"""Load a signed instalment contract in a second, fresh game process."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory() as save_dir:
        env = {**os.environ, "SLOPPY_SAVE_DIR": save_dir, "SLOPPY_NO_AUDIO": "1",
               "SLOPPY_THREADS": "1", "SLOPPY_JOYSTICK": "0"}
        env.pop("DISPLAY", None)
        env.pop("WAYLAND_DISPLAY", None)
        for write in ("1", "0"):
            subprocess.run(["sloppy", "--release", "tools/aircraft_sale_save_probe.jo"], cwd=ROOT,
                           env={**env, "AIRCRAFT_SALE_WRITE": write}, check=True)


if __name__ == "__main__":
    main()
