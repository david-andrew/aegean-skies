"""One rule for using things in the world: Space uses what is highlighted, a click on the thing
does the same, and so does a touch tap:
- on foot looking at a townsperson (AEGEAN_LEISURE=foot-person):
  - Space walks the pilot over and opens the conversation;
  - with the mouse free, a click on nothing takes the mouse for the view and talks to nobody; a
    click on the person under the pointer walks over and opens the conversation; with the mouse
    locked to the view, a click uses the lit person in the middle of the view;
  - a touch tap (without SLOPPY_TOUCH=1, proving it is gated on touch input rather than platform)
    walks over and opens the conversation.
- in a hotel room (AEGEAN_LEISURE=stay-hotel):
  - Tab highlights the bed and Space lies down and sleeps; Space wakes him; Left highlights the
    door and Space leaves the room;
  - clicking the bed lies down and sleeps, and clicking the door wakes him and leaves;
  - touch-tapping the bed (without SLOPPY_TOUCH=1) lies down and sleeps, and touch-tapping the
    door wakes him and leaves the room.
Run serially: python3 tests/space_interact_test.py.
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from _prebuilt import prebuilt_or_build

ROOT = Path(__file__).resolve().parents[1]


def run(work, name, frames, script, **extra):
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    for k in ("AEGEAN_TITLE", "AEGEAN_CAPTURE_PANEL", "AEGEAN_LEISURE", "AEGEAN_TALK",
              "SLOPPY_TOUCH", "AEGEAN_TOUCH", "AEGEAN_CAPTURE_MINUTES", "AEGEAN_TALK_FOLLOW",
              "AEGEAN_LOOK_TRACE"):
        env.pop(k, None)
    env.update(
        SLOPPY_NO_AUDIO="1",
        SLOPPY_JOYSTICK="0",
        SLOPPY_THREADS=env.get("SLOPPY_THREADS", "1"),
        SLOPPY_FRAMES=str(frames),
        SLOPPY_INPUT=script,
        SLOPPY_SAVE_DIR=str(Path(work) / name),
        SLOPPY_WINDOW="1280x720",
        SLOPPY_FIXED_STEP="1",
        AEGEAN_NO_WORLD="1",
        SLOPPY_SCREENSHOT=str(Path(work) / f"{name}.png"),
    )
    env.update(extra)
    binary = prebuilt_or_build("AEGEAN_PANEL_PROBE_BIN", "tools/panel_probe.jo", work, "panel_probe")
    out = subprocess.run([str(binary)], cwd=ROOT, env=env,
                         capture_output=True, text=True, timeout=1200)
    assert out.returncode == 0, f"{name}: exit {out.returncode}\n{out.stderr[-3000:]}"
    lines = out.stdout.splitlines()

    def table(head):
        return {int(d["f"]): d for d in (dict(re.findall(r"(\w+)=(\S*)", l)) for l in lines if l.startswith(head + " "))}
    return table("PROBE"), table("TALK"), table("ROOM"), out.stderr.splitlines()


def key(frame, k):
    return f"{frame}:{k}+ {frame + 2}:{k}-"


def click(frame, xy):
    return f"{frame}:mouse={xy} {frame + 2}:mouse_left+ {frame + 4}:mouse_left-"


def tap(frame, xy):
    return f"{frame}:touch1={xy} {frame + 3}:touch1-"


def main():
    scratch = Path.home() / "dev/tmp/aegean-skies/space-interact-test"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as work:
        # ---- on foot: looking at a townsperson, Space walks over and talks
        probe, talk, _, err = run(
            work, "foot-person-space", 320, "1:mouse=5x5 " + key(70, "space"),
            AEGEAN_LEISURE="foot-person", AEGEAN_LOOK_TRACE="1", AEGEAN_CAPTURE_MINUTES="40",
        )
        looks = [l for l in err if l.startswith("LOOK ")]
        assert looks and not looks[0].endswith(" -"), f"nothing highlighted on foot: {looks}"
        assert talk, f"Space did not open talk with highlighted person (looks={looks})"
        first = min(talk)
        assert first > 70 and probe[first]["ui"] == "talk", f"unexpected talk open at frame {first}"
        print(f"space on foot: highlighted ({looks[0]}), Space walked over and opened talk at frame {first}")

        # ---- on foot, mouse free: a click on nothing takes the mouse and talks to nobody
        probe, talk, _, err = run(
            work, "foot-person-click-off", 200, "1:mouse=5x5 " + click(70, "60x60"),
            AEGEAN_LEISURE="foot-person", AEGEAN_LOOK_TRACE="1", AEGEAN_CAPTURE_MINUTES="40",
        )
        assert not talk, f"a click on nothing opened talk on foot (first={min(talk) if talk else None})"
        assert probe[60]["locked"] == "false" and probe[90]["locked"] == "true", (
            f"a click on nothing did not take the mouse: {probe[60].get('locked')} -> {probe[90].get('locked')}")
        print("click on foot: a click on nothing took the mouse for the view")

        # ---- on foot, mouse free: a click on the person under the pointer walks over and talks
        probe, talk, _, err = run(
            work, "foot-person-click", 320, "1:mouse=5x5 " + click(70, "640x360"),
            AEGEAN_LEISURE="foot-person", AEGEAN_LOOK_TRACE="1", AEGEAN_CAPTURE_MINUTES="40",
        )
        looks = [l for l in err if l.startswith("LOOK ")]
        assert looks and not looks[0].endswith(" -"), f"nothing highlighted on foot for click test: {looks}"
        assert talk, f"a click on the highlighted person did not open talk (looks={looks})"
        first = min(talk)
        assert first > 70 and probe[first]["ui"] == "talk", f"unexpected talk open at frame {first}"
        assert probe[first - 1]["locked"] == "false", "the click on the person took the mouse"
        print(f"click on foot: a free click on the person walked over and opened talk at frame {first}")

        # ---- on foot, mouse locked to the view: a click uses what the middle of the view lights
        probe, talk, _, err = run(
            work, "foot-person-click-locked", 360, "1:mouse=5x5 " + click(40, "60x60") + " " + click(110, "60x60"),
            AEGEAN_LEISURE="foot-person", AEGEAN_LOOK_TRACE="1", AEGEAN_CAPTURE_MINUTES="40",
        )
        assert talk and min(talk) > 110, f"a locked click on the lit person did not open talk (talk={sorted(talk)[:3]})"
        print(f"click on foot: locked to the view, a click on the lit person opened talk at frame {min(talk)}")

        # ---- on foot: touch tap (without SLOPPY_TOUCH=1) walks over and talks
        probe, talk, _, err = run(
            work, "foot-person-touch", 320, "1:mouse=5x5 " + tap(70, "640x360"),
            AEGEAN_LEISURE="foot-person", AEGEAN_LOOK_TRACE="1", AEGEAN_CAPTURE_MINUTES="40",
        )
        assert talk, f"touch tap did not open talk with highlighted person"
        first = min(talk)
        assert first > 70 and probe[first]["ui"] == "talk", f"unexpected touch talk open at frame {first}"
        print(f"touch on foot: tap walked over and opened talk at frame {first} (without SLOPPY_TOUCH)")

        # ---- in a room: Tab + Space lies down on the bed; Space wakes; Left + Space leaves by the door
        script = " ".join([
            "1:mouse=5x5",
            key(40, "tab"),      # highlight bed
            key(65, "space"),    # Space -> walk to bed, lie down, sleep
            key(520, "space"),   # Space -> wake
            key(550, "left"),    # highlight door
            key(575, "space"),   # Space -> get up, walk to door, leave
        ])
        probe, _, room, _ = run(work, "room-space", 1500, script, AEGEAN_LEISURE="stay-hotel")
        assert all(probe[f]["ui"] == "leisure" and probe[f]["leisure"] == "15" for f in range(20, 100)), "not in hotel room"
        assert any(room[f]["skip"] == "true" for f in range(100, 520)), "Space on bed did not sleep"
        left = next((f for f in sorted(probe) if f > 575 and probe[f]["ui"] == "none"), None)
        assert left is not None, f"Space on highlighted door did not leave room (final={probe.get(1490)})"
        bed = room[30]["bed"]
        door = room[30]["door"]
        door_asleep = room[515]["door"]
        assert bed != "none" and door != "none" and door_asleep != "none", f"room coords missing: bed={bed} door={door} door_asleep={door_asleep}"
        print(f"space in room: Tab+Space used bed, Space woke, Left+Space left by the door at frame {left}")

        # ---- in a room: clicking the bed lies down and sleeps; clicking the door wakes him and leaves
        script = " ".join([
            f"30:mouse={bed}",
            click(45, bed),
            click(520, door_asleep),
        ])
        probe, _, room, _ = run(work, "room-click", 1500, script, AEGEAN_LEISURE="stay-hotel")
        assert room[44]["hover"] == "0", f"bed not hovered before click: {room.get(44)}"
        slept = next((f for f in sorted(room) if 60 <= f < 520 and room[f]["skip"] == "true"), None)
        assert slept is not None, "a click on the bed did not sleep"
        left = next((f for f in sorted(probe) if f > 520 and probe[f]["ui"] == "none"), None)
        assert left is not None, f"a click on the door did not wake and leave the room (final={probe.get(1490)})"
        print(f"click in room: the bed clicked slept at frame {slept}, the door clicked woke and left at frame {left}")

        # ---- in a room: touch-tapping the bed sleeps, and touch-tapping the door leaves (without SLOPPY_TOUCH=1)
        script = " ".join([
            "1:mouse=5x5",
            tap(50, bed),
            tap(520, door_asleep),
        ])
        probe, _, room, _ = run(work, "room-touch", 1500, script, AEGEAN_LEISURE="stay-hotel")
        slept = next((f for f in sorted(room) if 60 <= f < 520 and room[f]["skip"] == "true"), None)
        assert slept is not None, "touch tap on bed did not sleep"
        left = next((f for f in sorted(probe) if f > 520 and probe[f]["ui"] == "none"), None)
        assert left is not None, f"touch tap on door did not wake and leave room (final={probe.get(1490)})"
        print(f"touch in room: tap bed slept at frame {slept}, tap door woke and left at frame {left} (without SLOPPY_TOUCH)")
    print("ok")


if __name__ == "__main__":
    main()
