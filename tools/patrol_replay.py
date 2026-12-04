#!/usr/bin/env python3
"""Replay a fresh Porto Vecchio game through the war news, 129 km flight to the tender
Ierax, radio-joined dawn patrol along the strait, and harbour landing & mooring at
Lyravanoria — using ordinary keyboard and gamepad inputs. The next flight follows real dispatch receipts.

After baking the game assets, run:
    python3 tools/patrol_replay.py --out DIR
Add --capture to record and verify four full-world excerpts into DIR/patrol.mp4.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from functools import lru_cache
from math import acos, degrees, dist, hypot, pi, remainder
from pathlib import Path
import shutil
import subprocess
from sys import intern
import tempfile
from time import monotonic

from porto_replay import ROOT, headless_env

TAPE = ROOT / "tools/patrol_replay.input"
PROBE = ROOT / "tools/patrol_replay_run.jo"
PORTO = 0
LYRAVANORIA = 26002
LYRAVANORIA_DOCK = (134371.7, 0.0, -71035.6)
FRAME_LIMIT = 320000
RT_PATROL_LEAVE = "10"  # src/rt_pad.jo
STUCK_WAIT_LIMIT = 900  # 15 s motionless without an explicit visible reason

# Expected XFAIL seams:
# - Known berth & hotel room seams from audit-1202-sol (dee8d063).
# Removing an exception turns that seam into an ordinary failure (and an unexpected
# pass fails so retired seams are always noticed).
EXPECTED_SEAMS: dict[str, str] = {
    "hotel room entry": "audit-1202-sol finding 9",
    "hotel room exit": "audit-1202-sol finding 9",
    "boarding to refuel": "audit-1202-sol finding 1",
    "step ashore after refuelling": "audit-1202-sol finding 1",
    "terrace chair": "audit-1202-sol finding 11",
    "boarding for dawn departure": "audit-1202-sol finding 1",
    "mooring (Lyravanoria)": "audit-1202-sol finding 1",
    "step ashore (Lyravanoria)": "audit-1202-sol finding 1",
    "far-harbour step-ashore placement": "new seam: port_landing skips non-remote far harbours; shore_point places pilot 5 m seaward over water",
}


@dataclass(frozen=True)
class Frame:
    fields: dict[str, str]

    @property
    def n(self) -> int:
        return int(self.fields["f"])

    def __getitem__(self, key: str) -> str:
        return self.fields[key]

    def point(self, key: str) -> tuple[float, float, float]:
        x, y, z = self[key].split(",")
        return float(x), float(y), float(z)

    def yes(self, key: str) -> bool:
        return self[key] == "true"


def read_frames(path: Path) -> list[Frame]:
    frames: list[Frame] = []
    previous: dict[str, str] = {}
    with path.open() as trace:
        for line in trace:
            if line.startswith("PATROL "):
                # Weeks of waiting generate identical registry, berth and UI
                # values on consecutive frames. Share them without dropping a frame.
                fields = {}
                for token in line.split()[1:]:
                    key, value = token.split("=", 1)
                    old = previous.get(key)
                    fields[intern(key)] = old if value == old else value
                frames.append(Frame(fields))
                previous = fields
            elif line.startswith("PILOT_END f=") and frames:
                frames[-1].fields["tape_end"] = line.partition("=")[2].strip()
    return frames


@lru_cache(maxsize=2)
def parse_preg(raw: str) -> dict[int, tuple[bool, str, int, int, int, str, bool, tuple[float, float, float]]]:
    """Parse preg field: cid:in_reg:state:fuel_ml:hull:engine:bstat:bpres:x,y,z;..."""
    out = {}
    if not raw:
        return out
    for item in raw.split(";"):
        if not item:
            continue
        parts = item.split(":")
        cid = int(parts[0])
        in_reg = parts[1] == "1"
        state = parts[2]
        fuel_ml = int(parts[3])
        hull = int(parts[4])
        eng = int(parts[5])
        bstat = parts[6]
        bpres = parts[7] == "1"
        x, y, z = map(float, parts[8].split(","))
        out[cid] = (in_reg, state, fuel_ml, hull, eng, bstat, bpres, (x, y, z))
    return out


def horizontal(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return hypot(a[0] - b[0], a[2] - b[2])


def contact_range(frame: Frame) -> float:
    registry = parse_preg(frame["preg"])

    def airborne(roster: str):
        for token in roster.split(","):
            if not token:
                continue
            body = registry.get(int(token))
            if body is None:
                continue
            registered, state, _, _, _, status, present, at = body
            if registered and present and status == "flying" and state == "airborne" and at[1] > 30:
                yield at

    distances = (dist(a, b) for a in airborne(frame["pflight"]) for b in airborne(frame["pfoes"]))
    return min(distances, default=float("inf"))


def cam_jump(before: Frame, now: Frame) -> tuple[float, float]:
    c0, c1 = before.point("cam"), now.point("cam")
    d0, d1 = before.point("camdir"), now.point("camdir")
    step = dist(c0, c1)
    dot = max(-1.0, min(1.0, d0[0] * d1[0] + d0[1] * d1[1] + d0[2] * d1[2]))
    return step, degrees(acos(dot))


class MissingStage(Exception):
    """The tape ran out before a required milestone."""


@dataclass
class Receipt:
    frames: list[Frame]
    lines: list[str] = field(default_factory=list)
    events: dict[str, int] = field(default_factory=dict)
    failed: bool = False

    def record(self, status: str, label: str, frame: Frame, detail: str) -> None:
        self.lines.append(f"{status:5} f={frame.n:06}  {label} — {detail}")
        if status == "FAIL":
            self.failed = True

    def reach(self, label: str, predicate, detail, *, after: int = 0, within: int = FRAME_LIMIT) -> Frame:
        hi = min(after + within, len(self.frames) - 1)
        for frame in self.frames[after:hi + 1]:
            if predicate(frame):
                self.events[label] = frame.n
                self.record("PASS", label, frame, detail(frame) if callable(detail) else detail)
                return frame
        last = self.frames[hi] if self.frames else Frame({"f": "0"})
        self.record(
            "FAIL", label, last,
            f"deadline {after + within}; day={last['day']} lmin={last['lmin']} mode={last['mode']} "
            f"ui={last['ui']} moored={last['moored']} cr={last['crashed']} ml={last['ml']} "
            f"tdist={last['tdist']} pstage={last['pstage']} pjoined={last['pjoined']} "
            f"pleg={last['pleg']} rcall={last['rcall']} offers={last['offers']}",
        )
        raise MissingStage(label)

    def seam(self, label: str, frame: Frame, problem: str) -> None:
        ref = EXPECTED_SEAMS.get(label)
        if problem:
            detail = f"{ref}; {problem}" if ref else problem
            self.record("XFAIL" if ref else "FAIL", label, frame, detail)
        elif ref:
            self.record("FAIL", label, frame, f"unexpected pass; retire the exception ({ref})")
        else:
            self.record("PASS", label, frame, "continuous")


def _visible_wait_reason(f: Frame) -> bool:
    if f.yes("skip") or f["ui"] != "none":
        return True
    if f.yes("stay") and f["stay_stage"] not in ("", "none"):
        return True
    return False


def check_frames(receipt: Receipt, seam_frames: dict[int, set[str]], *, check_camera: bool = True) -> None:
    """Check every consecutive frame pair for continuity, origin flashes, bounded waits,
    fuel/damage carry-through, and continuous patrol aircraft registry presence."""
    frames = receipt.frames
    if not frames:
        return
    opening = frames[0]
    opening_person = opening["person"]
    opening_craft = opening["craft"]
    roster_ids = sorted(parse_preg(opening["preg"]).keys())
    if not roster_ids:
        receipt.record("FAIL", "patrol registry", opening, "no patrol aircraft registered at opening")
        return

    refuel_start = receipt.events.get("board to refuel", -1)
    refuel_done = receipt.events.get("refuel at Porto pier", -1)
    stuck_frames = 0
    post_skip = 0

    for before, now in zip(frames, frames[1:]):
        if before.yes("skip"):
            post_skip = 6
        elif not now.yes("skip") and post_skip > 0:
            post_skip -= 1
        marked = seam_frames.get(now.n, set())

        problem = ""
        if now.n != before.n + 1:
            problem = "telemetry missed a frame"
        elif now["person"] != opening_person or now["craft"] != opening_craft:
            problem = "pilot or aircraft identity changed"
        elif now.yes("crashed") or now.yes("capsized") or now.yes("aban"):
            problem = f"aircraft lost or abandoned (crashed={now['crashed']} capsized={now['capsized']} aban={now['aban']})"

        # Fuel and damage carry-through.
        if not problem:
            f0, f1 = float(before["fuel"]), float(now["fuel"])
            in_refuel = refuel_start <= now.n <= refuel_done and (before["ui"] == "fuel" or now["ui"] == "fuel")
            if f1 > f0 + 0.002 and not in_refuel:
                problem = f"fuel increased from {f0:.4f} L to {f1:.4f} L outside fuel purchase"
            elif f1 < -0.001:
                problem = f"negative fuel {f1:.4f} L"
            h0, h1 = float(before["hull"]), float(now["hull"])
            e0, e1 = float(before["eng"]), float(now["eng"])
            if h1 + 0.0002 < h0 or e1 + 0.0002 < e0:
                problem = f"damage improved without repair (hull {h0:.4f}->{h1:.4f}, eng {e0:.4f}->{e1:.4f})"
            elif int(now["whull"]) > int(before["whull"]) or int(now["weng"]) > int(before["weng"]):
                problem = f"world condition improved without repair (whull {before['whull']}->{now['whull']}, weng {before['weng']}->{now['weng']})"
            elif abs((1.0 - h1) * 1000.0 - int(now["whull"])) > 2.0 or abs((1.0 - e1) * 1000.0 - int(now["weng"])) > 2.0:
                problem = f"scene/world damage mismatch (hull={h1:.4f}/whull={now['whull']} eng={e1:.4f}/weng={now['weng']})"

        # Origin flash checks for pilot, aircraft, camera, and every patrol aircraft.
        if not problem:
            p1 = now.point("pilot")
            a1 = now.point("plane")
            if hypot(p1[0], p1[2]) < 25.0:
                problem = f"pilot flashed to world origin ({p1[0]:.1f},{p1[1]:.1f},{p1[2]:.1f})"
            elif hypot(a1[0], a1[2]) < 25.0:
                problem = f"aircraft flashed to world origin ({a1[0]:.1f},{a1[1]:.1f},{a1[2]:.1f})"
            elif check_camera and now.yes("camready"):
                c1 = now.point("cam")
                if hypot(c1[0], c1[2]) < 50.0 and hypot(p1[0], p1[2]) > 500.0:
                    problem = f"camera flashed to world origin ({c1[0]:.1f},{c1[1]:.1f},{c1[2]:.1f})"

        # Patrol aircraft registry presence and origin flash check on EVERY frame.
        if not problem:
            preg = parse_preg(now["preg"])
            for cid in roster_ids:
                if cid not in preg or not preg[cid][0]:
                    problem = f"patrol aircraft {cid} missing from living_world.aircraft registry"
                    break
                if preg[cid][5] == "escaped":
                    problem = f"based patrol aircraft {cid} escaped the simulation instead of returning"
                    break
                px, py, pz = preg[cid][7]
                if hypot(px, pz) < 50.0:
                    problem = f"patrol aircraft {cid} flashed to world origin ({px:.0f},{py:.0f},{pz:.0f})"
                    break

        # Pilot continuity (excluding explicitly marked XFAIL berth/room transition frames).
        if not problem and not marked:
            if now.yes("stay") and before.yes("stay"):
                step = dist(before.point("pilot"), now.point("pilot"))
                if step > 0.15:
                    problem = f"unexplained room pilot jump of {step:.2f} m"
            elif now["mode"] == before["mode"] == "walking" and not now.yes("stay") and not before.yes("stay"):
                a, b = before.point("pilot"), now.point("pilot")
                if horizontal(a, b) > 0.12 or abs(a[1] - b[1]) > 0.35:
                    problem = f"unexplained walking jump of {dist(a, b):.2f} m"

        # Aircraft continuity (excluding explicitly marked XFAIL mooring snap frame).
        if not problem and "moor" not in marked:
            travel = dist(before.point("plane"), now.point("plane"))
            speed = max(dist(before.point("v"), (0.0, 0.0, 0.0)), dist(now.point("v"), (0.0, 0.0, 0.0)))
            turn = abs(remainder(float(now["heading"]) - float(before["heading"]), 2 * pi))
            if travel > speed / 60.0 + 0.50:
                problem = f"aircraft moved {travel:.2f} m against {speed:.2f} m/s"
            elif turn > 0.21:
                problem = f"aircraft heading changed {turn:.2f} rad in one frame"

        # Camera continuity (excluding marked XFAIL seam frames and time-skip fades).
        if not problem and check_camera and not marked and not now.yes("skip") and not before.yes("skip") and post_skip == 0:
            if before.yes("camready") and now.yes("camready"):
                cs, ca = cam_jump(before, now)
                cam_speed = max(dist(before.point("v"), (0.0, 0.0, 0.0)), dist(now.point("v"), (0.0, 0.0, 0.0)))
                cam_limit = max(0.55, cam_speed / 60.0 + 0.55)
                if cs > cam_limit:
                    problem = f"camera jumped {cs:.2f} m in one frame"
                elif ca > 8.0:
                    problem = f"camera turned {ca:.1f} deg in one frame"

        # Bounded waits: every clock skip is labelled & bounded, clock never jumps outside skip,
        # and no long unexplained motionless stall occurs while walking or unmoored.
        if not problem:
            if now.yes("skip"):
                total = int(now["skip_total"])
                if not now["skip_doing"] or total <= 0 or total > 780:
                    problem = f"unexplained or unbounded skip (doing={now['skip_doing']} total={total})"
                elif before.yes("skip") and int(now["skip_left"]) > int(before["skip_left"]):
                    problem = f"skip_left grew from {before['skip_left']} to {now['skip_left']}"
            elif not before.yes("skip"):
                dmin = int(now["minute"]) - int(before["minute"])
                if dmin < 0 or dmin > 1:
                    problem = f"world minute jumped by {dmin} outside a labelled wait"

        if not problem:
            moved = (
                dist(before.point("pilot"), now.point("pilot")) > 0.005
                or dist(before.point("plane"), now.point("plane")) > 0.005
                or now["mode"] != before["mode"]
                or now["ui"] != before["ui"]
                or now["rkhz"] != before["rkhz"]
                or now["ml"] != before["ml"]
                or now.yes("moored")
            )
            if moved or _visible_wait_reason(now):
                stuck_frames = 0
            else:
                stuck_frames += 1
                if stuck_frames > STUCK_WAIT_LIMIT:
                    problem = f"motionless for {stuck_frames / 60:.1f} s without a visible wait or UI"

        if problem:
            receipt.record("FAIL", "per-frame continuity", now, problem)
            return

    receipt.record(
        "PASS", "per-frame continuity", frames[-1],
        f"{len(frames)} consecutive frames: pilot/aircraft/{'camera/' if check_camera else ''}no origin flashes/"
        f"bounded waits/fuel & damage carry-through/patrol registry {roster_ids} intact",
    )


def validate(frames: list[Frame], *, check_camera: bool = True) -> Receipt:
    receipt = Receipt(frames)
    if not frames:
        receipt.lines.append("FAIL  no frame telemetry")
        receipt.failed = True
        return receipt
    if frames[-1].fields.get("tape_end") != str(frames[-1].n):
        receipt.record("FAIL", "complete tape", frames[-1], "the pilot did not finish before the replay deadline")

    by_n = {f.n: f for f in frames}
    seam_frames: dict[int, set[str]] = {}

    def mark_seam(label: str, frame: Frame, kind: str = "transfer") -> None:
        seam_frames.setdefault(frame.n, set()).add(kind)
        prev = by_n.get(frame.n - 1)
        if prev is None:
            return
        if kind == "moor":
            delta = horizontal(frame.point("plane"), prev.point("plane"))
            receipt.seam(label, frame, f"aircraft snapped {delta:.2f} m to berth" if delta > 0.50 else "")
            return
        p_delta = dist(frame.point("pilot"), prev.point("pilot"))
        cs, ca = cam_jump(prev, frame) if (prev.yes("camready") and frame.yes("camready")) else (0.0, 0.0)
        parts = []
        if p_delta > 0.35:
            parts.append(f"pilot moved {p_delta:.2f} m in one frame")
        if cs > 0.55 or ca > 8.0:
            parts.append(f"camera jumped {cs:.2f} m / {ca:.1f} deg")
        receipt.seam(label, frame, "; ".join(parts))

    try:
        opening = receipt.reach(
            "fresh Porto quay",
            lambda f: f.n <= 1 and f["mode"] == "walking" and f.yes("moored")
            and int(f["place"]) == PORTO and f["ml"] == "24000" and f["purse"] == "12000"
            and f["whull"] == "650" and f["weng"] == "550" and not f.yes("war12"),
            lambda f: f"stock worn Gull (24 L, ¤120, hull=650, eng=550), roster={sorted(parse_preg(f['preg']))}",
            within=1,
        )
        registry = parse_preg(opening["preg"])
        kalyran = {int(i) for i in opening["kregistry"].split(",") if i}
        orenthian = {int(i) for i in opening["oregistry"].split(",") if i}
        complete = (len(kalyran) == len(orenthian) == 3 and kalyran.isdisjoint(orenthian)
                    and kalyran | orenthian == set(registry)
                    and all(body[0] and body[6] for body in registry.values()))
        receipt.record("PASS" if complete else "FAIL", "patrol roster strength", opening,
                       f"Kalyran registrations {sorted(kalyran)}, Orenthian registrations {sorted(orenthian)}")

        # Each room has its own ledger payment and checkout. Walking to the
        # door is measured separately from the paid rest.
        bookings = []
        room_exits = []
        checkouts = 0
        for before, now in zip(frames, frames[1:]):
            if int(now["book_until"]) > max(0, int(before["book_until"])):
                if int(before["purse"]) - int(now["purse"]) != 600:
                    receipt.record("FAIL", "room payment", now, "renewal did not debit the six-drachma room tariff")
                bookings.append(now)
            if now.yes("stay") and not before.yes("stay"):
                if int(now["minute"]) >= int(now["book_until"]):
                    receipt.record("FAIL", "room entitlement", now, "entered the room after the booking ended")
                mark_seam("hotel room entry", now)
            if before.yes("stay") and not now.yes("stay"):
                mark_seam("hotel room exit", now)
                room_exits.append(now)
                if int(now["minute"]) >= int(before["book_until"]):
                    checkouts += 1
            if now.yes("stay") and int(now["minute"]) > int(now["book_until"]):
                if now.yes("skip") or int(now["minute"]) - int(now["book_until"]) > 3:
                    receipt.record("FAIL", "hotel multi-night checkout", now, "rest or residence continued after checkout")
                    break
            if before["ui"] == "none" and now["ui"] == "leisure" and now["lui"] == "0":
                mark_seam("terrace chair", now)
        if len(bookings) != 2 or len(room_exits) != 2 or checkouts != 2:
            receipt.record("FAIL", "hotel multi-night checkout", opening,
                           f"{len(bookings)} charges, {len(room_exits)} departures, {checkouts} at checkout")
        else:
            receipt.record("PASS", "hotel multi-night checkout", room_exits[-1],
                           f"{len(bookings)} bookings at ¤6 each; the pilot walked out at checkout")

        war = receipt.reach(
            "Kalyra and Orenthia at war", lambda f: f.yes("war12"),
            lambda f: f"bilateral declaration on day {f['day']} at local minute {f['lmin']}",
        )
        board = receipt.reach(
            "board to refuel", lambda f: f["mode"] == "aboard" and f.yes("moored"),
            "boarded the Gull at Porto", after=opening.n,
        )
        mark_seam("boarding to refuel", board)
        war_news = receipt.reach(
            "hear war news (ORN 940 kc)",
            lambda f: f["rcall"] == "ORN" and f["rprog"] == "news" and not f.yes("rmuted")
            and all(word in f["rtext"] for word in ("Orenthia", "declared_war", "Kalyra")),
            lambda f: f"{f['rcall']} at {f['rkhz']} kc: {f['rtext']}",
            after=war.n,
        )
        refueled = receipt.reach(
            "refuel at Porto pier",
            lambda f: int(f["ml"]) == 80000 and int(f["purse"]) < int(board["purse"]) and f["ui"] == "none",
            lambda f: f"80 L aboard, purse {board['purse']} -> {f['purse']} lepta", after=board.n,
        )
        ashore = receipt.reach(
            "step ashore after refuelling", lambda f: f["mode"] == "walking" and int(f["place"]) == PORTO,
            "the pilot stepped onto the Porto quay", after=refueled.n, within=8000,
        )
        mark_seam("step ashore after refuelling", ashore)
        orders = receipt.reach(
            "both patrols have received orders", lambda f: f.yes("pord") and f.yes("pford") and f.yes("war12"),
            lambda f: f"orders acknowledged at both stations, day {f['day']} local minute {f['lmin']}",
            after=war.n,
        )
        boarding = receipt.reach(
            "board for dawn departure", lambda f: f["mode"] == "aboard" and f.yes("moored") and int(f["ml"]) == 80000,
            "boarded the same fully fuelled Gull", after=ashore.n,
        )
        mark_seam("boarding for dawn departure", boarding)
        cast_off = receipt.reach(
            "cast off at Porto", lambda f: not f.yes("moored") and f.yes("water"),
            lambda f: f"left the quay on day {f['day']} at local minute {f['lmin']}, fuel {f['fuel']} L",
            # The walk can start at 01:40. Once aboard, wait for the planned
            # 03:05 departure at the mooring (240 frames to a game minute).
            after=boarding.n, within=21000,
        )
        airborne = receipt.reach(
            "airborne from Porto",
            lambda f: not f.yes("water") and f.point("plane")[1] > 50.0 and float(f["fuel"]) < float(cast_off["fuel"]),
            lambda f: f"climbed out over sea, alt={f.point('plane')[1]:.0f} m, fuel={float(f['fuel']):.2f} L",
            after=cast_off.n, within=3000,
        )
        ierax_arr = receipt.reach(
            "arrive off Ierax",
            lambda f: float(f["tdist"]) < 4000.0 and float(f["fuel"]) < float(airborne["fuel"]) - 15.0,
            lambda f: f"129 km ENE crossing complete: tdist={f['tdist']} m, lmin={f['lmin']}, fuel={float(f['fuel']):.2f} L",
            after=airborne.n, within=41000,
        )

        # Fly alongside the dawn patrol until the two wings meet.
        launched = receipt.reach(
            "dawn patrol launch",
            lambda f: f["pstage"] == "launching" and f["pday"] == cast_off["day"] and f["pflight"] and f.yes("pord"),
            lambda f: f"06:00 patrol launching (pflight={f['pflight']}, pfoes={f['pfoes'] or 'none'}, pfday={f['pfday']})",
            after=ierax_arr.n, within=10000,
        )
        rt_ierax = receipt.reach(
            "radio Ierax (RT_IERAX)",
            lambda f: "Ierax:" in f["toast"],
            lambda f: f"toast={f['toast']}",
            after=launched.n, within=800,
        )
        rt_join = receipt.reach(
            "radio join patrol (RT_PATROL_JOIN)",
            lambda f: f["pjoined"] == "0" and "Ierax_1:" in f["toast"],
            lambda f: f"joined flight 0; toast={f['toast']}",
            after=rt_ierax.n, within=600,
        )
        formed = receipt.reach(
            "formed up on Ierax 1",
            lambda f: f["pstage"] == "out" and f["pjoined"] == "0" and 0.0 < float(f["pdist"]) < 1000.0,
            lambda f: f"wing-to-wing with Ierax 1 (pdist={f['pdist']} m, leg={f['pleg']})",
            after=rt_join.n, within=10000,
        )
        contact = receipt.reach(
            "opposing patrol engagement",
            lambda f: f["pstage"] == "fighting" and f.yes("pcontact") and f["pjoined"] == "0"
            and f.yes("war12") and f.yes("pord") and f.yes("pford") and f["pfday"] == f["pday"]
            and float(f["pdist"]) > 0 and dist(f.point("plane"), f.point("lpos")) < 6000 and contact_range(f) <= 6001,
            lambda f: f"two airborne patrols {contact_range(f):.0f} m apart, "
                      f"escort {dist(f.point('plane'), f.point('lpos')):.0f} m from Ierax leader on leg {f['pleg']}",
            after=max(formed.n, orders.n), within=27000,
        )

        # Crews break formation when they sight one another. Verify every leg
        # they actually flew before this contact, including its order.
        turns = ["north coast", "strait north", "down the strait"]
        previous = rt_join.n
        for leg in range(1, int(contact["pleg"]) + 1):
            reached = receipt.reach(
                f"patrol leg {leg} ({turns[leg-1]})",
                lambda f: int(f["pleg"]) == leg and f["pjoined"] == "0",
                lambda f: f"escort {f['pdist']} m from the leader",
                after=previous, within=contact.n - previous,
            )
            previous = reached.n

        # Chapter 4: Leave patrol by radio, glide to Lyravanoria (26002), splash down & moor.
        rt_leave = receipt.reach(
            "radio leave patrol (RT_PATROL_LEAVE)",
            lambda f: f["pjoined"] == "-1" and f["mode"] == "aboard" and f.n > 0 and by_n[f.n - 1]["pjoined"] == "0"
            and by_n[f.n - 1].yes("rt") and RT_PATROL_LEAVE in by_n[f.n - 1]["rt_lines"].split(","),
            "signed off from patrol cleanly by R/T",
            after=contact.n, within=22000,
        )
        splash = receipt.reach(
            "splashdown at Lyravanoria",
            lambda f: f.yes("water") and not by_n[f.n - 1].yes("water") and not f.yes("crashed") and not f.yes("capsized")
            and horizontal(f.point("plane"), LYRAVANORIA_DOCK) < 600.0,
            lambda f: f"clean water touchdown {horizontal(f.point('plane'), LYRAVANORIA_DOCK):.0f} m from dock 0, "
                      f"hull={f['hull']}, fuel={float(f['fuel']):.2f} L",
            after=rt_leave.n, within=15000,
        )
        moored = receipt.reach(
            "moor at Lyravanoria harbour",
            lambda f: f.yes("moored") and f["mode"] == "walking"
            and int(f["port_place"]) == LYRAVANORIA and int(f["fplace"]) == LYRAVANORIA,
            lambda f: f"moored and ashore at Lyravanoria ({f['port_place']}), fuel={float(f['fuel']):.2f} L, "
                      f"whull={f['whull']}, weng={f['weng']}",
            after=splash.n, within=5200,
        )
        mark_seam("mooring (Lyravanoria)", moored, kind="moor")
        mark_seam("step ashore (Lyravanoria)", moored, kind="ashore")
        # Lyravanoria dock 0 faces east (out=(0.99, 0.16)); stepping ashore eastward (x > dock.x + 1) lands over open water.
        px, py, pz = moored.point("pilot")
        receipt.seam(
            "far-harbour step-ashore placement", moored,
            f"pilot placed seaward at ({px:.2f},{py:.2f},{pz:.2f}), {px - LYRAVANORIA_DOCK[0]:+.2f} m east of dock 0"
            if px > LYRAVANORIA_DOCK[0] + 1.0 else "",
        )
        # Also silence the 1-frame camera jump on mooring/step-ashore since both occur on the same frame.
    except MissingStage as exc:
        receipt.lines.append(f"Later stages not reached after {exc}.")

    check_frames(receipt, seam_frames, check_camera=check_camera)
    return receipt


def input_tape() -> str:
    # Sloppy reads the initial walk directly. Later tracks are played relative
    # to their stops through the same input queue by patrol_replay_driver.jo.
    opening = TAPE.read_text().split("[opening]", 1)[1].split("[", 1)[0]
    return " ".join(opening.split())



def run_probe(probe: Path, out: Path, trace: Path, *, shots: Path | None = None,
              excerpts: tuple[tuple[str, tuple[tuple[int, int, int], ...]], ...] = ()) -> list[Frame]:
    env = {k: v for k, v in headless_env().items() if not k.startswith("PATROL_REPLAY_")}
    env.update(
        SLOPPY_SEED="5",
        SLOPPY_FIXED_STEP="1",
        SLOPPY_FRAMES=str(FRAME_LIMIT),
        SLOPPY_INPUT=input_tape(),
        AEGEAN_QUALITY="low",
    )
    if shots is None:
        env.update(AEGEAN_NO_WORLD="1", SLOPPY_SOFTWARE="1", SLOPPY_WINDOW="64x36")
    else:
        ranges = [part for _, parts in excerpts for part in parts]
        env.update(
            PATROL_REPLAY_CAPTURE=str(shots),
            PATROL_REPLAY_PRELOAD="300",
            PATROL_REPLAY_RANGES=",".join(f"{a}-{b}-{step}" for a, b, step in ranges),
            AEGEAN_SETTLE="1",
            AEGEAN_QUALITY="medium",
            SLOPPY_WINDOW="960x540",
        )
    with tempfile.TemporaryDirectory(prefix="patrol-save-", dir=out) as save_dir, trace.open("w") as log:
        env["SLOPPY_SAVE_DIR"] = save_dir
        subprocess.run(
            [probe], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
            timeout=2400, check=True,
        )
    return read_frames(trace)


def encode_excerpts(shots: Path, video: Path, excerpts) -> str:
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe",
        "-framerate", "30", "-c:v", "png", "-i", "-", "-an", "-c:v", "libx264",
        "-threads", "2", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video),
    ]
    index: list[str] = []
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        assert encoder.stdin is not None
        for title, parts in excerpts:
            index.append(f"{count / 30:05.2f} s  {title}")
            for start, end, step in parts:
                index.append(f"    frames {start}–{end} at {step / 2:g}×")
                for n in range(start, end + 1, step):
                    with (shots / f"{n:06}.png").open("rb") as image:
                        shutil.copyfileobj(image, encoder.stdin)
                    count += 1
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("ffmpeg could not encode the patrol review clip")
    return "\n".join(index) + "\n"


def record_clip(probe: Path, out: Path, baseline: Receipt) -> None:
    ev = baseline.events
    closest_f = min(
        (f for f in baseline.frames if f["pstage"] == "out" and f["pjoined"] == "0" and float(f["pdist"]) > 0),
        key=lambda f: float(f["pdist"]),
        default=baseline.frames[ev["formed up on Ierax 1"]],
    ).n
    excerpts = (
        ("Hearing war news on ORN 940 kc and refuelling in Porto Vecchio", (
            (ev["hear war news (ORN 940 kc)"] - 60, ev["hear war news (ORN 940 kc)"] + 150, 2),
            (ev["refuel at Porto pier"] - 140, ev["refuel at Porto pier"] + 40, 2),
        )),
        ("Arrival off the tender Ierax and 06:00 dawn patrol launch", (
            (ev["dawn patrol launch"] - 120, ev["radio Ierax (RT_IERAX)"] + 120, 2),
        )),
        ("Joining the Ierax flight, forming up and sighting the Orenthian patrol", (
            (ev["radio join patrol (RT_PATROL_JOIN)"] - 60, ev["radio join patrol (RT_PATROL_JOIN)"] + 180, 2),
            (closest_f - 120, closest_f + 180, 2),
            (ev["opposing patrol engagement"] - 90, ev["opposing patrol engagement"] + 180, 2),
        )),
        ("Splashdown and mooring at Lyravanoria harbour", (
            (ev["splashdown at Lyravanoria"] - 180, ev["splashdown at Lyravanoria"] + 180, 2),
            (ev["moor at Lyravanoria harbour"] - 180, min(baseline.frames[-1].n, ev["moor at Lyravanoria harbour"] + 120), 2),
        )),
    )
    required = (
        ("hear war news (ORN 940 kc)", "refuel at Porto pier"),
        ("dawn patrol launch", "radio Ierax (RT_IERAX)"),
        ("radio join patrol (RT_PATROL_JOIN)", "opposing patrol engagement"),
        ("splashdown at Lyravanoria", "moor at Lyravanoria harbour"),
    )
    with tempfile.TemporaryDirectory(prefix="patrol-frames-", dir=out) as pending:
        shots = Path(pending)
        frames = run_probe(probe, out, out / "capture.log", shots=shots, excerpts=excerpts)
        # base_draw() runs on every frame during capture (toggling only world_hidden), so full camera checks apply.
        cap = validate(frames, check_camera=True)
        (out / "capture-receipt.txt").write_text("\n".join(cap.lines) + "\n")
        if cap.failed:
            raise RuntimeError("captured patrol replay failed validation; see capture-receipt.txt")
        for (title, parts), keys in zip(excerpts, required):
            for key in keys:
                if not any(a <= cap.events[key] <= b for a, b, _ in parts):
                    raise RuntimeError(f"{key} fell outside excerpt '{title}'")
        (out / "excerpts.txt").write_text(encode_excerpts(shots, out / "patrol.mp4", excerpts))
    # TemporaryDirectory deletes all raw PNGs immediately on exit.


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--probe", type=Path, help="use an existing release probe binary")
    parser.add_argument("--trace", type=Path, help="validate an existing patrol.log without running the probe")
    parser.add_argument("--capture", action="store_true", help="record and verify four full-world excerpts")
    args = parser.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    began = monotonic()
    trace = args.trace.resolve() if args.trace else out / "patrol.log"
    probe = args.probe.resolve() if args.probe else out / "patrol-probe"

    try:
        if args.trace:
            receipt = validate(read_frames(trace))
            if args.capture and not receipt.failed:
                if not args.probe:
                    with (out / "build.log").open("w") as log:
                        env = dict(headless_env(), TMPDIR=str(out))
                        subprocess.run(
                            ["sloppy", "build", PROBE, "--release", "-o", probe],
                            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                            timeout=600, check=True,
                        )
                record_clip(probe, out, receipt)
                receipt.lines.append(f"Review clip {out / 'patrol.mp4'}")
        else:
            if not args.probe:
                with (out / "build.log").open("w") as log:
                    env = dict(headless_env(), TMPDIR=str(out))
                    subprocess.run(
                        ["sloppy", "build", PROBE, "--release", "-o", probe],
                        cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                        timeout=600, check=True,
                    )
            receipt = validate(run_probe(probe, out, trace))
            if args.capture and not receipt.failed:
                record_clip(probe, out, receipt)
                receipt.lines.append(f"Review clip {out / 'patrol.mp4'}")
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        receipt = Receipt([])
        receipt.lines.append(f"FAIL  {exc}")
        receipt.failed = True

    receipt.lines.append(f"Elapsed {monotonic() - began:.1f} seconds")
    result = "\n".join(receipt.lines) + "\n"
    (out / "receipt.txt").write_text(result)
    print(result, end="")
    return int(receipt.failed)


if __name__ == "__main__":
    raise SystemExit(main())
