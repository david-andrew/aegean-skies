"""A paid dish mid-carry, a partly drunk glass and a clearing trip survive independent game processes."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory(prefix="bar-service-") as directory:
        root = Path(directory)
        binary = root / "bar-service"
        subprocess.run(["sloppy", "build", "tools/bar_service_probe.jo", "--release", "-o", binary],
                       cwd=ROOT, check=True)
        env = {k: v for k, v in os.environ.items()
               if k not in ("DISPLAY", "WAYLAND_DISPLAY") and not k.startswith(("AEGEAN_", "SLOPPY_"))}
        env.update(SLOPPY_NO_DRAW="1", SLOPPY_NO_AUDIO="1", SLOPPY_THREADS="1", SLOPPY_JOYSTICK="0",
                   SLOPPY_FRAMES="3601", SLOPPY_FIXED_STEP="1", SLOPPY_SAVE_DIR=str(root / "saves"),
                   AEGEAN_ROOM="0", AEGEAN_PREP_SCALE="0.02")
        receipts = {}
        for case in ("carry", "resume", "held", "clear"):
            run = subprocess.run([binary], cwd=ROOT, env=dict(env, BAR_SERVICE_CASE=case), text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=420)
            assert run.returncode == 0 and f"BAR_PASS {case}" in run.stdout, run.stdout[-5000:]
            for line in run.stdout.splitlines():
                if line.startswith("BAR_RECEIPT "):
                    _, phase, *state = line.split()
                    receipts.setdefault(phase, []).append(state)
        for phase in ("carry", "held", "clear"):
            saved, loaded = receipts[phase]
            assert saved == loaded, (phase, saved, loaded)
            print(f"PASS {phase} restored with identical cash, service and table settings")


if __name__ == "__main__":
    main()
