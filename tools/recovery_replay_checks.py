"""Check the player, airframe, rescuers and money on each recovery replay frame."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import dist, hypot
from pathlib import Path

from porto_replay import Frame
from replay_fuel import fuel_accuracy

LAST = {"sea": 25759, "shore": 16000, "radio": 23300, "swimmer": 15420, "late": 17360}
ZERO = (0.0, 0.0, 0.0)
HZ = 60


def fields(line):
    return dict(item.split("=", 1) for item in line.split()[1:])


def read_trace(path: Path):
    frames, charges = [], []
    with path.open() as log:
        for line in log:
            if line.startswith("REC "):
                frames.append(Frame(fields(line)))
            elif line.startswith("CHARGE "):
                charges.append(fields(line))
    return frames, charges


def vector(value):
    return tuple(map(float, value.split(",")))


def horizontal(a, b):
    return hypot(a[0] - b[0], a[2] - b[2])


def vehicles(value):
    result = {}
    for item in value.split(";") if value else ():
        who, at, velocity = item.split(":")
        result[who] = (vector(at), vector(velocity))
    return result


class ReplayFailure(Exception):
    pass


@dataclass
class Receipt:
    branch: str
    frames: list[Frame]
    lines: list[str] = field(default_factory=list)
    events: dict[str, Frame] = field(default_factory=dict)
    failed: bool = False

    def log(self, status, f, label, detail):
        self.lines.append(f"{status:5} f={f.n:05}  {label}" + (f" — {detail}" if detail else ""))

    def require(self, f, condition, message):
        if not condition:
            raise ReplayFailure(f"f={f.n:05}  {message}")

    def stage(self, label, after, within, predicate, detail=""):
        end = min(after + within, len(self.frames) - 1)
        for f in self.frames[after:end + 1]:
            if predicate(f):
                self.events[label] = f
                self.log("PASS", f, label, detail(f) if callable(detail) else detail)
                return f
        last = self.frames[end]
        raise ReplayFailure(f"f={end:05}  {label} missed its deadline from {after}. "
                            f"mode={last['mode']} ui={last['ui']} help={last['by']}/{last['stage']} "
                            f"plane={last['plane']} pilot={last['pilot']} offers={last['offers']}")


def check_departure_fuel(r, off, end):
    at = next((f for f in r.frames[off.n:end.n + 1]
               if horizontal(f.point("plane"), off.point("plane")) >= 2000), None)
    r.require(end, at is not None, "departure did not reach the two-kilometre mark")
    ok, detail = fuel_accuracy(float(off["outbound_fuel"]), float(off["fuel"]), float(at["fuel"]))
    r.require(at, ok, detail)
    r.log("PASS", at, "outbound fuel reckoning", detail)


def check_stages(r):
    stage = r.stage
    opening = stage("fresh Porto quay", 0, 1, lambda f: f["mode"] == "walking" and f["quay"] == "0"
                    and f.yes("moored") and f["model"] == "gull" and f["ml"] == "24000"
                    and f["money"] == "12000" and f["whull"] == "650" and f["wengine"] == "550" and f["yard"] == "-1", "stock worn Gull, 24 L and ¤120")
    board = stage("board at Porto", opening.n, 420, lambda f: f["mode"] == "aboard")
    off = stage("cast off", board.n, 90, lambda f: not f.yes("moored") and f.yes("water"))
    flight = stage("outbound flight", off.n, 2400, lambda f: not f.yes("water") and f.point("plane")[1] > 15
                   and float(f["ground"]) < -20 and horizontal(f.point("plane"), opening.point("plane")) > 1500
                   and int(f["ml"]) < int(off["ml"]), "airborne over open water under power")
    if r.branch == "shore":
        stage("force-land off the islet", flight.n, 650, lambda f: f.yes("water") and "splash" in f["hits"]
              and horizontal(f.point("plane"), flight.point("plane")) > 500, "floats contact the sea on approach")
    failure = stage("engine failure", flight.n, 660, lambda f: float(f["engine"]) == 1
                    and "engine:" in f["hits"] and float(f["fuel"]) > 0,
                    lambda f: f"impact events {f['hits']}, {float(f['fuel']):.3f} L aboard")
    check_departure_fuel(r, off, failure)
    wreck = stage("disabled airframe", failure.n, 12, lambda f: f.yes("crashed") and f["wengine"] == "0")
    if r.branch == "shore":
        bail = stage("leave the wreck", wreck.n, 20, lambda f: f.yes("abandoned") and f["mode"] == "descent",
                     "pilot and wreck separate at the harbourless shoreline")
        stage("open canopy", bail.n, 30, lambda f: f["phase"] == "canopy")
        dry = stage("dry unserved shore", bail.n, 220, lambda f: f["mode"] == "walking" and f["quay"] == "-1"
                    and float(f["land"]) > 0 and "r:shore-help" in f["offers"],
                    lambda f: f"ordinary shore-flare offer, ground {f['land']} m")
        # (the harbour's launch, sent out really: routed, then coming; a wait skips her way but her
        # last stretch, which she sails in view; she holds off the shore and he wades out to her)
        flare = stage("fire shore flare", dry.n, 380, lambda f: f["by"] == "search" and f["need"] == "none"
                      and f["stage"] in ("routing", "coming") and abs(float(f["time"]) - float(f["flare"])) < .03
                      and dist(f.point("flare_at"), f.point("pilot")) < .1 and int(f["eta"]) > 0,
                      lambda f: f"flare leaves the pilot's position, {f['eta']} minute search")
        # The survey depends on the exact patch of beach where the
        # pilot lands. Wait for the route and the player's actual offer.
        surveyed = stage("launch finds a way to the beach", flare.n, 8 * HZ,
                         lambda f: f["stage"] == "coming" and "f:search-wait" in f["offers"]
                         and f["vessel"] == flare["vessel"] and float(f["lane_m"]) > 0)
        wait = stage("wait for the harbour launch", surveyed.n, 2 * HZ, lambda f: f.yes("skip") and "launch" in f["reason"])
        held = stage("launch holds off the shore", wait.n, 2500, lambda f: f["stage"] == "alongside"
                     and "f:search-board" in f["offers"] and int(f["minute"]) > int(wait["minute"]),
                     lambda f: f"her last stretch sailed in view, in by minute {f['minute']}")
        board = stage("wade out and go aboard", held.n, 2400, lambda f: f["stage"] == "carrying" and f.yes("rider")
                      and f["transfer"] == "seated", "swum out to her and up her side")
        passage = stage("hurry the passage in", board.n, 400, lambda f: f.yes("skip") and "aboard_" in f["reason"])
        stage("shore pilot back at Porto", passage.n, 8000, lambda f: f["quay"] == "0" and f["mode"] == "walking" and not f.yes("rider")
              and f.yes("abandoned") and f.yes("crashed") and not f.yes("moored")
              and horizontal(f.point("plane"), f.point("pilot")) > 3000 and int(f["minute"]) > int(board["minute"]),
              "wreck still offshore, the passage in and harbour receipt")
        return

    ditch = stage("ditch in the sea", wreck.n, 200, lambda f: f["mode"] == "aboard" and f.yes("water")
                  and float(f["ground"]) < -20 and "splash" in f["hits"] and not f.yes("moored"),
                  lambda f: f"unpowered water contact above a {abs(float(f['ground'])):.0f} m seabed")
    radio = stage("open R/T", ditch.n, 80, lambda f: f.yes("rt"))
    reply = stage("distress acknowledged", radio.n, 60, lambda f: not f.yes("rt") and f["need"] == "tow"
                  and f["stage"] == "coming" and f["air"] and f["name"] in f["toast"],
                  lambda f: f"{f['name'].replace('_',' ')} answered by radio")
    if r.branch in ("radio", "swimmer"):
        identifier = next(iter(vehicles(reply["air"])))
        r.require(reply, reply["rescuer"] == reply["crew"] != "-1", "missing pilot on the distress call")

        def responding(f):
            return (f["by"] == "pilot" and f["name"] == reply["name"] and identifier in vehicles(f["air"])
                    and f["rescuer"] == reply["rescuer"])

        if r.branch == "swimmer":
            swimmer = stage("leave the wreck", reply.n, 120, lambda f: f["mode"] == "descent" and f.yes("abandoned"))
            stage("swimming", swimmer.n, 60, lambda f: f["phase"] == "swimming" and responding(f))
        wet = stage("radio pilot lands on the sea", reply.n, int(reply["eta"]) * 3600,
                    lambda f: responding(f) and f.yes("air_wet"))
        near = stage("radio pilot taxis alongside", wet.n, 8200,
                     lambda f: responding(f) and f.yes("air_wet") and f["stage"] == "alongside"
                     and horizontal(vehicles(f["air"])[identifier][0], f.point("pilot")) < 42)
        aboard = stage("radio pilot takes survivor aboard", near.n, 2600,
                       lambda f: responding(f) and f.yes("rider") and f["transfer"] == "seated"
                       and f["stage"] == "carrying"
                       and dist(vehicles(f["air"])[identifier][0], f.point("pilot")) < 10)
        r.require(aboard, aboard.yes("abandoned") and not aboard.yes("moored"), "the pilot is still recorded aboard the wreck")
        up = stage("rescue aircraft flies away with survivor", aboard.n, 3200,
                   lambda f: responding(f) and f.yes("rider") and not f.yes("air_wet")
                   and vehicles(f["air"])[identifier][0][1] > 20)
        for f in r.frames[reply.n:aboard.n + 1]:
            r.require(f, responding(f), "the radio responder lost the survivor before boarding")
        if r.branch == "swimmer":
            wait = stage("ride with the clock running", up.n, 1200,
                         lambda f: f.yes("skip") and reply["name"] in f["reason"])
        landing = stage("radio pilot ties up at Porto", up.n, 10000,
                        lambda f: responding(f) and f["carrier_state"] == "moored" and f.yes("berth")
                        and f["carrier_place"] == f["crew_place"] == f["port"] == "0"
                        and int(f["carrier_dock"]) >= 0 and f["carrier_trip"] == "-1",
                        lambda f: f"{f['name'].replace('_', ' ')}, berth {f['carrier_dock']}, minute {f['minute']}")
        for f in r.frames[aboard.n:landing.n + 1]:
            r.require(f, responding(f) and f["crew"] == reply["crew"] and f.yes("rider")
                      and dist(f.point("pilot"), f.point("seat")) < .10, "survivor separated from the second seat")
            if f.n < landing.n:
                r.require(f, f["stage"] == "carrying" and f["mode"] == "free"
                          and f["carrier_trip"] == aboard["carrier_trip"], "passenger lost the original flight")
            if r.branch == "radio":
                r.require(f, not f.yes("skip"), "the witnessed flight skipped ahead")
            elif f.n >= wait.n:
                r.require(f, f.yes("skip") and horizontal(f.point("carrier_pos"), vehicles(f["air"])[identifier][0]) < .1,
                          "rescue aircraft left its trip behind the wait card")
        if r.branch == "swimmer":
            r.require(landing, int(landing["minute"]) - int(wait["minute"]) == int(landing["total"]) > 0,
                      "the wait did not stop at the carrier's first arrival")
        step = stage("rise from the second seat", landing.n, 3,
                     lambda f: f["mode"] == "walking" and f["xfer"] == "rescue-ashore")
        front = stage("pilot waits in the front seat", step.n, 3,
                      lambda f: f.fields.get("crew_step") == "4" and f["crew_aircraft"] == identifier
                      and float(f["crew_wait"]) > 2 and .55 < dist(f.point("crew_at"), f.point("seat")) < 2.5)
        follow = stage("pilot follows the survivor", front.n, 5 * HZ,
                       lambda f: f.fields.get("crew_step") == "4" and float(f["crew_wait"]) == 0
                       and dist(f.point("crew_at"), front.point("crew_at")) > 1)
        r.require(follow, follow.n - front.n >= 2 * HZ, "pilot cut in front of the survivor")
        ashore = stage("survivor steps off the gangplank", step.n, 9 * HZ,
                       lambda f: not f.yes("rider") and f["mode"] == "walking" and f["stage"] == "none"
                       and f["quay"] == "0" and not f.yes("skip"))
        for f in r.frames[step.n:ashore.n]:
            r.require(f, responding(f) and f.yes("berth") and f["xfer"] == "rescue-ashore"
                      and f["carrier_dock"] == landing["carrier_dock"], "rescue aircraft left during the climb")
            if f.n >= front.n:
                r.require(f, f["crew_aircraft"] == identifier and f["crew_step"] == "4"
                          and dist(f.point("pilot"), f.point("crew_at")) > .5, "pilot disappeared or walked through the survivor")
        r.require(ashore, 1 < horizontal(ashore.point("pilot"), landing.point("pilot")) < 12
                  and ashore.point("pilot")[1] > .3 and horizontal(ashore.point("pilot"), ashore.point("plane")) > 2000,
                  "the survivor did not walk off the actual aircraft at the destination")
        for f in r.frames[reply.n:ashore.n]:
            r.require(f, f["memories"] == "0,0", "the rescue was credited before the survivor reached the quay")
        r.require(ashore, ashore["memories"] == "1,1" and ashore["saved_by"] == reply["crew"]
                  and ashore["rescued_place"] == landing["carrier_place"]
                  and ashore["rescued_minute"] == ashore["minute"] and dist(ashore.point("rescued_at"), ashore.point("pilot")) < .1,
                  "the pilots remembered the wrong landing")
        for f in r.frames[ashore.n:]:
            r.require(f, f["memories"] == "1,1" and f["pilot_memory"] == f["survivor_memory"] == ashore["pilot_memory"],
                      "rescue missing or counted twice after the news spread")
        stage("quay crew can fetch the original wreck", ashore.n, HZ,
              lambda f: f.yes("abandoned") and "r:salvage" in f["offers"])
        if r.branch == "swimmer":
            spoke = stage("pilot checks on the survivor", ashore.n, 6 * HZ,
                          lambda f: f["ui"] == "talk" and f["speaking"] == reply["crew"] and f["question"] == "safe_ashore")
            thanked = stage("thank the pilot on the quay", spoke.n, 6 * HZ,
                            lambda f: f["ui"] == "talk" and f["speaking"] == reply["crew"] and f["question"] == "none"
                            and f["said"] and f["said"] != spoke["said"])
            stage("part company at the steps", thanked.n, 6 * HZ,
                  lambda f: f["ui"] == "none" and "r:salvage" in f["offers"])
        return
    signal = reply
    if r.branch == "late":
        signal = stage("wait aboard drifting wreck", reply.n, 3650, lambda f: f["air"] and f["mode"] == "aboard"
                       and float(f["time"]) - float(reply["time"]) >= 60,
                       "the original responder is still on the call after a minute")
    swimmer = stage("leave the wreck", signal.n, 1800 if r.branch == "late" else 120, lambda f: f["mode"] == "descent" and f.yes("abandoned"))
    wet = stage("swimming", swimmer.n, 60, lambda f: f["phase"] == "swimming")
    launch = stage("harbour launch puts out", wet.n, 330, lambda f: f["stage"] == "routing" and f["need"] == "pickup"
                   and f["vessel"] in vehicles(f["boats"]) and f["toast"] and f["by"] == "launch"
                   and abs(float(f["time"]) - float(f["flare"])) < .03, "the swimmer signalled a working launch")
    hull = launch["vessel"]
    berth = vehicles(opening["boats"])[hull][0]
    r.require(launch, horizontal(berth, opening.point("plane")) < 70
              and horizontal(berth, vehicles(launch["boats"])[hull][0]) < 1
              and horizontal(berth, launch.point("pilot")) > 3000, "pickup launch was not at her original Porto berth")
    underway = stage("boat approaching", launch.n, 540, lambda f: f["stage"] == "coming" and f["vessel"] == hull)
    wait = stage("wait for the launch", underway.n, 330, lambda f: f.yes("skip") and "waiting_for_" in f["reason"])
    beside = stage("boat alongside", wait.n, 2280, lambda f: f["stage"] == "alongside" and f["vessel"] == hull
                   and dist(vehicles(f["boats"])[hull][0], f.point("pilot")) < 29
                   and horizontal(vehicles(f["boats"])[hull][0], berth) > 3000
                   and int(f["minute"]) >= int(wait["minute"]) + int(wait["total"]),
                   "the same hull crossed from Porto, the last stretch in sight")
    # In the later departure the wreck has drifted into the approach.
    # Allow only the actual swimming distance at 1.4 m/s, plus the turn around a quarter.
    gap = horizontal(vehicles(beside["boats"])[hull][0], beside.point("pilot"))
    swim_frames = int((gap + 4.0) * HZ / 1.4)
    at_rail = stage("swimmer reaches the rail", beside.n, swim_frames,
                    lambda f: f["vessel"] == launch["vessel"] and "is_alongside" in f["card"])
    for f in r.frames[beside.n:at_rail.n + 1]:
        if horizontal(vehicles(f["boats"])[launch["vessel"]][0], f.point("pilot")) > 7:
            r.require(f, "is_alongside" not in f["card"], "alongside called before the swimmer reached the hull")
    aboard = stage("pilot aboard rescue boat", beside.n, swim_frames + 160, lambda f: f["stage"] == "carrying" and f.yes("rider")
                   and f["vessel"] == launch["vessel"] and f["transfer"] == "seated"
                   and dist(vehicles(f["boats"])[f["vessel"]][0], f.point("pilot")) < 8,
                   "swim and climb completed, wreck still at sea")
    # (aboard, the passage hurried on: her way in, minute by minute, the last of it sailed in view)
    passage = stage("passage to Porto", aboard.n, 330, lambda f: f.yes("skip") and "aboard_" in f["reason"])
    home = stage("pilot ashore, wreck at sea", passage.n, 3400, lambda f: f["mode"] == "walking" and f["quay"] == "0"
                 and f.yes("abandoned") and f.yes("crashed") and f["money"] == opening["money"]
                 and horizontal(f.point("plane"), f.point("pilot")) > 3000
                 and int(f["minute"]) >= int(passage["minute"]) + int(passage["total"]),
                 "free pickup, clock advanced through the passage")
    r.require(home, horizontal(vehicles(home["boats"])[hull][0], home.point("pilot")) < 6,
              "the pilot was put ashore away from his rescue boat")
    late = r.branch == "late"
    order = stage("ask the harbour crew", home.n, 1600 if late else 520, lambda f: f["salvage"] == "0" and f["need"] == "tow"
                  and f["vessel"] in vehicles(f["boats"]) and f["stage"] == "routing")
    tug = order["vessel"]
    r.require(order, tug == hull and order["name"] == launch["name"] and order["by"] == "launch",
              "another launch replaced the one that brought the pilot in")
    harbour = vehicles(opening["boats"])[tug][0]
    if late:
        outbound = vehicles(order["boats"])[tug]
        r.require(order, dist(outbound[1], ZERO) > .3 and horizontal(outbound[0], harbour) > 4,
                  "the recall must catch the launch on her way back to her berth")
    # Backing off the steps can move the hull several metres before the
    # outward route exists. Start measuring headway once it is surveyed.
    ready = stage("clear of the steps", order.n, 20 * HZ,
                  lambda f: f["stage"] == "coming" and f["vessel"] == tug)
    cast = vehicles(ready["boats"])[tug][0]
    backing = r.frames[order.n:ready.n]
    r.require(ready, all(f["stage"] == "routing" and f["vessel"] == tug and not f.yes("skip") for f in backing)
              and horizontal(cast, vehicles(order["boats"])[tug][0]) <= 12.1,
              "the launch must clear the steps in real time")
    clear = stage("launch departs for salvage", ready.n, 800 + 60 * HZ,
                  lambda f: f["stage"] == "coming" and not f.yes("skip") and f["vessel"] == tug
                  and horizontal(vehicles(f["boats"])[tug][0], cast) > 3)
    leaving = r.frames[ready.n:clear.n]
    held = [f for f in leaving if f.yes("giving_way") and dist(vehicles(f["boats"])[tug][1], ZERO) < .11]
    r.require(clear, all(f["stage"] == "coming" and f["vessel"] == tug and not f.yes("skip") for f in leaving)
              and len(leaving) - len(held) <= 800,
              "launch did not cast off in clear water")
    if held:
        r.log("PASS", held[0], "harbour traffic", f"held for a seaplane for {len(held) / HZ:.1f} s before sailing")
    if late:
        # She stopped on her old leg and turned offshore. A failed
        # dispatch followed by a retry would drop the job in between.
        r.require(clear, all(f["stage"] == "coming" and f["vessel"] == tug for f in r.frames[clear.n:]),
                  "the recalled launch abandoned the salvage order")
        return
    stage("wait for outward voyage", clear.n, 600, lambda f: f.yes("skip") and "waiting_for_" in f["reason"])
    meet = stage("launch reaches wreck", clear.n, 3000, lambda f: f["stage"] == "alongside" and f["vessel"] == tug
                 and horizontal(f.point("plane"), vehicles(f["boats"])[tug][0]) < 42)
    line = stage("launch takes wreck in tow", meet.n, 450, lambda f: f["stage"] == "towing" and f.yes("rope")
                 and f.yes("moored") and f.yes("abandoned") and f["vessel"] == tug)
    # A departure can cross the launch's course as she makes fast. Keep
    # the original 850-frame bound on getting under way in clear water.
    # Count only a real standstill for an aircraft, never a skipped wait.
    motion = stage("tow under way", line.n, 850 + 60 * HZ, lambda f: f["stage"] == "towing" and not f.yes("skip")
                   and horizontal(vehicles(f["boats"])[tug][0], vehicles(line["boats"])[tug][0]) > 2
                   and horizontal(f.point("plane"), line.point("plane")) > 2)
    pending = r.frames[line.n:motion.n]
    r.require(motion, all(f["vessel"] == tug and f["stage"] == "towing" and not f.yes("skip") for f in pending),
              "the tow must start in real time on the same launch")
    stopped = [f for f in pending if f.yes("giving_way") and dist(vehicles(f["boats"])[tug][1], ZERO) < .11]
    r.require(motion, motion.n - line.n - len(stopped) <= 850, "launch idled with a clear course")
    if stopped:
        r.log("PASS", stopped[0], "launch gives way", f"held for a seaplane for {len(stopped) / HZ:.1f} s, then resumed")
    # On a day with no traffic the pilot watches more of the tow before
    # pressing R. Either way the tape has to show the boat and wreck move.
    wait = stage("wait for tow home", motion.n, 1100 + max(0, 2000 - len(stopped)),
                 lambda f: f.yes("skip") and "towing_the_aircraft" in f["reason"])
    quay = stage("tow arrives at yard", wait.n, 3500, lambda f: f["stage"] == "warping" and f["vessel"] == tug
                 and horizontal(vehicles(f["boats"])[tug][0], harbour) < 1 and f.yes("rope") and f.yes("abandoned"))
    yard = stage("wreck received by yard", quay.n, 3600, lambda f: f["yard"] == "0" and f.yes("moored") and f.yes("crashed")
                 and not f.yes("abandoned") and f["quay"] == "0" and horizontal(f.point("plane"), opening.point("plane")) < 1
                 and tug in vehicles(f["boats"]), "yard lines made fast, original damage and launch still present")
    r.require(yard, abs(yard.point("plane")[1] - quay.point("plane")[1]) < .3,
              "the stripped hull rose out of the water when the yard took its line")
    offered = stage("fitters quote", yard.n, 190, lambda f: "r:yard-repair" in f["offers"] and int(f["quote"]) > 0)
    repair = stage("pay fitters", offered.n, 250, lambda f: f.yes("skip") and "fitters" in f["reason"] and f["total"] == "45",
                   lambda f: f"45 minute running repair, quoted {offered['quote']} cents")
    fixed = stage("running repair complete", repair.n, 120, lambda f: f["yard"] == "-1" and not f.yes("crashed")
                  and min(vector(f["parts"])) >= .60 and int(f["minute"]) >= int(repair["minute"]) + 45)
    r.require(fixed, abs(fixed.point("plane")[1] - opening.point("plane")[1]) < .1,
              "the repaired Gull did not rise onto its replacement floats")
    board = stage("board repaired Gull", fixed.n, 600, lambda f: f["mode"] == "aboard" and f.yes("moored"))
    unmoor = stage("test repaired Gull at berth", board.n, 100, lambda f: not f.yes("moored"))
    tie = stage("make fast and step ashore", unmoor.n, 900, lambda f: f.yes("moored") and f["mode"] == "walking" and f["quay"] == "0")
    reboard = stage("reboard for departure", tie.n, 800, lambda f: f["mode"] == "aboard")
    off = stage("cast off again", reboard.n, 600, lambda f: not f.yes("moored") and f.yes("water"))
    lift = stage("repaired Gull lifts off", off.n, 2500, lambda f: not f.yes("water") and f.point("plane")[1] > 5
                 and float(f["throttle"]) > .5 and f.point("v")[1] > 2)
    flying = stage("flying again", lift.n, 380, lambda f: not f.yes("crashed") and not f.yes("water") and f.point("plane")[1] > 75
          and horizontal(f.point("plane"), lift.point("plane")) > 240 and int(f["ml"]) < int(fixed["ml"]),
          lambda f: f"same Gull climbing at {f.point('plane')[1]:.1f} m, using its original fuel")
    check_departure_fuel(r, off, flying)


def check_money(r, charges):
    """Reconcile every purse observation with the new journal entries on that frame."""
    ev = r.events
    if r.branch in ("radio", "swimmer", "late"):
        r.require(r.frames[-1], not charges and all(f["money"] == r.frames[0]["money"] for f in r.frames),
                  "unexpected charge for a pilot pickup")
        return
    if r.branch == "sea":
        arrival = ev["wreck received by yard"]
        request = ev["launch takes wreck in tow"]
        expected = {ev["pay fitters"].n: int(ev["fitters quote"]["quote"])}
    else:
        arrival = ev["shore pilot back at Porto"]
        request = ev["wait for the harbour launch"]
        expected = {}
    if r.branch == "sea":
        tug = ev["ask the harbour crew"]["vessel"]
        berth = vehicles(r.frames[0]["boats"])[tug][0]
        route = float(ev["tow under way"]["lane_m"])
        r.require(request, route >= horizontal(vehicles(request["boats"])[tug][0], berth) - 1,
                  "verified return route is shorter than its endpoints")
        km = route / 1000
    else:
        km = horizontal(request.point("target"), r.frames[0].point("plane")) / 1000
    expected[arrival.n] = 700 + int(40 * km)
    remaining = expected.copy()
    net = {}
    ids = set()
    for e in charges:
        n = int(e["f"])
        r.require(arrival, 0 <= n < len(r.frames), "out-of-range charge")
        f = r.frames[n]
        cents = int(e["cents"])
        r.require(f, e["id"] not in ids and remaining.pop(n, None) == cents
                  and e["kind"] == "repair" and e["debit"] == f["account"] and e["credit"] == f["harbour_account"],
                  f"duplicate, misdirected or unexpected recovery charge {e}")
        ids.add(e["id"])
        net[n] = cents
        r.log("PASS", f, "single harbour debit", f"journal entry {e['id']}, {cents} cents to account {e['credit']}")
    r.require(arrival, not remaining, f"missing payments {remaining}")
    balance = int(r.frames[0]["money"])
    for f in r.frames:
        balance -= net.get(f.n, 0)
        r.require(f, int(f["money"]) == balance, "purse changed without the matching one-time charge")


def check_condition(r, prev, f):
    fuel = float(f["fuel"])
    repaired = r.events.get("running repair complete")
    fixing = repaired is not None and f.n == repaired.n
    r.require(f, f["person"] == r.frames[0]["person"] and f["craft"] == r.frames[0]["craft"]
              and f["model"] == r.frames[0]["model"], "pilot or airframe identity changed")
    r.require(f, 0 <= fuel and abs(fuel * 1000 - int(f["ml"])) <= 1.01,
              "tank and aircraft record disagree on fuel")
    used = float(prev["fuel"]) - fuel
    r.require(f, -.001 <= used <= .003, f"fuel changed by {used:.5f} L in one frame")
    if float(prev["engine"]) == 1 or prev.yes("moored") and f.yes("moored"):
        r.require(f, f["ml"] == prev["ml"], "fuel changed while the engine was dead or the aircraft berthed")
    old, new = vector(prev["parts"]), vector(f["parts"])
    r.require(f, len(new) == len(old) == 7, "missing airframe part")
    for k in ("hull", "engine"):
        r.require(f, abs((1 - float(f[k])) * 1000 - int(f["w" + k])) <= 1,
                  f"scene and world disagree on {k} damage")
    if fixing:
        r.require(f, all(abs(b - max(.60, a)) <= .000002 for a, b in zip(old, new)),
                  "fitters did not preserve sound parts and patch damaged parts to 60%")
    else:
        r.require(f, all(b <= a + .000002 for a, b in zip(old, new))
                  and all(float(f[k]) + .00002 >= float(prev[k]) for k in ("engine", "hull"))
                  and (not prev.yes("crashed") or f.yes("crashed")), "damage improved without a completed repair")
    r.require(f, f["overlap"] == "-1", f"player shares a berth with aircraft {f['overlap']}")
    if prev.yes("abandoned") and not f.yes("abandoned"):
        r.require(f, f["parts"] == prev["parts"] and f["ml"] == prev["ml"], "salvage changed the wreck's condition")
        r.require(f, r.branch == "sea" and f.n == r.events["wreck received by yard"].n,
                  "aircraft left unattended custody before salvage")
    if f.yes("abandoned") and f["stage"] not in ("towing", "warping"):
        r.require(f, not f.yes("moored") and f["yard"] == "-1", "untowed wreck was claimed or moored offshore")


def pilot_speed(f):
    if f["mode"] == "aboard":
        return dist(f.point("v"), ZERO)
    if f["mode"] == "descent":
        return max(2, dist(f.point("fall"), ZERO))
    if f.yes("rider") and f["transfer"] == "seated" and f["air"]:
        return dist(next(iter(vehicles(f["air"]).values()))[1], ZERO) + 1
    return 4.5  # running, climbing or swimming at the boat


def flight_minute(r, prev, f):
    # One world minute of the same trip, with the screen fully dark.
    # Every other carrier, the wreck and ordinary frames keep their bounds.
    return (r.branch == "swimmer" and prev.yes("skip") and f.yes("skip")
            and prev["by"] == f["by"] == "pilot" and prev["stage"] == "carrying"
            and float(f["fade"]) == 1 and int(f["minute"]) == int(prev["minute"]) + 1)


def check_rescuers(r):
    if r.branch in ("sea", "late"):
        # Include unloading and backing out. The call can be cleared or
        # change to a salvage order while the same launch is still moving.
        passage = r.events["passage to Porto"]
        cast = r.events["launch departs for salvage"]
        gaps = [(float(gap), f.n, craft, hull) for f in r.frames[passage.n:cast.n + 1] if not f.yes("skip")
                for item in f["passing"].split(";") if item
                for hull, craft, gap in [item.split(":")] if hull in (passage["vessel"], "shuttle")]
        for key, name in ((passage["vessel"], "rescue launch"), ("shuttle", "moored shuttle")):
            seen = [item for item in gaps if item[3] == key]
            r.require(cast, bool(seen), f"no local seaplane traffic seen near the {name}")
            gap, n, craft, _ = min(seen)
            r.require(r.frames[n], gap > 0, f"aircraft {craft} overlapped the {name} by {-gap:.2f} m")
            r.log("PASS", r.frames[n], "closest passing wing", f"aircraft {craft} cleared the {name} by at least {gap:.2f} m")
        boats = [(float(gap), f.n) for f in r.frames[passage.n:cast.n + 1] if not f.yes("skip")
                 for item in f["shuttles"].split(";") if item
                 for hull, gap in [item.split(":")] if hull == passage["vessel"]]
        r.require(cast, bool(boats), "no pilots' launch seen on the rescue passage")
        gap, n = min(boats)
        r.require(r.frames[n], gap > 0, f"pilots' launch overlapped the rescue boat by {-gap:.2f} m")
        r.log("PASS", r.frames[n], "pilots' launch", f"at least {gap:.2f} m between hulls")
    for prev, f in zip(r.frames, r.frames[1:]):
        boats, old_boats = vehicles(f["boats"]), vehicles(prev["boats"])
        for key, before in (("boats", old_boats), ("air", vehicles(prev["air"]))):
            current = boats if key == "boats" else vehicles(f["air"])
            for who in before.keys() & current.keys():
                p0, v0 = before[who]
                p1, v1 = current[who]
                speed = max(dist(v0, ZERO), dist(v1, ZERO))
                elapsed = passage_seconds(prev, f)
                if key == "air" and flight_minute(r, prev, f):
                    # One minute is four seconds of flight, at 60 m/s in the schedule.
                    r.require(f, dist(p0, p1) <= 245, "carrier exceeded one minute of flight")
                    continue
                metres = (2.4 if f["stage"] in ("coming", "carrying") else 1.8) * elapsed if key == "boats" and who == f["vessel"] else 0
                if r.branch == "shore" and who == f["vessel"] and f["stage"] == "carrying" and (prev.yes("skip") or f.yes("skip")):
                    # The clock advances in minutes. Each displayed passenger frame pays down
                    # the resulting distance along the surveyed passage.
                    metres = 1.8
                r.require(f, dist(p0, p1) <= metres + speed / HZ + .18, f"rescue {key} {who} jumped {dist(p0,p1):.2f} m")
        added = boats.keys() - old_boats.keys()
        removed = old_boats.keys() - boats.keys()
        r.require(f, all(horizontal(boats[key][0], f.point("pilot")) > 24000 for key in added),
                  "unannounced rescue hull appeared within sight")
        r.require(f, all(horizontal(old_boats[key][0], prev.point("pilot")) > 24000 for key in removed),
                  "rescue hull disappeared within sight")
        if f.yes("rider") and f["transfer"] == "seated" and f["vessel"] in boats:
            r.require(f, dist(boats[f["vessel"]][0], f.point("pilot")) < 8, "pilot left the moving deck")


def passage_seconds(prev, f):
    # (a skipped wait for the harbour launch, a salvage or a search, advances her along her way)
    if f.yes("skip") and (f["salvage"] == "0" or f["by"] in ("search", "launch")) and f["stage"] in ("coming", "towing", "carrying"):
        return max(0, int(f["minute"]) - int(prev["minute"])) * 60
    return 0


def check_aircraft_motion(r):
    yard = r.events.get("wreck received by yard")
    tie = r.events.get("make fast and step ashore")
    # (she is made fast first, hauled in on her line; the pilot steps ashore after)
    unmoor = r.events.get("test repaired Gull at berth")
    made_fast = next((f for f in r.frames[unmoor.n:tie.n + 1] if f.yes("moored")), None) if tie and unmoor else None
    drift = None
    for prev, f in zip(r.frames, r.frames[1:]):
        step = dist(f.point("plane"), prev.point("plane"))
        speed = max(dist(f.point("v"), ZERO), dist(prev.point("v"), ZERO))
        plane_limit = speed / HZ + .20
        if prev["stage"] in ("towing", "warping") or f["stage"] == "towing":
            tug = r.events["ask the harbour crew"]["vessel"]
            pos = vehicles(f["boats"])[tug][0]
            elapsed = passage_seconds(prev, f)
            if f["stage"] == "towing":
                r.require(f, horizontal(f.point("line_anchor"), pos) < 6,
                          "aircraft tow line is detached from the moving launch")
                r.require(f, horizontal(pos, f.point("plane")) > 9,
                          "launch turned across the wreck under tow")
                if prev["stage"] == "towing" and not (prev.yes("skip") or f.yes("skip")):
                    # Measure both positions from the same stern. While she
                    # turns, a slack line cannot push the wreck away.
                    stern = f.point("line_anchor")
                    r.require(f, horizontal(f.point("plane"), stern) <= horizontal(prev.point("plane"), stern) + .002,
                              "tow line pushed the wreck away from the stern")
            if f["stage"] == "warping":
                r.require(f, horizontal(f.point("line_anchor"), yard.point("plane")) < 18,
                          "the yard line is not secured to the quay")
            # (the first towing frame is when the line is made fast: before it, none need be out)
            r.require(f, (prev.yes("rope") or prev["stage"] not in ("towing", "warping")) and (f.yes("rope") or yard and f.n == yard.n)
                      and horizontal(pos, f.point("plane")) < 65, "wreck separated from its tow")
            r.require(f, step <= (1.8 + 1.2) * (elapsed + 1/HZ) + .03,
                      f"wreck moved {step:.2f} m faster than its tow")
        elif made_fast and f.n == made_fast.n:
            r.require(f, step < 22 and f.yes("moored") and not prev.yes("moored"), "mooring outside dock reach")
            r.require(f, step <= plane_limit, f"aircraft snapped {step:.2f} m to berth")
        else:
            r.require(f, step <= plane_limit, f"aircraft moved {step:.2f} m against {speed:.2f} m/s")
            if prev.yes("abandoned") and f.yes("abandoned") and prev["stage"] != "towing":
                # Ditch momentum and tide move a wreck. Displacement must agree
                # with its own velocity vector, not merely a scalar speed cap.
                observed = tuple(b - a for a, b in zip(prev.point("plane"), f.point("plane")))
                predicted = tuple(x / HZ for x in f.point("v"))
                r.require(f, dist(observed, predicted) < .20, "untowed wreck moved independently of its drift")
        # Once the wreck has shed its ditching momentum, accumulate its
        # measured tide drift across the entire unattended stay, including
        # clock skips where the local physics clock stops.
        if f.yes("crashed") and f.yes("water") and not f.yes("moored"):
            if drift is not None:
                dt = float(f["time"]) - float(prev["time"])
                velocity = f.point("v")[::2]
                drift = tuple(x + v * dt for x, v in zip(drift, velocity))
                r.require(f, hypot(*velocity) < 2 and dist(drift, f.point("plane")[::2]) < .25,
                          "settled wreck departed its measured drift without a tow")
            elif hypot(*f.point("v")[::2]) < 1.5:
                drift = f.point("plane")[::2]
        gap = dist(f.point("plane"), f.point("worldplane"))
        r.require(f, gap <= .50, "world and scene put the aircraft in different places")
    r.require(r.frames[-1], drift is not None, "wreck never settled into measurable tidal drift")


def check_pilot_motion(r):
    ev = r.events
    opening = r.frames[0]
    # Only these observed transitions allow an exception. Neighbouring frames
    # and the other actors on the exceptional frame retain their motion bounds.
    boardings = {v.n for k, v in ev.items() if k in ("board at Porto", "board repaired Gull", "reboard for departure")}
    tie = ev.get("make fast and step ashore")
    ashore = ev.get("pilot ashore, wreck at sea") or ev.get("shore pilot back at Porto")
    bail = ev.get("leave the wreck")
    seen_transfers = set()
    for prev, f in zip(r.frames, r.frames[1:]):
        step = dist(prev.point("pilot"), f.point("pilot"))
        if flight_minute(r, prev, f):
            r.require(f, dist(f.point("pilot"), f.point("seat")) < .10 and step <= 250,
                      "flight wait moved the passenger off the carrier")
            continue
        if r.branch == "shore" and f.n > ev["dry unserved shore"].n:
            r.require(f, step <= 3, f"shore rescue moved the pilot {step:.2f} m in one frame")
        # A descent is drawn between combat ticks. Its published speed can
        # reach zero one frame before the visible landing interval finishes.
        interval = r.frames[max(0, f.n - 2):f.n + 1] if "descent" in (prev["mode"], f["mode"]) else (prev, f)
        limit = max(pilot_speed(sample) for sample in interval) / HZ + .20
        if r.branch == "shore" and (f.yes("skip") or prev.yes("skip")) and f["reason"] == "walking_down_to_the_launch":
            limit = max(limit, 0.85)
        if f.n in boardings or tie and f.n == tie.n:
            r.require(f, step <= 22 and f.yes("moored"), "pilot boarded or disembarked outside dock reach")
            r.require(f, step <= limit, f"{'boarding' if f.n in boardings else 'step ashore'}: pilot moved {step:.2f} m in one frame")
        elif bail and f.n == bail.n:
            r.require(f, step <= limit, f"bailout moved pilot {step:.2f} m against {limit:.2f} m allowance")
            if r.branch != "shore":
                r.require(f, prev["by"] == f["by"] == "pilot" and f["need"] == "pickup"
                          and f["name"] == prev["name"], "the responding pilot lost the survivor at bailout")
            r.log("PASS", f, "bailout seat transfer", f"pilot moved {step:.2f} m against {limit:.2f} m allowance")
        elif ashore and f.n == ashore.n:
            # (in alongside the landing aboard her: he steps from her deck onto the quay, within the
            # reach a boarding at a dock has; no cut)
            r.require(f, not prev.yes("skip") and f["quay"] == "0" and dist(f.point("pilot"), opening.point("pilot")) < 20
                      and step <= 22, f"pilot arrival: moved {step:.1f} m")
            r.log("PASS", f, "pilot steps ashore from the boat", f"{step:.1f} m from her deck to the quay")
        elif prev.yes("rider") and f.yes("rider") and prev["transfer"] != f["transfer"]:
            change = (prev["transfer"], f["transfer"])
            r.require(f, change in {("drop", "swim"), ("swim", "climb"), ("climb", "seated")}
                      and step <= limit and horizontal(f.point("pilot"), prev.point("pilot")) < .10,
                      f"unexpected rescue boarding displacement {step:.2f} m")
            r.log("PASS", f, f"pilot height at {change[0]} to {change[1]}", f"body origin moved {step:.3f} m")
            seen_transfers.add(change)
        elif step > limit and prev.yes("rider") and f.yes("rider") and f["transfer"] == "seated" and f["vessel"] in vehicles(f["boats"]):
            # (seated aboard the boat as her passage in is hurried on: he goes where she goes, and is
            # on her when the card lifts)
            r.require(f, horizontal(f.point("pilot"), vehicles(f["boats"])[f["vessel"]][0]) < 8, f"aboard pilot moved {step:.1f} m away from the boat")
        else:
            r.require(f, step <= limit, f"{prev['mode']} to {f['mode']} pilot moved {step:.2f} m against {limit:.2f} m")
    if r.branch in ("sea", "late", "radio", "swimmer"):
        r.require(r.frames[-1], len(seen_transfers) == 3, "rescue swimmer skipped a boarding phase")


def check_frames(r):
    for prev, f in zip(r.frames, r.frames[1:]):
        check_condition(r, prev, f)
        if f.yes("skip"):
            r.require(f, bool(f["reason"]) and 0 < int(f["total"]) <= 90, "unexplained or unbounded clock skip")
        elif f["stage"] not in ("none", "done"):
            r.require(f, bool(f["card"] or f["toast"]), "no visible reason for active rescue wait")
        if not prev.yes("skip") and not f.yes("skip"):
            r.require(f, 0 <= int(f["minute"]) - int(prev["minute"]) <= 1, "clock jumped outside a labelled wait")
    check_rescuers(r)
    check_aircraft_motion(r)
    check_pilot_motion(r)
    final = r.frames[-1]
    r.require(final, not final.yes("skip") and final["ui"] == "none", "controls did not return before the tape ended")
    if r.branch in ("sea", "shore", "radio", "swimmer"):
        r.require(final, final["stage"] == "none", "recovery still pending")
    r.log("PASS", final, "per-frame continuity",
          f"{len(r.frames)} consecutive frames, including waits, separate custody, fuel, parts and every recovery vehicle")


def validate(branch, frames, charges):
    r = Receipt(branch, frames)
    try:
        if len(frames) != LAST[branch] + 1 or any(f.n != n for n, f in enumerate(frames)):
            raise ReplayFailure(f"incomplete {branch} tape, expected frames 0–{LAST[branch]}, read {len(frames)}")
        check_stages(r)
        check_money(r, charges)
        check_frames(r)
    except (ReplayFailure, ValueError, KeyError) as exc:
        r.lines.append(f"FAIL  {exc}")
        r.failed = True
    return r
