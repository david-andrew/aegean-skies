#!/usr/bin/env python3
"""Fly a fresh Porto Gull through a sea rescue and an independent shore flare.
Two timing controls stay with the radio responder or leave the wreck after its low pass.

Bake the game assets, then run python3 tools/recovery_replay.py --out DIR.
--capture also records four full-world excerpts and validates the captured run.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import monotonic

from porto_replay import ROOT, headless_env
from recovery_replay_checks import LAST, read_trace, validate

PROBE = ROOT / "tools/recovery_replay_probe.jo"
# Source frames at 60 Hz. Keep the rescue swimmer in view until aboard. The
# fourth excerpt accelerates only the long water run between repair and flight.
EXCERPTS = (
    ("Engine failure", ((2580, 2760, 2),)),
    ("Ditching and R/T", ((2780, 2890, 2),)),
    ("Fishing boat arrives", ((4970, 5920, 2),)),
    ("Repair and take-off", ((6600, 7250, 2), (7252, 9110, 12), (9112, 9570, 2))),
)


def tape(branch):
    inputs = []
    names = ["departure", "shore"] if branch == "shore" else ["departure", "distress"]
    if branch in ("sea", "late"):
        names.append(branch)
    for name in names:
        path = PROBE.with_name(f"recovery_replay_{name}.input")
        inputs += [line.partition("#")[0] for line in path.read_text().splitlines()]
    return " ".join(" ".join(inputs).split())


def run(probe, out, branch, shots=None):
    trace = out / (f"{branch}.log" if shots is None else "capture.log")
    env = {k: v for k, v in headless_env().items() if not k.startswith("RECOVERY_REPLAY_")}
    env.update(SLOPPY_SEED="5", SLOPPY_FIXED_STEP="1", SLOPPY_FRAMES=str(LAST[branch]),
               SLOPPY_WINDOW="640x360", SLOPPY_INPUT=tape(branch), AEGEAN_QUALITY="low")
    if shots is None:
        env.update(AEGEAN_NO_WORLD="1", SLOPPY_SOFTWARE="1")
    else:
        ranges = [part for _, parts in EXCERPTS for part in parts]
        env.update(RECOVERY_REPLAY_CAPTURE=str(shots), RECOVERY_REPLAY_RANGES=",".join(
            f"{start}-{end}-{step}" for start, end, step in ranges),
            AEGEAN_SETTLE="1", AEGEAN_QUALITY="medium", SLOPPY_WINDOW="960x540")
    with tempfile.TemporaryDirectory(prefix=f"save-{branch}-", dir=out) as save, trace.open("w") as log:
        env["SLOPPY_SAVE_DIR"] = save
        subprocess.run([probe], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                       timeout=1500 if shots else 240, check=True)
    return validate(branch, *read_trace(trace))


def encode(shots, out):
    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe",
               "-framerate", "30", "-c:v", "png", "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out / "recovery.mp4")]
    index = []
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for title, parts in EXCERPTS:
            index.append(f"{count / 30:05.2f} s  {title}")
            for start, end, step in parts:
                index.append(f"    frames {start}–{end} at {step / 2:g}×")
                for n in range(start, end + 1, step):
                    with (shots / f"{n:06}.png").open("rb") as image:
                        shutil.copyfileobj(image, encoder.stdin)
                    count += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg could not encode the review clip")
    (out / "excerpts.txt").write_text("\n".join(index) + "\n")


def record_clip(probe, out):
    with tempfile.TemporaryDirectory(prefix="review-frames-", dir=out) as pending:
        shots = Path(pending)
        r = run(probe, out, "sea", shots)
        (out / "capture-receipt.txt").write_text("\n".join(r.lines) + "\n")
        if r.failed:
            raise RuntimeError("captured flight failed validation, see capture-receipt.txt")
        required = (("engine failure",), ("ditch in the sea", "distress acknowledged"),
                    ("boat alongside", "pilot aboard rescue boat"), ("pay fitters", "flying again"))
        for (name, parts), keys in zip(EXCERPTS, required):
            if not all(any(a <= r.events[k].n <= b for a, b, _ in parts) for k in keys):
                raise RuntimeError(f"{name} fell outside its footage")
        encode(shots, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--probe", type=Path, help="use an existing release probe")
    parser.add_argument("--capture", action="store_true", help="record and verify four full-world excerpts")
    parser.add_argument("--workers", type=int, default=1, help="parallel branch runs (default 1)")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    start = monotonic()
    lines, failed = [], False
    try:
        if args.probe:
            probe = args.probe.resolve()
        else:
            probe = out / "recovery-probe"
            with (out / "build.log").open("w") as log:
                subprocess.run(["sloppy", "build", PROBE, "--release", "-o", probe], cwd=ROOT,
                               env=dict(headless_env(), TMPDIR=str(out)), stdout=log, stderr=subprocess.STDOUT,
                               timeout=600, check=True)
        branches = list(LAST)
        if args.workers > 1:
            with ThreadPoolExecutor(max_workers=min(args.workers, len(branches))) as pool:
                results = list(pool.map(lambda b: run(probe, out, b), branches))
        else:
            results = [run(probe, out, b) for b in branches]
        for branch, r in zip(branches, results):
            lines.extend([f"\n{branch.upper()}", *r.lines])
            failed |= r.failed
        if args.capture and not failed:
            record_clip(probe, out)
            lines.append(f"Review clip {out / 'recovery.mp4'}")
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        lines.append(f"FAIL  {exc}")
        failed = True
    lines.append(f"Elapsed {monotonic() - start:.1f} seconds")
    result = "\n".join(lines) + "\n"
    (out / "receipt.txt").write_text(result)
    print(result, end="")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
