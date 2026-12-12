# Tuning the Aegean geography

The original ten islands remain defined by `ISLANDS` in `src/world.jo`. Their coordinates, profiles, erosion bake and canonical vertices are unchanged. Near coasts, contact and rendering now add sub-source refinement to their triangles; see [coast-refinement.md](coast-refinement.md). New geography lives outside the protected ±20 km square. Coordinates are metres at query boundaries; the authored region/range/group controls in `src/geography.jo` are kilometres, with x east and z south.

## Authored controls and seeded variation

- `LAND_REGIONS`: nine major outlines. Their vertices define the large gulfs, headlands, channels, peninsula fingers and large islands. Kilometre-scale noise refines the signed-distance coast before the 896 m macro bake; a smaller three-octave perturbation adds coves at query time. Narrow channels must leave room for those perturbations.
- `MOUNTAIN_CHAINS`: region, endpoints, width and peak envelope for 33 range segments. Noise bends the spines; overlapping segments form several ranges instead of a single stripe. Only mainland envelopes approach 2,950 m; the largest southern island is near 2,400 m.
- `LAND_BASINS`: 12 region-specific river/basin corridors with width and terminal floor. They lower the existing relief, with warped coordinates and varying width/floor. They are a procedural drainage approximation, not a hydraulic simulation.
- `PRINCIPAL_ISLANDS`: a dozen larger drowned summits placed before the random tail. The existing archipelago sits inside the central group and retains its own protected water space.
- `ISLAND_GROUPS`: six elliptical arc/corridor controls: centre, radii, angular interval, scatter and orientation. One random candidate in three goes to the central plateau; the remainder rotates through all five other corridors. A test requires every group to receive islands.
- Remaining radii follow a truncated Pareto proposal with exponent 0.95, minimum 100 m and maximum 8 km. Minor axes are 30–70% of major axes; orientations follow their group with bounded variation. Candidates overlapping the legacy reserve, mainlands or other islands are rejected. Consequently the accepted distribution is not an unmodified analytic power law; inspect the measured bins when tuning.
- Large candidates use moderate peak envelopes; many small ones are low rocks/islets. Small islands select the existing `.cliffs`, `.hills`, `.rock` or `.cay` profiles from their size/height class. No new island material style is introduced.

The final v4 seed 7319 produces 660 accepted principal/seeded islands. Major-radius bins are 475 below 300 m, 147 from 300 m to 1 km, 15 from 1–2 km, 13 from 2–5 km and 10 at least 5 km. The six groups contain 269, 72, 65, 93, 91 and 70 islands. These are generated counts, not a list of real named Greek islands.

## Shared ground and vegetation rules

`src/landforms.jo` contains the original island coastline and height-profile arithmetic, extracted into public functions. Small islands use it directly. Mainland coasts blend the same hill and cliff profiles according to signed-distance curvature: concave sheltered bays favour hills/beaches; convex exposed headlands favour cliffs. The original slope/elevation shader then selects limestone, sand or vegetation. Coast curvature, depth and region outlines remain available for future harbor-site searches; this change places no harbors or towns.

The 8 m authoritative source includes erosion height and ridge data. Computing the original filter per query was too expensive, so the bake creates a 98,304-byte periodic directional basis using that same filter: original 1,000 m units, 0.13 scale, 0.2 strength, three resolved octaves, eight slope directions, 64² samples at 8 m. Runtime blends neighbouring directions, shifts phase by seed and fades amplitude off flats/beaches. This approximation uses a moderate reference slope and neutral ridge/valley fade; it does not reproduce the complete five-octave, locally oriented legacy bake. The 512 m repeat is a known tuning limit. Original island erosion remains unchanged.

The source is quantized, interpolated on 8 m cells and projected onto the same 14 m canonical triangles used by rendering/contact queries. A bounded render-thread memo accelerates repeated samples; physics and parallel chart queries are pure and do not depend on cache order. The macro interior gradient shortcut is checked against the finite-difference footprint.

New terrain supplies the original shader's 5 m normal footprint, fbm/noise tint and erosion-ridge channel instead of a constant ridge value. The only new elevation policy fades vegetation from 900–1,800 m into the existing bare limestone material. The old islands never reach that range. There is no snow, new palette or new lighting model. On new land, existing limestone bands are filtered by their screen-pixel footprint to prevent distant aliasing; resolved nearby bands retain their original values and unresolved ones approach their mathematical means. The original-island shader specializes the same function with these extensions disabled, preserving its shading and cost.

`src/world_groves.jo` streams the existing pine/bush meshes, grove ecology thresholds, shade/scale variation, instancing shader, wind and aerial perspective. The shared ecology helper preserves the original islands' random draw order. New candidate cells use independent deterministic seeds on the original 26 m grid. No houses means no house-adjacent cypresses. Above the original islands' height range, the same 900–1,800 m vegetation fade is used.

Grove residency is capped at 64 reusable buffer sets; one new grove is prepared per update. Only fully published canonical near tiles within 700 m receive trees. This is intentionally a shorter tree range than the original whole-island grove draw distance, to bound cost over a continent. Far forest representation remains the shared ground material. The original island groves and their draw range are unchanged.

## Rebuild and check

Bump `GEOGRAPHY_VERSION` when changing generator behavior, not only authored data. Run `sloppy --release tools/bake_world.jo` to regenerate the ignored `assets/world.bin`, including the erosion basis. It contains the validated macro field plus basis, not a country-wide fine terrain bake. The full bake command remains `tools/bake.jo`.

Relevant checks are `tests/geography_test.jo`, `tests/world_detail_test.jo`, `tools/terrain_check.jo`, `tools/world_cache_check.jo`, `tools/world_depth_check.jo`, and the 720-frame `tools/world_flight.jo`. Use the headless/silent environment in the README. `tools/geography_stats.jo` reports sampled region area/peaks and the native/wasm fingerprint. The game's `AEGEAN_WORLD_CHECK=1` prints the same fingerprint in either backend.

The whole-world chart omits subpixel erosion at its roughly 780 m horizontal pixel spacing; its coastline/profile geometry uses the same source. The local chart remains unchanged. The sea's exact near-water queries retain authoritative source heights, while wholly dry/deep cells can skip erosion. Neither the sea material nor the sky/cloud implementation is changed.

## Land risen from the sea

`src/risen_land.jo` holds stamps on the old islands' ground: for now one dome of bare black rock,
off Thera Minor's south-west cliffs, as high as the world's ledger has it (`new_land`,
docs/game-saves.md). It is pure, and the only place its shape is worked out:

- `canonical_height` and `height` (`src/world.jo`) take the higher of the ground as it was and the
  stamp, so walking, flight contact, boats' soundings, swell and sea paths all have it. Every memo
  of those asks `risen_revision`, or is told (`src/surface_corners.jo`, `src/sea.jo` swell_depth).
- `src/risen_ground.jo` puts the same 14 m corners in the island's height and material textures,
  the bare rock's mark in its fields map (read by `ground_surface` in `src/terrain.jo`), the new
  depths in the sea's depth map, and the patches' bounds: only the samples it can reach, in the
  frame it changes. What was there is kept and put back to the byte.
- `src/risen_boats.jo` has any sea lane it lies across found again, from where its boat is.

No bake, `terrain_key` or settlement layout knows of it, and with none of it every height is bit
for bit what it was (`tests/risen_land_test.jo`). What is drawn is what is stood on, read back
from the textures at every sample and between (`tests/risen_land_draw_test.py`); and so it is the
moment a saved game is loaded (`tests/risen_land_save_test.py`).

A stamp must stay within its island's drawn samples as deep as 28 m (below that the sea is opaque),
and clear of land: `RISEN_REACH` round its middle must be sea, for the fields map keeps no copy of
what its mark would cover. Two must not overlap.

### An eruption building it

`src/eruption.jo` gives an eruption's state for its age in days, a pure function: the sea stained and
warm over it for a day and a half; a shoal by day four, the swell breaking on it; a black back awash
among clouds of steam by day six; then an island growing for a week to 40 m, its steam thinning for
weeks after. `src/eruption_view.jo` draws what is not ground, over the world as the wakes are and never
in the sea's program: the stained sea (a translucent sheet, milky green over the vent and rust as it
drifts downwind, with pumice rafts made out only near, and a low haze of steam over it that is what
shows of it from a boat), and the steam (painted puffs from the top, its hot shore, or the water over
it), lit from below by the hot rock after dark: the vent, the cracks hotter toward it, and the two places
its lava runs into the sea (`eruption_entry`); the rest of its shore is dark. Puffs that fill much of the
view are drawn as half as many, larger and denser, and each puff's lighting and haze is worked out at its
corners: on the laptop's GPU that took the steam at its thickest from 5 ms to about 1.5. The ground shader's rock
takes one more uniform for the glow of its cracks (`GroundParams.risen_glow`); no texture is added.

How it is heard of (`src/eruption_words.jo`): the first day or two the fishermen of Mikra and Kryfo Cove's
smugglers (it has no fishermen), who were out there, talk of the water gone milky and warm; from day three to six the sailors and fishermen
of the sea breaking over it and the steam; once it is an island, anyone, and the Courier leads with it at
every harbour (days 6 to 9, and again on days 13 to 16) and the wireless's bulletin gives it (days 6 to 12). Each only in
its own stage, and nothing in a world without one (`tests/eruption_words_test.jo`). Near it on the water
the pilot is told once of the hot water. The situation "The new island" (docs/SCENARIOS.md) opens on its
fourth morning.
