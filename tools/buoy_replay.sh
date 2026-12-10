#!/bin/bash
# A full harbour's buoy played through on the game's own keys (tools/buoy_replay.jo), headless. Usage:
#   tools/buoy_replay.sh <scratch dir>
# Builds the probe once and runs it with the quay full by day and by night, and filling as he watches.
# Every case must end with BUOY_REPLAY PASS.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:?scratch dir}
mkdir -p "$OUT"
sloppy build tools/buoy_replay.jo --release -o "$OUT/buoy-replay"
BAD=0
for CASE in far watched night; do
    HOUR=10
    START=()
    if [ "$CASE" = night ]; then
        HOUR=22
        START=(AEGEAN_CAPTURE_MINUTES=750)
    fi
    mkdir -p "$OUT/save-$CASE"
    env -u DISPLAY -u WAYLAND_DISPLAY "${START[@]}" SLOPPY_NO_AUDIO=1 SLOPPY_JOYSTICK=0 SLOPPY_THREADS=1 SLOPPY_SAVE_DIR="$OUT/save-$CASE" \
        SLOPPY_FIXED_STEP=1 SLOPPY_SOFTWARE=1 AEGEAN_NO_WORLD=1 SLOPPY_WINDOW=64x36 AEGEAN_QUALITY=low \
        AEGEAN_TITLE=0 AEGEAN_HOUR=$HOUR AEGEAN_HAND_TRACE=1 AEGEAN_BUOY_REPLAY=$CASE SLOPPY_SEED=5 SLOPPY_FRAMES=${BUOY_REPLAY_FRAMES:-20000} \
        SLOPPY_SCREENSHOT="$OUT/last-$CASE.png" "$OUT/buoy-replay" > "$OUT/replay-$CASE.log" 2>&1 || true
    echo "== $CASE"
    grep "BUOY_REPLAY\|HAND \|LINE \|rror" "$OUT/replay-$CASE.log" || true
    grep -q 'BUOY_REPLAY .* PASS' "$OUT/replay-$CASE.log" || BAD=1
done
exit $BAD
