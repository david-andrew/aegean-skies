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
    ("newsreel", "Newsreel film-company hook", ["paper", "talk", "board", "active"]),
]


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
) -> SeedResult:
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"wander-s{seed}-") as td:
        env = base_env(Path(td))
        env["WANDER_SEED"] = str(seed)
        env["WANDER_DAYS"] = str(days)
        env["WANDER_MAX_FRAMES"] = str(max_frames)
        if welcome:
            env["AEGEAN_WELCOME"] = "1"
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
    sr = SeedResult(seed=seed, returncode=rc, wall_s=round(wall, 2), stderr_tail=err[-600:])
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

    return {
        "seeds_total": n,
        "seeds_ok": len(ok),
        "seeds_failed": n - len(ok),
        "breadcrumbs": breadcrumbs,
        "world_availability": avail,
        "activity": agg,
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
    ap.add_argument("--margins-only", action="store_true", help="Only run live-engine margins probe")
    ap.add_argument("--out", type=Path, default=None, help="Directory to write summary.json and summary.md")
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

        seeds = list(range(args.start_seed, args.start_seed + args.seeds))
        results: list[SeedResult] = []
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futs = {
                pool.submit(
                    run_seed, binary, s, args.days, args.max_frames, not args.no_welcome, args.timeout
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
                        "days_count": len(r.days),
                    }
                    for r in results
                ],
            }
            (args.out / "summary.json").write_text(json.dumps(payload, indent=2) + "\n")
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
        return 0
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
