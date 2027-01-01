# Art direction

Aegean Skies aims for the painted, sunlit Mediterranean of 1920s-30s adventure films: a low-poly
world whose light and color do the work. Everything here is drawn by our own shaders (no
tone-mapping from the engine), so the palette below is what reaches the screen.

## The sea

- Open water is a **luminous teal-blue** low over it: deep cobalt only straight down in deep water,
  brightening toward the horizon where it takes the sky's color. Seen from height (above about
  60 m, fully by 700 m) the deep water darkens toward **navy**, so islands, wakes and spray read
  against it; the shallows, the fine marks, glints and crests keep their look. (The Tweaks page's
  "Brighter ocean" keeps the teal at any height.)
- Over sand it turns **turquoise**, glowing from within, and at the shore it is clear enough to
  see the white sand and rocks through it.
- The surface carries **short painted dashes**: pale streaks along the swell, scattered and
  drifting, rather than realistic ripples. Far off it lies flat and calm.
- The sun's glitter is a small, hard sparkle; foam is a lace at the shoreline and a white
  wake behind a hull.
- In a sheltered port the ripples carry the shapes and colours of the waterfront.
  At dusk the shutters and windows leave broken strokes below each house.
  Rain, speed and a climb above the basin let the ordinary sea take over.

Follow a breaker onto the sand. The leading edge keeps its white crest.
Holes open behind it and leave the seabed visible through the water.
The bubbles use the same two moving scales on sand and sea. As they
become too small to see they merge into the broad shape of the wave.

Harbour reflections use the visible scene and its depth. A hull outside
the picture or hidden by a quay cannot appear in the water. The reflected
view fades at the edge of the picture and under steep angles. The open sea,
including the fine marks on a low pass, keeps its own shader.
Use `AEGEAN_HARBOUR_REFLECTION=0` for a comparison.

## The sky and its clouds

- Clear cerulean overhead, a pale luminous band along the horizon.
- **Cumulus are huge** and heaped: crisp cream-white sunlit tops, **slate blue-grey shaded
  sides** with a clear painted edge between the two, flat darker bases. Towering ones near
  islands, scattered small ones over open sea, flat stratus sheets at times.
- Sunset: gold and amber light. While the sun is on the water: a deep orange band low on its
  side, rose round the horizon, a dusky violet-blue sky overhead, a deep blue-violet sea; the
  disc graded pale gold to red as it sinks, flattened and wavering where it meets the water;
  clouds lit from below, gold bases and edges, rose-violet shade. The glow outlasts the sun: for over an hour after sunset an amber band stays low on the sun's side above
  near-black land and sea (silhouettes), then a teal blue hour, then night. Dawn mirrors it.
- At night a high full moon picks out the shoulders of the clouds in
  silver blue. When the moon sets, or passes into eclipse, the sky
  supplies a much softer light from overhead. Shafts of rain and
  cloud banks keep the same direction of light as the cumulus.

The tops of the clouds take their light from the sky before a rain deck
dims the view below it. Keep that colour with the frame's light. A view
in the title sequence or a change of hour in the sky controls may show
a different time of day from the weather simulation. The direction of
moonlight never sets off the sunset palette or daylight brushwork.

## The islands

- **White-grey limestone** with strong horizontal **strata** and overhangs; cliffs fall straight
  to the sea on some islands, and hidden coves have small white beaches.
- Above the cliffs, **dry ochre/straw summer grass**, grey-green maquis patches and darker pine
  stands. Slope, elevation and geographic aspect distinguish exposed dry slopes from cooler
  wooded folds; pale limestone appears in broad outcrops, not thin bright erosion scars. Dark
  **cypresses** stand up like brush strokes around villas and churches.
- Villages: whitewashed and ochre houses, **terracotta roofs**, stone quays, small boats.
- A small hotel on its own islet, with a dock, cypresses and a garden: the kind of place
  pilots gather in the evening.

## Aircraft

- Bright, saturated liveries (red, cream, navy, olive) with flags and numbers; seaplanes with
  floats or flying-boat hulls, propellers that blur, a white wake on takeoff.
- The sky is often busy: other pilots on their errands, formations, the odd pirate.

## Light

- A soft two-tone (cel-like) light: lit and shaded sides with a narrow soft edge. Whitewash
  stays **warm cream in sun and a pale, near-neutral grey in shade**, warmed by the bounce from the
  sunlit ground (more so in the evening), with broad neutral ambient fill.
  Richer cool shadows belong to foliage/cloud masses, not a blue dye over every wall.
- Distance fades to a pale blue haze, warm gold in the evening. Far land fades in layers: each
  farther ridge a clear step paler and bluer, the valleys holding the air; never a pale flat
  cut-out.

- Around a landing, the sun casts the profiles of roofs, shutters, awnings,
  harbour fittings and trees in the square onto the surfaces beneath them.
  Follow the length of a lamp's shadow over the quay and down onto the sea.
  The blue in the shade weakens under cloud and at the ends of the day.
- At walking distance, a person's shadow follows each footfall and the
  load in their arms. Follow a porter from the sun into the shade of a
  building. Where the two shadows meet, the stone keeps one shade.

The town uses a local depth map looking along the sunlight. It stays aligned
with the stones as the pilot moves, widening in flight and fading out by
520 m above sea level. The low and phone settings trade reach on foot for
definition at the pilot's feet. Software rendering, the experimental speed
stretch and views without the cloud composite keep the painted shading.
Use `AEGEAN_TOWN_SHADOW=0` for a direct comparison.

The people and cargo use a smaller map of their current poses. It shares
the direction of light and the final colour pass with the buildings. That
lets the pilot move every frame while most of the street stays cached.
Both maps store depth alone. Only a surface facing the sun can lose
direct light. Look along a shaded quay wall at noon to check that
its own coping leaves no repeated teeth in the stone.

At dusk, follow the lanterns along the quay. Each lamp comes on at its
own hour and throws a warm pool onto the stones, the pilot and whatever
is being carried past. The red pierhead signal and the keeper's light
follow their charted colours and timing. A town blackout leaves those
navigation lights alone. A fallen house loses its windows until rebuilt.

The near lights come from the glass in the standing meshes. They use
the visible surface and its slope, with no extra shadow map for each
lamp. An intervening wall can therefore admit some light. From the air
the harbour glows and long streaks on the water take over. Use
`AEGEAN_STREET_LIGHT=0` to compare without the local light on objects
and paving. Software rendering keeps only the luminous glass and glows.
