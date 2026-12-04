#!/usr/bin/env python3
"""Spend thirty days at a Porto terrace table and audit both distant patrols."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from patrol_replay import ROOT, headless_env

PROBE = ROOT / "tools/patrol_replay_probe.jo"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--probe", type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in headless_env().items() if not k.startswith("PATROL_REPLAY_")}
    env["TMPDIR"] = str(out)
    probe = args.probe.resolve() if args.probe else out / "patrol-probe"
    if not args.probe:
        subprocess.run(["sloppy", "build", PROBE, "--release", "-o", probe], cwd=ROOT,
                       env=env, timeout=600, check=True)
    # Follow the same public path to the terrace as the evening replay. W is
    # the seated pilot's ordinary one-hour wait. No cockpit or patrol controls.
    terrace = "60:shift+ 60:s+ 920:s- 920:d+ 1425:d- 1425:w+ 1820:w- 1820:shift- 1840:f+ 1842:f-"
    waits = " ".join(f"{f}:w+ {f+2}:w-" for f in range(1880, 1880 + 2160 * 100, 100))
    env.update(SLOPPY_SEED="5", SLOPPY_FIXED_STEP="1", SLOPPY_INPUT=f"{terrace} {waits}",
               SLOPPY_FRAMES="218000", PATROL_REPLAY_SOAK="1", AEGEAN_QUALITY="low",
               AEGEAN_NO_WORLD="1", SLOPPY_SOFTWARE="1", SLOPPY_WINDOW="64x36")
    path = out / "soak.log"
    with tempfile.TemporaryDirectory(dir=out) as save, path.open("w") as log:
        subprocess.run([probe], cwd=ROOT, env=dict(env, SLOPPY_SAVE_DIR=save),
                       stdout=log, stderr=subprocess.STDOUT, timeout=2400, check=True)
    days, flights, contacts, roster = set(), {1: set(), 2: set()}, set(), {}
    billets = {}
    first = last = None
    deliveries = []
    crude = {}
    press = {}
    fuel = {}
    closing = {}
    for line in path.read_text().splitlines():
        if not line.startswith("SOAK_"):
            continue
        event, *columns = line.split()
        data = dict(c.split("=", 1) for c in columns)
        day = int(data["day"])
        if event == "SOAK_POSTING":
            billet = (int(data["side"]), int(data["slot"]))
            assert billets.get(billet, ("-1", "-1")) == (data["old"], data["previous_pilot"]), line
            assert data["predecessor"] == data["relief"] == "true", line
            billets[billet] = (data["craft"], data["pilot"])
        elif event == "SOAK_DAY":
            days.add(day)
            crude[day] = int(data["crude"])
            fuel[day] = tuple(int(data[k]) for k in ("fuel_ml", "created_ml", "consumed_ml"))
            assert data["goods"] == data["money"] == "true" and data["root_errors"] == data["escaped"] == "0", line
            assert int(data["fuel_ml"]) == int(data["opened_ml"]) + int(data["created_ml"]) - int(data["consumed_ml"]), line
            ids = {side: set(data[field].split(",")) for side, field in [(1, "kalyran"), (2, "orenthian")]}
            assert len(ids[1] | ids[2]) == 6 and len(ids[1]) == len(ids[2]) == 3, line
            assert all(ids[side] == {craft for (s, _), (craft, _) in billets.items() if s == side}
                       for side in ids), line
            roster = ids
        elif event == "SOAK_FLIGHT":
            side, craft, pilot = int(data["side"]), data["craft"], data["pilot"]
            assert (craft, pilot) in {pair for (s, _), pair in billets.items() if s == side}, line
            flights[side].add(day)
        elif event == "SOAK_WINDOW":
            first, last = int(data["first"]), day
            assert int(data["minutes"]) >= 30 * 1440, line
        elif event == "SOAK_DELIVERY":
            assert int(data["ml"]) > 0, line
            deliveries.append(line)
        elif event == "SOAK_CONTACT":
            contacts.add(day)
        elif event == "SOAK_PRESS":
            press[data["subject"]] = day
        elif event == "SOAK_CREW":
            closing[data["craft"]] = line
    assert first is not None and last is not None, "No complete thirty-day watch before the input deadline"
    window = set(range(first, last + 1))
    flights = {side: observed & window for side, observed in flights.items()}
    contacts &= window
    assert window <= days and all(first in dates and len(dates) >= 2 for dates in flights.values()) and contacts, (days, flights, contacts)
    assert deliveries, "No batch from the Orenthian refinery reached the naval port"
    assert len(billets) == len({pilot for _, pilot in billets.values()}) == 6, billets
    assert closing.keys() == {craft for craft, _ in billets.values()}, f"Incomplete closing roster: {closing.keys()}"
    assert crude[last] < crude[first], "No Orenthian crude was refined during the watch"
    assert press.keys() == {"war", "patrol"}, f"Missing Porto newspaper dispatch: {press}"
    print(f"Orenthian refinery processed {(crude[first]-crude[last])/100:.1f} L over the watch.")
    print(f"Porto, day {first} to {last}. Kalyran flight days: {sorted(flights[1])}. "
          f"Orenthian flight days: {sorted(flights[2])}. Contact days: {sorted(contacts)}.")
    opening, made, burnt = fuel[first]
    final, made_end, burnt_end = fuel[last]
    print(f"World fuel between daily counts: {opening/1000:.3f} L + {(made_end-made)/1000:.3f} L "
          f"produced - {(burnt_end-burnt)/1000:.3f} L consumed = {final/1000:.3f} L.")
    print(f"Porto's newspaper carried the declaration on day {press['war']} and the patrol on day {press['patrol']}.")
    for delivery in deliveries:
        print(delivery)
    for craft in sorted(closing, key=int):
        print(closing[craft])
    print(f"Six registrations {roster}. All daily fuel, money and batch-root balances passed. {path}")


if __name__ == "__main__":
    main()
