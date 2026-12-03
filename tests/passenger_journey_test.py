"""A paying passenger takes the physical trip, including across independent game processes."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory(prefix="passenger-trip-") as directory:
        work = Path(directory)
        binary = work / "passenger-probe"
        subprocess.run(["sloppy", "build", "--release", "-o", binary, "tools/passenger_probe.jo"],
                       cwd=ROOT, check=True)
        env = {k: v for k, v in os.environ.items()
               if k not in ("DISPLAY", "WAYLAND_DISPLAY") and not k.startswith(("AEGEAN_", "SLOPPY_"))}
        env.update(SLOPPY_NO_DRAW="1", SLOPPY_NO_AUDIO="1", SLOPPY_THREADS="1", SLOPPY_JOYSTICK="0",
                   SLOPPY_FRAMES="6002", SLOPPY_FIXED_STEP="1", SLOPPY_SEED="5",
                   SLOPPY_SAVE_DIR=str(work / "saves"), AEGEAN_PREP_SCALE="0.02")
        receipts = {}
        for case in ("trip", "map", "wait", "wait-afoot", "expire-quay", "expire-seat",
                     "save-walk", "load-walk", "save-seat", "load-seat"):
            inputs = "40:m+ 42:m- 750:m+ 752:m-" if case == "map" else ""
            settings = dict(env)
            if case.startswith("expire-"):
                # At the origin this person walks the quay and the whole road home.
                settings["SLOPPY_FRAMES"] = "15002"
            if case in ("wait", "wait-afoot"):
                inputs = "600:t+ 602:t- 950:n1+ 952:n1- 1250:n1+ 1252:n1-"
                settings.pop("SLOPPY_NO_DRAW")
                settings.update(SLOPPY_SOFTWARE="1", SLOPPY_WINDOW="640x360", AEGEAN_NO_WORLD="1")
            run = subprocess.run([binary], cwd=ROOT, env=dict(settings, PASSENGER_CASE=case, SLOPPY_INPUT=inputs),
                                 text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=420)
            assert run.returncode == 0 and f"PASS passenger {case}" in run.stdout, run.stdout[-5000:]
            print(f"PASS passenger {case}", flush=True)
            for line in run.stdout.splitlines():
                if line.startswith("FARE_RECEIPT "):
                    _, stage, *state = line.split()
                    receipts.setdefault(stage, []).append(state)
        for stage in ("walk", "seat"):
            saved, loaded = receipts[stage]
            assert saved == loaded, (stage, saved, loaded)
            print(f"PASS {stage} restored with identical person, job, route, pose, payment and manifest")


if __name__ == "__main__":
    main()
