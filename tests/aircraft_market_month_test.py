"""Fly funded jobs for a month and sign the earned handover through the game dialogue."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory() as scratch:
        env = {**os.environ, "SLOPPY_SAVE_DIR": scratch, "SLOPPY_THREADS": "1",
               "SLOPPY_JOYSTICK": "0", "SLOPPY_NO_AUDIO": "1"}
        for name in ("DISPLAY", "WAYLAND_DISPLAY", "SLOPPY_NO_DRAW"):
            env.pop(name, None)
        subprocess.run(["sloppy", "--release", "tools/aircraft_market_soak.jo"], cwd=ROOT,
                       env={**env, "AIRCRAFT_MARKET_DAYS": "30", "AIRCRAFT_MARKET_CHECKPOINT": "1"},
                       check=True)
        viewing, = Path(scratch).rglob("aircraft-viewing")
        scene = {**env, "AIRCRAFT_MARKET_VIEWING": str(viewing), "AEGEAN_TITLE": "0",
                 "AEGEAN_QUALITY": "low", "AEGEAN_NO_WORLD": "1", "SLOPPY_SOFTWARE": "1",
                 "SLOPPY_FIXED_STEP": "1", "SLOPPY_WINDOW": "640x360", "SLOPPY_FRAMES": "875",
                 "AIRCRAFT_MARKET_KEYS": "1",
                 "SLOPPY_INPUT": "340:t+ 342:t- 524:n1+ 526:n1- 705:escape+ 707:escape- 860:r+ 862:r-",
                 "SLOPPY_SCREENSHOT": str(Path(scratch) / "handover.png")}
        subprocess.run(["sloppy", "--release", "tools/aircraft_handover.jo"],
                       cwd=ROOT, env=scene, check=True)


if __name__ == "__main__":
    main()
