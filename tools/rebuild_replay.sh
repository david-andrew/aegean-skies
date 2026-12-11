#!/bin/bash
# Kalamos put up again after the quake, three weeks of it and a month on, in an ordinary game
# (tools/rebuild_replay.jo), headless. Usage: tools/rebuild_replay.sh <scratch dir>
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:?scratch dir}
mkdir -p "$OUT/save"
sloppy build tools/rebuild_replay.jo --release -o "$OUT/rebuild-replay"
env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_JOYSTICK=0 SLOPPY_THREADS=1 SLOPPY_SAVE_DIR="$OUT/save" \
    SLOPPY_FIXED_STEP=1 SLOPPY_SOFTWARE=1 AEGEAN_NO_WORLD=1 SLOPPY_WINDOW=64x36 AEGEAN_QUALITY=low \
    AEGEAN_TITLE=0 AEGEAN_QUAKE=tonight AEGEAN_WIRE_ASKS=fire SLOPPY_SEED=5 SLOPPY_FRAMES=90000 \
    SLOPPY_SCREENSHOT="$OUT/last.png" "$OUT/rebuild-replay" > "$OUT/replay-rebuild.log" 2>&1 || true
grep "REBUILD_REPLAY" "$OUT/replay-rebuild.log" || true
grep -q 'REBUILD_REPLAY .* PASS' "$OUT/replay-rebuild.log" || { tail -5 "$OUT/replay-rebuild.log"; exit 1; }
