# World ambience

The cockpit engine still leads. World sounds come from nearby state and geometry, with no
recordings or downloaded audio. `src/ambience_synth.jo` makes 23 short instruments once at
startup. `src/ambience.jo` schedules and mixes them; `src/ambience_scene.jo` is the read-only
adapter to terrain, settlements, people, vessels and weather. No simulation or save schema
changes are required.

The pause menu's World → Sounds... button reveals controls for Bells, Harbour, Cafes, Music, Shore, Nature, Animals,
Ships and Weather separately, beside the existing Air/Cloth/Airframe switches. The expanded category rows replace
the money controls in that panel; click Sounds... again to return. This keeps the switches
within the existing panel height on short screens. These have the
same session-only lifetime as the existing sound switches. Pausing stops active ambience and
musician tails and drops delayed events; resuming does not replay missed bells or thunder.
A clock rewind, load jump or large listener teleport also discards queued ambience.

| Source | Authority and conditions |
|---|---|
| Hour bells / service peals | Registry church/hill-church landmarks and original towns' visible chapel anchors. Nearest audible church strikes 1–12 on the hour; at 09:00 on Sundays/feasts a short three-pitch service peal replaces the hour count. No startup backlog. |
| Harbour voices / ropes / rigging | Awake, non-travelling, non-carried people physically near the quay. The voices are a recorded bed (`src/ambience_beds.jo`; `docs/CREDITS.md`), streamed: a few people's talk (village bed) for one to three nearby, crossfading into a busy quay's (harbour bed) between four and fourteen; squares and markets the same in the day and evening. Wind drives single rope/fender creaks and halyard slaps at uneven moments, more often in a stronger wind. Hull hammering (a few blows at a time, then a pause) also requires an arrived, working mechanic nearby. |
| Cafe voices / clinks | Actual cafe landmarks/core life venues, nearby awake bodies, 17:00–23:00: a room's recorded talk and glasses (bar bed) indoors, the village bed on an open terrace. No settlement population multiplier. |
| Rivers | The nearest bank of a river (a canal at a third of the level), louder for a wider river, heard to some 160 m: a recorded river bed. |
| Birdsong | Trees and fields about the listener by day, not in rain or strong wind: one phrase at a time from each tree's own singer at uneven moments, four synthesized birds (a trill, a warble, chips, a whistled phrase). |
| Musicians | Existing arrived performers and notes; square performances get four quiet early reflections baked into the note. Occlusion softens the note and its reflections. The tune is the theme every fourth phrase and variations on it between (`life_phrase_note`). |
| Beaches / cliffs | A nearby zero crossing of the canonical height field, classified by the same slope criterion as the terrain beach material. A steady wash, and over it single waves (beach) or surges (cliff), each its own size, at uneven intervals that shorten as the wind rises; sources stay at the coast. |
| Wind / insects / owl | Actual resident tree-stand bounds, plane-tree landmarks, olive ecology and the shared `grass_cover` query. Summer afternoon sun/low rain favours cicadas; dry, calm nights favour crickets and occasional owls. |
| Dogs / goats / donkeys | Stable ambient habitat locations: inhabited quays, elevated farm/hill/hamlet sites, and occupied farms during daylight. These are ambient off-screen fauna, not new saved animal actors or livestock counts. Rain suppresses goats; calls are sparse deterministic events at uneven moments, each a take of its own with a little pitch spread. |
| Ships | Vessel pose, kind, status and speed control the motor. The public boat idles at the steps. Sailboats luff in the apparent wind. Steam whistles sound on observed departures and arrivals. |
| Boarding | At the passenger steps the skipper gives one pull on the bell beside the wheel as the plank goes out. Listen for the clapper on the backswing. This falls under Bells. The plank landing and sliding back sound at both ends of the crossing under Harbour. A tow, rescue or return to the home berth has no boarding call. |
| Rain / thunder | Saved spatial weather. Drops excite nearby roofs, the open sea and the airframe differently. The nearest bright stretch of each flash sets the direction and delay of the peal. Sound travels at 343 m/s on shore and at the aircraft's 3.3× speed scale in flight. The crack blends into the diffuse roll between 1.8 and 8.1 km in the air. Gulls linger on their perches and call less often in driving rain, but still scatter at a disturbance. Pauses, waits and changes of save clear pending peals. |

No ambience repeats on a beat. Single events (hammering, creaks, slaps, waves, animals, birds)
come at uneven moments from `ambience_due`: time is cut into cells of the event's mean
period and each cell holds one event at its own hashed moment. Each event plays one of a few
takes with a little pitch spread. Beds that loop run 3.3-7 s with random, not periodic, swells;
short textures (cicadas, rain) stay level; crickets and a ship's engine beat by nature.
`tests/ambience.jo` checks all of this. The bank keeps most instruments at half the rate and the
muffled copies at a quarter (`ambience_rate_step`, `AMBIENCE_SOFT_STEP`), about 39 MB in all.

The game builds the bank over its first frames. `ambience_build_step` allows
3 ms each frame. A take, its level and seam, and the half-rate and muffled
copies can all be built in pieces. The shore and quay get priority in
`AMBIENCE_BUILD_ORDER`. Recorded beds stream from the first frame.
`tests/ambience.jo` compares sliced and uninterrupted renders.
`tools/ambience_slices.jo` times each piece on a benchmark host.

There is no animal simulation, air-temperature field or seasonal climate in main. Habitat and
fixed-summer solar time are explicit proxies for animal presence and daytime heat. Civil dates
below do not silently change that climate. Crowd murmurs come from the recorded beds in `src/ambience_beds.jo`.
The game does not give each voice in a crowd its own lines.

## Calendar shared with daily life

The checked main has Sunday routines (`day_index(minute) % 7 == 6`) but no feast notion.
`src/calendar.jo` therefore has no sound or world dependencies. Day zero is **Monday, 3 June
1929**, matching the existing weekly clock. `calendar_date(day)` returns year/month/day/weekday;
`calendar_feast(date)` returns a name or none; `calendar_service_day(day)` combines Sunday and
feasts. Gregorian leap years and backwards dates are supported.

The initial common summer list is 24 June (Nativity of Saint John), 29 June (Saints Peter and
Paul), and 15 August (Dormition / Assumption). This is a deliberately small common observance
set, not a complete regional liturgical calendar. **Daily-life routines do not yet read these
feasts.** Their owner can import this module instead of adding a second calendar. The sound
adapter passes the existing saved `day_index`, whose epoch is 09:30 on day zero.

## Bounds and integration

- State selection runs twice a second; geometry is cached until 64 m movement or registry growth.
  Registry lookup uses spatial bins and at most eight nearby districts. Grass/shore probes and
  occlusion samples are fixed small grids. Population positions are gathered once per scan.
- Six loop sources maximum, at most one per instrument; each has direct and 850 Hz softened
  voices. Up to eight one-shots play at once and 32 events can wait. Music adds at most three notes.
  Old loops fade before their slots are reused. No per-frame synthesis or convolution.
- All sources use positional `play_at` / `move_sound`. Distance reduces loudness; terrain and
  building footprints reduce gain and favour softened audio. This is inexpensive approximate
  obstruction, not a ray-traced indoor acoustics model.
- Loop amplitudes share a gain budget of 0.055 aboard / 0.65 ashore; hits share 0.035 / 0.42.
  A nearby peal gets a larger share during its first seconds, tapering back to an equal
  share during the tail. Both shore and cockpit thunder take their level from the first
  three seconds so the crack leaves room for an audible roll.
  Instruments have a 0.45 peak bound. Musicians use 0.012 per note aboard. A conservative
  file-based comparison of maximum ambient layers against idle engine audio is in the lab.
- The complete direct/soft instrument bank is 38,741,760 PCM bytes (about 36.9 MiB); notes and
  early-reflection copies are additional. Sound arrays are shared between emitter voices.
  No WAV or sample assets add to the download. `SLOPPY_NO_AUDIO=1` skips live sound-bank startup.
- `Ambience(active=true, playback=false)` allows state/queue evaluation without device calls.
  `build_ambience(render_only=true)` builds the bank with playback disabled. The offline lab
  never calls play. Tests that exercise mixer handles require `SLOPPY_NO_AUDIO=1` explicitly.

## Reproduce

Use the repository's pinned Sloppy 0.29.2, a scratch save directory, one process at a time and
`SLOPPY_THREADS=1`. No window or speaker output is needed:

```sh
env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_THREADS=1 \
  SLOPPY_SAVE_DIR="$HOME/dev/tmp/aegean-skies/sound/save" sloppy test tests/ambience.jo

env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_THREADS=1 \
  AMBIENCE_SAMPLES="$HOME/dev/tmp/aegean-skies/sound/samples" \
  sloppy --release tools/ambiencelab.jo
```

Create the sample directory first. The lab writes individual instruments, contextual quay/night/
storm mixes, dry/reflected musician phrases, a softened quay and idle-engine comparisons. The
storm fixture has a flash at t=1 and a source 1,029 m away; thunder begins at t=4.
To hear the game's own mix at a start, a screenshot run writes it offline to a WAV file
(`AEGEAN_AUDIO_SECONDS`, default 30, sets its length; a fresh save directory gives the normal
new-game start on the Porto Vecchio jetty):

```sh
env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_THREADS=1 SLOPPY_SAVE_DIR=<empty dir> \
  AEGEAN_AUDIO_CAPTURE=<out.wav> AEGEAN_AUDIO_SECONDS=40 SLOPPY_SCREENSHOT=<out.png> \
  SLOPPY_FRAMES=2405 sloppy --release aegean.jo
```

For a clean picture and synchronous stereo, add `AEGEAN_CAPTURE_CLEAN=1`,
`AEGEAN_FRAMES_ONLY=1` and `AEGEAN_FRAMES="<existing dir> 1 2400 2"` to the
same run with `SLOPPY_FIXED_STEP=1`. This writes 1,200 pictures at 30 fps
while the mixer still records all 2,400 steps at 60 Hz. When the first
picture comes later, trim the WAV by the skipped time.

`tools/ambience_cost.jo` is a silent adapter workload through a generated capital. Only enable
`AMBIENCE_TIMING=1` on the quiet laptop under the shared benchmark lock; use instruction counts
on the desktop. See `~/dev/tmp/aegean-skies/sound/report.md` for measured checks and limitations.

## Animal calls

`src/animal_calls.jo` shapes the vibration and air of each call through three
resonances. One bird keeps its approximate pitch. Two colonies in earshot
avoid repeating the same call back to back, and a gull's longer laughing
phrase has a nine-second gap. This memory belongs to the listener. Off-screen
animals beyond hearing and muted calls leave it alone.

In `src/grove_sound.jo` a bird keeps a phrase shape while it changes
its pitch and pace. Cicadas overlap during the heat of the day. At night
a cricket's short runs of wing strokes leave room for a fainter reply.

## Harbour

In `src/harbour_sound.jo`, a blow starts several vibrations, some of which
ring into the next blow. Small differences between the frequencies in a cast
bell cause a slow beat as it fades. The quay has a shorter, harder sound as
iron hits wood. A mooring line slips as it takes up strain, and a loose sail
rolls, fills and cracks as the wind catches its edge. A launch has a firing
stroke, an exhaust pulse and the clank of the return stroke. A steamer vents
steam before the whistle chambers sound.

## Water

Breaking surf, the wake under a float, the spring and falling spray use the
same water model in `src/water_sound.jo`. The moving body of water, the lip of
a wave and the spray each rise and fall in their own time. Trapped air rings
at a range of pitches. The rock face takes a single heavy blow while a second
lip of foam overtakes the first on the beach.

## The pilot and the people nearby

Boots land when the supporting foot changes in the walking animation. Each
landing needs some travel, so pushing against a wall, coming back into view
or advancing the clock cannot set off a row of steps. A boot on a plank
excites the boards under it. The same heel and sole make a short tap on the
quay and shift loose grains on earth. In grass a softer tread follows the
first brush of stems against cloth, with a second rustle as the stems lift.
The choice follows the same ground cover that grows the meadow, even when
the walker is out of view. The game uses the positions of the
people walking around each other or crossing to a waiting aircraft. Up to
five neighbouring footfalls can sound alongside the pilot within 14 metres.
The **Footsteps** switch under **Sounds** isolates the change.

When a passing pilot picks you up, the climb into the second seat brings
the engine, exhaust, wind, rain and float wash of that aircraft with it.
The outside motor fades back in on the last slow taxi. The listener moves
with the aircraft, so only relative motion gives another pilot's engine
its passing shift in pitch. The low pass in the sample tool also includes
the reflected sound off the water.

When a taxi ends at a mooring, the last few turns have their own sound.
The gaps between compression strokes open up and the valve gear rattles
as the blades come to rest. The propeller eases back on the same beat.
Aircraft already at rest stay quiet when you arrive or load a save.

## Comparing sound effects

With an existing output folder, run `AV_SAMPLES=/path/to/folder SLOPPY_NO_AUDIO=1 sloppy --release tools/av_samples.jo`.
The tool writes the four propeller, exhaust, exterior and shutdown voices, rain, wind, two
thunder distances and the synthesized shore instruments. Listen to the four
`-run.wav` files to hear each motor under load. They use the actual cockpit
mixer, including the different response times of the propeller and exhaust.
In a worn motor a missed stroke briefly cuts the exhaust. Listen for the
propeller slowing and recovering through the gap, especially under power.
For the same takeoff with and without wear, use `AEGEAN_CAPTURE_TAKEOFF=worn`
or `AEGEAN_CAPTURE_TAKEOFF=1` on a fresh save with `AEGEAN_MISS_TRACE=1`.
`flyby.wav` follows a passing Gull and the sound reflected off the sea.
Add `AV_EFFECTS=1` to save the individual water, airframe, combat and town
sounds alongside those takes, including four `boot-` takes per surface.
For a longer flight with cloth, wire, airframe and water, run
`FLIGHT_AUDIO_DIR=/path/to/folder SLOPPY_NO_AUDIO=1 sloppy --release tools/flight_polish_audio.jo`.

The 15-second departure uses the game mixer at 60 Hz.
It starts at idle, opens the throttle, builds rain and gusts, plays a close strike at eight
seconds and eases back on the throttle. The control inputs and strike are scripted for
repeatability. This is an isolated mixer scene without music, traffic or world ambience.
