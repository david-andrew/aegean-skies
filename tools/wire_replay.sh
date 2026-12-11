#!/bin/bash
# The last wire played through on ordinary inputs (tools/wire_replay.jo), headless: each of its ways,
# or the one named. Usage:
#   tools/wire_replay.sh <scratch dir> [names|stay|nurse|late|ordinary]
# Builds the probe, runs the scenario's start (AEGEAN_SCENARIO=wire; "ordinary": an ordinary game's, the
# quake to come that night) with the replay pilot, and
# fails unless every way ends with WIRE_REPLAY PASS.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:?scratch dir}
mkdir -p "$OUT/save"
sloppy build tools/wire_replay.jo --release -o "$OUT/wire-replay"
bad=0
for route in ${2:-names stay nurse late ordinary}; do
    start="AEGEAN_SCENARIO=wire"; [ $route = ordinary ] && start="AEGEAN_QUAKE=tonight"
    env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_JOYSTICK=0 SLOPPY_THREADS=1 SLOPPY_SAVE_DIR="$OUT/save" \
        SLOPPY_FIXED_STEP=1 SLOPPY_SOFTWARE=1 AEGEAN_NO_WORLD=1 SLOPPY_WINDOW=64x36 AEGEAN_QUALITY=low \
        AEGEAN_TITLE=0 $start AEGEAN_WIRE_TRACE=1 SLOPPY_SEED=5 SLOPPY_FRAMES=${WIRE_REPLAY_FRAMES:-70000} \
        WIRE_REPLAY_ROUTE=$route SLOPPY_SCREENSHOT="$OUT/last.png" "$OUT/wire-replay" > "$OUT/replay-$route.log" 2>&1 || true
    echo "== $route"
    grep "WIRE_REPLAY\|WIRE " "$OUT/replay-$route.log" | grep -v watch || true
    grep -q 'WIRE_REPLAY .* PASS' "$OUT/replay-$route.log" || { bad=1; tail -5 "$OUT/replay-$route.log"; }
done
exit $bad
