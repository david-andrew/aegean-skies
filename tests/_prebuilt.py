"""Shared release binary resolution for headless Python test harnesses.

In CI, the prepare job builds the shared release binaries once (after baking)
and passes them via AEGEAN_*_BIN environment variables. When a test is run
standalone locally, it builds the binary once into its temporary directory and
reuses it across all sub-runs instead of recompiling via `sloppy --release`.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def prebuilt_or_build(env_var: str, source: str, work: Path | str, name: str) -> Path:
    """Return a prebuilt release binary from `env_var`, or build `source` once into `work`."""
    given = os.environ.get(env_var, "").strip()
    if given:
        p = Path(given)
        if p.is_file() and os.access(p, os.X_OK):
            return p
    bin_dir = Path(work) / ".prebuilt"
    bin_dir.mkdir(parents=True, exist_ok=True)
    binary = bin_dir / name
    if binary.is_file() and os.access(binary, os.X_OK):
        return binary
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    env.update(
        SLOPPY_NO_AUDIO="1",
        SLOPPY_JOYSTICK="0",
        SLOPPY_THREADS=env.get("SLOPPY_THREADS", "1"),
    )
    built = subprocess.run(
        ["sloppy", "build", "--release", source, "-o", str(binary)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert built.returncode == 0, (
        f"sloppy build --release {source} failed (exit {built.returncode}):\n"
        f"{built.stdout[-1500:]}\n{built.stderr[-2500:]}"
    )
    return binary
