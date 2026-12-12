"""Exercise the paid room, fuel pier, a bailout and shore signalling through the game update loop."""
import os
from pathlib import Path
import subprocess
import tempfile

from _prebuilt import prebuilt_or_build

ROOT = Path(__file__).resolve().parents[1]


def play(binary, saves, case, frames, **fixture):
    env = {key: value for key, value in os.environ.items()
           if key not in ("DISPLAY", "WAYLAND_DISPLAY") and not key.startswith(("AEGEAN_", "SLOPPY_", "PLAYTEST_"))}
    env.update(SLOPPY_NO_DRAW="1", SLOPPY_NO_AUDIO="1", SLOPPY_JOYSTICK="0", SLOPPY_THREADS="1",
               SLOPPY_FIXED_STEP="1", SLOPPY_SAVE_DIR=str(saves), SLOPPY_FRAMES=str(frames + 1),
               PLAYTEST_CASE=case, PLAYTEST_FRAMES=str(frames), **fixture)
    result = subprocess.run([binary], cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=420)
    assert result.returncode == 0 and f"PLAYTEST PASS {case}" in result.stdout, result.stdout[-5000:]
    print(f"PASS {case}", flush=True)


def main():
    with tempfile.TemporaryDirectory(prefix="recovery-playtest-") as directory:
        root = Path(directory)
        binary = prebuilt_or_build("AEGEAN_PLAYTEST_PROBE_BIN", "tools/playtest_probe.jo", root, "playtest_probe")
        play(binary, root / "room", "room", 3000, AEGEAN_LEISURE="stay-hotel-window")
        play(binary, root / "room", "room-resume", 3000)
        play(binary, root / "fuel", "fuel-passenger", 3000)
        play(binary, root / "sea", "bail-sea", 20000, AEGEAN_FLYING="150 60")
        # The passenger crosses the surveyed passage during fast-forward. The helm
        # then takes her to the dock at walking pace (arrival around frame 14,750).
        play(binary, root / "shore", "audit-shore", 16000)
        # (a rescue's way in found blocked, or not set, once he is aboard; the crew followed after him)
        play(binary, root / "help-blocked", "help-blocked", 16000, AEGEAN_AT="1390 0 1.57")
        play(binary, root / "help-underway", "help-underway", 16000, AEGEAN_AT="1390 0 1.57")
        play(binary, root / "help-escort", "help-escort", 30000, AEGEAN_AT="-740 605 2.40")


if __name__ == "__main__":
    main()
