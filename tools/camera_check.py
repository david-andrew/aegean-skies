#!/usr/bin/env python3
"""Check that the economy does not depend on what the scene draws.

Runs the patrol replay's game (a fresh Porto game; the pilot stays at Porto and its harbours
for weeks, so the scene keeps drawing the economy's ships there) twice: as the game draws them
(at low quality: at most 6 hulls) and with no hulls drawn (AEGEAN_NO_FAR_HULLS). One line a
world minute records every ship, journey, account, the news and the diplomacy; the two runs
must agree line for line.

    python3 tools/camera_check.py --out DIR [--days 31] [--quality low]
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porto_replay import ROOT, headless_env  # noqa: E402
import patrol_replay  # noqa: E402

PROBE = ROOT / "tools/camera_check_run.jo"


def run(probe: Path, out: Path, name: str, quality: str, frames: int, hulls: bool) -> Path:
    env = {k: v for k, v in headless_env().items() if not k.startswith("PATROL_REPLAY_")}
    env.update(SLOPPY_SEED="5", SLOPPY_FIXED_STEP="1", SLOPPY_FRAMES=str(frames),
               SLOPPY_INPUT=patrol_replay.input_tape(), AEGEAN_QUALITY=quality,
               AEGEAN_NO_WORLD="1", SLOPPY_SOFTWARE="1", SLOPPY_WINDOW="64x36")
    if not hulls:
        env["AEGEAN_NO_FAR_HULLS"] = "1"
    log = out / f"{name}.log"
    with tempfile.TemporaryDirectory(prefix=f"{name}-save-", dir=out) as save_dir, log.open("w") as f:
        env["SLOPPY_SAVE_DIR"] = save_dir
        subprocess.run([probe], cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=7200, check=True)
    return log


def econ(log: Path) -> list[str]:
    return [line.rstrip("\n") for line in log.open() if line.startswith("ECON ")]


def most_hulls(log: Path) -> int:
    return max([int(line.split()[1]) for line in log.open() if line.startswith("HULLS ")] or [0])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--days", type=int, default=31)
    parser.add_argument("--quality", default="low")
    parser.add_argument("--frames", type=int, default=0, help="frames to run (default: enough for --days)")
    parser.add_argument("--probe", type=Path, help="use an existing release probe binary")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    probe = args.probe.resolve() if args.probe else out / "camera-probe"
    if not args.probe:
        with (out / "build.log").open("w") as log:
            subprocess.run(["sloppy", "build", PROBE, "--release", "-o", probe], cwd=ROOT,
                           env=dict(headless_env(), TMPDIR=str(out)), stdout=log,
                           stderr=subprocess.STDOUT, timeout=900, check=True)
    # (the replay passes about 3,000 frames a game day while the pilot waits at Porto)
    frames = args.frames or min(patrol_replay.FRAME_LIMIT, 3200 * args.days + 4000)
    with ThreadPoolExecutor(2) as pool:
        drawn = pool.submit(run, probe, out, "drawn", args.quality, frames, True)
        bare = pool.submit(run, probe, out, "undrawn", args.quality, frames, False)
        drawn_log, bare_log = drawn.result(), bare.result()
        a, b = econ(drawn_log), econ(bare_log)
    hulls, none = most_hulls(drawn_log), most_hulls(bare_log)
    if hulls == 0 or none != 0:
        print(f"FAIL  the runs did not draw as asked: up to {hulls} hulls drawn, {none} with none")
        return 1
    n = min(len(a), len(b))
    for k in range(n):
        if a[k] != b[k]:
            print(f"FAIL  the economy differs at line {k}:\n  drawn   {a[k]}\n  undrawn {b[k]}")
            return 1
    last = a[n - 1] if n else "none"
    days = int(last.split()[2].split("=")[1]) if n else 0
    if days < args.days:
        print(f"FAIL  only {days} days compared ({n} minutes); last: {last}")
        return 1
    print(f"PASS  the economy identical at all {n} samples over {days} days with up to {hulls} hulls drawn ({args.quality}) and with none; last: {last}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
