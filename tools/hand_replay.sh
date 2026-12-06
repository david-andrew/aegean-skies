#!/bin/bash
# The hand from the deep played through on ordinary inputs (tools/hand_replay.jo), headless. Usage:
#   tools/hand_replay.sh <scratch dir>
# Builds the probe, runs the scenario's start (AEGEAN_SCENARIO=hand) with the replay pilot flying,
# and fails unless it ends with HAND_REPLAY PASS.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:?scratch dir}
mkdir -p "$OUT/save"
sloppy build tools/hand_replay.jo --release -o "$OUT/hand-replay"
env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_JOYSTICK=0 SLOPPY_THREADS=1 SLOPPY_SAVE_DIR="$OUT/save" \
    SLOPPY_FIXED_STEP=1 SLOPPY_SOFTWARE=1 AEGEAN_NO_WORLD=1 SLOPPY_WINDOW=64x36 AEGEAN_QUALITY=low \
    AEGEAN_TITLE=0 AEGEAN_SCENARIO=hand AEGEAN_HAND_TRACE=1 SLOPPY_SEED=5 SLOPPY_FRAMES=${HAND_REPLAY_FRAMES:-40000} \
    SLOPPY_SCREENSHOT="$OUT/last.png" "$OUT/hand-replay" > "$OUT/replay.log" 2>&1 || true
grep "HAND_REPLAY\|HAND " "$OUT/replay.log" | grep -v watch || true
grep -q 'HAND_REPLAY .* PASS' "$OUT/replay.log"
