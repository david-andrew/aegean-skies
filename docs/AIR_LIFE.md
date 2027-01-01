# Living air traffic and capital meetings

`traffic.jo` still projects the living world's aircraft and trips. The new `air_pilot.jo`
layer supplies flight intentions to the existing autopilot: a wind-aligned water run,
terrain-aware waypoints, predictable right-of-way, loose echelon following, occasional
wing greetings, offshore coast following and one inspection circle around an actual ship.
Occupation/traits select the style: couriers keep a high, economical route; racers fly
lower and faster; pirates stay low. Social manoeuvres are disabled during final approach.
An occupied berth is still resolved by the world's reservation/holding logic.

Pilots operate the controls; they never assign an airborne attitude or position. NPC
approach procedures reduce flare power at accelerated travel speeds, finish a clear-water
flare beyond the nominal point, and brake the water run before turning toward a dock; waypoint
flying limits each heading step so racers stay upright at the pylons. The shared autopilot and
player flight equations remain intact. (The chaotic-stalls trial's rate feedback, climb handoff
and approach-entry leg were retired 2026-11-15 with the trial.)

## In the second seat

When a pilot answers your distress call, you swim to the float on the near
side. The crossing and climb run automatically. Once aboard, hold **Q**
or **E** to look over a wing. You can also drag with the right mouse
button, use the right stick or turn the view on the touchscreen. Zoom
with the wheel or a pinch. **F** skips the flight or the wait for a
berth. Either way, you can speak to your pilot on the quay.

The swimmer and the quay crew use the same footholds on each model.
The camera keeps the float in sight, then eases back astern. In flight
it follows the carrier's pose after the traffic update. The passenger
sits in the aircraft's frame, banking and pitching with the pilot.

## Capital clubs

`air_events.jo` owns the *flight schedule*, not a second population or fleet. It uses the
living world's `register_far_aircraft`, `fill_far_tank` and berth APIs. Each capital can
purchase one Swift and one Falco, promote two real cohort pilots, consume yard parts and
pay for finite fuel. Each new aircraft purchase is limited to 5% of the household purse.
Registration keys are permanent; wrecks, missing stock and insufficient money do not
produce free replacements. A practice sortie is scheduled at 10:00 on ordinary days.

The shared capital feast calendar schedules an over-water six-gate, two-lap race at 17:00,
followed by a display at 19:00, ending at 21:00. Club pilots begin departure at 15:00.
Courses are checked against terrain; an unsafe venue is omitted and unsafe weather
cancels the event. Race heights are separated, arrivals are queued, and a 22-litre reserve
can end a display early. The course speed is limited to 140 m/s before each type's race
pace factor, independently of the debug travel-speed multiplier. Scoring uses swept
forward crossings, height, width, gate order and completed circuits. Discontinuities are
rejected. Finished times survive subsequent accidents; unfinished entrants become DNF.

The quay audience represents a bounded sample of the calendar's existing unnamed
residents (24 on low quality, 48 otherwise). Named people remain with the living scene.
No entry fee, prize, reward, new inventory or race-specific HUD is added.

## UI integration

The application holds one `AirEvents` value named `air_events` and updates it after the
world's clock/traffic update. Public entry points:

- `nearby_air_meets(events, position) -> AirMeet[]`: meetings/results within 15 km.
- `enter_player_air_meet(events, world, meet_id) -> AirEntryResult`: guarded admission,
  with `accepted` and a human-readable `reason`. Requires the player's actual aircraft,
  at least 10 litres, hull/engine health >= 700/1000, proximity and registration still open.
- `withdraw_air_meet(events, meet_id, craft_id) -> bool`: mark an unfinished entry DNF.
- `air_standings(meet) -> AirEntry[]`: finishes, then progress, then DNF; stable ID ties.
- `snapshot_air_events(events, world) -> str`: save-boundary snapshot, including flight
  integrators in each club aircraft's opaque scene extension. Save this returned string
  **alongside** the world. Restore with `from_text[AirEvents]` before resuming updates.
  The game currently has no live world-save command to wire this to. Race state must not
  be reconstructed from aircraft poses alone.

UI needed: a harbor/notebook meeting listing and entry/withdraw buttons; start countdown;
next-gate direction/height and lap counter; finish/DNF standings and cancellation reason.
Use `AirMeet.id` (not its array index). `race_tick`, `display_tick`, `end_tick`,
`AirEntry.started_tick` and `finished_tick` use world simulation ticks: **60 ticks per real
second, 120 ticks per world minute**. Gate zero starts timing and closes each full lap.
`AirEntry.gate` is the next required gate. `missed` means the pilot needs to rejoin behind
that gate. Positions/forward vectors, half-width, floor and ceiling are in `AirGate`.
Player controls are never taken over; entering does not teleport, refuel or repair them.

## Rendering and budgets

`air_view.jo` replaces full ordinary aircraft meshes beyond 1.8 km with one instanced
silhouette batch, visible to 12 km. Distant dots, view-dependent sun glints, forward-facing
dusk approach lights and short exhaust histories provide recognition cues. Exhaust is
bounded at 256/768 ribbon segments; water-run spray at 160/480 particles. Combat-owned
models keep their existing renderer. Club bodies join the existing engine audio, wakes,
shadows and aircraft rendering through a combined *render-only* traffic projection.
They are never inserted into the core harbor/trip-indexed adapter.

`tools/airlab.jo` is an explicit synthetic visual/performance fixture; it is not game data.
Use `AIR_SCENE=traffic|dusk|meet|quay`, `AIR_BASELINE=1` for the old far-model rendering, and
`AIR_CPU=3600` for the eight-aircraft control/physics workload. Run timings only on the
quiet laptop under its bench lock. The implementation report records measured results.

## The Orenthian airship (debug-only for now)

Orenthia's airship flies a goodwill and mail crossing from her shed behind Orenthessa to Kalyrassa
aerodrome, over the islands on the way (`src/airship.jo`; the plan is in the scratch notes). Nothing
in an ordinary game sets her crossing yet: she is brought in from the debug menu's Place page ("The
Orenthian airship": due in 3 h, over us in a minute, moored, put off by the war, none;
`AEGEAN_CAPTURE_PANEL=place-airship` shows the row) or by
`AEGEAN_AIRSHIP` (`due [hours]`, `over [seconds]`, `arrived`, `put_off`, `none`, or the minutes since
she was let up; `AEGEAN_AIRSHIP` also traces her every ten seconds).

- **The ledger** holds one `airship` entry: the tick she is let up (`moves`), the day's wind she drifts
  in (`fx`, `fz`) and how it stands (`word`: due, put_off, flying, arrived). If Orenthia and Kalyra are
  at war when she is to go, she stays in her shed and is put off.
- **Her flight** is a simple airship's, the float model of Sky Barons: she turns at most 0.03 rad/s
  toward where she is going, eases her speed (92 m/s as the world draws speeds: 100 km/h at the speed
  scale of 3.3) and climb (±4 m/s) toward what she wants, keeps 520 m over the sea and 320 m over any
  ground ahead, drifts in the wind, and slows and comes down to her lines over the last 9 km. The whole
  crossing is stepped once a second from the entry alone, about 52 minutes of play (some thirteen hours
  of the world's day), so where she is at any tick is read off one track: the same through a skip, a
  save and a load (`tests/airship_test.jo`).
- **Her look** (`src/airship_look.jo`): a rigid airship as they were built about 1929, from the era's
  shape and parts and none of any real ship's. A cigar 230 by 35 m, the nose blunt and the tail drawn
  fine; a hull of 24 flat panels round, as the frame held the cover, with the main rings faint through
  it every 15 m; cruciform fins with rudders and elevators, Orenthia's stripes on her rudders and her
  roundel on her fins; the control car under the bow, windowed round its front; four engine cars on
  struts, pushers, their discs drawn as aircraft's are (`queue_prop_disc`); her roundel and her name,
  ALCYONE (a working title), on the bow: tall block capitals of one solid stroke, as a sign-painter of
  the period would letter a hull, built from straight strokes and arcs (`airship_letter`). The dope is lit as the towns'
  plaster is (a neutral fill in shade, so she reads silver all round, not blue underneath) and her
  lower panels are painted a little lighter. Her car's and engine cars' windows light after dark; her
  navigation lamps (red port, green starboard, white at the stern) are three times an aircraft's.
  About 4,200 triangles near; beyond 2.5 km a 530-triangle mesh, a bright sliver at 3 km
  (`AEGEAN_AIRSHIP_LOOK=far` shows it at any distance). `tests/airship_look_test.jo`.
- **Her shadow** is a stamp in the cloud shadow map (`cloud_shadow_bodies`, an ellipse at her height),
  so it falls where the clouds' do and as softly (35-73 m texels), and nothing is added to the sea's or
  the ground's shaders. The map's spare channel holds her underside's height, so it falls only below
  her and not on her own belly.
- **Sound:** none yet. `airship_drone` in aegean.jo is how loud her four engines would be where the
  camera is (0 to 1); nothing plays it until a drone is approved.
- **Where she comes down** for the night (a later slice): Kalamos's upper fields, about (-1200, -80),
  76 m up and 1.1 km south of the village, some 14 m of relief over 250 by 60 m running east and
  west. The ground behind Porto Vecchio's harbour rises 20 to 80 m over the same span.
- **Hearsay** (`src/airship_words.jo`), each in its own time and only where her crossing is set: the
  Courier announces her four to seven and a half days before she flies; in the last two and a half days
  the wireless gives it every other bulletin and about half the islands' people talk of it; on the day,
  while she is on her way, they talk of waiting for her, and those out of doors near her stop and look
  up at her as she goes over (the eclipse's way of looking up); once she is over the islands, for four
  days, they talk of having seen her, and the Courier reports it for two. If the two countries are at
  war when she was to go, the Courier, the wireless and the talk say she is put off, for three days.
  `tests/airship_words_test.jo`.
- **The night at Kalamos** (`what` "night"; src/airship.jo "the night down", src/airship_night.jo), behind
  the same switches (`AEGEAN_AIRSHIP=squall|coming_down|moored [seconds]`; the Place page's second row).
  A squall some two kilometres short of the islands carries away her starboard after propeller (its
  disc stops). She turns for
  Kalamos, comes in over its square low enough to drop a weighted bag where it falls, and holds over
  the upper fields at 110 m. One of the village comes out, fetches the bag, carries it to the square
  and reads it out; then the village's people come out of their doors (48 of them, drawn as one crowd
  in the place's own dress, the way the big towns' unnamed people are) and walk up through the square
  to her lines, a lantern in every third pair of hands after dark: each throws a pool of warm light on
  the grass and the hands near it, her car's windows light the ground under her, and a touch of moonlight
  on her cover keeps her a pale shape over the dark field (glows as the quake's lantern is drawn). When two in three have a line she is
  walked down onto them, turned to lie east and west along the field, her keel 8 m over the highest
  ground under her, and lies there the night. When the message is read her engineer's want goes to
  Porto Vecchio, and the part is posted there as an ordinary, refusable job (`ErrandKind.part`, a
  magneto in a crate, Porto Vecchio to Kalamos: the core harbours' jobs want someone at a core harbour
  to post them, and Kalyrassa has nobody the world knows by name); any of the island's couriers may
  take it as with any job. At seven the morning after, if it has come she is let up at half past seven;
  if not, the job is called off and its crate goes into the keeping of a Porto Vecchio fisherman aboard his
  caique (as soon as one is home from the morning's fishing), who lands it at Kalamos; it is carried up
  to her, and she is let up the morning after her engineer has it (with no boat in two days her crew make
  do on three engines). All of it runs in the world's minute rules (src/living_sim.jo), so a skip and play
  come out the same. Let up, she flies back onto
  her own cached track, lined up on it, and takes it up where she would have been, the little she
  misses it by closed over a minute, on to Kalyrassa. Every stage, the bag, the fetcher and each hand's
  walk are pure functions of the entry (`till`: when she is let up, 0 until the morning decides it;
  `job`; `sent`: the caique's trip) and the clock, so a save, a load or a skip finds them where they
  were. Cost: the 48 hands and their lines add about 0.6 ms on the laptop's GPU and 0.4 ms of CPU on the
  phone, which holds its 30 fps. `tests/airship_night_test.jo`.
- **After her night:** while she lies on the fields the islands talk of her down at Kalamos; for four days
  after she is let up, of the village holding her all night (and, if the pilot flew her the part, of
  that); the Courier has "The Airship's Night at Kalamos" for two days from the morning after.
- **The wanderers** report `WANDER_AIRSHIP` at the end of a run (her stage, the part's job and who carried
  it, the caique's trip, anyone of the world's own left on the upper fields), and `tools/wanderer.py`
  fails a run of four days or more in which she has not reached Kalyrassa or anyone is left there.
