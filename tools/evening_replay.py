#!/usr/bin/env python3
"""Replay a dusk landing at Porto Vecchio, terrace drink, paid hotel stay across a
separate-process save/reload, overnight sleep, and dawn take-off using ordinary input.

After baking the game assets, run python3 tools/evening_replay.py --out DIR.
Add --capture to check the same tapes with the world drawn and export an MP4 of four excerpts.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from math import acos, degrees, dist, hypot, pi, remainder
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
TAPE_PART1 = ROOT / "tools/evening_replay.input"
TAPE_PART2 = ROOT / "tools/evening_replay_part2.input"
PROBE = ROOT / "tools/evening_replay_probe.jo"
PORTO = 0
PORTO_BERTH = (452.405, 0.0, -6263.062)
HOTEL_DESK = (375.668, 1.2, -6272.891)
ROOM_KEY = "0/hotel/sea-room"
ROOM_PRICE = 600

# Known seams from audit-1202-sol (dee8d063) and newly discovered evening-replay seams.
# Removing an exception turns that continuity seam into an ordinary failure.
EXPECTED: dict[str, str] = {
    "terrace sit (morning)": "audit-1202-sol finding 11",
    "post-skip npc snap": "new seam (src/townsfolk.jo:339)",
    "boarding (dusk)": "audit-1202-sol finding 1",
    "mooring (dusk)": "audit-1202-sol finding 1",
    "step ashore (dusk)": "audit-1202-sol finding 1",
    "npc quay-edge height drop": "new seam (src/townsfolk.jo:335)",
    "terrace sit (dusk)": "audit-1202-sol finding 11",
    "hotel room entry": "audit-1202-sol finding 9",
    "hotel room exit": "audit-1202-sol finding 9",
    "boarding (dawn)": "audit-1202-sol finding 1",
    "chase camera occlusion snap": "new seam (src/pilot.jo:869)",
}

PART1_LAST_FRAME = 14450
PART2_LAST_FRAME = 6280
STUCK_WAIT_LIMIT = 900  # 15 s without progress and without a visible reason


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
    with path.open() as trace:
        return [
            Frame(dict(field.split("=", 1) for field in line.split()[1:]))
            for line in trace if line.startswith("EVENING ")
        ]


class MissingStage(Exception):
    """The tape ran out before a required event."""


class Receipt:
    def __init__(self, part1: list[Frame], part2: list[Frame]):
        self.part1 = part1
        self.part2 = part2
        self.lines: list[str] = []
        self.events: dict[str, tuple[int, int]] = {}  # label -> (part, frame)
        self.failed = False

    def record(self, result: str, label: str, part: int, frame: Frame, detail: str) -> None:
        self.lines.append(f"{result:5} p{part} f={frame.n:05}  {label} — {detail}")
        if result == "FAIL":
            self.failed = True

    def reach(self, part: int, label: str, predicate, detail, *, after: int = 0, within: int = 20000) -> Frame:
        frames = self.part1 if part == 1 else self.part2
        candidates = [f for f in frames if after <= f.n <= after + within]
        if frame := next((f for f in candidates if predicate(f)), None):
            self.events[label] = (part, frame.n)
            self.record("PASS", label, part, frame, detail(frame) if callable(detail) else detail)
            return frame
        last = candidates[-1] if candidates else frames[-1]
        self.record(
            "FAIL", label, part, last,
            f"deadline {after + within}; mode={last['mode']} ui={last['ui']}/{last['lui']} "
            f"hour={last['hour']} plane={last['plane']} pilot={last['pilot']} "
            f"sit={last['sitting']} coming={last['coming']} served={last['served']} "
            f"room_paid={last['room_paid']} stay={last['stay']}/{last['stay_stage']} "
            f"offers={last['offers']} prompt={last['prompt']}",
        )
        raise MissingStage(label)

    def seam(self, part: int, label: str, frame: Frame, problem: str) -> None:
        ref = EXPECTED.get(label)
        if problem:
            detail = f"{ref}; {problem}" if ref else problem
            self.record("XFAIL" if ref else "FAIL", label, part, frame, detail)
        elif ref:
            self.record("FAIL", label, part, frame, f"unexpected pass; retire the {ref} exception")
        else:
            self.record("PASS", label, part, frame, "continuous")


def horizontal(a, b) -> float:
    return hypot(a[0] - b[0], a[2] - b[2])


def cam_jump(before: Frame, now: Frame) -> tuple[float, float]:
    c0, c1 = before.point("cam"), now.point("cam")
    d0, d1 = before.point("camdir"), now.point("camdir")
    step = dist(c0, c1)
    ang = degrees(acos(max(-1.0, min(1.0, d0[0] * d1[0] + d0[1] * d1[1] + d0[2] * d1[2]))))
    return step, ang


def _has_visible_reason(f: Frame) -> bool:
    if f.yes("title") or f.yes("paused") or f.yes("skip") or f.yes("save_busy"):
        return True
    if int(f["coming"]) > 0 or f["waiter"] != "0":
        return True
    if f.yes("stay") and int(f["room_going"]) >= 0:
        return True
    if f["ui"] != "none" and not (f["ui"] == "leisure" and f["lui"] in ("0", "15")):
        return True
    return False


def check_part_frames(
    receipt: Receipt,
    part: int,
    frames: list[Frame],
    seam_frames: dict[int, set[str]],
    opening_person: str,
    opening_craft: str,
    *,
    locked_purse: str | None = None,
) -> None:
    """Check every consecutive frame pair in one process run."""
    if not frames:
        return
    # Track post-TimeSkip catch-up frames (explicit player wait or overnight sleep advances world minutes).
    post_skip = 0
    stuck_frames = 0
    npc_snaps: list[tuple[Frame, float]] = []
    npc_drops: list[tuple[Frame, float]] = []
    cam_snaps: list[tuple[Frame, float]] = []
    for before, now in zip(frames, frames[1:]):
        if before.yes("skip"):
            post_skip = 6
        elif not now.yes("skip") and post_skip > 0:
            post_skip -= 1
        in_skip = now.yes("skip") or before.yes("skip")
        skip_grace = in_skip or post_skip > 0
        marked = seam_frames.get(now.n, set())

        problem = ""
        if now.n != before.n + 1:
            problem = "telemetry missed a frame"
        elif now["person"] != opening_person or now["craft"] != opening_craft:
            problem = "pilot or aircraft identity changed"
        elif now.yes("crashed") or now.yes("capsized"):
            problem = "the aircraft was lost"
        elif float(now["fuel"]) > float(before["fuel"]) + 0.002:
            problem = "fuel increased despite no fuel purchase"
        elif int(now["drink_tx"]) > 1:
            problem = f"drink charged {now['drink_tx']} times"
        elif int(now["room_tx"]) > 1:
            problem = f"room charged {now['room_tx']} times"
        elif locked_purse is not None and not now.yes("title") and now["purse"] != locked_purse:
            problem = f"purse changed from {locked_purse} to {now['purse']} with no purchase"

        # Origin flash checks (always active outside title screen).
        if not problem and not now.yes("title"):
            p1 = now.point("pilot")
            c1 = now.point("cam")
            if hypot(p1[0], p1[2]) < 25.0:
                problem = f"pilot flashed to world origin ({p1[0]:.1f},{p1[1]:.1f},{p1[2]:.1f})"
            elif now.yes("camready") and hypot(c1[0], c1[2]) < 50.0 and hypot(p1[0], p1[2]) > 500.0:
                problem = f"camera flashed to world origin ({c1[0]:.1f},{c1[1]:.1f},{c1[2]:.1f})"
            elif now.yes("npc_orig"):
                problem = "an in-world NPC flashed to world origin"
            elif now.yes("ves_orig"):
                problem = "a vessel flashed to world origin"

        # Pilot continuity (skip title screen load and marked seams).
        if not problem and not now.yes("title") and not before.yes("title") and not marked:
            if now.yes("stay") and before.yes("stay"):
                step = dist(before.point("pilot"), now.point("pilot"))
                if step > 0.15:
                    problem = f"unexplained room pilot jump of {step:.2f} m"
            elif now["mode"] == before["mode"] == "walking" and not now.yes("stay") and not before.yes("stay"):
                a, b = before.point("pilot"), now.point("pilot")
                if horizontal(a, b) > 0.12 or abs(a[1] - b[1]) > 0.35:
                    problem = f"unexplained walking jump of {dist(a, b):.2f} m"

        # Aircraft continuity.
        if not problem and not now.yes("title") and not before.yes("title") and "moor" not in marked:
            travel = dist(before.point("plane"), now.point("plane"))
            speed = max(dist(f.point("v"), (0, 0, 0)) for f in (before, now))
            turn = abs(remainder(float(now["heading"]) - float(before["heading"]), 2 * pi))
            if travel > speed / 60 + 0.50:
                problem = f"aircraft moved {travel:.2f} m against {speed:.2f} m/s"
            elif turn > 0.21:
                problem = f"aircraft heading changed {turn:.2f} rad in one frame"

        # Camera continuity.
        if not problem and not now.yes("title") and not before.yes("title") and not marked:
            if before.yes("camready") and now.yes("camready"):
                cs, ca = cam_jump(before, now)
                cam_speed = max(dist(f.point("v"), (0, 0, 0)) for f in (before, now))
                cam_limit = max(0.55, cam_speed / 60 + 0.55)
                if cs > cam_limit:
                    if (
                        now["mode"] == "aboard" and now.yes("water") and ca <= 2.0 and cs <= 1.5
                        and "chase camera occlusion snap" in EXPECTED
                    ):
                        cam_snaps.append((now, cs))
                    else:
                        problem = f"camera jumped {cs:.2f} m in one frame"
                elif ca > 8.0:
                    problem = f"camera turned {ca:.1f} deg in one frame"

        # Vessel continuity (outside non-visible time skip catch-up).
        if not problem and not now.yes("title") and not before.yes("title") and not skip_grace:
            ves_exc = float(now["ves_exc"])
            if ves_exc > 0.0:
                problem = f"vessel {now['ves_who']} jumped {now['ves_max']} m (+{ves_exc:.2f} m over speed cap) at {now['ves_at']}"

        # In-scene NPC continuity (outside explicit time-skip catch-up).
        if not problem and not now.yes("title") and not before.yes("title") and not skip_grace:
            npc_max = float(now["npc_max"])
            if npc_max > 0.35:
                npc_h = float(now.fields.get("npc_hmax", now["npc_max"]))
                npc_v = float(now.fields.get("npc_vmax", "0"))
                if npc_h > 10.0 and "post-skip npc snap" in EXPECTED:
                    npc_snaps.append((now, npc_h))
                elif npc_h <= 0.25 and npc_v > 0.35 and "npc quay-edge height drop" in EXPECTED:
                    npc_drops.append((now, npc_v))
                else:
                    problem = f"NPC {now['npc_who']} jumped {npc_max:.2f} m (h={npc_h:.2f} v={npc_v:.2f}) at {now['npc_at']}"

        # Bounded wait check: no long motionless stall without an explicit visible reason.
        if not problem and not now.yes("title") and not before.yes("title"):
            moved = (
                dist(before.point("pilot"), now.point("pilot")) > 0.005
                or dist(before.point("plane"), now.point("plane")) > 0.02
                or abs(float(now["yaw"]) - float(before["yaw"])) > 0.002
                or now["ui"] != before["ui"]
                or now["lui"] != before["lui"]
                or now["mode"] != before["mode"]
                or now["stay"] != before["stay"]
                or now["sitting"] != before["sitting"]
                or now["room_focus"] != before["room_focus"]
            )
            if moved or _has_visible_reason(now):
                stuck_frames = 0
            else:
                stuck_frames += 1
                if stuck_frames > STUCK_WAIT_LIMIT:
                    problem = f"stuck without visible reason for {stuck_frames / 60:.1f} s"

        if problem:
            receipt.record("FAIL", f"part {part} per-frame continuity", part, now, problem)
            return

    if cam_snaps:
        first, step_m = cam_snaps[0]
        extra = f" (+{len(cam_snaps) - 1} more)" if len(cam_snaps) > 1 else ""
        receipt.seam(
            part,
            "chase camera occlusion snap",
            first,
            f"chase camera pulled inward {step_m:.2f} m in one frame during harbour taxi turn{extra}",
        )
    if npc_snaps:
        first, dist_m = npc_snaps[0]
        extra = f" (+{len(npc_snaps) - 1} more)" if len(npc_snaps) > 1 else ""
        receipt.seam(
            part,
            "post-skip npc snap",
            first,
            f"person {first['npc_who']} snapped {dist_m:.2f} m to {first['npc_at']} after camera turn{extra}",
        )
    if npc_drops:
        first, drop_m = npc_drops[0]
        extra = f" (+{len(npc_drops) - 1} more)" if len(npc_drops) > 1 else ""
        receipt.seam(
            part,
            "npc quay-edge height drop",
            first,
            f"person {first['npc_who']} stepped {drop_m:.2f} m vertically at {first['npc_at']}{extra}",
        )
    receipt.record(
        "PASS",
        f"part {part} per-frame continuity",
        part,
        frames[-1],
        "pilot, aircraft, camera, NPC, vessel, origin-flash, payment and wait bounds across all consecutive frames",
    )


def validate(part1: list[Frame], part2: list[Frame]) -> Receipt:
    receipt = Receipt(part1, part2)
    if not part1:
        receipt.lines.append("FAIL  no part 1 frame telemetry")
        receipt.failed = True
        return receipt
    if not part2:
        receipt.lines.append("FAIL  no part 2 frame telemetry")
        receipt.failed = True
        return receipt
    if part1[-1].n != PART1_LAST_FRAME:
        receipt.record("FAIL", "part 1 complete tape", 1, part1[-1], f"expected final frame {PART1_LAST_FRAME}")
    if part2[-1].n != PART2_LAST_FRAME:
        receipt.record("FAIL", "part 2 complete tape", 2, part2[-1], f"expected final frame {PART2_LAST_FRAME}")

    p1_by = {f.n: f for f in part1}
    p2_by = {f.n: f for f in part2}
    p1_seams: dict[int, set[str]] = {}
    p2_seams: dict[int, set[str]] = {}
    mark = lambda table, n, tag: table.setdefault(n, set()).add(tag)
    reloaded_purse: str | None = None

    try:
        # --- Part 1: Fresh game -> dusk flight & landing -> terrace drink -> room payment -> save Slot 1 ---
        start = receipt.reach(
            1, "fresh Porto quay",
            lambda f: f["mode"] == "walking" and f.yes("moored") and int(f["place"]) == PORTO
            and f["ui"] == "none" and f.n <= 1,
            lambda f: f"ordinary Gull at Porto Vecchio; purse {f['purse']} lepta",
            within=1,
        )
        m_sit = receipt.reach(
            1, "morning terrace seat",
            lambda f: f["sitting"] == "hotel" and f["ui"] == "leisure",
            "walked to Hotel Ancora terrace to pass the day to dusk",
            after=start.n, within=2200,
        )
        mark(p1_seams, m_sit.n, "sit")
        cs, ca = cam_jump(p1_by[m_sit.n - 1], m_sit)
        ps = dist(p1_by[m_sit.n - 1].point("pilot"), m_sit.point("pilot"))
        receipt.seam(
            1, "terrace sit (morning)", m_sit,
            f"pilot moved {ps:.2f} m and camera cut {cs:.2f} m / {ca:.1f} deg on sit"
            if (ps > 0.12 or cs > 0.55 or ca > 8.0) else "",
        )
        dusk_ready = receipt.reach(
            1, "waited to dusk",
            lambda f: float(f["hour"]) >= 17.5 and not f.yes("skip") and f["sitting"] == "none",
            lambda f: f"clock reached {float(f['hour']):.2f} h and stood up for the dusk flight",
            after=m_sit.n, within=1500,
        )
        d_board = receipt.reach(
            1, "dusk aboard",
            lambda f: f["mode"] == "aboard" and f.yes("moored"),
            "walked back to the Gull and boarded",
            after=dusk_ready.n, within=2400,
        )
        mark(p1_seams, d_board.n, "board")
        delta = dist(d_board.point("pilot"), p1_by[d_board.n - 1].point("pilot"))
        receipt.seam(
            1, "boarding (dusk)", d_board,
            f"pilot moved {delta:.2f} m to the seat in one frame" if delta > 0.35 else "",
        )
        d_cast = receipt.reach(
            1, "dusk cast off",
            lambda f: not f.yes("moored") and not f.yes("rope") and f.yes("water"),
            "line released on the water at dusk",
            after=d_board.n, within=600,
        )
        d_run = receipt.reach(
            1, "dusk water run",
            lambda f: f.yes("water") and horizontal(f.point("v"), (0, 0, 0)) > 10,
            "Gull accelerated past 10 m/s on its floats",
            after=d_cast.n, within=2400,
        )
        d_air = receipt.reach(
            1, "dusk lift-off",
            lambda f: not f.yes("water") and f.point("plane")[1] > 5 and float(f["fuel"]) < float(d_cast["fuel"]),
            lambda f: f"airborne at {float(f['hour']):.2f} h; height {f.point('plane')[1]:.1f} m",
            after=d_run.n, within=2400,
        )
        d_leg = receipt.reach(
            1, "dusk short leg",
            lambda f: not f.yes("water") and f.point("plane")[1] > 30
            and horizontal(f.point("plane"), d_air.point("plane")) > 600,
            lambda f: f"sustained dusk flight at {f.point('plane')[1]:.1f} m",
            after=d_air.n, within=1500,
        )
        d_land = receipt.reach(
            1, "dusk water landing",
            lambda f: f.yes("water") and f["mode"] == "aboard" and not f.yes("crashed")
            and 17.5 <= float(f["hour"]) <= 20.5
            and horizontal(f.point("plane"), PORTO_BERTH) < 900,
            lambda f: f"dusk water contact outside Porto Vecchio at {float(f['hour']):.2f} h ({f['plane']})",
            after=d_leg.n, within=2400,
        )
        d_moor = receipt.reach(
            1, "dusk tied up",
            lambda f: f.yes("moored") and f.yes("rope") and int(f["craft_place"]) == PORTO,
            lambda f: f"moored at Porto Vecchio berth {f['dock']}",
            after=d_land.n, within=1800,
        )
        d_moor_start = next(f for f in part1 if d_land.n <= f.n <= d_moor.n and f.yes("moored"))
        mark(p1_seams, d_moor_start.n, "moor")
        delta = horizontal(d_moor_start.point("plane"), p1_by[d_moor_start.n - 1].point("plane"))
        receipt.seam(
            1, "mooring (dusk)", d_moor_start,
            f"aircraft snapped {delta:.2f} m to the berth" if delta > 0.5 else "",
        )
        d_ashore = receipt.reach(
            1, "dusk ashore",
            lambda f: f["mode"] == "walking" and int(f["place"]) == PORTO,
            "stepped ashore onto Porto Vecchio quay at dusk",
            after=d_moor_start.n, within=90,
        )
        mark(p1_seams, d_ashore.n, "ashore")
        delta = dist(d_ashore.point("pilot"), p1_by[d_ashore.n - 1].point("pilot"))
        receipt.seam(
            1, "step ashore (dusk)", d_ashore,
            f"pilot moved {delta:.2f} m from seat to quay in one frame" if delta > 0.35 else "",
        )

        # Terrace drink at Hotel Ancora.
        t_sit = receipt.reach(
            1, "terrace table seat",
            lambda f: f["sitting"] == "hotel" and f["ui"] == "leisure",
            "walked to Hotel Ancora and sat at a terrace table",
            after=d_ashore.n, within=2400,
        )
        mark(p1_seams, t_sit.n, "sit")
        cs, ca = cam_jump(p1_by[t_sit.n - 1], t_sit)
        ps = dist(p1_by[t_sit.n - 1].point("pilot"), t_sit.point("pilot"))
        receipt.seam(
            1, "terrace sit (dusk)", t_sit,
            f"pilot moved {ps:.2f} m and camera cut {cs:.2f} m / {ca:.1f} deg on sit"
            if (ps > 0.12 or cs > 0.55 or ca > 8.0) else "",
        )
        ordered = receipt.reach(
            1, "order drink",
            lambda f: int(f["drink_tx"]) == 1 and int(f["drink_cents"]) > 0
            and (int(f["coming"]) == 1 or int(f["served"]) == 1),
            lambda f: f"ordered {f['coming_items'] if f['coming_items'] != 'none' else p1_by.get(f.n + 1, f)['coming_items']} for {f['drink_cents']} lepta (1 ledger entry)",
            after=t_sit.n, within=300,
        )
        pre_order = p1_by[ordered.n - 1]
        drink_cost = int(ordered["drink_cents"])
        if int(pre_order["purse"]) - int(ordered["purse"]) != drink_cost:
            receipt.record("FAIL", "single drink payment", 1, ordered, "purse change differs from drink charge")
        if int(ordered["keeper_purse"]) - int(pre_order["keeper_purse"]) != drink_cost:
            receipt.record("FAIL", "single drink payment", 1, ordered, "keeper purse change differs from drink charge")

        served = receipt.reach(
            1, "receive drink",
            lambda f: int(f["served"]) == 1 and int(f["coming"]) == 0 and int(f["drink_tx"]) == 1,
            lambda f: f"waiter delivered {f['served_items']} after {(f.n - ordered.n) / 60:.1f} s",
            after=ordered.n, within=2400,
        )

        # Desk room payment + save to Slot 1.
        desk = receipt.reach(
            1, "hotel desk offer",
            lambda f: f["ui"] == "leisure" and f["lui"] == "2" and not f.yes("room_paid"),
            "walked to Hotel Ancora desk and asked for a room",
            after=served.n, within=1200,
        )
        paid_room = receipt.reach(
            1, "pay for room",
            lambda f: f.yes("room_paid") and f["booking"] == ROOM_KEY
            and int(f["room_tx"]) == 1 and int(f["room_cents"]) == ROOM_PRICE,
            lambda f: f"booked {f['booking']} until minute {f['booking_until']} for {f['room_cents']} lepta",
            after=desk.n, within=240,
        )
        pre_room = p1_by[paid_room.n - 1]
        if int(pre_room["purse"]) - int(paid_room["purse"]) != ROOM_PRICE:
            receipt.record("FAIL", "single room payment", 1, paid_room, "purse change differs from room rate")
        if int(paid_room["keeper_purse"]) - int(pre_room["keeper_purse"]) != ROOM_PRICE:
            receipt.record("FAIL", "single room payment", 1, paid_room, "keeper purse change differs from room rate")

        saved = receipt.reach(
            1, "save slot 1",
            lambda f: f.yes("slot0") and not f.yes("save_busy") and "Saved_in_slot_1" in f["save_note"],
            lambda f: f"saved at purse={f['purse']} booking={f['booking']} until={f['booking_until']}",
            after=paid_room.n, within=600,
        )

        # --- Part 2: Separate process -> Title Continue -> verify booking -> room & sleep -> dawn takeoff ---
        title = receipt.reach(
            2, "title screen",
            lambda f: f.yes("title") and f.yes("slot0"),
            "separate process sees Slot 1 on the title screen",
            within=120,
        )
        reloaded = receipt.reach(
            2, "reload slot 1",
            lambda f: not f.yes("title") and f["mode"] == "walking" and int(f["place"]) == PORTO,
            lambda f: f"loaded Slot 1 at {float(f['hour']):.2f} h; booking={f['booking']} until={f['booking_until']}",
            after=title.n, within=450,
        )
        reloaded_purse = reloaded["purse"]
        # Verify booking persistence and zero duplicate payment across process boundary.
        persist_problems = []
        if not reloaded.yes("room_paid"):
            persist_problems.append("room_paid=false after reload")
        if reloaded["booking"] != saved["booking"]:
            persist_problems.append(f"booking {reloaded['booking']} != {saved['booking']}")
        if reloaded["booking_until"] != saved["booking_until"]:
            persist_problems.append(f"booking_until {reloaded['booking_until']} != {saved['booking_until']}")
        if reloaded["purse"] != saved["purse"]:
            persist_problems.append(f"purse {reloaded['purse']} != {saved['purse']}")
        if reloaded["room_tx"] != "1" or reloaded["drink_tx"] != "1":
            persist_problems.append(f"ledger counts room_tx={reloaded['room_tx']} drink_tx={reloaded['drink_tx']}")
        if persist_problems:
            receipt.record("FAIL", "booking survives reload", 2, reloaded, "; ".join(persist_problems))
        else:
            receipt.record(
                "PASS", "booking survives reload", 2, reloaded,
                f"room_paid=true, {reloaded['booking']} until minute {reloaded['booking_until']}, "
                f"purse={reloaded['purse']}, drink_tx=1, room_tx=1 across separate process",
            )

        # Enter hotel room, sleep overnight, wake at dawn, exit downstairs.
        in_room = receipt.reach(
            2, "enter hotel room",
            lambda f: f.yes("stay") and f["ui"] == "leisure" and f["lui"] == "15",
            "used desk offer to go upstairs into the paid sea room",
            after=reloaded.n, within=450,
        )
        mark(p2_seams, in_room.n, "room_enter")
        ps = dist(p2_by[in_room.n - 1].point("pilot"), in_room.point("pilot"))
        cs, ca = cam_jump(p2_by[in_room.n - 1], in_room)
        receipt.seam(
            2, "hotel room entry", in_room,
            f"pilot cut {ps:.2f} m and camera cut {cs:.2f} m / {ca:.1f} deg upstairs (no stair/threshold walk)"
            if (ps > 0.35 or cs > 0.55 or ca > 8.0) else "",
        )
        asleep = receipt.reach(
            2, "sleep overnight",
            lambda f: f.yes("stay") and f["stay_stage"] == "asleep" and f.yes("skip") and f.yes("skip_vis"),
            lambda f: f"lying in bed; visible sleep timelapse started at {float(f['hour']):.2f} h",
            after=in_room.n, within=600,
        )
        woke = receipt.reach(
            2, "wake at dawn",
            lambda f: f.yes("stay") and not f.yes("skip") and f.yes("stay_slept")
            and f["stay_stage"] == "morning" and 6.5 <= float(f["hour"]) <= 8.0,
            lambda f: f"woke in room at {float(f['hour']):.2f} h (stage={f['stay_stage']})",
            after=asleep.n, within=900,
        )
        left_room = receipt.reach(
            2, "exit hotel room",
            lambda f: not f.yes("stay") and f["mode"] == "walking" and f["ui"] == "none",
            lambda f: f"walked to door and returned downstairs at {float(f['hour']):.2f} h",
            after=woke.n, within=600,
        )
        mark(p2_seams, left_room.n, "room_exit")
        ps = dist(p2_by[left_room.n - 1].point("pilot"), left_room.point("pilot"))
        cs, ca = cam_jump(p2_by[left_room.n - 1], left_room)
        receipt.seam(
            2, "hotel room exit", left_room,
            f"pilot cut {ps:.2f} m and camera cut {cs:.2f} m / {ca:.1f} deg downstairs to desk"
            if (ps > 0.35 or cs > 0.55 or ca > 8.0) else "",
        )

        # Walk back to the Gull, board, cast off, and take off at dawn.
        dawn_board = receipt.reach(
            2, "dawn aboard",
            lambda f: f["mode"] == "aboard" and f.yes("moored"),
            "walked from Hotel Ancora back to the Gull and boarded at dawn",
            after=left_room.n, within=2600,
        )
        mark(p2_seams, dawn_board.n, "board")
        delta = dist(dawn_board.point("pilot"), p2_by[dawn_board.n - 1].point("pilot"))
        receipt.seam(
            2, "boarding (dawn)", dawn_board,
            f"pilot moved {delta:.2f} m to the seat in one frame" if delta > 0.35 else "",
        )
        dawn_cast = receipt.reach(
            2, "dawn cast off",
            lambda f: not f.yes("moored") and not f.yes("rope") and f.yes("water"),
            "line released on the water at dawn",
            after=dawn_board.n, within=600,
        )
        dawn_run = receipt.reach(
            2, "dawn water run",
            lambda f: f.yes("water") and horizontal(f.point("v"), (0, 0, 0)) > 10,
            "Gull accelerated past 10 m/s on its floats at dawn",
            after=dawn_cast.n, within=2400,
        )
        dawn_air = receipt.reach(
            2, "dawn lift-off",
            lambda f: not f.yes("water") and f.point("plane")[1] > 5
            and float(f["fuel"]) < float(dawn_cast["fuel"])
            and 6.5 <= float(f["hour"]) <= 8.5,
            lambda f: f"airborne at dawn ({float(f['hour']):.2f} h); height {f.point('plane')[1]:.1f} m",
            after=dawn_run.n, within=2400,
        )
        receipt.reach(
            2, "dawn climb",
            lambda f: not f.yes("water") and f.point("plane")[1] > 15
            and horizontal(f.point("plane"), dawn_air.point("plane")) > 250,
            lambda f: f"climbing cleanly over the dawn sea at {f.point('plane')[1]:.1f} m",
            after=dawn_air.n, within=900,
        )
    except MissingStage as exc:
        receipt.lines.append(f"Later stages not reached after {exc}.")

    check_part_frames(receipt, 1, part1, p1_seams, part1[0]["person"], part1[0]["craft"])
    check_part_frames(
        receipt, 2, part2, p2_seams, part1[0]["person"], part1[0]["craft"],
        locked_purse=reloaded_purse,
    )
    return receipt


def input_tape(path: Path) -> str:
    events = []
    for line in path.read_text().splitlines():
        keys, _, _comment = line.partition("#")
        events.extend(keys.split())
    return " ".join(events)


def headless_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")
           and not k.startswith(("SLOPPY_", "AEGEAN_", "EVENING_REPLAY_"))}
    env.update(SLOPPY_THREADS="1", SLOPPY_NO_AUDIO="1", SLOPPY_JOYSTICK="0")
    return env


def run_two_part(
    probe: Path,
    out: Path,
    trace1: Path,
    trace2: Path,
    *,
    shots1: Path | None = None,
    footage1=(),
    shots2: Path | None = None,
    footage2=(),
) -> tuple[list[Frame], list[Frame]]:
    with tempfile.TemporaryDirectory(prefix="save-", dir=out) as save_dir:
        # Process 1: fresh new game -> save Slot 1.
        env1 = headless_env()
        env1.update(
            SLOPPY_FIXED_STEP="1", SLOPPY_SEED="5", SLOPPY_WINDOW="640x360", AEGEAN_QUALITY="low",
            SLOPPY_SAVE_DIR=save_dir, SLOPPY_INPUT=input_tape(TAPE_PART1), SLOPPY_FRAMES=str(PART1_LAST_FRAME),
        )
        if shots1:
            env1.update(
                EVENING_REPLAY_CAPTURE=str(shots1),
                EVENING_REPLAY_PRELOAD="180",
                EVENING_REPLAY_RANGES=",".join(f"{a}-{b}" for a, b in footage1),
            )
        else:
            env1.update(AEGEAN_NO_WORLD="1", SLOPPY_SOFTWARE="1")
        with trace1.open("w") as log:
            subprocess.run([probe], cwd=ROOT, env=env1, stdout=log, stderr=subprocess.STDOUT, timeout=1200, check=True)

        # Process 2: separate process loading Slot 1 from the real title screen.
        env2 = headless_env()
        env2.update(
            SLOPPY_FIXED_STEP="1", SLOPPY_SEED="5", SLOPPY_WINDOW="640x360", AEGEAN_QUALITY="low",
            AEGEAN_TITLE="1", SLOPPY_SAVE_DIR=save_dir, SLOPPY_INPUT=input_tape(TAPE_PART2),
            SLOPPY_FRAMES=str(PART2_LAST_FRAME),
        )
        if shots2:
            env2.update(
                EVENING_REPLAY_CAPTURE=str(shots2),
                EVENING_REPLAY_PRELOAD="180",
                EVENING_REPLAY_RANGES=",".join(f"{a}-{b}" for a, b in footage2),
            )
        else:
            env2.update(AEGEAN_NO_WORLD="1", SLOPPY_SOFTWARE="1")
        with trace2.open("w") as log:
            subprocess.run([probe], cwd=ROOT, env=env2, stdout=log, stderr=subprocess.STDOUT, timeout=1200, check=True)
    return read_frames(trace1), read_frames(trace2)


def render_replay(probe: Path, out: Path, baseline: Receipt) -> None:
    ev = baseline.events
    ranges1 = [
        (max(0, ev["dusk water landing"][1] - 120), min(PART1_LAST_FRAME, ev["dusk ashore"][1] + 90)),
        (max(0, ev["terrace table seat"][1] - 60), min(PART1_LAST_FRAME, ev["receive drink"][1] + 90)),
    ]
    ranges2 = [
        (max(0, ev["enter hotel room"][1] - 60), min(PART2_LAST_FRAME, ev["exit hotel room"][1] + 90)),
        (max(0, ev["dawn lift-off"][1] - 180), min(PART2_LAST_FRAME, ev["dawn climb"][1] + 90)),
    ]
    names = ("dusk landing", "terrace drink", "room and wake", "dawn take-off")
    req1 = (("dusk water landing", "dusk tied up", "dusk ashore"), ("terrace table seat", "order drink", "receive drink"))
    req2 = (("enter hotel room", "sleep overnight", "wake at dawn", "exit hotel room"), ("dawn lift-off", "dawn climb"))
    clip = out / "evening-replay.mp4"
    with tempfile.TemporaryDirectory(prefix="frames-p1-", dir=out) as p1_dir, \
            tempfile.TemporaryDirectory(prefix="frames-p2-", dir=out) as p2_dir:
        s1, s2 = Path(p1_dir), Path(p2_dir)
        f1, f2 = run_two_part(
            probe, out, out / "capture-part1.log", out / "capture-part2.log",
            shots1=s1, footage1=ranges1, shots2=s2, footage2=ranges2,
        )
        capture = validate(f1, f2)
        (out / "capture-receipt.txt").write_text("\n".join(capture.lines) + "\n")
        if capture.failed:
            raise RuntimeError("The full-world evening replay failed. See capture-receipt.txt.")
        for (first, last), milestones in zip(ranges1, req1):
            for m in milestones:
                if not first <= capture.events[m][1] <= last:
                    raise RuntimeError(f"{m} fell outside its recorded Part 1 excerpt.")
        for (first, last), milestones in zip(ranges2, req2):
            for m in milestones:
                if not first <= capture.events[m][1] <= last:
                    raise RuntimeError(f"{m} fell outside its recorded Part 2 excerpt.")
        encode_excerpts([(s1, r) for r in ranges1] + [(s2, r) for r in ranges2], clip)
    excerpts = []
    recorded = 0
    for name, (part, (first, last)) in zip(names, [(1, r) for r in ranges1] + [(2, r) for r in ranges2]):
        excerpts.append(f"{recorded / 30:05.2f} s  {name}, part {part} simulation frames {first}–{last}")
        recorded += (last // 2) - ((first + 1) // 2) + 1
    (out / "excerpts.txt").write_text("\n".join(excerpts) + "\n")
    print(clip)


def encode_excerpts(segments: list[tuple[Path, tuple[int, int]]], clip: Path) -> None:
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe",
        "-framerate", "30", "-c:v", "png", "-i", "-", "-an", "-c:v", "libx264",
        "-threads", "2", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        assert encoder.stdin is not None
        for shots, (first, last) in segments:
            for n in range(first + first % 2, last + 1, 2):
                with (shots / f"{n:06}.png").open("rb") as frame:
                    shutil.copyfileobj(frame, encoder.stdin)
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("ffmpeg did not complete the review clip")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--probe", type=Path, help="use an existing release probe in this checkout")
    parser.add_argument("--capture", action="store_true",
                        help="replay full-world footage headlessly and encode four excerpts")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    probe = args.probe.resolve() if args.probe else out / "evening-replay"
    began = monotonic()
    trace1 = out / "part1-trace.log"
    trace2 = out / "part2-trace.log"
    try:
        if not args.probe:
            with (out / "build.log").open("w") as log:
                env = dict(headless_env(), TMPDIR=str(out))
                subprocess.run(["sloppy", "build", PROBE, "--release", "-o", probe], cwd=ROOT,
                               env=env, stdout=log, stderr=subprocess.STDOUT, timeout=600, check=True)
        part1, part2 = run_two_part(probe, out, trace1, trace2)
        receipt = validate(part1, part2)
    except (subprocess.SubprocessError, OSError) as exc:
        receipt = validate(read_frames(trace1) if trace1.exists() else [],
                           read_frames(trace2) if trace2.exists() else [])
        receipt.lines.append(f"FAIL  process did not complete: {exc}")
        receipt.failed = True
    result = "\n".join(receipt.lines + [f"Elapsed {monotonic() - began:.1f} seconds"]) + "\n"
    (out / "receipt.txt").write_text(result)
    print(result, end="")
    if args.capture and not receipt.failed:
        render_replay(probe, out, receipt)
    return int(receipt.failed)


if __name__ == "__main__":
    raise SystemExit(main())
