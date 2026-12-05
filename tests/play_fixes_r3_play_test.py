"""End-to-end headless playtest regressions for play-fixes-r3 (Part A partials & Part B gameplay bugs).

Exercises real aegean.jo behavior via tools/playtest_probe.jo (reusing AEGEAN_PLAYTEST_PROBE_BIN in CI):
- r3-bail: B#1 calm floating healthy aircraft never bails/offers bail; airborne tap ignored; deliberate hold bails.
- r3-wreck-wait: B#11 wrecked/capsized aboard offers F: wait for the boat (pickup-wait) after calling help.
- r3-patrol-rt: A#12 civilian pilot joining military patrol gets no commander orders (0..4).
- r3-y-and-talk: A#15 Y on foot gives toast feedback; early 1 press while not heard.ready is not dropped.
- r3-market: B#7 viewing shows options with reason when aircraft_exchange_reason != ""; A#4 unaffordable cash disabled.
- r3-eclipse-and-fish: A#11 eclipse debug forcing shifts clock to visible hour; B#14 fishing_begin blends smoothly.
"""
import os
from pathlib import Path
import subprocess
import tempfile

from _prebuilt import prebuilt_or_build

ROOT = Path(__file__).resolve().parents[1]

CASES = [
    ("r3-bail", 350),
    ("r3-wreck-wait", 500),
    ("r3-patrol-rt", 300),
    ("r3-y-and-talk", 300),
    ("r3-market", 300),
    ("r3-eclipse-and-fish", 300),
]


def run_case(binary: Path, work: Path, case: str, frames: int):
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("DISPLAY", "WAYLAND_DISPLAY")
        and not k.startswith(("AEGEAN_", "SLOPPY_", "PLAYTEST_"))
    }
    env.update(
        SLOPPY_NO_AUDIO="1",
        SLOPPY_JOYSTICK="0",
        SLOPPY_THREADS=os.environ.get("SLOPPY_THREADS", "1"),
        SLOPPY_FIXED_STEP="1",
        SLOPPY_SOFTWARE="1",
        SLOPPY_WINDOW="640x360",
        SLOPPY_FRAMES=str(frames),
        SLOPPY_SAVE_DIR=str(work / case),
        SLOPPY_SCREENSHOT=str(work / f"{case}.png"),
        AEGEAN_NO_WORLD="1",
        AEGEAN_QUALITY="low",
        PLAYTEST_CASE=case,
        PLAYTEST_FRAMES=str(frames),
    )
    r = subprocess.run([str(binary)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=180)
    out = r.stdout + "\n" + r.stderr
    assert r.returncode == 0 and f"PLAYTEST PASS {case}" in out, (
        f"{case} failed (exit {r.returncode}):\n{out[-2000:]}"
    )
    for ln in out.splitlines():
        if f"PLAYTEST PASS {case}" in ln:
            print(ln, flush=True)


def main():
    with tempfile.TemporaryDirectory(prefix="play-fixes-r3-") as td:
        work = Path(td)
        binary = prebuilt_or_build("AEGEAN_PLAYTEST_PROBE_BIN", "tools/playtest_probe.jo", work, "playtest_probe")
        for case, frames in CASES:
            run_case(binary, work, case, frames)


if __name__ == "__main__":
    main()
