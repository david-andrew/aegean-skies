"""Run the funded-job affordability and listing-turnover soak on the audit seed."""
import os
from pathlib import Path
import subprocess

if __name__ == "__main__":
    env = {**os.environ, "AIRCRAFT_MARKET_DAYS": "30", "SLOPPY_THREADS": "1",
           "SLOPPY_JOYSTICK": "0", "SLOPPY_NO_AUDIO": "1"}
    for name in ("DISPLAY", "WAYLAND_DISPLAY", "AIRCRAFT_MARKET_CHECKPOINT"):
        env.pop(name, None)
    subprocess.run(["sloppy", "--release", "tools/aircraft_market_soak.jo"],
                   env=env, cwd=Path(__file__).resolve().parents[1], check=True)
