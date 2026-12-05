#!/usr/bin/env python3
"""End-to-end headless playtest for walking approaches via real Space input (SLOPPY_INPUT).

Verifies:
1. Blocked approach across Hotel Ancora (terrace -> desk, previously teleported 2.23 m and dropped)
   routes cleanly around the building with zero jumps.
2. Blocked approach from Hotel Ancora side -> terrace table routes cleanly around the walls.
3. Market-stall vendor in Kalyrassa (Pavel behind stall) routes around the stall and opens talk.
4. Truly unreachable enclosed target cancels cleanly with a visible pilot refusal bubble (never silent).
5. Kalyrassa's notice board opens from the quay and a funded local freight agreement appears in the notebook.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "tools/approach_play_probe.jo"

CASES = [
    ("porto-desk", 70, 1800, "REACHED"),
    ("porto-table", 70, 1500, "REACHED"),
    ("kalyrassa-vendor", 110, 1400, "REACHED"),
    ("port-board", 360, 1190, "SIGNED"),
    # (he walks as near as he can get, to the enclosure's wall, before he says he can't get through)
    ("unreachable-refusal", 70, 1500, "REFUSED"),
]


def clean_env() -> dict[str, str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("DISPLAY", "WAYLAND_DISPLAY")
        and not k.startswith(("SLOPPY_", "AEGEAN_", "APPROACH_"))
    }
    env.update(
        SLOPPY_THREADS="1",
        SLOPPY_NO_AUDIO="1",
        SLOPPY_JOYSTICK="0",
        SLOPPY_SOFTWARE="1",
        SLOPPY_FIXED_STEP="1",
        SLOPPY_SEED="5",
        SLOPPY_WINDOW="320x180",
        AEGEAN_QUALITY="low",
        AEGEAN_TITLE="0",
        AEGEAN_NO_WORLD="1",
    )
    return env


def parse_kv(line: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in re.finditer(r"(\w+)=('([^']*)'|(\S+))", line):
        out[m.group(1)] = m.group(3) if m.group(3) is not None else m.group(4)
    return out


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="approach-play-") as tmp:
        work = Path(tmp)
        binary = work / "approach_play_probe"
        env = clean_env()
        subprocess.run(
            ["sloppy", "build", "--release", "-o", str(binary), str(PROBE)],
            cwd=ROOT,
            env=env,
            check=True,
        )
        for case, space_f, frames, expected in CASES:
            run_env = clean_env()
            save_dir = work / f"save-{case}"
            save_dir.mkdir(parents=True, exist_ok=True)
            run_env.update(
                APPROACH_CASE=case,
                APPROACH_SPACE_FRAME=str(space_f),
                SLOPPY_INPUT=f"{space_f}:space+ {space_f + 2}:space-",
                SLOPPY_FRAMES=str(frames),
                SLOPPY_SAVE_DIR=str(save_dir),
            )
            if case == "port-board":
                run_env["SLOPPY_WINDOW"] = "960x540"
                run_env["SLOPPY_INPUT"] = " ".join((ROOT / "tools/port_board.input").read_text().split())
            proc = subprocess.run(
                [str(binary)],
                cwd=ROOT,
                env=run_env,
                capture_output=True,
                text=True,
                timeout=300,
            )
            assert proc.returncode == 0, f"{case} exited {proc.returncode}\n{proc.stderr[-1500:]}"
            assert "WALK unstuck" not in proc.stdout, f"{case} fired runtime walk_unstick!\n{proc.stdout}"
            matches = [l for l in proc.stdout.splitlines() if l.startswith("APPROACH_PLAY ")]
            assert matches, f"{case} produced no APPROACH_PLAY line\n{proc.stdout[-1500:]}"
            kv = parse_kv(matches[-1])
            print(matches[-1], flush=True)
            assert kv["hovered"] == "true", f"{case}: target not hovered before Space ({kv})"
            assert kv["outcome"] == expected, f"{case}: expected {expected}, got {kv}"
            assert int(kv["jumps"]) == 0, f"{case}: single-frame relocation detected ({kv})"
            assert float(kv["max_step"]) < 0.15, f"{case}: max_step too high ({kv})"
            if expected == "REFUSED":
                assert kv["word"] != "", f"{case}: refusal had no visible message ({kv})"
    print("approach_play_test: PASS")


if __name__ == "__main__":
    main()
