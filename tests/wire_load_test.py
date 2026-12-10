"""An ordinary morning checkpoint can be drawn after leaving The Last Wire."""

import os
import subprocess
import tempfile
from pathlib import Path

from _prebuilt import prebuilt_or_build

ROOT = Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    scratch = Path.home() / "dev/tmp/aegean-skies/wire-load-test"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as directory:
        binary = prebuilt_or_build("AEGEAN_WIRE_LOAD_BIN", "tools/wire_load_probe.jo", directory, "wire-load")
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
        env.update(
            SLOPPY_NO_AUDIO="1", SLOPPY_SOFTWARE="1", SLOPPY_JOYSTICK="0",
            SLOPPY_THREADS="1", SLOPPY_FIXED_STEP="1", SLOPPY_FRAMES="30",
            SLOPPY_WINDOW="96x54", SLOPPY_SAVE_DIR=directory,
            SLOPPY_SCREENSHOT=str(Path(directory) / "last.png"),
            AEGEAN_TITLE="0", AEGEAN_NO_WORLD="1",
        )
        run = subprocess.run([str(binary)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
        assert run.returncode == 0 and "WIRE_LOAD ordinary checkpoint drawn" in run.stdout, run.stdout + run.stderr
        print("Ordinary checkpoint draws after leaving The Last Wire.")
