"""Land risen from the sea, saved and loaded in the running game (tools/risen_land_save_probe.jo)."""

import os
import subprocess
import tempfile
from pathlib import Path

from _prebuilt import prebuilt_or_build

ROOT = Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    scratch = Path(os.environ.get("SLOPPY_SAVE_DIR") or Path.home() / "dev/tmp/aegean-skies/risen-land-test")
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as directory:
        binary = prebuilt_or_build("AEGEAN_RISEN_SAVE_BIN", "tools/risen_land_save_probe.jo", directory, "risen-save")
        slots = Path(directory) / "slots"
        slots.mkdir()
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
        env.update(
            SLOPPY_NO_AUDIO="1", SLOPPY_SOFTWARE="1", SLOPPY_JOYSTICK="0", SLOPPY_THREADS="1",
            SLOPPY_FIXED_STEP="1", SLOPPY_FRAMES="4100", SLOPPY_WINDOW="96x54",
            SLOPPY_SCREENSHOT=str(Path(directory) / "last.png"), SLOPPY_SAVE_DIR=str(slots),
            AEGEAN_TITLE="0", AEGEAN_NO_WORLD="1",
        )
        run = subprocess.run([str(binary)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=500)
        assert run.returncode == 0 and "RISEN SAVE PASS" in run.stdout, run.stdout[-3000:] + run.stderr[-3000:]
        print([line for line in run.stdout.splitlines() if line.startswith("RISEN")][-1])
