"""Two-process regression test for autosave during paid harbour launch transfers and reload fidelity.

Process 1 (tools/launch_autosave_probe.jo, LAUNCH_CASE=save) tests:
  - manual save during launch.active still refuses with "Wait until the launch has arrived.";
  - a queued autosave racing with launch.active defers quietly with no error/toast/cooldown reset;
  - paid ¤1.50 outward launch (quay -> Gull) produces zero "Autosave failed" notices and autosaves
    to slot 0 promptly after launch completion;
  - paid ¤1.50 return launch (Gull -> quay) produces zero "Autosave failed" notices and autosaves
    to slot 1 promptly after stepping ashore.

Process 2 (LAUNCH_CASE=load, LAUNCH_SLOT=0 and 1) boots fresh for each slot and verifies that
reloading restores the pilot (aboard or walking ashore), the Gull moored on the offshore buoy,
and the exact purse with a balanced ledger.
"""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    scratch = Path.home() / "dev/tmp/aegean-skies/launch-autosave-test"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as directory:
        root = Path(directory)
        binary = (
            Path(os.environ["AEGEAN_LAUNCH_AUTOSAVE_BIN"])
            if os.environ.get("AEGEAN_LAUNCH_AUTOSAVE_BIN")
            else root / "launch-autosave-probe"
        )
        if not binary.is_file():
            subprocess.run(
                ["sloppy", "build", "tools/launch_autosave_probe.jo", "--release", "-o", binary],
                cwd=ROOT,
                check=True,
            )
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("DISPLAY", "WAYLAND_DISPLAY") and not k.startswith(("AEGEAN_", "SLOPPY_"))
        }
        env.update(
            SLOPPY_SOFTWARE="1",
            SLOPPY_WINDOW="320x180",
            SLOPPY_NO_AUDIO="1",
            SLOPPY_THREADS="1",
            SLOPPY_JOYSTICK="0",
            SLOPPY_FRAMES="6000",
            SLOPPY_FIXED_STEP="1",
            SLOPPY_SAVE_DIR=str(root / "saves"),
            AEGEAN_TITLE="0",
            AEGEAN_ROOM="0",
            AEGEAN_PREP_SCALE="0.02",
        )

        run = subprocess.run(
            [binary],
            cwd=ROOT,
            env=dict(env, LAUNCH_CASE="save"),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=420,
        )
        assert run.returncode == 0 and "LAUNCH_AUTOSAVE_PASS save" in run.stdout, run.stdout[-5000:]
        print("save: " + " | ".join(l for l in run.stdout.splitlines() if l.startswith("LAUNCH_AUTOSAVE_")))

        for slot in ("0", "1"):
            run = subprocess.run(
                [binary],
                cwd=ROOT,
                env=dict(env, LAUNCH_CASE="load", LAUNCH_SLOT=slot),
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=420,
            )
            assert run.returncode == 0 and f"LAUNCH_AUTOSAVE_PASS load_{slot}" in run.stdout, run.stdout[-5000:]
            print(
                f"load slot {slot}: "
                + " | ".join(l for l in run.stdout.splitlines() if l.startswith("LAUNCH_AUTOSAVE_"))
            )


if __name__ == "__main__":
    main()
