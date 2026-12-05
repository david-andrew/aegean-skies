#!/bin/bash
# The newsreel's ordinary-input replay (tools/newsreel_replay.jo), headless. Usage:
#   tools/newsreel_replay.sh <scratch dir> [rock]
# Builds the probe, runs it with the taped opening (tools/newsreel_replay.input) and fails unless
# it ends with NEWSREEL_REPLAY PASS.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:?scratch dir}
mkdir -p "$OUT/save"
TAPE=$(grep -v '^#' tools/newsreel_replay.input | tr '\n' ' ')
sloppy build tools/newsreel_replay.jo --release -o "$OUT/newsreel-replay"
EXTRA=()
if [ "${2:-}" = "rock" ]; then EXTRA=(NEWSREEL_REPLAY_ROCK=1); fi
env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_JOYSTICK=0 SLOPPY_THREADS=1 SLOPPY_SAVE_DIR="$OUT/save" \
    SLOPPY_FIXED_STEP=1 SLOPPY_SOFTWARE=1 AEGEAN_NO_WORLD=1 SLOPPY_WINDOW=64x36 AEGEAN_QUALITY=low \
    AEGEAN_NEWSREEL_FIRST=0 SLOPPY_SEED=5 SLOPPY_INPUT="$TAPE" SLOPPY_FRAMES=${NEWSREEL_REPLAY_FRAMES:-60000} \
    SLOPPY_SCREENSHOT="$OUT/last.png" "${EXTRA[@]}" "$OUT/newsreel-replay" > "$OUT/replay.log" 2>&1 || true
grep NEWSREEL_REPLAY "$OUT/replay.log" | grep -v watch || true
grep -q 'NEWSREEL_REPLAY .* PASS' "$OUT/replay.log"
