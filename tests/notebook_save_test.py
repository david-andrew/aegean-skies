"""The notebook is kept with its save slot (U4), across two separate game processes
(tools/notebook_save_probe.jo): the first writes a log line and a line by hand, saves in slot 1, then
writes one more of each and quits; the second loads slot 1. The notebook comes back as saved, with
the line written by hand after the save put back after it; the world's log line from after the save
goes back with the world. Run serially: python3 tests/notebook_save_test.py.
"""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    scratch = Path.home() / "dev/tmp/aegean-skies/notebook-save-test"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as directory:
        root = Path(directory)
        binary = Path(os.environ.get("AEGEAN_NOTEBOOK_PROBE_BIN", "")) if os.environ.get("AEGEAN_NOTEBOOK_PROBE_BIN") else root / "notebook-save"
        if not binary.is_file():
            subprocess.run(["sloppy", "build", "tools/notebook_save_probe.jo", "--release", "-o", binary],
                           cwd=ROOT, check=True)
        env = {k: v for k, v in os.environ.items()
               if k not in ("DISPLAY", "WAYLAND_DISPLAY") and not k.startswith(("AEGEAN_", "SLOPPY_"))}
        env.update(SLOPPY_NO_DRAW="1", SLOPPY_NO_AUDIO="1", SLOPPY_THREADS="1", SLOPPY_JOYSTICK="0",
                   SLOPPY_FRAMES="3601", SLOPPY_FIXED_STEP="1", SLOPPY_SAVE_DIR=str(root / "saves"),
                   AEGEAN_ROOM="0", AEGEAN_PREP_SCALE="0.02")
        for case in ("save", "load"):
            run = subprocess.run([binary], cwd=ROOT, env=dict(env, NOTEBOOK_CASE=case), text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=420)
            lines = [l for l in run.stdout.splitlines() if l.startswith("NOTEBOOK_")]
            assert run.returncode == 0 and f"NOTEBOOK_PASS {case}" in run.stdout, run.stdout[-5000:]
            print(f"{case}: " + " | ".join(lines))


if __name__ == "__main__":
    main()
