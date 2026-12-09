#!/usr/bin/env python3
"""Compute a sound SHA-256 cache key from the transitive Sloppy imports and embeds of entry files.

Usage:
  python3 tools/ci_cache_key.py [--sloppy-version v0.46.0] [--extra TEXT] [--verbose] FILE...
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent

# Match Sloppy module references (`use`, `import`, `from`) and compile-time `embed(...)` / `embed_dir(...)`.
IMPORT_RE = re.compile(r"""^\s*(?:use|import|from)\s+(['"])([^'"]+)\1""")
EMBED_RE = re.compile(r"""\bembed\s*\(\s*(['"])([^'"]+)\1\s*\)""")
EMBED_DIR_RE = re.compile(r"""\bembed_dir\s*\(\s*(['"])([^'"]+)\1\s*\)""")


def strip_comment(line: str) -> str:
    in_quote: str | None = None
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if in_quote:
            if ch == "\\":
                escaped = True
            elif ch == in_quote:
                in_quote = None
        elif ch in ("'", '"'):
            in_quote = ch
        elif ch == "#":
            return line[:i]
    return line


GENERATED_ASSETS = {
    "assets/terrain.bin",
    "assets/terrain_lod.bin",
    "assets/world.bin",
    "assets/clouds.png",
    "assets/river_material.png",
}


def is_generated(path: Path) -> bool:
    try:
        rel = path.relative_to(ROOT).as_posix()
    except ValueError:
        return False
    if rel in GENERATED_ASSETS:
        return True
    if rel.startswith("assets/baked/") and rel != "assets/baked/README.md":
        return True
    return False


def collect_deps(entries: list[Path], exclude_generated: bool = False) -> tuple[list[Path], list[Path]]:
    """Return (existing_files, missing_embedded_paths) reachable from entries."""
    seen: set[Path] = set()
    missing: set[Path] = set()
    stack = [p.resolve() for p in entries]
    while stack:
        path = stack.pop()
        if path in seen:
            continue
        if exclude_generated and is_generated(path):
            continue
        if not path.is_file():
            missing.add(path)
            continue
        seen.add(path)
        if path.suffix != ".jo":
            continue
        text = path.read_text("utf-8", errors="replace")
        for raw_line in text.splitlines():
            line = strip_comment(raw_line)
            if not line.strip():
                continue
            if m := IMPORT_RE.match(line):
                rel = m.group(2)
                if rel.endswith(".jo") or "/" in rel or rel.startswith("."):
                    stack.append((path.parent / rel).resolve())
            for em in EMBED_RE.finditer(line):
                stack.append((path.parent / em.group(2)).resolve())
            for ed in EMBED_DIR_RE.finditer(line):
                d = (path.parent / ed.group(2)).resolve()
                if d.is_dir():
                    for child in sorted(d.rglob("*")):
                        if child.is_file():
                            stack.append(child.resolve())
                else:
                    missing.add(d)
    return sorted(seen), sorted(missing)


def compute_key(
    entries: list[Path],
    sloppy_version: str,
    extras: list[str],
    *,
    exclude_generated: bool = False,
    verbose: bool = False,
) -> str:
    files, missing = collect_deps(entries, exclude_generated=exclude_generated)
    h = hashlib.sha256()
    h.update(f"sloppy:{sloppy_version}\n".encode())
    for ex in extras:
        h.update(f"extra:{ex}\n".encode())
    for path in files:
        try:
            rel = path.relative_to(ROOT).as_posix()
        except ValueError:
            rel = path.as_posix()
        data = path.read_bytes()
        h.update(f"file:{rel}:{len(data)}\n".encode())
        h.update(data)
        h.update(b"\n")
    for path in missing:
        try:
            rel = path.relative_to(ROOT).as_posix()
        except ValueError:
            rel = path.as_posix()
        h.update(f"missing:{rel}\n".encode())
    digest = h.hexdigest()[:24]
    if verbose:
        print(f"# {len(files)} files ({len(missing)} missing/generated) -> {digest}")
        for p in files:
            try:
                print(f"  + {p.relative_to(ROOT).as_posix()}")
            except ValueError:
                print(f"  + {p.as_posix()}")
        for p in missing:
            try:
                print(f"  ? {p.relative_to(ROOT).as_posix()}")
            except ValueError:
                print(f"  ? {p.as_posix()}")
    return digest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sloppy-version", default="")
    ap.add_argument("--extra", action="append", default=[])
    ap.add_argument("--exclude-generated", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("files", nargs="+", type=Path)
    args = ap.parse_args()
    entries = [(ROOT / f if not f.is_absolute() else f) for f in args.files]
    digest = compute_key(
        entries,
        args.sloppy_version,
        args.extra,
        exclude_generated=args.exclude_generated,
        verbose=args.verbose,
    )
    if not args.verbose:
        print(digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
