#!/usr/bin/env python3
"""Spend thirty days at a Porto terrace table and audit both distant patrols."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from patrol_replay import PROBE, ROOT, headless_env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--probe", type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(headless_env(), TMPDIR=str(out))
    probe = args.probe.resolve() if args.probe else out / "patrol-probe"
    if not args.probe:
        subprocess.run(["sloppy", "build", PROBE, "--release", "-o", probe], cwd=ROOT, env=env, check=True)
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
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    days, flights, contacts, roster = set(), {1: set(), 2: set()}, set(), {}
    identities = {}
    first = last = None
    deliveries = []
    crude = {}
    press = {}
    for line in path.read_text().splitlines():
        if not line.startswith("SOAK_"):
            continue
        event, *columns = line.split()
        data = dict(c.split("=", 1) for c in columns)
        day = int(data["day"])
        if event == "SOAK_DAY":
            days.add(day)
            crude[day] = int(data["crude"])
            assert data["goods"] == data["money"] == "true" and data["root_errors"] == data["escaped"] == "0", line
            assert int(data["fuel_ml"]) == int(data["opened_ml"]) + int(data["created_ml"]) - int(data["consumed_ml"]), line
            ids = {side: set(data[field].split(",")) for side, field in [(1, "kalyran"), (2, "orenthian")]}
            assert len(ids[1] | ids[2]) == 6 and len(ids[1]) == len(ids[2]) == 3, line
            assert not roster or roster == ids, line
            roster = ids
        elif event == "SOAK_FLIGHT":
            side, craft, pilot = int(data["side"]), data["craft"], data["pilot"]
            assert craft in roster[side] and identities.setdefault(craft, pilot) == pilot, line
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
    assert first is not None and last is not None, "No complete thirty-day watch before the input deadline"
    assert set(range(first, last + 1)) <= days and min(map(len, flights.values())) >= 2 and contacts, (days, flights, contacts)
    assert deliveries, "No batch from the Orenthian refinery reached the naval port"
    assert len(identities) == len(set(identities.values())) == 6, identities
    assert crude[last] < crude[first], "No Orenthian crude was refined during the watch"
    assert press.keys() == {"war", "patrol"}, f"Missing Porto newspaper dispatch: {press}"
    print(f"Orenthian refinery processed {(crude[first]-crude[last])/100:.1f} L over the watch.")
    print(f"Porto, day {first} to {last}. Airborne patrol days {flights}. Contact days {sorted(contacts)}.")
    print(f"Porto's newspaper carried the declaration on day {press['war']} and the patrol on day {press['patrol']}.")
    for delivery in deliveries:
        print(delivery)
    print(f"Six registrations {roster}. All daily fuel, money and batch-root balances passed. {path}")


if __name__ == "__main__":
    main()
