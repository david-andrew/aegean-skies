# Repeatable situations

Pause (P/F1), select **Scenarios**, then **Battle over the strait**. On the first selection, the current view stays on screen with a small loading cue while the strait is prepared. Play resumes when the new situation is ready. P opens the ordinary pause menu again; all normal flight, weapons, bailout, weather and debug controls remain available. No restart, mission mode, victory screen or automatic return timer is involved. This does not overwrite a living-world save. Scenario notebook edits use a separate save key.

Each side's pilots have a skill, aggression and caution by formation slot (`STRAIT_PILOTS` in
`src/scenarios.jo`), and pairs fly on each other's wing: Orenthia brings a reckless ace at the
point and a cautious pair behind him. The fight is kept under the overcast's base
(`Battle.ceiling` 600 m).

The first situation starts at 09:30 on day zero. Kalyra's blue-and-white Gull flight meets Orenthia's navy-and-gold flight (both carry their national roundels) over the eastern channel. Eight aircraft per side approach from roughly six kilometres apart. The player starts at the back of a loose V, with cruise power already set. The saved weather combines an overcast deck and a mild rain cell: about 650 m cloud base, above a 440–500 m approach. The cloud layer remains the normal three-dimensional weather and can be flown through.

**How the strait ends.** A side breaks off when it has lost half its aircraft and is outnumbered
two to one by those still fighting; a side with no enemy left fighting turns for home too. Pilots
going home, or withdrawing hurt, no longer hold the fight open (`Battle.finished`). Each side's base
is the Kalyran tender Ierax or the Orenthian harbour at Lyravanoria. Scattered by the fight, they first regroup at a rally point
under the cloud (over the fight for the winners, 5 km toward home for the beaten): each flies to
it and circles, calling in on the radio, for at least a minute and at most two and a half (a
straggler waited for). Then its pilots form on the leader in their own slots, the player's slot
left open and marked with a faint ring; the leader flies the autopilot's approach and the rest
start their approaches at 12-second intervals and taxi to their own moorings. The player can land at any time. The remaining flight keeps flying, calling in and publishing its position after the player comes ashore or reloads a save. The radio's words show over each Morse cue
(`src/homeward_view.jo`). Flying 40 s in the slot and landing at the base records
`flew_home_in_formation`; going 7 km from the fight while it is on records `left_the_fight`.

**Pilots in the water.** A pilot shot down low over the sea with the engine gone and the aircraft
still answering ditches rather than jumps (`_can_ditch`, `_ditch_controls`), and climbs out beside
the floating aircraft; others come down under the canopy. Either way they wait in the water in a
life vest of the period (kapok in buff canvas pockets), waving at aircraft that come near
(`src/survivor_view.jo`), for a day. The living world's rescue takes it from there: land, taxi
alongside, F to take them aboard, moor at a harbour, F to set them ashore. A foe set ashore in the
player's own country's harbour can be handed to the guard (F) or let go (R). A few words are said
on the quay (`src/rescue_exchange.jo`), and the deeds are recorded (`src/deeds.jo`).

## Ownership and loading

`src/scenario_catalog.jo` supplies stable keys, names and one-line descriptions. `build_scenario(key, towns, models)` in `src/scenarios.jo` dispatches a builder and returns an optional `ScenarioState`. Unknown keys return none. Builders create a fresh seeded `World`; they do not edit the running world or read input/cosmetic randomness. The result contains the entire living world (including its clock, people, diplomacy, jobs, weather and boats), physical player aircraft, player mode/position, combat aircraft, vessels and camera settings. Terrain and meshes are existing shared resources.

`load_scenario` in `aegean.jo` caches the pristine result on first use. Sloppy's value semantics keep subsequent world and battle changes out of that cached snapshot. Loading installs the result, rebinds the player, reconstructs traffic projections/leases and clears UI references, pending conversations, notebook state, moorings, air events, camera springs, trails, particles and sound scheduling. It reuses graphics and synthesized audio resources. Flight/debug settings return to the authored defaults; display, input and audio preferences survive. Cosmetic walkers and their random stream also restart.

The strait's fifteen NPC pilots are promoted from real national harbor cohorts and buy registered aircraft through `register_far_aircraft`. Authored funding and full tanks are accounted for in the normal ledgers. There are no duplicate actors, free replacement aircraft or independent ammunition/economy tables. The countries' saved diplomatic relation starts at war.

`Battle` owns NPC physics at the existing fixed tick; `commit_scenario_aircraft` commits its sparse aircraft poses, finite fuel and damage back to the same world records, plus actual descent positions for bailed pilots. `scenario_air_traffic` is a **read-only presentation projection**, used for engine audio, exhaust, glints and shadows. Never give that list to `update_traffic`: that would create a second flight owner. The player remains externally integrated by the usual controls.

`CombatPilot.formation` is an opt-in approach controller. Heading, speed, leader ID and a unique offset define the slot. The existing autopilot supplies controls. Terrain danger, damage/withdrawal or a hostile within 1.4 km releases the slot permanently to combat AI. There are no attitude/position animations and no time-triggered attack. Existing engagements leave this flag false and retain their prior behavior.

## Add the next scenario

1. Add **one** metadata record to `SCENARIOS`, with a permanent key. The menu renders this list automatically.
2. Add a builder and dispatch that key in `build_scenario`. Return a complete `ScenarioState`, starting from `living.build_world` with an explicit seed. Initialize the cargo/life catalogs before placing sparse residents. Account for fixture money/fuel edits; use existing registration/ownership APIs for additional people and vehicles.
3. Set `mode = .walking`, `.aboard` or `.free`, physical player state and camera fields explicitly. Foot/quest scenarios set jobs, cargo, people and their positions inside `world`; they need no menu changes or special update loop. Put additional combat bodies in `battle`, not in both battle and traffic. If a new persistent subsystem is added to the game, add its authored state/reset to the loader too.
4. Add builder/invariant/replay and bounded simulation tests, then inspect captures of the actual game. Do not add a catalog button until that situation is ready.

## Capture and audit hooks

Run a native build headlessly with `SLOPPY_NO_AUDIO=1 SLOPPY_THREADS=1`, unset DISPLAY/WAYLAND_DISPLAY, and use a private `SLOPPY_SAVE_DIR`.

- `AEGEAN_SCENARIO=strait` calls the **same loader** as the menu before the first frame.
- `AEGEAN_CAPTURE_PANEL=scenarios` opens that pause page for a capture.
- `AEGEAN_CAPTURE_TRACE=1` prints the initial world/battle hashes, flight poses and per-second battle counts. Equal initial hashes after a UI reload check the cached snapshot, not just the builder.
- `AEGEAN_SCENARIO_TIMING=1` reports load milliseconds; benchmark only on the designated laptop.
- `AEGEAN_SHOTS="/absolute/dir 120 600 900"` saves those frames as `dir/<frame>.png` and prints a `SHOT` line for each (mode, position, open panel, minute, purse): one scripted `SLOPPY_INPUT` session, many captures.
- `SLOPPY_SCREENSHOT=/absolute/path.png SLOPPY_FRAMES=N` captures frame N with fixed 1/60-second updates. `SLOPPY_INPUT` can exercise the actual menu and flight controls.

This is an in-situ battle fixture, not a national-war campaign or a new save-slot UI. No surrender/scoring screen or strategic fleet replacement has been added.

`canal` — **Canal takeoff** starts a repaired gull with its engine running on the cradle at the
head of Neravessa's workshop slipway at 06:05 (`ScenarioState.slipway`; the loader runs
`start_slip_launch`). It slides down the ways, splashes in, and the yard swings it to the canal's
heading before the pilot has it, about eleven seconds in, near the old launch point. Beyond the repair yard the run follows the market bridges, the dyers' bend
and the mill basin to the lagoon. The last straight faces the rising sun. Three civilian
boats are already underway while market crews unpack along the banks. Two real
registered hostile aircraft approach behind the quarter; an allied courier is
already departing ahead. Boats brake for the player's path, but remain physical
obstacles. The builder resets the whole world, aircraft, finite combat state and
vessel fleet through the existing Scenarios page loader.
Orenthian riflemen and machine-gun posts hold roofs, the iron and pedestrian bridges and the
promenades along the run (`src/canal_ground_fire.jo`). They are the scenario Battle's
`ground` guns, not living-world people, and hold fire until the hand-over. The pursuers start far
enough back to reach gun range a few seconds into the water run.

`newsreel` — **The newsreel** (`src/newsreel.jo`, drawn by `src/newsreel_view.jo`). 10:36 on a
bright morning off the Hotel Selene. A film unit has the hotel's motor yacht hove-to with its camera on
the foredeck (on a tripod, panned after the picture's villain and cranked by the cameraman), the
director at the rail with a megaphone, and smoke pots burning on floats. Enzo Ricci flies the villain
in borrowed Orenthian navy and gold; the player flies the hero a few lengths behind him. Nobody's
guns are loaded. Enzo flies a right-hand circuit (`newsreel_circuit`): in from the camera's left
low past it at 70 m, a climbing turn back behind the yacht, and round again. The director's word
comes by megaphone (a speech bubble over him, within about 2.5 km) and by the yacht's Aldis
(`DirectorLine.lamp`). A pass is judged through the lens: the hero on Enzo's tail, within 450 m,
low, and in the same frame. Three good passes and the last with smoke ("Now you get him!") wrap
the picture. If the hero is nowhere near on the last take, Ricci rolls for the camera instead and
the director wants it again. About the third pass, the morning ferry to Agios Nikolaos crosses
behind the run with a wedding party at her rail, and the director keeps cranking.

At about 50 s Salvatore Greco, the islands' patrol pilot on his beat, comes round the north cape of
Agios Nikolaos and sees an Orenthian fighter diving on an island aircraft over a yacht. His doubt
(`Newsreel.doubt`, 0 pretend to 1 real) is moved only by what he can see or hear. The mock chase
going on, Enzo diving, or smoke push it up. Rocked wings in sight of him (`newsreel_watch_wings`:
three banks past 20° within three seconds), the R/T's "It's a picture! Hold your fire"
(`RT_PICTURE`), a Very light (`RT_VERY`), flying side by side with Enzo, or landing by the yacht
pull it down. Persuaded, he flies on the hero's wing through the next pass (he is in the picture)
and goes home. If not, the combat brain takes him in on Enzo, who runs for the yacht and weaves
round her low with empty guns. A word, a rock or Enzo never firing back calms him in time
(`stood_down`), and the shoot starts again from the top. A downed Enzo is a pilot in the water for
the ordinary rescue. After the wrap Enzo flies home to the Selene and Greco to Porto Vecchio on the
battle's own way home. The yacht weighs anchor for the Selene's quay, and the ferry docks at Agios
Nikolaos.

Captures: `AEGEAN_CAPTURE_NEWSREEL=chase|rock|lag|wander` flies the hero for the player
(`newsreel_stand_in`, the same stand-in the tests use) and prints a `NEWSREEL` line for each word
the director says. `AEGEAN_CAPTURE_NEWSREEL_DECK="from to"` (seconds of the shoot) looks down over
the camera crew; with `AEGEAN_CAPTURE_NEWSREEL_AERIAL="aft side up"` (metres, in the yacht's frame,
or with a fourth `1` in the camera's, so the smoke pots are ahead) it is a pilot's view of her from
the air instead. Tests: `tests/newsreel_test.jo`.

**Seen from the air** (`src/newsreel_view.jo`). A pilot passing at 100–150 m sees a person a few
pixels tall on a yacht that is white and cream all over, so the crew stand where they read:
- **On the deckhouse roof** for the height and the clear view round, the one broad flat of her seen
  from every side (the foredeck hides behind the deckhouse from astern).
- **The director** in white at the roof's forward corner, against the buff roof and the sea, his
  megaphone (a big tin one) up while he shouts and while the camera turns.
- **The camera** black on a pale sailcloth spread under the tripod; the cameraman in shirtsleeves and a
  dark waistcoat, the white arm on the crank going round.
- **The striped awning** over the after deck, out of their way.
- **The smoke pots:** white drums with a red band on their rafts, each with a red flag on a staff, the
  smoke going up in thicker, bigger puffs.
- The crew and the camera are drawn a fifth over life size.

**The newsreel in ordinary play** (`src/newsreel_live.jo`).
- **When:** the film unit comes to the islands on a seeded day between 7 and 11, and every 12 days after.
  Each visit has two shoot mornings, 09:00–15:30.
- **The word:** four days before, a dated harbour bulletin (`film_wanted`) is filed at the Selene and at
  Porto Vecchio. It travels by the ordinary carriage and by people telling people. Papers print it
  ("Pilot Wanted for a Picture"), and townsfolk who carry it mention it.
- **The yacht:** she sails in from the east the day before and lies at the Selene's quay. Each shoot
  morning she goes out to her anchorage with the smoke pots, and after the visit she sails away.
- **Enzo:** he takes off from wherever he is moored (the dawn patrol's choice of clear water) and flies the
  circuit, waiting.
- **Joining:** a pilot who turns up low over the yacht is in the picture.
- **Greco:** he goes up from his own mooring if his aircraft is in.
- **Afterwards:** everyone flies home on the ordinary autopilot and is handed back to the living world.
  The fee is paid, a `RepKind.filmed` deed is recorded (with the patrol's outcome and the recorded film),
  and if the patrol went in, a `film_scare` dispatch goes out.
- **Saving:** refused while the unit is out.
- **Debug:** `AEGEAN_NEWSREEL_FIRST=<day>` moves the first visit.
- **Tests:** `tests/newsreel_live_test.jo`; `tools/newsreel_replay.jo` (the whole game, ordinary inputs).

**The picture at the Ancora** (`src/newsreel_screen.jo`).
- **When:** two evenings after a shoot, from 21:00 to 23:30.
- **The set-up:** a sheet on poles behind the bandstand and the projector on a small table among the
  tables. Both are put up in the afternoon and taken down the next morning, each only while the pilot is
  away from the hotel.
- **The picture:** made from what the camera recorded during the passes, sampled a quarter-second at a
  time. Enzo is held in the middle of the frame; the hero is where he really was; Greco shows when he was
  in the shot; and the smoke shows when it was lit. It is grainy, black and white and flickering, with a
  leader between showings.
- **The band:** plays over it.
- **The terrace:** remarks on the moments.
- **Papers:** announce it the day before and on the day.
- **Captures:** `AEGEAN_NEWSREEL_FILM_OUT=<file>` (a shoot's film written at its wrap),
  `AEGEAN_SCREENING_FILM=<file>` (shown now) and `AEGEAN_CAPTURE_SCREENING=1` (the camera on the
  terrace).

**The film company's card and the shoot morning (r4).**
- **The card:** on the harbour board it reads like the others: the fee, and when ("in 2 days, 9:00",
  "tomorrow 9:00", "today from 9:00"). It says so on the last morning. Taking it notes the job in the
  pilot's log.
- **Too early:** a pilot who arrives over the yacht before she is at her mark, or before Ricci is up, is
  waved off to circle ("Not yet!").
- **Smoke pots:** they go out only once she lies at her mark.
- **Ricci's paint:** his own paint comes back once he is home at his mooring.
- **Greco:** he judges the fight only while near enough to read a signal (2.2 km); his look and his doubt
  count from then.
- **Replay:** `tools/newsreel_replay.sh <dir> [rock]` (CI: `.github/workflows/newsreel-replay.yml`) plays
  a fresh game on ordinary inputs to the wrap. With `rock`, the wings are rocked at Greco until he
  understands.

**Finding it, the papers after, and the guests (r5).**
- **The word:** the bulletin names both mornings by weekday and where the Selene lies ("the hotel island
  between Porto Vecchio and Agios Nikolaos"); its subject is the Selene and the first morning's 09:00
  (`FarReport.subject_place`/`subject_minute`), so it holds good wherever and whenever it is read.
- **Told in passing:** anyone who has had the word mentions it as a lead (`LeadKind.film` in
  `src/leads.jo`): "They're making a picture off the Selene Thursday morning." Townsfolk's openings
  (`src/town_chat.jo`) say the morning too.
- **The papers after:** every shoot the pilot was in files a dispatch at the Selene by what it is
  remembered for (`newsreel_story_kind`): `film_scare` (the patrol in for real; "shot down" when Ricci
  went into the sea), `film_stolen` (Ricci looped instead of going down), `film_patrol` (Greco waved in)
  or `film_made`. Other harbours' papers print it under its own headline; the Selene's own paper tells it
  in its words (`rep_paper_pieces`); people open with it for a few days.
- **The guests:** on a screening evening Ricci flies over from the Selene in the afternoon by an ordinary
  living-world trip, stays in town, and flies home the next morning (`newsreel_guest_step`). He, and
  Greco when the patrol was in it, sit down to watch from 20:30 (`screening_guest` in
  `src/living_life.jo`) and say their own piece at their moments, by name (`screening_reaction_by`).
- **Ricci engaged:** on the shoot mornings, at home on the Selene, he tops up his tank for the morning and
  takes on nothing else until the unit is done (`newsreel_enzo_engaged`); he goes up from there.
- **The yacht in time:** she sails in in real time the day before; when a sleep or a long wait ashore
  outruns her passage she is at the quay by late evening, moved only with the pilot nowhere near.
- **Reachability:** `tools/wanderer.py --newcomer` hears it only in the game's words (a remark, a talk, the
  paper, the board card), goes out on the morning it heard of, looks for the yacht off the Selene and
  joins the shoot. The report counts who heard in time, reached the yacht, was in the picture and saw the
  wrap. It takes the shoot's day only from the call for a pilot, goes on the morning heard of or the next
  (once in the picture, not again), circles the Selene and the yacht clear of the hills, and logs its steps
  as `film_*` events. On CI: `gh workflow run wander-nightly.yml --ref <branch> -f newcomer=true -f days=14
  -f max_frames=700000` (a newcomer spends about 50,000 frames a day); `-f newsreel_first=3` brings the
  first shoot forward for a quick look.
- **Tests:** `tests/newsreel_word_test.jo`.

**No dead ends when Ricci cannot fly (r6).**
- **Fuelled by the company:** the evening before each shoot morning (or, failing that, its small hours)
  the company has Ricci's tank filled to 25 L wherever he is moored, the harbour's fuel bought for him
  with money from outside the islands, done only while the pilot himself is more than 120 m off
  (`newsreel_enzo_fuelled`). No hold on him.
- **Grounded:** a shoot morning whose villain is not up by ten is given up and the yacht comes in. A
  pilot who turns up while she is out is told "Our villain's grounded. Tomorrow, same time."
- **Put off:** both mornings lost, the company files `film_postponed` at the Selene and Porto Vecchio;
  the visit's mornings move NEWSREEL_POSTPONE (5) days on (`newsreel_postponed_to` in
  src/newsreel_calendar.jo) and the yacht waits at the quay. The papers ("The Picture Put Off"), talk,
  leads and the board card ("Put off: our villain was grounded.") follow the new day; again if lost again.
- **Tests:** `tests/newsreel_word_test.jo` (the put-off calendar, card and paper).

## The last wire

The morning after the shock at Kalamos (`src/last_wire.jo`; `build_wire` in src/scenarios.jo; the scene
in aegean.jo under "the last wire"). Ordinary play has it only when asked: the quake itself is in the
world's own time (`src/quake.jo`), set from the debug menu's Place page or by `AEGEAN_QUAKE=tonight`
(or `now`, or a number of minutes), and the morning after is this one, from wherever the pilot wakes.

- **Opening:** first light, 06:14, the Gull at rest off the pier. The town as `src/town_damage.jo` has it
  after QUAKE_HOUSES, dust over it, two dozen people asleep or sat by fires on the ground by the water
  (`src/square_night.jo`), the telegraph's pole down across the square and its wire slack. The schoolteacher, who keeps the post,
  wades out with the list of those who answered to their names.
- **The list** is one `wire_list` entry of the change ledger: `word` where it is (keeper, pilot, boat,
  sent), `lift` when it left there, `crew` how many had not answered then, `sent`/`pair`/`kept` when, where
  and by whom it was got to a working wire, `stage` who has been found since.
- **Taken:** to Leila at Porto Vecchio's dock, or whoever keeps the post at another harbour. **Not
  taken:** she keeps it by the pier's end and the caique sails with it at half past nine, ten hours' rumour
  ahead of it. **Taken and never delivered:** written out again after eight hours. No way strands it.
- **After:** the paper leads with it at every harbour but Kalamos (no word; what is said; the names, how
  they came, and a correction if the rumour had been printed), and people's small talk of the day, their
  home or their troubles answers from it. The miller comes down from his mill; the flier reads her own
  name in Porto Vecchio; the nurse at Agios Nikolaos asks for a passage over, an ordinary one.
- **Stopping** (`src/wire_asks.jo`): one at a time, and a good while apart, people come over and ask. Despina,
  for Yusuf, who is up at his mill (he comes down, and the list is one fuller; shouted at on foot, or flown
  over low). Evi's father, or Despina, for the nurse at Agios Nikolaos (an ordinary fare; she goes among the
  hurt). Yusuf, for a sack of grain from Porto Vecchio (an ordinary job; his mill turns, and by the evening
  there is bread). And old Anna at the fire asks nothing: sit down by it and she tells it, and keeps the place.
  Each is a `wire_ask` entry of the ledger, can be said no to, and is seen to by somebody in the end.
- **The day** (`src/square_day.jo`): the fires kept, the pot going round at noon and at dusk, the stones of a
  fallen house passed hand to hand to a stack, beds rolled, blankets out on a line, more tents, lanterns.
- **After that:** those sleeping out go home over four nights, and the fires are let go out; Radio
  Mandolinata is off the air until the fourth morning, when the pole is put up again. In the scenario
  itself the houses stay down; a quake in an ordinary game has them built again, below.
- **Tests:** `tests/quake_test.jo` (the quake in an ordinary game, saved all through it), `tests/last_wire_test.jo`, `tests/wire_asks_test.jo`, `tests/wire_start_test.jo`; `tools/wire_replay.sh` plays its five
  ways through to the paper (the Hand replay workflow); wanderers begun in it: `gh workflow run
  wander-nightly.yml --ref <branch> -f scenario=wire -f days=2 -f max_frames=60000`
  (`WANDER_WIRE=stay`: all of them say they are stopping).
- **Captures:** `AEGEAN_SCENARIO=wire AEGEAN_TITLE=0`, `AEGEAN_WIRE_VIEW="x y z tx ty tz [frame]"`,
  `AEGEAN_WIRE_HOUR=<minute>`, `AEGEAN_WIRE_ASKS="miller,nurse,bread,fire"` (already seen to),
  `AEGEAN_WIRE_TRACE=1`.

### The night of it

In an ordinary game, the night the quake comes (`src/quake.jo`, `src/town_shelter.jo` `quake_night_out`;
the scene in aegean.jo under "the night of the quake"). It comes whether or not the pilot is by.

- **Twenty to ten:** a small shock. The lamps swing and the town goes out to its square with its
  bedding for the night (their day says so; the beds are brought out where he isn't looking). Asleep
  in a spare room in Kalamos, his host wakes him and he goes out with them; a skip in Kalamos stops
  for it, and again a minute before the quake.
- **Twenty to two:** in Kalamos, eight seconds of shaking (the camera only; he can't be hurt), the
  lamps out, each house going down in its own dust and what is left of them put in under it
  (`QN_HOLD`). A while after, Miss Mavrou strikes a match, lights a lantern and calls the names; the
  fires are got going later. From the air or the water by it, its lights go out and the dust stands
  up in the dark. Ashore at another harbour, two seconds of trembling and the lamps swinging. Asleep
  elsewhere, or passing the hours, nothing.
- **Sound:** none yet. Where a rumble and crockery would go is `quake_sound`.
- **Tests:** `tests/quake_test.jo`; `tools/quake_night.sh` plays it from the spare room and the square,
  and at Porto Vecchio (`QN_AT=square|island|air`; `QN_SHOTS`, `QN_CLIP` for stills and a clip).

### Kalamos put up again

The weeks after the shock in an ordinary game (`src/rebuild.jo`; the meshes in `src/town_rebuild.jo`; the
scene in aegean.jo under "Kalamos put up again").

- **Days 3 to 5:** a line of hands clears the street; on the fourth morning the pole goes up, and the wire
  and Radio Mandolinata with it; those whose houses stand go home.
- **Days 5 to 18:** the houses, in REBUILDS' order, Despina's first for its oven. A house goes up by the
  minutes its crew are at it, in work hours and only while one of Kostas, Despina or Yusuf is in Kalamos;
  it is on the ledger, so it goes up the same watched, slept through or flown away from. The Vrettos
  brothers bring the timber in on days 5, 9 and 13, and the bell.
- **The bell** is hauled up the tower at ten on day 18, or the morning after the last house if that is later. Two
  evenings later, or on the next dry one, there is **supper in the square**; the register is called again at it, and there is now one
  name more on it, the pilot's. The morning after, the school plants **the garden** where Old Anna's house
  stood: she won't have it built again. Thirty-six plants, one for each name on that first list, and a
  lemon for Irene Mavrou, whom nobody tells.
- **Helping** (`src/wire_asks.jo`, after the first morning's asks): one at a time, people come over
  and ask. Irene, for the bag of letters to the post at Porto Vecchio (days 1–3); Maria or Despina,
  for the box of medicine put by there (1–4); Kostas, for the gap in the line of hands (1–4) and
  a box of nails from Paolo (6–12); Despina, for her cousin Farid, who tiles, to be fetched over
  (7–11), and Farid, his roofs done, for a lift home; any of a house's people, for a ladder held
  (5 on, in working hours). Each is an ordinary job on the board (his a day before anyone else's) or,
  the line and the ladder, his hands for a while; each can be said no to, and the caique, or other
  hands, see to it in the end (`help_minute`). Despina, too, for Omar, ten, to be flown to his aunt Aylin
  Yilmaz on Mikra till there's a roof again (days 1–3): a household's child carried as a passenger
  (`RIDER_CHILD`), met on Mikra's harbour by his aunt; on the morning caique if the pilot doesn't, and home
  with her on it once Kalamos stands again. What he saw to is spoken of for six days after
  (`help_talk`), and at the supper a place is kept for him. `tests/help_asks_test.jo`;
  `tools/quake_night.sh` `QN_AT=line` plays the line through.
- **Tests:** `tests/rebuild_test.jo`; `tools/rebuild_replay.sh` plays the three weeks with saves and loads
  all through (the Hand replay workflow; `REBUILD_FROM=<k>` starts part way).
- **Captures:** `AEGEAN_REBUILD="<day> <minute of the day>"` with `AEGEAN_WIRE_VIEW`.

## The new island

The fourth morning of the eruption off Thera Minor's south-west cliffs (`build_island` in
src/scenarios.jo; the eruption is in docs/world-geography.md, "An eruption building it"). Like the eruption
itself it is a debug-only piece for now: nothing in an ordinary game starts one.

- **Opening:** 08:15, aboard the Gull at a free berth in Kryfo Cove, facing out of the cove. The mail
  for Kalamos has been posted by someone at the cove and taken by the pilot (`errand_parcel`, then
  `take_job`); it is brought down to the berth and loaded in a few minutes, as any mail is. The steam
  lies behind the cove's cliff, so it is seen once in the air: the way east to Kalamos passes about
  two kilometres south of it. A prepared opening (`island-opening-v1`) is baked with the others.
- **Hearsay** (`src/eruption_words.jo`): on day four the cove's smugglers (it has no fishermen) and the
  islands' sailors and fishermen talk of the sea breaking where the chart says sixty metres, and of the steam.
- **The island:** a shoal with the swell breaking on it and steam off it. Two of the cove's own people lie a
  mile off on the cove's side in their caiques, watching: its smuggler who isn't posting the mail and its
  mechanic, out since 06:40 (`begin_watching` in src/living_boats.jo, the world's own working-boat trip
  sent there instead of to the grounds) and home a little after noon. Taxi or drift within 260 m of its shore while it steams and the
  pilot is told once that the water is warm and the caiques keep a mile off (again only after going
  700 m away). Nothing there hurts; nothing waits there.
- **No dead end:** the mail is delivered at Kalamos as any other, whether or not anyone goes near the
  island.
- **Tests:** `tests/island_situation_test.jo` (the opening the same every time, its invariants, the two
  watchers, the mail loaded and delivered with no call at the island), `tests/eruption_words_test.jo`.
- **Captures:** `AEGEAN_SCENARIO=island AEGEAN_TITLE=0`, with `AEGEAN_VIEW_AT="x y z tx ty tz [hour]"`
  for the free camera there once it has loaded (any scenario; its own hour kept), to see the caiques
  (near `-7189 -1151` and `-7646 -1911`); the eruption's own `AEGEAN_ERUPTION=<days>` with
  `AEGEAN_VIEW_AT` for the island from anywhere.

## The airship

The afternoon the Orenthian airship is due over the islands (`build_airship` in src/scenarios.jo; her
crossing and her night at Kalamos are in docs/AIR_LIFE.md). Debug-only, as she is.

- **Opening:** 13:45, aboard the Gull at a free berth in Porto Vecchio, the afternoon mail for Kalamos
  posted and taken; the waterfront's talk is all of her ("today"). Her crossing (the night version) is set
  so the squall takes her a little over two minutes on: she is out of sight to the east at first, in sight
  from the dock a little before it, and the way to Kalamos crosses her line, so whoever is up meets her
  lame and turning for Kalamos. A prepared opening (`airship-opening-v1`) is baked with the others.
- **No dead end:** the mail is ordinary; the part for her engine is an ordinary, refusable job, and a
  caique goes for it if nobody flies it; she goes on to Kalyrassa either way.
- **Tests:** `tests/airship_situation_test.jo`, `tests/airship_night_test.jo`, `tests/airship_words_test.jo`.
- **Captures:** `AEGEAN_SCENARIO=airship AEGEAN_TITLE=0`, with `AEGEAN_AIRSHIP_TRACE=1` for where she is.
