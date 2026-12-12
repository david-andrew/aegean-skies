#!/usr/bin/env python3
"""Run seeded, ordinary-input wanderer sessions and live-engine chain margin probes.

Usage:
  python3 tools/wanderer.py --seeds 16 --days 20 --workers 4 --out DIR
  python3 tools/wanderer.py --smoke --seeds 2 --days 4 --max-frames 18000
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
WANDER_JO = ROOT / "tools/wanderer_run.jo"

BREADCRUMBS = [
    ("war_news", "War news (any channel)", ["radio", "paper", "talk"]),
    ("war_day12_radio", "Day-12 war bulletin on radio", ["radio"]),
    ("patrol", "Dawn patrol / Ierax", ["paper", "radio", "talk", "rt_ierax", "visual_tender", "tender_duty"]),
    ("board_off_porto", "Notice-board job off Porto", ["seen_open", "seen_taken", "claimed", "delivered"]),
    ("hotel", "Hotel Ancora", ["seen_offer", "talk_mention", "paper_ad", "seated", "room_booked", "slept"]),
    ("fitters", "Fitters / mechanic / repairs", ["mechanic_talk", "paper_ad", "yard_repair_offer", "workshop_offer", "tender_repair_offer", "tinker_menu"]),
    ("radio_help", "Radio help / distress", ["rt_help_available", "distress_offer", "rt_opened", "help_called"]),
    ("aircraft_market", "Aircraft market", ["board", "paper", "talk"]),
    ("newsreel", "Newsreel film-company hook", ["paper", "talk", "chat", "board", "over_yacht", "joined", "wrapped"]),
]

FIRST_HOUR_EVENTS = [
    ("first_heard", "First remark heard"),
    ("first_job_heard", "First job heard of"),
    ("first_paid_job", "First job taken"),
    ("first_takeoff", "First take-off"),
    ("first_paid_takeoff", "First take-off with a job"),
    ("first_delivery", "First delivery"),
]

JOB_CHANNELS = [
    ("eleni_callout", "Eleni's call-out"),
    ("board", "Board"),
    ("talk", "Talk"),
    ("paper_stand", "Paper stand"),
]


def parse_detail(detail: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in detail.split(","):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k] = v
    return out


def parse_kv(line: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for tok in line.split()[1:]:
        if "=" in tok:
            k, v = tok.split("=", 1)
            out[k] = v
    return out


def base_env(save_dir: Path) -> dict[str, str]:
    env = dict(os.environ)
    env.pop("DISPLAY", None)
    env.pop("WAYLAND_DISPLAY", None)
    env.update({
        "SLOPPY_SOFTWARE": "1",
        "SLOPPY_NO_AUDIO": "1",
        "SLOPPY_JOYSTICK": "0",
        "SLOPPY_THREADS": "1",
        "SLOPPY_FIXED_STEP": "1",
        "SLOPPY_WINDOW": "64x36",
        "AEGEAN_NO_WORLD": "1",
        "AEGEAN_QUALITY": "low",
        "SLOPPY_SAVE_DIR": str(save_dir),
    })
    return env


def build_binary(dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.pop("DISPLAY", None)
    env.pop("WAYLAND_DISPLAY", None)
    env.update({"SLOPPY_THREADS": "1", "SLOPPY_NO_AUDIO": "1", "SLOPPY_JOYSTICK": "0"})
    cmd = ["sloppy", "build", "--release", str(WANDER_JO), "-o", str(dest)]
    res = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        sys.stderr.write(res.stdout + "\n" + res.stderr + "\n")
        raise RuntimeError(f"Failed to build {WANDER_JO} (rc={res.returncode})")
    return dest


def run_margins(binary: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="wander-margins-") as td:
        env = base_env(Path(td))
        env["WANDER_MARGINS"] = "1"
        res = subprocess.run([str(binary)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        if res.returncode != 0:
            raise RuntimeError(f"Margins probe failed (rc={res.returncode}): {res.stderr[-800:]}")
        spec = {}
        chains: list[dict[str, str]] = []
        patrol_staging = {}
        market = {}
        for line in res.stdout.splitlines():
            if line.startswith("MARGIN_SPEC "):
                spec = parse_kv(line)
            elif line.startswith("MARGIN_CHAIN "):
                chains.append(parse_kv(line))
            elif line.startswith("MARGIN_PATROL_STAGING "):
                patrol_staging = parse_kv(line)
            elif line.startswith("MARGIN_MARKET "):
                market = parse_kv(line)
        return {"spec": spec, "chains": chains, "patrol_staging": patrol_staging, "market": market}


@dataclass
class SeedResult:
    seed: int
    returncode: int
    wall_s: float
    stats: dict[str, str] = field(default_factory=dict)
    hand: dict[str, str] = field(default_factory=dict)
    wire: dict[str, str] = field(default_factory=dict)
    airship: dict[str, str] = field(default_factory=dict)
    world: dict[str, str] = field(default_factory=dict)
    found: dict[str, dict[str, dict]] = field(default_factory=dict)  # kind -> channel -> event
    days: list[dict[str, str]] = field(default_factory=list)
    events: list[dict[str, str]] = field(default_factory=list)
    stderr_tail: str = ""


def run_seed(
    binary: Path,
    seed: int,
    days: int,
    max_frames: int,
    welcome: bool,
    timeout_s: int,
    newcomer: bool = False,
    logs: Path | None = None,
) -> SeedResult:
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"wander-s{seed}-") as td:
        env = base_env(Path(td))
        env["WANDER_SEED"] = str(seed)
        env["WANDER_DAYS"] = str(days)
        env["WANDER_MAX_FRAMES"] = str(max_frames)
        # (WANDER_SCENARIO: one of Pause > Scenarios to begin in, rather than the game's own start)
        scenario = os.environ.get("WANDER_SCENARIO", "")
        if scenario:
            env["AEGEAN_SCENARIO"] = scenario
            env["AEGEAN_TITLE"] = "0"
        elif welcome:
            env["AEGEAN_WELCOME"] = "1"
        if newcomer:
            env["WANDER_NEWCOMER"] = "1"
        try:
            res = subprocess.run(
                [str(binary)],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            rc = res.returncode
            out = res.stdout
            err = res.stderr
        except subprocess.TimeoutExpired as exc:
            rc = 124
            out = (exc.stdout or b"").decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            err = f"TIMEOUT after {timeout_s}s"
    wall = time.monotonic() - t0
    if logs is not None:
        # (the seed's whole output, kept: WANDER_HASH=n lines line two runs up, tools/wander_diverge.py)
        logs.mkdir(parents=True, exist_ok=True)
        (logs / f"seed-{seed}.log").write_text(out + ("\n--- stderr ---\n" + err if err else ""))
    sr = SeedResult(seed=seed, returncode=rc, wall_s=round(wall, 2), stderr_tail=err[-600:])
    # (WANDER_QUAKE=<day>: the quake's lines, shown; a broken save, a child carried and at home both,
    # ruins left once Kalamos stands, fail the seed)
    for line in (out + "\n" + (err or "")).splitlines():
        # (anyone with a trip and a place at once, or any save refused: the player would lose it unawares)
        if line.startswith("TWO_PLACES") or (line.startswith("[game save]") and ": Wait " not in line):
            print(f"[seed {seed}] {line}", flush=True)
            if sr.returncode == 0:
                sr.returncode = 3
        if line.startswith("WANDER_QUAKE"):
            print(f"[seed {seed}] {line}", flush=True)
            if line.startswith("WANDER_QUAKE_FAIL") and sr.returncode == 0:
                sr.returncode = 3
    for line in out.splitlines():
        if line.startswith("WANDER_FOUND "):
            kv = parse_kv(line)
            kind = kv.get("kind", "")
            ch = kv.get("channel", "")
            sr.found.setdefault(kind, {})[ch] = {
                "day": int(kv.get("day", "-1")),
                "minute": int(kv.get("minute", "-1")),
                "lmin": int(kv.get("lmin", "-1")),
                "frame": int(kv.get("frame", "-1")),
                "place": int(kv.get("place", "-1")),
                "detail": kv.get("detail", ""),
            }
        elif line.startswith("WANDER_DAY "):
            sr.days.append(parse_kv(line))
        elif line.startswith("WANDER_EVENT "):
            sr.events.append(parse_kv(line))
        elif line.startswith("WANDER_STATS "):
            sr.stats = parse_kv(line)
        elif line.startswith("WANDER_WORLD "):
            sr.world = parse_kv(line)
        elif line.startswith("WANDER_HAND "):
            sr.hand = parse_kv(line)
        elif line.startswith("WANDER_WIRE "):
            sr.wire = parse_kv(line)
        elif line.startswith("WANDER_AIRSHIP "):
            sr.airship = parse_kv(line)
    return sr


def summarize(results: list[SeedResult]) -> dict:
    n = len(results)
    ok = [r for r in results if r.returncode == 0 and r.stats]
    breadcrumbs: dict[str, dict] = {}
    for kind, label, channels in BREADCRUMBS:
        any_days: list[int] = []
        ch_stats: dict[str, dict] = {}
        for ch in channels:
            c_days = [r.found[kind][ch]["day"] for r in ok if kind in r.found and ch in r.found[kind]]
            ch_stats[ch] = {
                "count": len(c_days),
                "rate": len(c_days) / len(ok) if ok else 0.0,
                "median_day": statistics.median(c_days) if c_days else None,
                "min_day": min(c_days) if c_days else None,
                "max_day": max(c_days) if c_days else None,
            }
        for r in ok:
            if kind in r.found and r.found[kind]:
                # For board_off_porto, "seen_taken" alone means missed-open; count any discovery separately
                ds = [ev["day"] for ch, ev in r.found[kind].items() if not (kind == "board_off_porto" and ch == "seen_taken")]
                if ds:
                    any_days.append(min(ds))
        breadcrumbs[kind] = {
            "label": label,
            "count": len(any_days),
            "total": len(ok),
            "rate": len(any_days) / len(ok) if ok else 0.0,
            "median_day": statistics.median(any_days) if any_days else None,
            "min_day": min(any_days) if any_days else None,
            "max_day": max(any_days) if any_days else None,
            "channels": ch_stats,
        }

    # World availability stats across ok seeds
    def first_day(pred):
        ds = [int(d["day"]) for r in ok for d in r.days if pred(d)]
        return min(ds) if ds else None

    avail = {
        "war_declared": sum(1 for r in ok if any(d.get("war") == "true" for d in r.days)),
        "first_war_day": first_day(lambda d: d.get("war") == "true"),
        "orn_radio_war": sum(1 for r in ok if any(d.get("orn_radio_war") == "true" for d in r.days)),
        "first_orn_radio_war_day": first_day(lambda d: d.get("orn_radio_war") == "true"),
        "porto_paper_war": sum(1 for r in ok if any(d.get("porto_paper_war") == "true" for d in r.days)),
        "first_porto_paper_war_day": first_day(lambda d: d.get("porto_paper_war") == "true"),
        "porto_paper_patrol": sum(1 for r in ok if any(d.get("porto_paper_patrol") == "true" for d in r.days)),
        "first_porto_paper_patrol_day": first_day(lambda d: d.get("porto_paper_patrol") == "true"),
        "open_off_porto_any_day": sum(1 for r in ok if any(int(d.get("open_off_porto", "0")) > 0 for d in r.days)),
        "ads_any_day": sum(1 for r in ok if any(int(d.get("ads_total", "0")) > 0 for d in r.days)),
        "first_ad_day": first_day(lambda d: int(d.get("ads_total", "0")) > 0),
        "ads_porto_any_day": sum(1 for r in ok if any(int(d.get("ads_porto", "0")) > 0 for d in r.days)),
    }

    agg = {}
    if ok:
        for k in ["days", "frames", "talks", "boards", "papers", "hotel_books", "hotel_sleeps",
                  "flights", "landings", "refuels", "radio_tunes", "distress", "waits",
                  "harbors_known", "harbors_visited", "cents"]:
            vals = [int(r.stats.get(k, "0")) for r in ok]
            agg[k] = {"min": min(vals), "median": statistics.median(vals), "max": max(vals)}
        fvals = [float(r.stats.get("flown_km", "0")) for r in ok]
        agg["flown_km"] = {"min": round(min(fvals), 1), "median": round(statistics.median(fvals), 1), "max": round(max(fvals), 1)}
        agg["crashed_seeds"] = sum(1 for r in ok if r.stats.get("crashed") == "true")
        agg["wall_s_median"] = round(statistics.median([r.wall_s for r in ok]), 1)

    # First-hour / newcomer event timings (fixed-step 60 Hz -> real_min = frame / 3600.0)
    fh_per_seed: list[dict] = []
    fh_medians: dict[str, dict] = {}
    job_channel_counts: dict[str, int] = {k: 0 for k, _ in JOB_CHANNELS}
    heard_channel_counts: dict[str, int] = {k: 0 for k, _ in JOB_CHANNELS}
    for r in ok:
        ev_map: dict[str, dict] = {}
        for ev in r.events:
            k = ev.get("kind", "")
            if k and k not in ev_map:
                fr = int(ev.get("frame", "-1"))
                ev_map[k] = {
                    "frame": fr,
                    "real_min": round(fr / 3600.0, 2) if fr >= 0 else None,
                    "real_s": round(fr / 60.0, 1) if fr >= 0 else None,
                    "day": int(ev.get("day", "-1")),
                    "lmin": int(ev.get("lmin", "-1")),
                    "detail": parse_detail(ev.get("detail", "")),
                    "raw_detail": ev.get("detail", ""),
                }
        job_src = ev_map.get("first_paid_job", {}).get("detail", {}).get("source", "")
        if job_src in job_channel_counts:
            job_channel_counts[job_src] += 1
        heard_ch = ev_map.get("first_job_heard", {}).get("detail", {}).get("channel", "")
        if heard_ch in heard_channel_counts:
            heard_channel_counts[heard_ch] += 1
        fh_per_seed.append({
            "seed": r.seed,
            "events": ev_map,
            "first_job_channel": job_src or None,
            "first_job_heard_channel": heard_ch or None,
        })
    for ek, elabel in FIRST_HOUR_EVENTS:
        mins = [row["events"][ek]["real_min"] for row in fh_per_seed if ek in row["events"] and row["events"][ek]["real_min"] is not None]
        fh_medians[ek] = {
            "label": elabel,
            "count": len(mins),
            "total": len(ok),
            "rate": len(mins) / len(ok) if ok else 0.0,
            "median_min": round(statistics.median(mins), 2) if mins else None,
            "min_min": round(min(mins), 2) if mins else None,
            "max_min": round(max(mins), 2) if mins else None,
        }

    # The film company: heard of (a remark, a talk, the paper, the board), out over the yacht while
    # they shoot, in the picture, the wrap; against when its first morning was in that world.
    film_rows: list[dict] = []
    for r in ok:
        f = r.found.get("newsreel", {})
        heard = [(ev["day"], ev["frame"], ch) for ch, ev in f.items() if ch in ("paper", "talk", "chat", "board")]
        heard.sort()
        first = r.found.get("newsreel_world", {}).get("first_day", {}).get("detail", "")
        film_rows.append({
            "seed": r.seed,
            "days": int(r.stats.get("days", "0")),
            "first_day": int(first) if first.lstrip("-").isdigit() else None,
            "heard_day": heard[0][0] if heard else None,
            "heard_via": heard[0][2] if heard else None,
            "channels": sorted(ch for ch in f if ch in ("paper", "talk", "chat", "board")),
            "over_yacht": f.get("over_yacht", {}).get("day"),
            "joined": f.get("joined", {}).get("day"),
            "wrapped": f.get("wrapped", {}).get("detail"),
        })
    reachable = [row for row in film_rows if row["first_day"] is not None and row["days"] >= row["first_day"] + 1]
    film = {
        "per_seed": film_rows,
        "seeds_past_shoot": len(reachable),
        "heard": sum(1 for row in reachable if row["heard_day"] is not None and row["heard_day"] <= row["first_day"] + 1),
        "over_yacht": sum(1 for row in reachable if row["over_yacht"] is not None),
        "joined": sum(1 for row in reachable if row["joined"] is not None),
        "wrapped": sum(1 for row in reachable if row["wrapped"]),
    }

    return {
        "film": film,
        "seeds_total": n,
        "seeds_ok": len(ok),
        "seeds_failed": n - len(ok),
        "breadcrumbs": breadcrumbs,
        "world_availability": avail,
        "activity": agg,
        "first_hour": {
            "medians": fh_medians,
            "first_job_channels": job_channel_counts,
            "first_job_heard_channels": heard_channel_counts,
            "per_seed": fh_per_seed,
        },
    }


def format_markdown(summary: dict, margins: dict | None) -> str:
    lines: list[str] = []
    n_ok = summary["seeds_ok"]
    lines.append(f"## Wanderer Discovery Summary ({n_ok}/{summary['seeds_total']} seeds completed)")
    lines.append("")
    lines.append("| Breadcrumb | Found | Rate | Median day | Channel breakdown |")
    lines.append("| --- | ---: | ---: | ---: | --- |")
    for kind, label, channels in BREADCRUMBS:
        b = summary["breadcrumbs"][kind]
        med = f"{b['median_day']:.1f}" if b["median_day"] is not None else "—"
        ch_parts = []
        for ch in channels:
            cs = b["channels"][ch]
            if cs["count"] > 0:
                cm = f"d{cs['median_day']:.0f}" if cs["median_day"] is not None else ""
                ch_parts.append(f"{ch}: {cs['count']}/{n_ok} ({cm})")
            else:
                ch_parts.append(f"{ch}: 0")
        lines.append(f"| {label} | {b['count']}/{n_ok} | {b['rate']*100:.0f}% | {med} | {', '.join(ch_parts)} |")

    lines.append("")
    if summary.get("activity"):
        a = summary["activity"]
        lines.append(
            f"**Activity medians**: days={a['days']['median']:.0f}, talks={a['talks']['median']:.0f}, "
            f"boards={a['boards']['median']:.0f}, papers={a['papers']['median']:.0f}, "
            f"hotel_books={a['hotel_books']['median']:.0f}, flights={a['flights']['median']:.0f}, "
            f"flown_km={a['flown_km']['median']:.1f}, radio_tunes={a['radio_tunes']['median']:.0f}, "
            f"harbors_visited={a['harbors_visited']['median']:.0f}, wall={a['wall_s_median']:.1f}s/seed."
        )
        av = summary.get("world_availability", {})
        if av:
            lines.append(
                f"**World availability**: war_declared={av.get('war_declared',0)}/{n_ok} (d{av.get('first_war_day')}), "
                f"orn_radio_war={av.get('orn_radio_war',0)}/{n_ok} (d{av.get('first_orn_radio_war_day')}), "
                f"porto_paper_war={av.get('porto_paper_war',0)}/{n_ok} (d{av.get('first_porto_paper_war_day')}), "
                f"porto_paper_patrol={av.get('porto_paper_patrol',0)}/{n_ok} (d{av.get('first_porto_paper_patrol_day')}), "
                f"aircraft_ads={av.get('ads_any_day',0)}/{n_ok} (d{av.get('first_ad_day')})."
            )
        lines.append("")

    fh = summary.get("first_hour")
    if fh and fh.get("per_seed"):
        ch_labels = dict(JOB_CHANNELS)
        lines.append("## First-Hour Discovery (Real Minutes at 60 Hz Fixed-Step)")
        lines.append("")
        lines.append("| Milestone | Reached | Rate | Median (min) | Min–Max (min) |")
        lines.append("| --- | ---: | ---: | ---: | ---: |")
        for ek, elabel in FIRST_HOUR_EVENTS:
            m = fh["medians"][ek]
            med = f"{m['median_min']:.2f}" if m["median_min"] is not None else "—"
            rng = f"{m['min_min']:.2f}–{m['max_min']:.2f}" if m["min_min"] is not None else "—"
            lines.append(f"| {elabel} | {m['count']}/{m['total']} | {m['rate']*100:.0f}% | {med} | {rng} |")
        lines.append("")
        jc = fh.get("first_job_channels", {})
        hc = fh.get("first_job_heard_channels", {})
        jc_str = ", ".join(f"{ch_labels[k]}: {jc.get(k, 0)}/{n_ok}" for k, _ in JOB_CHANNELS)
        hc_str = ", ".join(f"{ch_labels[k]}: {hc.get(k, 0)}/{n_ok}" for k, _ in JOB_CHANNELS)
        lines.append(f"**Channel that brought the first job**: {jc_str}.")
        lines.append(f"**First channel where a job was heard of**: {hc_str}.")
        wiped = [row["events"]["callout_wiped"]["real_min"] for row in fh["per_seed"] if "callout_wiped" in row["events"] and row["events"]["callout_wiped"].get("real_min") is not None]
        if wiped:
            lines.append(
                f"**Diagnostic (`callout_wiped`)**: {len(wiped)}/{n_ok} seeds triggered a waiting-load call-out at 7–12 m "
                f"(median {statistics.median(wiped):.2f} min) that was cleared on the same frame before draw by `pilot_reply_frame`'s 7 m listener check (`aegean.jo:850` vs `17710`)."
            )
        lines.append("")
        lines.append("| Seed | Remark heard | Job heard (min / ch) | Job taken (min / ch) | Take-off | Paid take-off | Delivery |")
        lines.append("| ---: | ---: | --- | --- | ---: | ---: | ---: |")
        def fmt_m(row: dict, key: str) -> str:
            ev = row["events"].get(key)
            return f"{ev['real_min']:.2f}" if ev and ev.get("real_min") is not None else "—"
        for row in fh["per_seed"]:
            h_ch = ch_labels.get(row.get("first_job_heard_channel") or "", row.get("first_job_heard_channel") or "—")
            j_ch = ch_labels.get(row.get("first_job_channel") or "", row.get("first_job_channel") or "—")
            jh = f"{fmt_m(row, 'first_job_heard')} ({h_ch})" if "first_job_heard" in row["events"] else "—"
            jt = f"{fmt_m(row, 'first_paid_job')} ({j_ch})" if "first_paid_job" in row["events"] else "—"
            lines.append(
                f"| {row['seed']} | {fmt_m(row, 'first_heard')} | {jh} | {jt} | "
                f"{fmt_m(row, 'first_takeoff')} | {fmt_m(row, 'first_paid_takeoff')} | {fmt_m(row, 'first_delivery')} |"
            )
        lines.append("")

    film = summary.get("film")
    if film and film.get("per_seed"):
        k = film["seeds_past_shoot"]
        lines.append("## The Film Company (Newsreel) in Ordinary Play")
        lines.append("")
        lines.append(
            f"Of {k} seeds that lived past the film company's first shoot morning: heard of it in time {film['heard']}/{k}, "
            f"over the yacht while they shot {film['over_yacht']}/{k}, in the picture {film['joined']}/{k}, to the wrap {film['wrapped']}/{k}."
        )
        lines.append("")
        lines.append("| Seed | Days | First shoot day | Heard (day / via) | Channels | Over the yacht | In the picture | Wrap |")
        lines.append("| ---: | ---: | ---: | --- | --- | ---: | ---: | --- |")
        for row in film["per_seed"]:
            heard = f"d{row['heard_day']} / {row['heard_via']}" if row["heard_day"] is not None else "—"
            dd = lambda v: f"d{v}" if v is not None else "—"
            lines.append(
                f"| {row['seed']} | {row['days']} | {dd(row['first_day'])} | {heard} | {', '.join(row['channels']) or '—'} | "
                f"{dd(row['over_yacht'])} | {dd(row['joined'])} | {row['wrapped'] or '—'} |"
            )
        lines.append("")

    if margins and margins.get("chains"):
        spec = margins.get("spec", {})
        lines.append(
            f"## Chain Fuel & Economy Margins (Live Engine: {spec.get('craft', 'gull')}, "
            f"tank {spec.get('tank_l', '?')} L, start {spec.get('start_fuel_l', '?')} L, "
            f"purse ¤{int(spec.get('start_cents', '0'))/100:.2f}, fill-up ¤{int(spec.get('fill_cents', '0'))/100:.2f})"
        )
        lines.append("")
        for row in margins["chains"]:
            lines.append("- `" + " ".join(f"{k}={v}" for k, v in row.items()) + "`")
        if margins.get("patrol_staging"):
            lines.append("- `patrol_staging " + " ".join(f"{k}={v}" for k, v in margins["patrol_staging"].items()) + "`")
        if margins.get("market"):
            lines.append("- `market " + " ".join(f"{k}={v}" for k, v in margins["market"].items()) + "`")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Aegean Skies wanderer reachability & margin analysis.")
    ap.add_argument("--bin", type=Path, default=None, help="Prebuilt wanderer_run binary")
    ap.add_argument("--seeds", type=int, default=16, help="Number of seeds to run")
    ap.add_argument("--start-seed", type=int, default=1, help="Starting seed integer")
    ap.add_argument("--days", type=int, default=20, help="Target game days per seed")
    ap.add_argument("--max-frames", type=int, default=140000, help="Max 60 Hz frames per seed")
    ap.add_argument("--workers", type=int, default=4, help="Parallel seed worker threads")
    ap.add_argument("--timeout", type=int, default=600, help="Per-seed wall-clock timeout (s)")
    ap.add_argument("--no-welcome", action="store_true", help="Disable AEGEAN_WELCOME=1")
    ap.add_argument("--newcomer", action="store_true", help="Run in newcomer mode (walk/linger, learn of board before using it, fly claimed jobs)")
    ap.add_argument("--margins-only", action="store_true", help="Only run live-engine margins probe")
    ap.add_argument("--out", type=Path, default=None, help="Directory to write summary.json and summary.md")
    ap.add_argument("--only-seeds", type=str, default="", help="Comma-separated seeds to run instead of --start-seed/--seeds")
    ap.add_argument("--logs", type=Path, default=None, help="Keep each seed's full output here as seed-N.log")
    ap.add_argument("--allow-bare-world", action="store_true", help="Run on even when the far economy was not made (no far-opening bake)")
    ap.add_argument("--smoke", action="store_true", help="Run smoke assertions for CI")
    args = ap.parse_args()

    tmp_ctx = None
    if args.bin and args.bin.exists():
        binary = args.bin
    else:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="wander-build-")
        binary = build_binary(Path(tmp_ctx.name) / "wanderer_run")

    try:
        margins = run_margins(binary)
        if args.margins_only:
            print(json.dumps(margins, indent=2))
            return 0

        seeds = [int(x) for x in args.only_seeds.split(",") if x.strip()] or list(range(args.start_seed, args.start_seed + args.seeds))
        results: list[SeedResult] = []
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futs = {
                pool.submit(
                    run_seed, binary, s, args.days, args.max_frames, not args.no_welcome, args.timeout, args.newcomer, args.logs
                ): s
                for s in seeds
            }
            for fut in as_completed(futs):
                sr = fut.result()
                results.append(sr)
                status = "OK" if sr.returncode == 0 and sr.stats else f"FAIL(rc={sr.returncode})"
                days_r = sr.stats.get("days", "?")
                fl = sr.stats.get("flights", "?")
                tk = sr.stats.get("talks", "?")
                bd = sr.stats.get("boards", "?")
                pp = sr.stats.get("papers", "?")
                print(
                    f"[seed {sr.seed:2d}] {status} wall={sr.wall_s:5.1f}s days={days_r} "
                    f"talks={tk} boards={bd} papers={pp} flights={fl} found={sorted(sr.found.keys())}",
                    flush=True,
                )

        results.sort(key=lambda r: r.seed)
        bare = [r.seed for r in results if r.world.get("far_populated") == "false"]
        if bare and not args.allow_bare_world:
            sys.stderr.write(
                f"WANDERER: the far economy was not made for seed(s) {bare}: no current opening bake "
                "(assets/baked/far-opening-*). Bake as the workflow does (tools/bake.jo, then "
                "tools/bake_far_opening.jo) and build the wanderer after it: the binary carries the assets it was built with, "
                "and a bake copied from another checkout is stale. Results are not comparable with CI.\n"
            )
            return 3
        summary = summarize(results)
        md = format_markdown(summary, margins)
        print("\n" + md)

        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            payload = {
                "config": {
                    "seeds": seeds,
                    "days": args.days,
                    "max_frames": args.max_frames,
                    "welcome": not args.no_welcome,
                    "newcomer": args.newcomer,
                },
                "margins": margins,
                "summary": summary,
                "per_seed": [
                    {
                        "seed": r.seed,
                        "returncode": r.returncode,
                        "wall_s": r.wall_s,
                        "stats": r.stats,
                        "found": r.found,
                        "events": r.events,
                        "hand": r.hand,
                        "wire": r.wire,
                        "airship": r.airship,
                        "days_count": len(r.days),
                    }
                    for r in results
                ],
            }
            (args.out / "summary.json").write_text(json.dumps(payload, indent=2) + "\n")
            # (the hand from the deep, come across in ordinary play)
            hands = [r.hand for r in results if r.hand]
            if hands:
                def count(key: str) -> int:
                    return sum(1 for h in hands if h.get(key) == "true")
                near = sum(1 for h in hands if float(h.get("nearest_m", "1e9")) < 500.0)
                md += (f"\n\n## The hand from the deep\n\nOf {len(hands)} seeds: {near} came within 500 m of the Vrettos boat, "
                       f"{count('heard_word')} heard of her ashore, {count('down_near')} came down on the water near her, "
                       f"{count('terms')} heard the brothers' terms.")
            # (the scenario "The last wire", begun in and wandered off from: where the list ended up)
            wires = [(r.seed, r.wire) for r in results if r.wire]
            if wires:
                md += "\n\n## The last wire\n\n| seed | first | answer | list | by | at | hours | nurse | paper |\n|---|---|---|---|---|---|---|---|---|\n"
                for s, v in wires:
                    md += f"| {s} | {v.get('mood')} | {v.get('pick', '')} | {v.get('where')} | {v.get('kept')} | {v.get('at')} | {v.get('hours')} | {v.get('nurse')} | {v.get('paper', '').replace('_', ' ')} |\n"
            # (the airship's crossing, where the world had one: she must reach Kalyrassa, and nobody of the
            # world's own be left on the upper fields)
            ships = [(r.seed, r.airship) for r in results if r.airship]
            if ships:
                md += "\n\n## The airship\n\n| seed | stage | arrived | part | carrier | caique | on field | day |\n|---|---|---|---|---|---|---|---|\n"
                for s_, v in ships:
                    md += f"| {s_} | {v.get('stage')} | {v.get('arrived')} | {v.get('job')} | {v.get('carrier')} | {v.get('caique')} | {v.get('on_field')} | {v.get('day')} |\n"
            (args.out / "summary.md").write_text(md + "\n")

        if args.smoke:
            errs = []
            if summary["seeds_failed"] > 0:
                errs.append(f"{summary['seeds_failed']} seed(s) failed or crashed")
            chain_names = {c.get("chain") for c in margins.get("chains", [])}
            for req in ("porto", "evening", "recovery", "patrol"):
                if req not in chain_names:
                    errs.append(f"margins probe missing chain '{req}'")
            max_days = max((int(r.stats.get("days", "0")) for r in results if r.stats), default=0)
            if args.days >= 2 and max_days < 1:
                errs.append(f"no smoke seed advanced past day 0 (max_days={max_days})")
            for r in results:
                if int(r.stats.get("minute", "0")) < 20:
                    errs.append(f"seed {r.seed} clock barely moved (minute={r.stats.get('minute', '0')})")
                act = sum(int(r.stats.get(k, "0")) for k in ("talks", "boards", "papers", "flights", "waits"))
                if act < 3:
                    errs.append(f"seed {r.seed} showed too little ordinary activity ({act}): {r.stats}")
            if errs:
                sys.stderr.write("SMOKE FAILURES:\n" + "\n".join(f"  - {e}" for e in errs) + "\n")
                return 1
            print("\nWANDERER SMOKE PASS")
        # (the airship, wherever a run went far enough for her to have gone on to Kalyrassa)
        bad = []
        for r in results:
            v = r.airship
            if not v or int(r.stats.get("days", "0")) < 4: continue
            if v.get("arrived") != "true": bad.append(f"seed {r.seed}: the airship {v.get('stage')} at the end, not at Kalyrassa")
            if v.get("what") == "night":
                if v.get("kept") != "fitted" or v.get("crate", "-1") == "-1":
                    bad.append(f"seed {r.seed}: no confirmed airship part handover ({v.get('custody')})")
                if v.get("caique") == "-2" and v.get("job") != "delivered":
                    bad.append(f"seed {r.seed}: no courier receipt ({v.get('custody')})")
            if v.get("on_field", "0") != "0": bad.append(f"seed {r.seed}: {v.get('on_field')} of the world's people left on the upper fields")
            if v.get("caique") not in ("-1", "-2", "arrived", "done"): bad.append(f"seed {r.seed}: the caique's trip {v.get('caique')}")
        if bad:
            sys.stderr.write("AIRSHIP FAILURES:\n" + "\n".join(f"  - {e}" for e in bad) + "\n")
            return 1
        return 0
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
