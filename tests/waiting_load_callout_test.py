"""Waiting-load call-out regression test, in the real game through tools/panel_probe.jo.

Places the pilot 15 m from Eleni in Porto on a fresh game, walks toward her at normal walking pace
('W'), stops outside the 7 m small-talk listener radius (~9-10 m), and verifies:
- Eleni calls out her waiting medicine load once the pilot closes inside 12 m (> 7 m);
- the call-out stays live AND its speech bubble actually draws on screen for at least 300 frames
  (~5+ seconds of its 7.0 s display window, never wiped by the 7 m nearest-listener check);
- the pilot's reply appears during the call-out, and the call-out expires cleanly after ~7 s.

Run: python3 tests/waiting_load_callout_test.py
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from _prebuilt import prebuilt_or_build

ROOT = Path(__file__).resolve().parents[1]
ELENI = "1"
MIN_VISIBLE_FRAMES = 300


def run(work):
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    for k in ("AEGEAN_TITLE", "AEGEAN_CAPTURE_PANEL", "AEGEAN_LEISURE", "AEGEAN_TALK",
              "SLOPPY_TOUCH", "AEGEAN_TOUCH", "AEGEAN_CAPTURE_MINUTES", "AEGEAN_TALK_FOLLOW"):
        env.pop(k, None)
    # Walk forward from 15 m toward Eleni for ~1.9 s (~5 m -> ~10 m, inside 12 m and outside 7 m),
    # then stand for 8+ s so we observe the full 7.0 s call-out display window and its expiry.
    script = "15:w+ 130:w-"
    env.update(
        SLOPPY_NO_AUDIO="1",
        SLOPPY_JOYSTICK="0",
        SLOPPY_THREADS=env.get("SLOPPY_THREADS", "1"),
        SLOPPY_FRAMES="660",
        SLOPPY_INPUT=script,
        SLOPPY_SAVE_DIR=str(Path(work) / "callout"),
        SLOPPY_WINDOW="1280x720",
        SLOPPY_FIXED_STEP="1",
        AEGEAN_NO_WORLD="1",
        AEGEAN_TITLE="0",
        PANEL_PROBE_APPROACH_ELENI="1",
        SLOPPY_SCREENSHOT=str(Path(work) / "callout.png"),
    )
    binary = prebuilt_or_build("AEGEAN_PANEL_PROBE_BIN", "tools/panel_probe.jo", work, "panel_probe")
    out = subprocess.run([str(binary)], cwd=ROOT, env=env,
                         capture_output=True, text=True, timeout=1800)
    assert out.returncode == 0, f"panel_probe exit {out.returncode}\n{out.stderr[-3000:]}"
    rows = []
    for line in out.stdout.splitlines():
        if line.startswith("CALLOUT "):
            d = dict(re.findall(r"(\w+)=(\S*)", line))
            d["f"] = int(d["f"])
            d["dist"] = float(d["dist"])
            rows.append(d)
    assert rows, f"no CALLOUT frames recorded\n{out.stdout[-2000:]}\n{out.stderr[-2000:]}"
    return rows


def main():
    scratch = Path.home() / "dev/tmp/aegean-skies/waiting-load-callout-test"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as work:
        rows = run(work)
        start_dist = rows[0]["dist"]
        assert start_dist >= 14.0, f"expected to start ~15 m from Eleni, started at {start_dist:.2f} m"
        min_dist = min(r["dist"] for r in rows)
        assert 7.0 < min_dist < 12.0, f"expected walk to close inside 12 m while staying > 7 m, min_dist={min_dist:.2f} m"

        live = [r for r in rows if r["speaker"] == ELENI and r["tag"].startswith("load:")]
        drawn = [r for r in live if r["drawn"] == "true"]
        assert live, f"Eleni's waiting-load call-out never fired (dist {start_dist:.2f} -> {min_dist:.2f} m)"

        first = live[0]
        last = live[-1]
        assert first["dist"] > 7.0 and first["dist"] <= 12.2, (
            f"expected call-out to fire between 7 m and 12 m, fired at {first['dist']:.2f} m (frame {first['f']})"
        )
        assert "board" in first["words"].lower(), f"expected call-out to mention the board, got: {first['words']}"
        assert len(drawn) >= MIN_VISIBLE_FRAMES, (
            f"call-out bubble drawn for only {len(drawn)} frames (< {MIN_VISIBLE_FRAMES}); "
            f"live={len(live)} frames ({first['f']}..{last['f']}), min_dist={min_dist:.2f} m"
        )
        answered = [r for r in live if r["answered"] == "true"]
        assert len(answered) >= 60, f"expected pilot reply during call-out, got {len(answered)} frames"
        after = [r for r in rows if r["f"] > last["f"]]
        assert after and all(r["speaker"] != ELENI for r in after), "call-out should expire after 7 s"
        print(
            f"waiting-load call-out: approached Eleni {start_dist:.2f} m -> {min_dist:.2f} m, "
            f"fired at {first['dist']:.2f} m (f={first['f']}), drawn {len(drawn)} frames "
            f"(live {len(live)} frames, reply {len(answered)} frames): {first['words'].replace('_', ' ')}"
        )


if __name__ == "__main__":
    main()
