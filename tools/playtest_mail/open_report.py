"""Open a locally received checkpoint in a new, isolated game session.

The sender supplies game state only. The reviewer chooses the executable,
input and destination for any images. This is never run by the receiver.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[2]
MAX_ATTACHMENT = 8 * 1024 * 1024
MAX_RAW = 80_000_000


def decompress(path):
    with path.open("rb") as src:
        packed = src.read(MAX_ATTACHMENT + 1)
    if len(packed) > MAX_ATTACHMENT:
        raise ValueError("oversized compressed checkpoint")
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    data = decoder.decompress(packed, MAX_RAW + 1)
    if len(data) > MAX_RAW or not decoder.eof or decoder.unused_data or not data.startswith(b"SLPB\x01"):
        raise ValueError("incomplete, oversized or unknown game checkpoint")
    return data


def view_options(info):
    # Only bounded numeric settings reach the game environment.
    width, height = info.get("screen", ())
    if not all(type(v) is int and 0 < v <= 65536 for v in (width, height)):
        raise ValueError("invalid screen size")
    scale = min(1, 1920 / max(width, height))
    width, height = (max(64, round(v*scale)) for v in (width, height))
    settings = {"SLOPPY_WINDOW": f"{width}x{height}"}
    match = re.search(r"^camera .*   quality ([012])   touch (true|false) ", info["game"], re.M)
    if match:
        settings["AEGEAN_QUALITY"] = ("low", "medium", "high")[int(match[1])]
        if match[2] == "true":
            settings["AEGEAN_TOUCH"] = "1"
    return settings


def run(args, tmp):
    point = args.report / "moment.slpb.gz"
    if not point.exists():
        raise ValueError("this report has no playable snapshot. Use report.json and view.jpg")
    raw = tmp / "moment.bin"
    raw.write_bytes(decompress(point))
    meta = json.loads((args.report / "report.json").read_text(encoding="utf-8"))
    env = {k: v for k, v in os.environ.items() if not k.startswith(("SLOPPY_", "AEGEAN_"))}
    env.update(view_options(meta))
    env.update(SLOPPY_SAVE_DIR=str(tmp / "saves"), AEGEAN_TITLE="0",
               AEGEAN_REPORT_MOMENT=str(raw), TMPDIR=str(tmp), SLOPPY_THREADS="1")
    if not args.play:
        env.pop("DISPLAY", None)
        env.pop("WAYLAND_DISPLAY", None)
        # The first eight draws settle terrain and GPU resources at the
        # recorded instant. Frame eight is the first one with controls.
        env.update(SLOPPY_NO_AUDIO="1", SDL_AUDIODRIVER="dummy", ALSOFT_DRIVERS="null",
                   SLOPPY_SCREENSHOT=str((args.after or tmp / "last.png").resolve()),
                   AEGEAN_REPORT_STILL=str(args.still.resolve()), AEGEAN_REPORT_HOLD="8",
                   SLOPPY_FRAMES=str(8 + args.frames), SLOPPY_FIXED_STEP="1",
                   SLOPPY_JOYSTICK="0", SLOPPY_INPUT=args.input)
    game = args.binary.resolve() if args.binary else tmp / "game"
    if not args.binary:
        subprocess.run(["sloppy", "build", "--release", "tools/playtest_mail/replay.jo",
                        "-o", str(game)], cwd=ROOT, check=True, env=env)
    subprocess.run([str(game)], cwd=ROOT, check=True, env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="private folder containing report.json and moment.slpb.gz")
    parser.add_argument("--binary", type=Path, help="use an existing build of replay.jo")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--play", action="store_true", help="take over in an interactive game window")
    mode.add_argument("--still", type=Path, help="save the recorded frame headlessly")
    parser.add_argument("--frames", type=int, default=60, help="frames of play after --still")
    parser.add_argument("--after", type=Path, help="also save the last frame")
    parser.add_argument("--input", default="", help="reviewer's Sloppy input tape starting at frame 8")
    args = parser.parse_args()
    if args.frames < 0 or (args.play and (args.input or args.after)):
        parser.error("use a nonnegative frame count, --input and --after with --still")
    if args.after and args.after.resolve() == args.still.resolve():
        parser.error("use separate files for --still and --after")
    os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix="aegean-report-") as tmp:
            run(args, Path(tmp))
    except (OSError, ValueError, KeyError, TypeError, zlib.error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Could not open report. {exc}\n")


if __name__ == "__main__":
    main()
