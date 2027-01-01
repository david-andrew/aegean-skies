"""Buy from the printed fare sheet, then find the same passage at the steps."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from _prebuilt import prebuilt_or_build

ROOT = Path(__file__).resolve().parents[1]


def run(binary, work, name, size, script):
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")
           and not k.startswith(("SLOPPY_", "PANEL_PROBE_", "AEGEAN_"))}
    env.update(SLOPPY_FIXED_STEP="1", SLOPPY_SEED="5", SLOPPY_THREADS="1",
               SLOPPY_JOYSTICK="0", SLOPPY_NO_AUDIO="1", SLOPPY_SOFTWARE="1",
               SLOPPY_SAVE_DIR=str(work / name), SLOPPY_WINDOW=size, SLOPPY_FRAMES="165",
               SLOPPY_INPUT=script, PANEL_PROBE_STEPS="1", AEGEAN_TITLE="0", AEGEAN_NO_WORLD="1",
               AEGEAN_QUALITY="low", SLOPPY_SCREENSHOT=str(work / f"{name}.png"))
    if name == "thumb":
        env.update(SLOPPY_TOUCH="1", AEGEAN_TOUCH="1")
    proc = subprocess.run([str(binary)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=240)
    assert proc.returncode == 0, (name, proc.stderr[-1200:])
    rows = [dict(re.findall(r"(\w+)=(\S*)", s)) for s in proc.stdout.splitlines() if s.startswith("STEPS ")]
    log = {int(r["f"]): r for r in rows}
    assert log[28]["ui"] == "passage" and log[28]["to"] == "-1", log[28]
    assert log[54]["ui"] == "none" and log[54]["purse"] == log[12]["purse"], log[54]
    assert log[94]["sel"] == "4" and log[94]["ui"] == "passage", log[94]
    paid = log[119]
    assert paid["ui"] == "none" and paid["to"] == "4", paid
    assert int(paid["purse"]) == int(log[12]["purse"]) - 620, paid
    assert any(t["skip"] == "true" for t in rows), log[145]
    assert log[164]["purse"] == paid["purse"], log[164]
    print(f"{name} closed without paying, booked Hotel Selene once and waited for the boat")


def main():
    root = Path.home() / "dev/tmp/aegean-skies/passage-test"
    root.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp)
        binary = prebuilt_or_build("AEGEAN_PANEL_PROBE_BIN", "tools/panel_probe.jo", work, "panel_probe")
        run(binary, work, "keys", "1280x720",
            "21:r+ 23:r- 42:escape+ 44:escape- 62:r+ 64:r- 78:n4+ 80:n4- "
            "104:enter+ 106:enter- 128:r+ 130:r-")
        run(binary, work, "pad", "1280x720",
            "21:r+ 23:r- 42:pad_b+ 44:pad_b- 62:r+ 64:r- 72:pad_down+ 74:pad_down- "
            "83:pad_down+ 85:pad_down- 104:pad_a+ 106:pad_a- 128:r+ 130:r-")
        # Touch coordinates on the game's 600-unit upright page.
        run(binary, work, "thumb", "320x568",
            "21:r+ 23:r- 42:touch1=527x160 46:touch1- 62:r+ 64:r- "
            "78:touch1=274x568 82:touch1- 104:touch1=297x994 108:touch1- 128:r+ 130:r-")


if __name__ == "__main__":
    main()
