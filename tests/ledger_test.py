"""Buy from the trader and sell back to her via the drawn book, keys and pad."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from _prebuilt import prebuilt_or_build

ROOT = Path(__file__).resolve().parents[1]


def key(f, k):
    return f"{f}:{k}+ {f+2}:{k}-"


def tap(f, point):
    return f"{f}:touch1={point} {f+3}:touch1-"


def run(binary, work, name, size, steps, frames=116):
    env = {k: v for k, v in os.environ.items()
           if k not in ("DISPLAY", "WAYLAND_DISPLAY", "SLOPPY_TOUCH") and not k.startswith("AEGEAN_")}
    env.update(SLOPPY_NO_AUDIO="1", SLOPPY_JOYSTICK="0", SLOPPY_THREADS="1",
               SLOPPY_FIXED_STEP="1", SLOPPY_SEED="12345", AEGEAN_TITLE="0",
               SLOPPY_WINDOW=size, SLOPPY_SAVE_DIR=str(work / name),
               SLOPPY_INPUT=" ".join(steps), SLOPPY_FRAMES=str(frames),
               AEGEAN_UI="trade", AEGEAN_NO_WORLD="1", SLOPPY_SCREENSHOT=str(work / f"{name}.png"))
    if size != "1280x720":
        env.update(SLOPPY_TOUCH="1", AEGEAN_TOUCH="1")
    if name == "queued":
        env["PANEL_PROBE_OLD_QUOTE"] = "1"
    proc = subprocess.run([str(binary)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, (name, proc.stderr[-1200:])
    lines = [dict(re.findall(r"(\w+)=(\S*)", line)) for line in proc.stdout.splitlines() if line.startswith("BOOK ")]
    assert lines, (name, proc.stdout[-400:])
    return {int(t["f"]): t for t in lines}


def check_trade(t, name):
    assert t[38]["name"] == name and t[38]["qty"] == "2"
    before, purchase, sale = t[38], t[57], t[91]
    assert int(purchase["cash"]) == int(before["cash"]) - int(before["cost"])
    assert int(sale["cash"]) == int(purchase["cash"]) + int(purchase["value"])
    assert int(purchase["stock"]) == int(before["stock"]) - 2
    assert before["stock"] == sale["stock"]
    assert before["have"] == sale["have"] == "0" and purchase["have"] == "2"
    assert max(t) < 110, "the book did not close"


def main():
    root = Path.home() / "dev/tmp/aegean-skies/ledger-test"
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp)
        binary = prebuilt_or_build("AEGEAN_PANEL_PROBE_BIN", "tools/panel_probe.jo", work, "panel_probe")
        for size in ("320x665", "650x326"):
            page = run(binary, work, size, size, ["1:mouse=1x1"], 10)[9]
            targets = dict(r.split("@") for r in page["rows"].split(","))
            script = [tap(12, targets["wine"]), tap(25, page["more"]), tap(44, page["buy"]),
                      tap(77, page["sell"]), tap(98, page["close"])]
            t = run(binary, work, f"wine-{size}", size, script)
            check_trade(t, "wine")
            if size == "650x326":
                assert page["next"] != "0x0" and "medicine" not in targets
                t = run(binary, work, "turn", size, [tap(12, page["next"]), tap(36, page["prev"])], 54)
                assert "medicine@" in t[30]["rows"] and t[49]["rows"] == page["rows"]
            print(f"{size} touch: two loads ashore, sold back, purse and stocks agree")
        for name, controls in [("keys", ["down", "right", "b", "tab", "enter", "escape"]),
                               ("controller", ["pad_down", "pad_right", "pad_a", "pad_rb", "pad_a", "pad_b"])]:
            t = run(binary, work, name, "1280x720", [key(f, k) for f, k in zip((12, 25, 44, 62, 77, 98), controls)])
            check_trade(t, "wine")
            print(f"{name}: row, quantity, buy, switch, sell and close")
        t = run(binary, work, "queued", "1280x720", ["1:mouse=2x2"], 45)
        assert t[8]["cash"] == t[24]["cash"] and t[24]["have"] == "0"
        assert t[40]["have"] == "1" and int(t[40]["cash"]) == int(t[24]["cash"]) - int(t[24]["cost"])
        print("a delayed order needs the same price")


if __name__ == "__main__":
    main()
