Run `sloppy --release tools/bake.jo` to prepare the terrain, settlement registry, canal layout and
other startup assets. Then run `AEGEAN_TITLE=1 sloppy --release tools/bake_far_opening.jo` to
prepare the title's far economy and the starting worlds for Situations.

The Situations bakes use the game's stock speed scale. On selection the game checks the current
speed scale and airframe table, the seed world, the terrain and route data, and Sloppy's build ID
of the full imported source tree. Missing or out-of-date bakes use the normal scenario builder.
The game still places the aircraft and other scenario fixtures at runtime.

CI makes these assets before building. Generated assets stay out of git.
