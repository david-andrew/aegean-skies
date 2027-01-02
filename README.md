# Aegean Skies

*A living-world aviation adventure in a sunlit, interwar Aegean.*

An open-world seaplane sandbox written in [Sloppy](https://github.com/david-andrew/sloppy-lang),
growing out of its Sky Barons example. Take off from a harbor, fly between islands, land in a cove,
taxi to a dock, get out and walk into town. The people of the archipelago go about their own lives:
trade, fish, smuggle, race, and fight, and the stories come from what they do.

**Play it in the browser:** https://david-andrew.github.io/aegean-skies/ (built from `main` on
every push).

To change the time of day, pause with **P** and open **World**. If that tab is hidden,
enable **Advanced settings** in **Settings**. Drag the sky time to preview the light
and use the arrows for individual minutes. **Set sky time** keeps that light as you
play, with the sun moving at the normal rate. **Use clock** returns it to local time.
The cockpit clock, work and travel keep their own schedule. To advance them too,
choose **Wait until** while ashore or moored and confirm the interval. An earlier
hour means tomorrow.

To learn the night sky, open **P → Settings → Accessibility → Constellations at night**.
Choose **Lines and names** to find the figures, **Lines** to practise recognising
them or **Off** for the unaided sky. A small ring marks Polaris in the named view.
The horizon directly below it is north. You can also take a seat on a
public bench, press **L** to study the sky and **H** to let an hour pass.

For the night in an outlying port, ask someone for directions to the inn.
Follow the blue **INN** sign and click the door, or press **F** at the step.
A room costs six phoinikes. Pick the bed to sleep, or try the chair and
window first. You can leave and return with the same key until eleven
the next morning. The Hotel Ancora and the inland baths have their own rates.

## Running it

```sh
sloppy --release tools/bake.jo                     # once: bake the original islands and compact world data
sloppy aegean.jo                                   # play
AEGEAN_TITLE=1 SLOPPY_SOFTWARE=1 SLOPPY_NO_AUDIO=1 sloppy --release tools/bake_far_opening.jo
sloppy build aegean.jo --target wasm --release --wasm-file -o site/index.html
python3 tools/stage_web_assets.py site             # prepare the soundtrack and situations, then serve over HTTP
```

The world spans 500 × 400 km around the original archipelago. Open the chart
with **M** and use **Tab** to switch between a single sheet and all the maps
you own. Click or tap a spot on a sheet to pencil in a cross. The margin gives
the compass bearing and distance from your current position, even after you
close the chart and come back. Tap the cross again or choose **Clear** to erase it.
Beyond the six home ports, coasters carry goods, orders and news between the
settlements of Kalyra, Orenthia and the islands. See [how the ports trade](docs/living-logistics.md).
`AEGEAN_WORLD=0` disables the expanded geography for comparisons.

The game derives the original 14 m render surface from its existing 8 m source at
startup. This saves a second terrain download without changing any source heights
or geometry. New land uses a bounded tile cache; a teleport initially shows coarse
terrain while nearby tiles fill in. `tools/bake_world.jo` rebuilds only the compact
world field after editing its authored regions. See
[the design and measurements](docs/world-renderer-design.md) and
[the geography controls and shared terrain pipeline](docs/world-geography.md).

Headless checks (no windows or audio):

```sh
env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_THREADS=1 sloppy test tests/geography_test.jo
env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_THREADS=1 sloppy --release tools/terrain_check.jo
# Use a path under ~/dev/tmp for SLOPPY_SCREENSHOT; never omit it for render checks.
env -u DISPLAY -u WAYLAND_DISPLAY SLOPPY_NO_AUDIO=1 SLOPPY_THREADS=1 SLOPPY_FRAMES=720 SLOPPY_SCREENSHOT="$HOME/dev/tmp/world-check.png" sloppy --release tools/world_flight.jo
```

## Layout

| file | what it holds |
| --- | --- |
| `aegean.jo` | the game: the loop, input, camera, what is drawn |
| `src/world.jo` | original islands and shared source/contact height queries |
| `src/geography.jo`, `src/world_terrain.jo` | authored mainland/islands, seeded detail, bounded quadtree renderer |
| `src/look.jo` | the light at each hour, and the shading every shader shares |
| `src/sky.jo`, `src/sea.jo`, `src/terrain.jo`, `src/clouds.jo` | the shaders and meshes of the world |

`src/erosion.jo` is a port of Rune Skovbo Johansen's Advanced Terrain Erosion Filter and Phacelle
noise, under the Mozilla Public License 2.0 (as stated in that file); the rest is the project's own.

See [docs/ART.md](docs/ART.md) for the art direction.
