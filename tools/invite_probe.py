#!/usr/bin/env python3
"""An invitation fired from ordinary play.

Plays the Porto medicine delivery (tools/porto_replay.input), lets three days pass at Agios
Nikolaos as a stay would, then walks the pilot about the town with pauses until someone tells
him who has a letter for him, and then to them. Checks that the delivery wrote the cousin's
letter, that it arrived, that word of it was passed, and that the harbour office's clerk came over
and handed it to the pilot (the notebook keeps its words, with the way and a town on it).

    python3 tools/invite_probe.py --out DIR [--probe BIN]
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from porto_replay import headless_env, input_tape  # noqa: E402

PROBE = ROOT / "tools/invite_probe.jo"


def tape() -> tuple[str, int]:
    # (the delivery's tape ends with the pilot on Agios Nikolaos's quay; the days pass, and he
    # strolls about the town, tapping places to walk to: tools/invite_probe.jo)
    return input_tape(), 25000


def fields(line: str) -> dict[str, str]:
    return dict(item.split("=", 1) for item in line.split()[1:] if "=" in item)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--probe", type=Path)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    probe = args.probe.resolve() if args.probe else out / "invite-probe"
    if not args.probe:
        with (out / "build.log").open("w") as log:
            subprocess.run(["sloppy", "build", PROBE, "--release", "-o", probe], cwd=ROOT,
                           env=dict(headless_env(), TMPDIR=str(out)), stdout=log, stderr=subprocess.STDOUT,
                           timeout=900, check=True)
    events, frames = tape()
    env = headless_env()
    save = out / "save"
    save.mkdir(exist_ok=True)
    for f in save.iterdir():
        if f.is_file():
            f.unlink()
    env.update(SLOPPY_FIXED_STEP="1", SLOPPY_SEED="5", SLOPPY_WINDOW="640x360", AEGEAN_QUALITY="low",
               AEGEAN_NO_WORLD="1", SLOPPY_SOFTWARE="1", SLOPPY_SAVE_DIR=str(save),
               SLOPPY_INPUT=events, SLOPPY_FRAMES=str(frames))
    with (out / "trace.log").open("w") as log:
        subprocess.run([probe], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=2400, check=True)
    rows = [fields(l) for l in (out / "trace.log").read_text().splitlines() if l.startswith("INVITE f=")]
    lines: list[str] = []
    failed = False

    def check(ok: bool, label: str, detail: str) -> None:
        nonlocal failed
        lines.append(f"{'PASS' if ok else 'FAIL'}  {label} — {detail}")
        failed |= not ok

    delivered = next((r for r in rows if "Delivered_the_medicine" in r.get("last", "")), None)
    check(delivered is not None, "medicine delivered", f"f={delivered['f']}" if delivered else "never")
    written = next((r for r in rows if ":cousin:" in r.get("invites", "")), None)
    check(written is not None, "the recipient writes", written["invites"] if written else "no invitation")
    ready = next((r for r in rows if ":cousin:ready:" in r.get("invites", "")), None)
    check(ready is not None, "the letter arrives", f"f={ready['f']} minute={ready['minute']}" if ready else "never")
    word = next((r for r in rows if r.get("told") == "true"), None)
    check(word is not None, "word passed of it", f"f={word['f']}" if word else "nobody said")
    called = next((r for r in rows if r.get("seek", "-1") != "-1"), None)
    check(called is not None, "the clerk comes over", f"f={called['f']} person {called['seek']}" if called else "nobody")
    told = next((r for r in rows if ":cousin:told:" in r.get("invites", "")), None)
    if told:
        check(told["seek"] != "-1" and abs(float(told["seek_dy"])) <= 1.0 and float(told["seek_fd"]) <= 2.7,
              "clerk within reach", f"across {told['seek_fd']} m, height difference {told['seek_dy']} m")
    letter = next((r["last"].replace("_", " ") for r in rows if r.get("last", "").startswith("Letter_from")), "")
    check(told is not None and letter != "", "handed over and read", f"f={told['f']}: {letter}" if told else "never")
    result = "\n".join(lines) + "\n"
    (out / "receipt.txt").write_text(result)
    print(result, end="")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
