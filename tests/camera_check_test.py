#!/usr/bin/env python3
"""The economy does not depend on what the scene draws.

Two days of the patrol replay's game, the pilot at Porto among its harbours' coasters and the
first battles of the war near Agios Nikolaos, with the far hulls drawn (low quality: at most 6)
and with none: every ship, journey, account, report and relation the same at every sample
(tools/camera_check.py; for a month: python3 tools/camera_check.py --out DIR --days 31).
"""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="camera-check-") as out:
        result = subprocess.run([sys.executable, str(ROOT / "tools/camera_check.py"), "--out", out, "--days", "2"], cwd=ROOT)
    sys.exit(result.returncode)
