"""Regression tests for frame-hitch fixes, through tools/hitch_probe.jo:
- Q and E only turn the camera and never flush a held world minute;
- open UI panels and active scenarios keep world-minute spread active;
- world-mutating actions pressed during a held minute queue across the boundary instead of
  flushing the whole minute synchronously;
- an early Enter on the title screen (during the opening fade) is queued instead of dropped;
- sleeping in a hotel room advances the timelapse smoothly without visibly teleporting or
  popping any townsperson in sight during sleep or on wake.
Run serially: python3 tests/hitches_test.py.
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run_probe(binary, work, name, frames, script="", **extra):
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    for k in list(env):
        if k.startswith("AEGEAN_"):
            env.pop(k, None)
    save = Path(work) / name
    save.mkdir(parents=True, exist_ok=True)
    env.update(
        SLOPPY_NO_AUDIO="1",
        SLOPPY_JOYSTICK="0",
        SLOPPY_THREADS=env.get("SLOPPY_THREADS", "1"),
        SLOPPY_SOFTWARE="1",
        SLOPPY_FIXED_STEP="1",
        SLOPPY_WINDOW="320x180",
        SLOPPY_FRAMES=str(frames),
        SLOPPY_SAVE_DIR=str(save),
        SLOPPY_SCREENSHOT=str(Path(work) / f"{name}.png"),
        AEGEAN_NO_WORLD="1",
        **extra,
    )
    if script:
        env["SLOPPY_INPUT"] = script
    else:
        env.pop("SLOPPY_INPUT", None)
    r = subprocess.run([str(binary)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, f"{name}: exit {r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    rows = []
    jumps = []
    pops = []
    for line in r.stdout.splitlines():
        if line.startswith("H f="):
            rows.append(dict(re.findall(r"(\w+)=([^\s]+)", line[2:])))
        elif line.startswith("NPC_JUMP"):
            jumps.append(line)
        elif line.startswith("NPC_POP"):
            pops.append(line)
    assert rows, f"{name}: no H lines\n{r.stdout[-2000:]}"
    return rows, jumps, pops, r.stdout


def main():
    scratch = Path.home() / "dev/tmp/aegean-skies/hitches-test"
    if scratch.parent.exists():
        scratch.mkdir(parents=True, exist_ok=True)
        tmp_ctx = tempfile.TemporaryDirectory(dir=scratch)
    else:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="aegean-hitches-")

    with tmp_ctx as work:
        binary = Path(work) / "hitch_probe"
        build = subprocess.run(
            ["sloppy", "build", "--release", "tools/hitch_probe.jo", "-o", str(binary)],
            cwd=ROOT, capture_output=True, text=True, timeout=300,
        )
        assert build.returncode == 0, build.stdout + "\n" + build.stderr

        # 1. Q/E camera turns do not flush a held world minute.
        rows, _, _, _ = run_probe(
            binary, work, "qe_no_flush", 290,
            "244:q+ 246:q- 252:e+ 254:e-",
            AEGEAN_TITLE="0", AEGEAN_WEATHER="fair",
            AEGEAN_MINUTE_SPREAD="1", AEGEAN_MINUTE_BUDGET_MS="0.0",
        )
        by_f = {int(r["f"]): r for r in rows}
        assert by_f[243]["held"] == "1", f"expected held minute before Q/E: {by_f.get(243)}"
        for f in range(244, 265):
            assert by_f[f]["held"] == "1", f"Q/E flushed held minute at frame {f}: {by_f[f]}"
            assert by_f[f]["flush"] == "0", f"unexpected flush at frame {f}: {by_f[f]}"
        print("ok  Q/E does not flush a held world minute")

        # 2. UI panels and active scenarios keep MINUTE_SPREAD active.
        rows_panel, _, _, _ = run_probe(
            binary, work, "panel_spread", 275,
            AEGEAN_TITLE="0", AEGEAN_WEATHER="fair", AEGEAN_LEISURE="sit",
            AEGEAN_MINUTE_SPREAD="1", AEGEAN_MINUTE_BUDGET_MS="0.0",
        )
        held_panel = [r for r in rows_panel if r["held"] == "1" and r["ui"] == "leisure"]
        assert len(held_panel) >= 15, f"UI panel disabled minute spread: held_panel={len(held_panel)}"
        print(f"ok  open UI panel keeps minute spread active ({len(held_panel)} held frames)")

        rows_scen, _, _, _ = run_probe(
            binary, work, "scenario_spread", 275,
            AEGEAN_TITLE="0", AEGEAN_WEATHER="fair", AEGEAN_SCENARIO="strait",
            AEGEAN_MINUTE_SPREAD="1", AEGEAN_MINUTE_BUDGET_MS="0.0",
        )
        held_scen = [r for r in rows_scen if r["held"] == "1" and r["scen"] == "strait"]
        assert len(held_scen) >= 15, f"active scenario disabled minute spread: held_scen={len(held_scen)}"
        print(f"ok  active scenario keeps minute spread active ({len(held_scen)} held frames)")

        # 3. Pressing F while a world minute is held queues the action instead of flushing synchronously.
        # (the queued F starts the walk to the step point and the climb in: seated some 4-5 s later)
        rows_act, _, _, _ = run_probe(
            binary, work, "action_queues", 760,
            "244:f+ 246:f-",
            AEGEAN_TITLE="0", AEGEAN_WEATHER="fair",
            AEGEAN_MINUTE_SPREAD="1", AEGEAN_MINUTE_BUDGET_MS="0.0",
        )
        act_f = {int(r["f"]): r for r in rows_act}
        assert act_f[243]["held"] == "1", f"expected held minute before F: {act_f.get(243)}"
        assert act_f[244]["held"] == "1" and act_f[244]["flush"] == "0", f"F flushed held minute synchronously: {act_f[244]}"
        assert act_f[244]["qworld"] != "0", f"F was not queued across held minute: {act_f[244]}"
        # With MINUTE_QUEUED_MS bumping the slice once queued, the minute still finishes and runs the action.
        finished = [r for r in rows_act if int(r["f"]) > 244 and r["held"] == "0"]
        assert finished, "queued action minute never completed"
        assert any(r["mode"] == "aboard" for r in finished), f"queued F did not board after minute finished: {finished[-1]}"
        print("ok  world action queues across held minute without synchronous flush and executes on completion")

        # 4. Early Enter during title opening fade is queued instead of dropped.
        # Allow enough frames for an unbaked CI runner (capped at 12 ms/frame during title_leaving)
        # to finish preparing the far economy and enter play.
        rows_title, _, _, out_title = run_probe(
            binary, work, "title_early_enter", 1200,
            "10:enter+ 12:enter-",
            AEGEAN_TITLE="1",
        )
        t_f = {int(r["f"]): r for r in rows_title}
        assert t_f[10]["topen"] == "1" and float(t_f[10]["tage"]) < 0.5, f"expected early title frame: {t_f.get(10)}"
        assert any(int(r["f"]) > 10 and (r["tleave"] == "1" or r["topen"] == "0") for r in rows_title), "early Enter did not trigger title_leaving"
        assert "TITLE play:" in out_title, f"early Enter was dropped instead of queued:\n{out_title[-1500:]}"
        assert rows_title[-1]["topen"] == "0", f"title still open after early Enter: {rows_title[-1]}"
        print("ok  early Enter on title is queued and enters play")

        # 5. Sleep timelapse and early wake: no visible townsfolk teleports or pops.
        rows_sleep, jumps, pops, _ = run_probe(
            binary, work, "sleep_no_teleport", 200,
            "140:space+ 142:space-",
            AEGEAN_TITLE="0", AEGEAN_WEATHER="fair", AEGEAN_LEISURE="stay-hotel-asleep",
        )
        skip_rows = [r for r in rows_sleep if r["skip"] == "1"]
        assert len(skip_rows) >= 100, f"expected active sleep timelapse: {len(skip_rows)}"
        assert rows_sleep[-1]["skip"] == "0", f"sleep did not wake cleanly: {rows_sleep[-1]}"
        in_sight_jumps = [j for j in jumps if float(re.search(r"sight=([-\d.]+)", j).group(1)) > 0.1]
        assert not in_sight_jumps, "visible townsfolk teleported during sleep/wake:\n" + "\n".join(in_sight_jumps[:10])
        assert not pops, "visible townsfolk popped during sleep/wake:\n" + "\n".join(pops[:10])
        print(f"ok  sleep timelapse and early wake ({len(skip_rows)} sleep frames, 0 visible jumps, 0 visible pops)")

        # 6. Full 2h nap (05:00 -> 07:00) finishes naturally at decoupled pace without stalling or teleporting.
        rows_nap, nap_jumps, nap_pops, _ = run_probe(
            binary, work, "sleep_full_nap", 220,
            AEGEAN_TITLE="0", AEGEAN_WEATHER="fair", AEGEAN_LEISURE="stay-hotel-asleep",
            AEGEAN_CAPTURE_MINUTES="1170",
        )
        nap_skip = [r for r in rows_nap if r["skip"] == "1"]
        assert 90 <= len(nap_skip) <= 170, f"unexpected 2h nap sleep frame count: {len(nap_skip)}"
        assert rows_nap[-1]["skip"] == "0", f"2h nap did not finish naturally: {rows_nap[-1]}"
        assert int(rows_nap[-1]["min"]) >= 1290, f"2h nap did not reach 07:00: {rows_nap[-1]}"
        nap_sight_jumps = [j for j in nap_jumps if float(re.search(r"sight=([-\d.]+)", j).group(1)) > 0.1]
        assert not nap_sight_jumps, "visible townsfolk teleported during full nap:\n" + "\n".join(nap_sight_jumps[:10])
        assert not nap_pops, "visible townsfolk popped during full nap:\n" + "\n".join(nap_pops[:10])
        print(f"ok  full 2h nap finishes naturally ({len(nap_skip)} sleep frames -> min={rows_nap[-1]['min']}, 0 visible jumps, 0 pops)")


if __name__ == "__main__":
    main()
