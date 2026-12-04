"""Short CI smoke test for the ordinary-input wanderer and live-engine chain margins.

Runs two seeded wanderer sessions across several game days plus the live-engine
chain margins check to ensure the wanderer, probe, and ordinary UI/flight loops
stay healthy on every branch push. The full multi-week N-seed reachability sweep
runs in .github/workflows/wander-nightly.yml.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    env.update({
        "SLOPPY_THREADS": "1",
        "SLOPPY_NO_AUDIO": "1",
        "SLOPPY_JOYSTICK": "0",
    })
    cmd = [
        sys.executable,
        str(ROOT / "tools/wanderer.py"),
        "--smoke",
        "--seeds", "2",
        "--days", "2",
        "--max-frames", "16000",
        "--workers", "2",
        "--timeout", "360",
    ]
    res = subprocess.run(cmd, cwd=ROOT, env=env)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
