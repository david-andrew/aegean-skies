#!/usr/bin/env python3
"""Replay the normal Porto Vecchio medicine delivery in a fresh, headless game.

After baking the game assets, run python3 tools/porto_replay.py --out DIR.
Add --capture to check the same tape with the world drawn and export an MP4.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from math import acos, degrees, dist, hypot, pi, remainder
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import monotonic

from replay_fuel import fuel_accuracy

ROOT = Path(__file__).resolve().parents[1]
TAPE = ROOT / "tools/porto_replay.input"
PROBE = ROOT / "tools/porto_replay_probe.jo"
ORIGIN, DESTINATION = 0, 2
MEDICINE_JOB, RECEIVER, REWARD = 3, 16, 4000
AGIOS_BERTH = (4898.567, 0.0, -4942.499)

# The exceptions name the corresponding findings in the dee8d063 game audit.
# Removing an exception makes its continuity check an ordinary failure.
EXPECTED: dict[str, int] = {}
LAST_FRAME = 17160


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
            for line in trace if line.startswith("PORTO ")
        ]


class MissingStage(Exception):
    """The tape ran out before a required event."""


class Receipt:
    def __init__(self, frames: list[Frame]):
        self.frames = frames
        self.lines: list[str] = []
        self.events: dict[str, int] = {}
        self.failed = False

    def record(self, result: str, label: str, frame: Frame, detail: str) -> None:
        self.lines.append(f"{result:5} f={frame.n:05}  {label} — {detail}")
        if result == "FAIL":
            self.failed = True

    def reach(self, label, predicate, detail, *, after=0, within=LAST_FRAME) -> Frame:
        candidates = [f for f in self.frames if after <= f.n <= after + within]
        if frame := next((f for f in candidates if predicate(f)), None):
            self.events[label] = frame.n
            self.record("PASS", label, frame, detail(frame) if callable(detail) else detail)
            return frame
        last = candidates[-1] if candidates else self.frames[-1]
        self.record(
            "FAIL", label, last,
            f"deadline {after + within}; mode={last['mode']} panel={last['ui']} "
            f"craft={last['plane']} job={last['state']} cargo={last['cargo']} "
            f"receiver={last['rpos']} tasks={last['tasks']} offers={last['offers']}",
        )
        raise MissingStage(label)

    def seam(self, label: str, frame: Frame, problem: str) -> None:
        finding = EXPECTED.get(label)
        if problem:
            detail = f"audit finding {finding}; {problem}" if finding else problem
            self.record("XFAIL" if finding else "FAIL", label, frame, detail)
        elif finding:
            self.record("FAIL", label, frame, f"unexpected pass; retire the finding {finding} exception")
        else:
            self.record("PASS", label, frame, "continuous")


def horizontal(a, b) -> float:
    return hypot(a[0] - b[0], a[2] - b[2])


def check_frames(receipt: Receipt) -> None:
    """Check every pair, with separate bounds for the marked transfer frames."""
    frames = receipt.frames
    opening_lot = frames[0]["cargo"].split(":")[:2]
    loaded_at = receipt.events.get("loaded", LAST_FRAME + 1)
    unload_at = receipt.events.get("request unload", LAST_FRAME + 1)
    for before, now in zip(frames, frames[1:]):
        problem = ""
        if now.n != before.n + 1:
            problem = "telemetry missed a frame"
        elif any(now[key] != frames[0][key] for key in ("person", "craft")):
            problem = "the pilot or aircraft identity changed"
        elif now.yes("crashed") or now.yes("capsized"):
            problem = "the aircraft was lost"
        elif float(now["fuel"]) > float(before["fuel"]) + 0.002:
            problem = "fuel increased despite the tape making no fuel purchase"
        elif now["state"] in ("open", "claimed") and (
            now["paid"] != "0" or now["received"] != "0" or now["purse"] != frames[0]["purse"]
        ):
            problem = "payment or delivered quantity changed before the signed receipt"
        elif now["state"] in ("open", "claimed"):
            fields = now["cargo"].split(":")
            if len(fields) != 6 or fields[:2] != opening_lot or fields[-1] != now["quantity"]:
                problem = "the original lot or its quantity changed before receipt"
            elif (fields[2] == "person") != (fields[4] != "-1"):
                problem = "the lot's physical custody and carrier disagree"
            elif fields[2] == "aircraft" and (not now.yes("loaded") or fields[3] != now["craft"]):
                problem = "the claimed load and aircraft hold disagree"
            elif loaded_at <= now.n < unload_at and fields[2] != "aircraft":
                problem = "the lot left the hold before the unload request"
            elif fields[2] == "person" and now["cargo"] == before["cargo"]:
                step = dist(now.point("cargo_at"), before.point("cargo_at"))
                if step > 0.35:
                    problem = f"the carried lot moved {step:.2f} m in one frame"
        if not problem and now["mode"] == before["mode"] == "walking":
            a, b = before.point("pilot"), now.point("pilot")
            if horizontal(a, b) > 0.12 or abs(a[1] - b[1]) > 0.35:
                problem = f"unexplained walking jump of {dist(a, b):.2f} m"
        if not problem and not (now.yes("moored") and not before.yes("moored")):
            travel = dist(before.point("plane"), now.point("plane"))
            speed = max(dist(f.point("v"), (0, 0, 0)) for f in (before, now))
            turn = abs(remainder(float(now["heading"]) - float(before["heading"]), 2 * pi))
            if travel > speed / 60 + 0.50:
                problem = f"aircraft moved {travel:.2f} m against {speed:.2f} m/s"
            elif turn > 0.21:
                problem = f"aircraft heading changed {turn:.2f} radians in one frame"
        if not problem and before.yes("camready") and now.yes("camready"):
            c0, c1 = before.point("cam"), now.point("cam")
            p1 = now.point("pilot")
            d0, d1 = before.point("camdir"), now.point("camdir")
            cam_step = dist(c0, c1)
            cam_ang = degrees(acos(max(-1.0, min(1.0, d0[0] * d1[0] + d0[1] * d1[1] + d0[2] * d1[2]))))
            cam_speed = max(dist(f.point("v"), (0, 0, 0)) for f in (before, now))
            if hypot(c1[0], c1[2]) < 50.0 and hypot(p1[0], p1[2]) > 500.0:
                problem = f"camera flashed to world origin ({c1[0]:.1f},{c1[1]:.1f},{c1[2]:.1f})"
            elif cam_step > max(0.55, cam_speed / 60 + 0.55):
                problem = f"camera jumped {cam_step:.2f} m in one frame"
            elif cam_ang > 8.0:
                problem = f"camera turned {cam_ang:.1f} deg in one frame"
        if problem:
            receipt.record("FAIL", "per-frame continuity", now, problem)
            return
    receipt.record("PASS", "per-frame continuity", frames[-1],
                   "walking, aircraft, camera, fuel, cargo identity and ledger across all consecutive frames")


def validate(frames: list[Frame]) -> Receipt:
    receipt = Receipt(frames)
    if not frames:
        receipt.lines.append("FAIL  no frame telemetry")
        receipt.failed = True
        return receipt
    if frames[-1].n != LAST_FRAME:
        receipt.record("FAIL", "complete tape", frames[-1], f"expected final frame {LAST_FRAME}")

    by_number = {f.n: f for f in frames}
    try:
        receipt.reach("fresh Porto quay",
                      lambda f: f["mode"] == "walking" and f.yes("moored") and f["state"] == "open"
                      and int(f["place"]) == ORIGIN and f["ui"] == "none" and f.n <= 1,
                      "the ordinary Gull and the unclaimed medicine lot", within=1)
        board = receipt.reach("read the notice", lambda f: f["ui"] == "handling" and int(f["board"]) == MEDICINE_JOB,
                              "walked to the board and selected Eleni's medicine notice", within=1350)
        claim = receipt.reach("claim", lambda f: f["state"] == "claimed" and f["carrier"] == "0"
                              and int(f["escrow"]) == REWARD,
                              "the player claimed the medicine with the funded escrow intact", after=board.n, within=180)
        carried = receipt.reach("loader takes the lot", lambda f: ":person:" in f["cargo"] and f["tasks"],
                                lambda f: f"lot {f['cargo']} in a named carrier's hands", after=claim.n, within=2400)
        loaded = receipt.reach("loaded", lambda f: f.yes("loaded") and ":aircraft:" in f["cargo"] and f.yes("moored"),
                               lambda f: f"same lot stowed in aircraft {f['craft']}", after=carried.n, within=5400)
        board_plane = receipt.reach("aboard", lambda f: f["mode"] == "aboard" and f.yes("loaded"),
                                    "pilot used the ordinary boarding action", after=loaded.n, within=1200)
        delta = dist(board_plane.point("pilot"), by_number[board_plane.n - 1].point("pilot"))
        receipt.seam("boarding", board_plane, f"pilot moved {delta:.2f} m to the seat in one frame" if delta > 0.35 else "")

        cast_off = receipt.reach("cast off", lambda f: not f.yes("moored") and not f.yes("rope") and f.yes("water"),
                                 "line released on the water", after=board_plane.n, within=600)
        water_run = receipt.reach("water run", lambda f: f.yes("water") and horizontal(f.point("v"), (0, 0, 0)) > 10,
                                   "the loaded aircraft accelerated past 10 m/s on its floats", after=cast_off.n, within=2400)
        airborne = receipt.reach("lift-off", lambda f: not f.yes("water") and f.point("plane")[1] > 5
                                 and float(f["fuel"]) < float(cast_off["fuel"]),
                                 lambda f: f"normal rotation and fuel burn; height {f.point('plane')[1]:.1f} m",
                                 after=water_run.n, within=3600)
        # The landing is a distinct crossing: an aborted rotation may touch the water again.
        stable = receipt.reach("crossing", lambda f: not f.yes("water") and f.point("plane")[1] > 15
                               and horizontal(f.point("plane"), airborne.point("plane")) > 600,
                               "same aircraft and medicine sustained in flight", after=airborne.n, within=2400)
        land = receipt.reach("water landing", lambda f: f.yes("water") and f["mode"] == "aboard"
                             and horizontal(f.point("plane"), AGIOS_BERTH) < 900,
                             lambda f: f"water contact outside Agios Nikolaos at {f['plane']}",
                             after=stable.n, within=4800)
        moor = receipt.reach("tied up", lambda f: f.yes("moored") and f.yes("rope")
                             and int(f["craft_place"]) == DESTINATION,
                             lambda f: f"arrived at Agios Nikolaos berth {f['dock']}", after=land.n, within=4200)
        # Compare simulation data at signature against the later independent tank readings.
        ok, detail = fuel_accuracy(float(claim["planned_litres"]), float(cast_off["fuel"]), float(moor["fuel"]))
        receipt.record("PASS" if ok else "FAIL", "medicine fuel reckoning", moor, detail)
        one_entry = all(int(f["petrol_notes"]) == int(f.n >= claim.n) for f in frames)
        dated = one_entry and claim.yes("note_dated")
        receipt.record("PASS" if dated else "FAIL", "dated notebook fuel entry", claim,
                       "one entry at the time of signing" if dated else "missing, undated or duplicate entry")
        moor_start = next(f for f in frames if land.n <= f.n <= moor.n and f.yes("moored"))
        delta = horizontal(moor_start.point("plane"), by_number[moor_start.n - 1].point("plane"))
        receipt.seam("mooring", moor_start, f"aircraft snapped {delta:.2f} m sideways to the berth" if delta > 0.5 else "")
        ashore = receipt.reach("ashore", lambda f: f["mode"] == "walking"
                               and int(f["place"]) == DESTINATION,
                               "pilot is on the destination quay", after=moor_start.n, within=900)
        before = by_number[ashore.n - 1]
        delta = dist(ashore.point("pilot"), before.point("pilot"))
        receipt.seam("step ashore", ashore, f"pilot moved {delta:.2f} m from seat to quay in one frame" if delta > 0.35 else "")
        await_receipt(receipt, ashore)
    except MissingStage as exc:
        receipt.lines.append(f"Later stages not reached after {exc}.")
    check_frames(receipt)
    return receipt


def await_receipt(receipt: Receipt, ashore: Frame) -> None:
    receiver = receipt.reach("meet Maria",
                             lambda f: int(f["receiver"]) == RECEIVER and f.yes("seen")
                             and dist(f.point("pilot"), f.point("rpos")) < 3.5
                             and ":handover" in f["offers"],
                             lambda f: f"receiver in reach {(f.n - ashore.n) / 60:.1f} s after stepping ashore; "
                                       f"offers {f['offers']}",
                             after=ashore.n, within=7200)
    accepted = receipt.reach("request unload", lambda f: int(f["handover"]) == MEDICINE_JOB or f.yes("collected"),
                             "Maria has the fetch task", after=receiver.n, within=300)
    receipt.reach("acknowledgement", lambda f: f.yes("fetching") and int(f["handover"]) == MEDICINE_JOB,
                  "Maria agrees to fetch the medicine", after=accepted.n, within=1)
    lot_id = receipt.frames[0]["cargo"].split(":", 1)[0]
    picked_up = receipt.reach("Maria takes the lot", lambda f: f["rcarrying"] == lot_id,
                              f"the original lot {lot_id} is in Maria's hands",
                              after=accepted.n, within=2400)
    if offer := next((f for f in receipt.frames if f.yes("offered_ride")), None):
        receipt.record("FAIL", "ride offer", offer, "Maria is still on the cargo job")
    if stale := next((f for f in receipt.frames if f.n >= picked_up.n and f.yes("fetching")), None):
        receipt.record("FAIL", "acknowledgement", stale, "Maria still promises to fetch a lot she collected")
    paid = receipt.reach("receipt", lambda f: f["state"] == "delivered" and f.yes("collected")
                         and f["received"] == f["quantity"] and int(f["paid"]) == REWARD and f["escrow"] == "0",
                         lambda f: f"Maria received {int(f['received']) / 1000:g} packages; paid {f['paid']} lepta once",
                         after=picked_up.n, within=600)
    early = next((f for f in receipt.frames if f["receipts"] != "0" and not f.yes("collected")), None)
    receipt.seam("handover", early or picked_up,
                 f"notebook logged the handover before collection; lot {early['cargo']}" if early else "")
    receipt.reach("notebook receipt", lambda f: f["receipts"] == "1", "one entry for Maria's medicine",
                  after=paid.n, within=0)
    if duplicate_note := next((f for f in receipt.frames if int(f["receipts"]) > 1), None):
        receipt.record("FAIL", "notebook receipt", duplicate_note, "duplicate entry for the same cargo")
    before_unload = next(f for f in receipt.frames if f.n == accepted.n - 1)
    if int(paid["purse"]) - int(before_unload["purse"]) != REWARD:
        receipt.record("FAIL", "single receipt", paid, "the purse change differs from the escrow payment")
    receipt.reach("walk on", lambda f: f["mode"] == "walking" and f["paid"] == paid["paid"]
                  and f["purse"] == paid["purse"] and horizontal(f.point("pilot"), paid.point("pilot")) > 0.5,
                  "pilot can move onward with the same payment", after=paid.n, within=900)
    if duplicate := next((f for f in receipt.frames if f.n > paid.n
                          and (f["paid"], f["purse"]) != (paid["paid"], paid["purse"])), None):
        receipt.record("FAIL", "single receipt", duplicate, "payment changed after final receipt")


def input_tape(conversation: bool = False) -> str:
    events = []
    for line in TAPE.read_text().splitlines():
        keys, _, comment = line.partition("#")
        if conversation and comment.strip().startswith("conversation input:"):
            keys = comment.strip().removeprefix("conversation input:")
        events.extend(keys.split())
    return " ".join(events)


def headless_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")
           and not k.startswith(("SLOPPY_", "AEGEAN_", "PORTO_REPLAY_"))}
    env.update(SLOPPY_THREADS="1", SLOPPY_NO_AUDIO="1", SLOPPY_JOYSTICK="0")
    return env


def run(probe: Path, out: Path, trace: Path, *, shots: Path | None = None, footage=(),
        conversation: bool = False) -> list[Frame]:
    env = headless_env()
    env.update(SLOPPY_FIXED_STEP="1", SLOPPY_SEED="5", SLOPPY_WINDOW="640x360", AEGEAN_QUALITY="low",
               SLOPPY_INPUT=input_tape(conversation), SLOPPY_FRAMES=str(LAST_FRAME))
    with tempfile.TemporaryDirectory(prefix="save-", dir=out) as save_dir, trace.open("w") as log:
        env["SLOPPY_SAVE_DIR"] = save_dir
        if shots:
            env.update(PORTO_REPLAY_CAPTURE=str(shots),
                       PORTO_REPLAY_RANGES=",".join(f"{a}-{b}" for a, b in footage))
        else:
            env.update(AEGEAN_NO_WORLD="1", SLOPPY_SOFTWARE="1")
        subprocess.run([probe], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                       timeout=900, check=True)
    return read_frames(trace)


def compare_conversation(dock: Receipt, talk: Receipt) -> None:
    if dock.failed or talk.failed:
        return
    agreed = talk.events["request unload"]
    before = next(f for f in talk.frames if f.n == agreed - 1)
    if before["ui"] != "talk":
        talk.record("FAIL", "conversation handover", before, "the request did not come from the conversation")
        return
    quay_receipt = next(f for f in dock.frames if f.n == dock.events["receipt"])
    spoken_receipt = next(f for f in talk.frames if f.n == talk.events["receipt"])
    fields = ("craft", "dock", "receiver", "rcarrying", "cargo", "received", "paid", "purse", "escrow", "receipts")
    different = [key for key in fields if quay_receipt[key] != spoken_receipt[key]]
    talk.record("FAIL" if different else "PASS", "conversation handover", spoken_receipt,
                f"receipts differ in {', '.join(different)}" if different else "same lot, recipient, notebook and payment")


def render_replay(probe: Path, out: Path, baseline: Receipt) -> None:
    events = baseline.events
    ranges = [
        (events["aboard"] - 90, events["aboard"] + 90),
        (events["lift-off"] - 120, events["lift-off"] + 180),
        (events["water landing"] - 90, events["ashore"] + 120),
        (events["request unload"] - 90, min(LAST_FRAME, events["receipt"] + 180)),
    ]
    names = ("boarding", "lift-off", "landing and tie-up", "receipt")
    required_events = (
        ("aboard",),
        ("lift-off",),
        ("water landing", "tied up", "ashore"),
        ("request unload", "receipt"),
    )
    clip = out / "porto-medicine.mp4"
    with tempfile.TemporaryDirectory(prefix="frames-", dir=out) as pending:
        shots = Path(pending)
        frames = run(probe, out, out / "capture-trace.log", shots=shots, footage=ranges)
        capture = validate(frames)
        (out / "capture-receipt.txt").write_text("\n".join(capture.lines) + "\n")
        if capture.failed:
            raise RuntimeError("The full-world replay failed. See capture-receipt.txt.")
        for (first, last), milestones in zip(ranges, required_events):
            for milestone in milestones:
                if not first <= capture.events[milestone] <= last:
                    raise RuntimeError(f"{milestone} fell outside its recorded excerpt. See capture-receipt.txt.")
        encode_excerpts(shots, clip, ranges)
    excerpts = []
    recorded = 0
    for name, (first, last) in zip(names, ranges):
        excerpts.append(f"{recorded / 30:05.2f} s  {name}, simulation frames {first}–{last}")
        recorded += (last // 2) - ((first + 1) // 2) + 1
    (out / "excerpts.txt").write_text("\n".join(excerpts) + "\n")
    print(clip)


def encode_excerpts(shots: Path, clip: Path, ranges) -> None:
    # An original frame every two simulation frames, with cuts only between the four excerpts.
    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe",
               "-framerate", "30", "-c:v", "png", "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for first, last in ranges:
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
    parser.add_argument("--capture", action="store_true", help="replay full-world footage headlessly and encode four excerpts")
    parser.add_argument("--compare-conversation", action="store_true",
                        help="replay the same delivery through Maria's dialogue and compare both receipts")
    parser.add_argument("--workers", type=int, default=1, help="parallel comparison runs (default 1)")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    probe = args.probe.resolve() if args.probe else out / "porto-replay"
    began = monotonic()
    trace = out / "trace.log"
    try:
        if not args.probe:
            with (out / "build.log").open("w") as log:
                env = dict(headless_env(), TMPDIR=str(out))
                subprocess.run(["sloppy", "build", PROBE, "--release", "-o", probe], cwd=ROOT,
                               env=env, stdout=log, stderr=subprocess.STDOUT, timeout=600, check=True)
        if args.compare_conversation and args.workers > 1:
            with ThreadPoolExecutor(max_workers=2) as pool:
                f_main = pool.submit(run, probe, out, trace)
                f_talk = pool.submit(run, probe, out, out / "conversation-trace.log", conversation=True)
                receipt = validate(f_main.result())
                talk_frames = f_talk.result()
            if not receipt.failed:
                talk = validate(talk_frames)
                compare_conversation(receipt, talk)
                (out / "conversation-receipt.txt").write_text("\n".join(talk.lines) + "\n")
                receipt.lines.append(talk.lines[-1])
                receipt.failed = talk.failed
        else:
            receipt = validate(run(probe, out, trace))
            if args.compare_conversation and not receipt.failed:
                talk = validate(run(probe, out, out / "conversation-trace.log", conversation=True))
                compare_conversation(receipt, talk)
                (out / "conversation-receipt.txt").write_text("\n".join(talk.lines) + "\n")
                receipt.lines.append(talk.lines[-1])
                receipt.failed = talk.failed
    except (subprocess.SubprocessError, OSError) as exc:
        receipt = validate(read_frames(trace) if trace.exists() else [])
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
