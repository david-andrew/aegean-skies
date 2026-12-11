#!/bin/bash
# The night of the quake at Kalamos in an ordinary game (tools/quake_night.jo), headless, from the
# square, and ashore at another island. Usage: tools/quake_night.sh <scratch dir>
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:?scratch dir}
mkdir -p "$OUT/save"
sloppy build tools/quake_night.jo --release -o "$OUT/quake-night"
for AT in square island; do
    env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_JOYSTICK=0 SLOPPY_THREADS=1 SLOPPY_SAVE_DIR="$OUT/save" \
        SLOPPY_FIXED_STEP=1 SLOPPY_SOFTWARE=1 AEGEAN_NO_WORLD=1 SLOPPY_WINDOW=64x36 AEGEAN_QUALITY=low \
        AEGEAN_TITLE=0 AEGEAN_QUAKE=tonight SLOPPY_SEED=5 SLOPPY_FRAMES=30000 QN_AT=$AT \
        "$OUT/quake-night" > "$OUT/quake-night-$AT.log" 2>&1 || true
    grep "QUAKE_NIGHT" "$OUT/quake-night-$AT.log" || true
    grep -q 'QUAKE_NIGHT .* PASS' "$OUT/quake-night-$AT.log" || { tail -5 "$OUT/quake-night-$AT.log"; exit 1; }
done
