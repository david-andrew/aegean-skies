"""Run the 120-day compact economy in the normal shard suite."""
import os
from pathlib import Path
import subprocess

if __name__ == "__main__":
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "ECONOMY_OBSERVE")}
    env.update(ECONOMY_CORE="1", ECONOMY_SEED="42", ECONOMY_DAYS="120",
               SLOPPY_THREADS="1", SLOPPY_NO_AUDIO="1", SLOPPY_JOYSTICK="0")
    for site in ("unattended", "porto", "capital"):
        env["ECONOMY_SITE"] = site
        subprocess.run(["sloppy", "--release", "tools/economy_soak.jo"],
                       cwd=Path(__file__).resolve().parents[1], env=env, check=True)
