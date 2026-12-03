"""Walk to each hotel seat, use two of them with Space, and check cargo and offer targets."""
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    env = {
        k: v for k, v in os.environ.items()
        if k not in ("DISPLAY", "WAYLAND_DISPLAY")
        and not k.startswith(("SLOPPY_", "AEGEAN_", "OBJECT_"))
    }
    env.update(SLOPPY_THREADS="1", SLOPPY_NO_AUDIO="1", SLOPPY_JOYSTICK="0",
               SLOPPY_FIXED_STEP="1", SLOPPY_SEED="5", SLOPPY_SOFTWARE="1",
               SLOPPY_WINDOW="320x180", AEGEAN_TITLE="0", AEGEAN_NO_WORLD="1",
               AEGEAN_QUALITY="low")
    with tempfile.TemporaryDirectory(prefix="object-targets-") as directory:
        work = Path(directory)
        binary = work / "probe"
        subprocess.run(["sloppy", "build", "--release", "-o", str(binary),
                        "tools/object_targets_probe.jo"], cwd=ROOT, env=env, check=True)
        for case, frames, keys, expected in [
            ("commands", 12, "7:page_down+ 8:page_down- 10:f+ 11:f-",
             "PASS Page Down then F uses an eighth offer"),
            ("quay", 167, "", "PASS Porto shop shortcuts"),
            ("terrace", 1500, "", "PASS terrace 22 seats"),
            ("rain", 1500, "", "PASS rain 22 seats"),
            ("film", 850, "210:space+ 212:space- 600:space+ 602:space-", "PASS film 2 seats"),
        ]:
            save = work / case
            save.mkdir()
            result = subprocess.run(
                [str(binary)], cwd=ROOT, env=dict(env, OBJECT_CASE=case,
                    AEGEAN_ROOM="2" if case == "rain" else "0", SLOPPY_FRAMES=str(frames),
                    SLOPPY_INPUT=keys, SLOPPY_SAVE_DIR=str(save)),
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300,
            )
            assert result.returncode == 0 and expected in result.stdout, result.stdout[-2500:]
            print(expected, flush=True)


if __name__ == "__main__":
    main()
