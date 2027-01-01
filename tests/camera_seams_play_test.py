"""End-to-end headless regression tests for continuous camera transitions:
1. Remote-harbour step ashore (Agios Nikolaos): no world-origin flash, smooth glide.
2. Boarding at Porto Vecchio dock: no 1-frame stale camera or 10 m snap.
3. Mooring and stepping ashore at Porto Vecchio: no stale-camera double snap.
4. Hotel room exit and entry by the stay's way: no snap or cut either way,
   no 55 m wall fly-through, and smooth entry/exit camera glide.
5. Sitting at a table and looking at the food and drink.
6. Opening a map or notebook before the first walking step.

Run serially: python3 tests/camera_seams_play_test.py.
"""
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KV_RE = re.compile(r"(\w+)=([^\s]+)")


def key(f, k, hold=2):
    return f"{f}:{k}+ {f+hold}:{k}-"


def run_trace(binary, work, name, frames, inp, **extra):
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("DISPLAY", "WAYLAND_DISPLAY") and not k.startswith("AEGEAN_")
    }
    env.update(
        SLOPPY_NO_AUDIO="1",
        SLOPPY_JOYSTICK="0",
        SLOPPY_THREADS=env.get("SLOPPY_THREADS", "1"),
        SLOPPY_FIXED_STEP="1",
        SLOPPY_SOFTWARE="1",
        SLOPPY_WINDOW="1280x720",
        SLOPPY_FRAMES=str(frames),
        SLOPPY_SAVE_DIR=str(Path(work) / name),
        SLOPPY_SCREENSHOT=str(Path(work) / f"{name}.png"),
        SLOPPY_INPUT=inp,
        AEGEAN_NO_WORLD="1",
        AEGEAN_CAMERA_TRACE="1",
        **extra,
    )
    os.makedirs(env["SLOPPY_SAVE_DIR"], exist_ok=True)
    out = subprocess.run([str(binary)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, f"{name}: exit {out.returncode}\n{out.stderr[-2000:]}"
    rows = []
    for line in out.stdout.splitlines():
        if line.startswith("CAMTRACE "):
            kv = dict(KV_RE.findall(line[9:]))
            rows.append((
                int(kv["f"]),
                kv["mode"],
                kv["stay"] == "true",
                float(kv["x"]), float(kv["y"]), float(kv["z"]),
                float(kv["dx"]), float(kv["dy"]), float(kv["dz"]),
                float(kv["mx"]), float(kv["mz"]),
            ))
    assert rows, f"{name}: no CAMTRACE lines"
    return rows


def check_smooth(name, rows, f_lo, f_hi, max_dp_lim=0.55, max_ang_lim=6.0):
    prev = None
    max_dp = 0.0
    max_ang = 0.0
    for r in rows:
        f, mode, stay, x, y, z, dx, dy, dz, mx, mz = r
        if prev is not None and f_lo <= f <= f_hi:
            dp = math.sqrt((x - prev[3])**2 + (y - prev[4])**2 + (z - prev[5])**2)
            dotp = max(-1.0, min(1.0, dx*prev[6] + dy*prev[7] + dz*prev[8]))
            ang = math.degrees(math.acos(dotp))
            max_dp = max(max_dp, dp)
            max_ang = max(max_ang, ang)
            assert not (math.hypot(x, z) < 50.0 and math.hypot(mx, mz) > 500.0), (
                f"{name}: world-origin flash at frame {f}: cam=({x:.2},{y:.2},{z:.2}) pilot=({mx:.1},{mz:.1})"
            )
            assert dp <= max_dp_lim, f"{name}: camera snapped {dp:.3f} m at frame {f} (limit {max_dp_lim})"
            assert ang <= max_ang_lim, f"{name}: camera turned {ang:.1f} deg at frame {f} (limit {max_ang_lim})"
        prev = r
    return max_dp, max_ang


from _prebuilt import prebuilt_or_build

def main():
    with tempfile.TemporaryDirectory(dir=os.environ.get("AEGEAN_TEST_TMP")) as work:
        binary = prebuilt_or_build("AEGEAN_GAME_BIN", "aegean.jo", work, "aegean_cam_test")

        # 1. Step ashore at Agios Nikolaos: no world-origin flash, continuous glide (lying at the
        # berth's slot, she is taken in alongside on her line first, then the pilot climbs out)
        rows = run_trace(
            binary, work, "ashore_remote", 600,
            " ".join(["1:mouse=5x5", key(60, "f")]),
            AEGEAN_CAPTURE_DELIVERY="2", AEGEAN_DELIVERY_MOORED="1",
        )
        assert any(r[1] == "aboard" for r in rows[:55]) and any(r[1] == "walking" for r in rows[65:])
        dp1, ang1 = check_smooth("ashore_remote", rows, 20, 595)
        print(f"ashore_remote: ok (max_dp={dp1:.3f}m, max_ang={ang1:.1f}deg)")

        # 2. Board at Porto Vecchio dock
        # (walking to the step point by the wing and climbing in: a few seconds)
        rows = run_trace(
            binary, work, "board_home", 450,
            " ".join(["1:mouse=5x5", key(60, "f")]),
        )
        assert any(r[1] == "walking" for r in rows[:55]) and any(r[1] == "aboard" for r in rows[65:])
        dp2, ang2 = check_smooth("board_home", rows, 20, 445)
        print(f"board_home: ok (max_dp={dp2:.3f}m, max_ang={ang2:.1f}deg)")

        # 3. Moor + step ashore at Porto Vecchio: aboard, off the berth and back, a line thrown and
        # hauled in, then out of the cockpit and onto the quay
        rows = run_trace(
            binary, work, "moor_home", 1500,
            " ".join(["1:mouse=5x5", key(60, "f"), "330:shift+ 375:shift-", "380:z+ 435:z-", "400:space+ 560:space-",
                      key(570, "f"), key(1150, "f")]),
        )
        assert any(r[1] == "aboard" for r in rows[780:1140]) and any(r[1] == "walking" for r in rows[1170:])
        dp3, ang3 = check_smooth("moor_home", rows, 780, 1495)
        print(f"moor_home: ok (max_dp={dp3:.3f}m, max_ang={ang3:.1f}deg)")

        # 4. Hotel room exit and entry: out of the room's door onto the landing, the view following
        # him out with no snap (src/stay_way.jo); and in again from the landing at the end of the
        # walk up (AEGEAN_WAY_AT: a few metres from the door), the room's view taking over the way's.
        rows = run_trace(
            binary, work, "room_exit", 420,
            " ".join(["1:mouse=5x5", key(30, "left"), key(55, "space")]),
            AEGEAN_LEISURE="stay-hotel",
        )
        exit_i = next((i for i in range(10, len(rows)) if rows[i - 1][2] and not rows[i][2]), -1)
        assert exit_i > 0, "did not leave hotel room"
        er = rows[exit_i]
        exit_cam_dist = math.hypot(er[3] - er[9], er[5] - er[10])
        assert exit_cam_dist < 4.0, f"leaving the room put the camera {exit_cam_dist:.2f} m from the pilot"
        dp_exit, ang_exit = check_smooth("room_exit", rows, 60, rows[-1][0], max_dp_lim=0.35)
        rows = run_trace(
            binary, work, "room_enter", 360, "1:mouse=5x5",
            AEGEAN_LEISURE="way-up", AEGEAN_WAY_AT="20.5",
        )
        enter_i = next((i for i in range(10, len(rows)) if not rows[i - 1][2] and rows[i][2]), -1)
        assert enter_i > 0, "did not enter hotel room"
        dp_in_room, ang_in_room = check_smooth("room_enter", rows, 30, rows[-1][0], max_dp_lim=0.35)
        print(f"room_exit_enter: ok (exit_cam_dist={exit_cam_dist:.2f}m, exit_dp={dp_exit:.3f}m/{ang_exit:.1f}deg, enter_dp={dp_in_room:.3f}m/{ang_in_room:.1f}deg)")

        # 5. Bar serving (served_look): gentle tabletop lean, no 91-degree cut across the table
        rows = run_trace(
            binary, work, "bar_served", 2200,
            "1:mouse=5x5",
            AEGEAN_LEISURE="order",
        )
        # (the drink is poured in moments now: set down about 22 s after the order, the nudge
        # from about frame 1330)
        dp5, ang5 = check_smooth("bar_served", rows, 1250, 1600, max_dp_lim=0.25, max_ang_lim=4.0)
        # Confirm camera actually nudged (moved > 0.25 m from its seated baseline) and settled back
        base_r = next(r for r in rows if r[0] == 1250)
        peak_shift = max(
            math.sqrt((r[3] - base_r[3])**2 + (r[4] - base_r[4])**2 + (r[5] - base_r[5])**2)
            for r in rows if 1280 <= r[0] <= 1580
        )
        assert peak_shift > 0.25, f"bar_served: expected smooth tabletop nudge, peak_shift={peak_shift:.3f}m"
        print(f"bar_served: ok (max_dp={dp5:.3f}m, max_ang={ang5:.1f}deg, peak_shift={peak_shift:.2f}m)")

        # A sheet can take the keyboard on frame zero. Its background
        # must still show the pilot's quay, including as the sheet closes.
        for name, inp, opts in [
            ("chart_first", key(0, "m") + " " + key(5, "m"), {}),
            ("book_first", key(5, "escape"), {"AEGEAN_CAPTURE_PANEL": "notebook"}),
        ]:
            rows = run_trace(binary, work, name, 12, inp, **opts)
            assert rows[0][0] == 0 and rows[-1][0] >= 10
            for r in rows:
                assert r[1] == "walking" and math.hypot(r[3]-r[9], r[5]-r[10]) < 6.0, (name, r)
            check_smooth(name, rows, 0, 11)
            print(f"{name}: ok")

    print("camera seams play: ok")


if __name__ == "__main__":
    main()
