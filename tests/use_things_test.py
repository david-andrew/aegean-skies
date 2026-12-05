"""One rule for using things in Porto, with guidance off: the notice board, the chart seller and the
fitter's bench at the shed are each used the same three ways, from a few steps off and facing them
(AEGEAN_LEISURE=foot-board, foot-maps, foot-shed):
  - Space uses what is highlighted;
  - a click on it, with the mouse free, does the same;
  - a touch tap on it does the same (without SLOPPY_TOUCH=1).
The day's paper on its stand by the board, and on the one by the Ancora's door
(AEGEAN_LEISURE=foot-paper, foot-hotel-paper), are used the same three ways and open the paper.
The board opens the board; the chart seller (Eleni) turns to talk, with their maps to ask about; the bench
walks the pilot to the shed, where the mechanic is asked, with repairs among the answers.
Run serially: python3 tests/use_things_test.py.
"""
from pathlib import Path
import tempfile

from space_interact_test import run, key, click, tap

WAYS = {
    "space": lambda: "1:mouse=5x5 " + key(70, "space"),
    "click": lambda: "1:mouse=5x5 " + click(70, "640x360"),
    "tap": lambda: "1:mouse=5x5 " + tap(70, "640x360"),
}


def used(stage, probe, talk, err):
    if stage == "foot-board":
        return next((f for f in sorted(probe) if f > 70 and probe[f]["ui"] == "board"), None)
    if stage in ("foot-paper", "foot-hotel-paper"):
        return next((f for f in sorted(probe) if f > 70 and probe[f]["ui"] == "leisure" and probe[f]["leisure"] == "9"), None)
    want = "What_maps_have_you?" if stage == "foot-maps" else "Could_you_look_her_over?"
    return next((f for f in sorted(talk) if f > 70 and want in talk[f].get("opts", "")), None)


def main():
    scratch = Path.home() / "dev/tmp/aegean-skies/use-things-test"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as work:
        for stage in ("foot-board", "foot-maps", "foot-shed", "foot-paper", "foot-hotel-paper"):
            for way, script in WAYS.items():
                # (the shed an hour on, its mechanic in from the morning's walk)
                extra = {"AEGEAN_CAPTURE_MINUTES": "60"} if stage == "foot-shed" else {}
                probe, talk, _, err = run(work, f"{stage}-{way}", 900, script(),
                                          AEGEAN_LEISURE=stage, AEGEAN_LOOK_TRACE="1", **extra)
                looks = [l for l in err if l.startswith("LOOK ")]
                frame = used(stage, probe, talk, err)
                assert frame is not None, f"{stage}: {way} did not use it (looks={looks[:4]}, ui={[probe[f]['ui'] for f in (60, 200, 400, 890) if f in probe]})"
                print(f"{stage}: {way} used it at frame {frame} (looked at {looks[0] if looks else '-'})")
    print("ok")


if __name__ == "__main__":
    main()
