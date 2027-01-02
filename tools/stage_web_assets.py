#!/usr/bin/env python3
"""Stage lazy-loaded web assets beside a built index.html/index.wasm site directory.

Copies the non-default scenario opening bakes, non-title music scores, recorded
ambience beds, and radio announcer voice bank into <site_dir>/lazy/ so the browser
fetches them on demand instead of embedding them into index.wasm before the title.
Also give the title orchestra a longer buffer in the bundled WebAudio pump.

Usage:
  python3 tools/stage_web_assets.py <site_dir> [--check]
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Sloppy's WebAudio pump has one fixed horizon. The title can use more
# than the controls in play. Even with the last 1024-frame block the
# longer horizon fits the 16384-frame ring at 48 kHz. Leave other pages
# and the installed compiler alone. If a new runtime changes the pump,
# keep its own setting until we can check that version.
PUMP = "const ahead = 0.09;"
TITLE_PUMP = "const ahead = ex.aegean_title_audio?.() ? 0.29 : 0.09;"


def stage_title_audio(site_dir: Path) -> None:
    page = site_dir / "index.html"
    if not page.is_file():
        return
    html = page.read_text(encoding="utf-8")
    if TITLE_PUMP in html:
        return
    start = html.find("function pump()")
    end = html.find("ex.__audio_fill(n)", start)
    if start < 0 or end < start or html[start:end].count(PUMP) != 1 or html.count(PUMP) != 1:
        print("stage_web_assets: unfamiliar audio pump, keeping the runtime buffer", file=sys.stderr)
        return
    page.write_text(html.replace(PUMP, TITLE_PUMP, 1), encoding="utf-8")

SCENARIO_OPENINGS = [
    "strait-opening-v1.bin",
    "canal-opening-v1.bin",
    "hand-opening-v1.bin",
    "newsreel-opening-v1.bin",
    "far-opening-wire-v1.bin",
    "island-opening-v1.bin",
    "airship-opening-v1.bin",
]

AMBIENCE_BEDS = [
    "harbour.ogg",
    "village.ogg",
    "bar.ogg",
    "river.ogg",
]

ANNOUNCER_FILE = "announcer-v4.z"


def title_music_piece() -> int:
    text = (ROOT / "src/title_music.jo").read_text("utf-8")
    m = re.search(r"const\s+TITLE_MUSIC_PIECE\s*=\s*(\d+)", text)
    if not m:
        raise RuntimeError("could not find TITLE_MUSIC_PIECE in src/title_music.jo")
    return int(m.group(1))


def music_files_by_piece() -> list[tuple[int, str]]:
    text = (ROOT / "src/music_data.jo").read_text("utf-8")
    out = []
    seen = set()
    for m in re.finditer(r"^\s+(\d+):\s*(?:embed\('\.\./data/music/([^']+\.z)'\)|\"lazy/music/([^\"]+\.z)\")", text, re.M):
        idx = int(m.group(1))
        name = m.group(2) or m.group(3)
        if idx not in seen:
            seen.add(idx)
            out.append((idx, name))
    if not out:
        raise RuntimeError("could not parse music piece files from src/music_data.jo")
    return sorted(out)


def expected_assets() -> list[tuple[Path, str]]:
    """Return list of (source_path, site_relative_path) for every lazy web asset."""
    items: list[tuple[Path, str]] = []
    for name in SCENARIO_OPENINGS:
        items.append((ROOT / "assets/baked" / name, f"lazy/openings/{name}"))
    title_idx = title_music_piece()
    for idx, name in music_files_by_piece():
        if idx == title_idx:
            continue
        items.append((ROOT / "data/music" / name, f"lazy/music/{name}"))
    for name in AMBIENCE_BEDS:
        items.append((ROOT / "assets/ambience" / name, f"lazy/ambience/{name}"))
    items.append((ROOT / "data/announcer" / ANNOUNCER_FILE, f"lazy/announcer/{ANNOUNCER_FILE}"))
    return items


def stage(site_dir: Path) -> tuple[int, int]:
    site_dir = site_dir.resolve()
    missing = [str(src) for src, _ in expected_assets() if not src.is_file() or src.stat().st_size == 0]
    if missing:
        raise RuntimeError("missing source asset(s) for web staging:\n  " + "\n  ".join(missing))
    count = 0
    total = 0
    for src, rel in expected_assets():
        dst = site_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        count += 1
        total += dst.stat().st_size
    stage_title_audio(site_dir)
    return count, total


def check(site_dir: Path) -> list[str]:
    site_dir = site_dir.resolve()
    problems = []
    page = site_dir / "index.html"
    if page.is_file():
        html = page.read_text(encoding="utf-8")
        if "ex.__audio_fill(n)" in html and PUMP in html and TITLE_PUMP not in html:
            problems.append("the title audio reserve has not been staged")
    for src, rel in expected_assets():
        dst = site_dir / rel
        if not dst.is_file() or dst.stat().st_size == 0:
            problems.append(f"{rel} is missing or empty")
        elif src.is_file() and dst.stat().st_size != src.stat().st_size:
            problems.append(f"{rel} size {dst.stat().st_size} != source {src.stat().st_size}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("site_dir", type=Path)
    ap.add_argument("--check", action="store_true", help="verify lazy assets are staged instead of copying")
    a = ap.parse_args(argv)
    if a.check:
        problems = check(a.site_dir)
        if problems:
            print(f"stage_web_assets: {'; '.join(problems)}", file=sys.stderr)
            return 1
        print(f"stage_web_assets: {a.site_dir} ok ({len(expected_assets())} files)")
        return 0
    count, total = stage(a.site_dir)
    print(f"staged {count} lazy web assets ({total / 1e6:.2f} MB) into {a.site_dir / 'lazy'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
