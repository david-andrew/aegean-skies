"""Two-process save/load regression test for custom pilot liveries in air traffic & combat.

Process 1 (tools/livery_save_probe.jo, LIVERY_CASE=save) saves slot 0 while an active combatant
in all_air_traffic carries a custom livery mesh at craft_models index >= 57, and also writes a
legacy pre-fix save into slot 1 whose WarSceneCheckpoint directly contains model=57.
Process 2 (LIVERY_CASE=load) boots fresh (craft_models.len() < 57) with drawing enabled so
draw_world (aegean.jo craft shadows), draw_traffic, and draw_combat all execute, loads both
slot 0 and slot 1, and verifies zero crash and full custom-livery rebuild without loss.
"""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    scratch = Path.home() / "dev/tmp/aegean-skies/livery-save-test"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as directory:
        root = Path(directory)
        binary = Path(os.environ.get("AEGEAN_LIVERY_PROBE_BIN", "")) if os.environ.get("AEGEAN_LIVERY_PROBE_BIN") else root / "livery-probe"
        if not binary.is_file():
            subprocess.run(["sloppy", "build", "tools/livery_save_probe.jo", "--release", "-o", binary],
                           cwd=ROOT, check=True)
        env = {k: v for k, v in os.environ.items()
               if k not in ("DISPLAY", "WAYLAND_DISPLAY") and not k.startswith(("AEGEAN_", "SLOPPY_"))}
        env.update(SLOPPY_SOFTWARE="1", SLOPPY_WINDOW="320x180", SLOPPY_NO_AUDIO="1",
                   SLOPPY_THREADS="1", SLOPPY_JOYSTICK="0", SLOPPY_FRAMES="2400",
                   SLOPPY_FIXED_STEP="1", SLOPPY_SAVE_DIR=str(root / "saves"),
                   AEGEAN_ROOM="0", AEGEAN_PREP_SCALE="0.02")

        run = subprocess.run([binary], cwd=ROOT, env=dict(env, LIVERY_CASE="save"), text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=420)
        assert run.returncode == 0 and "LIVERY_PASS save" in run.stdout, run.stdout[-5000:]
        print("save: " + " | ".join(l for l in run.stdout.splitlines() if l.startswith("LIVERY_")))

        for slot in ("0", "1"):
            run = subprocess.run([binary], cwd=ROOT, env=dict(env, LIVERY_CASE="load", LIVERY_SLOT=slot),
                                 text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=420)
            assert run.returncode == 0 and f"LIVERY_PASS load_{slot}" in run.stdout, run.stdout[-5000:]
            print(f"load slot {slot}: " + " | ".join(l for l in run.stdout.splitlines() if l.startswith("LIVERY_")))


if __name__ == "__main__":
    main()
