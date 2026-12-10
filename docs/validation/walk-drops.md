# Walks the path search offers and a walker refuses

`tests/walk_drop_test.jo` (survey: `WALK_DROP_SURVEY=1`, about 4 minutes). At each authored
harbour, from each thing a player is walked to (the board, the paper stand, the quay beside each
berth, the quays' roots and ends, the stairs' feet and heads, the four houses nearest the
waterfront) to each other one, the pilot's tap path (walked at 1.7 and 4.2 m/s) and a
townsperson's path (1.2 m/s) are walked frame by frame at 60 Hz, as the game walks a route. A walk
is refused when the walker gets no nearer for 2.2 s, short of the path's end.
The hotel, the coffee house and other seats are only in the whole game and are not in the survey.

## The edge rule (fixed)

A step was judged by the ground at a probe's two ends (a probe is at most 15 cm). Where an edge's
foot slopes away from it, a long probe lands higher than a short one, so the drop was smaller to
the path search (13 cm probes) than to the pilot (3 cm a frame). Mikra's quay is 1.20 m; at its
foot below the paper stand the ground is 0.38 m, rising away: 0.82 m to the pilot (refused),
0.78 m to the search (allowed). He was walked to the lip and stopped there, again at each try.

Now, where the ground changes by more than 0.25 m within a probe, the step is judged across the
edge: the ground every 2 cm, the largest rise or fall between neighbours, against the same 0.8 m
for everyone. The path search allows itself 0.77 m, so the small difference where the samples fall
along an edge never makes it offer a step a walker refuses. The 0.8 m limit itself is unchanged.

The same stride accident had let two baked island roads climb onto far ports' quays 0.82 m above
them (tests/access_connections_test.jo, segment 110): a long probe started higher up the road and
saw 0.79 m. The drop off those quays' ramp abutments was already exempt from the guard; the rise
back onto them now is too, up to 1.0 m (WALK_RAMP_RISE), outside the legacy harbours only.

With townsfolk walking a little differently, the shared dice roll differently: in the evening
replay someone at the Gull now asks for a ride at dawn, so the tape turns them down (Escape) and
walks on 12 frames longer (tools/evening_replay_part2.input).

## Survey, 2144 walks offered

| | old edge rule | new edge rule |
| --- | ---: | ---: |
| walker turns for the next point 0.45 m short (as the game) | 665 refused | 547 refused |
| walker reaches each point (6 cm) | 190 refused | 119 refused |

What stopped the walker after the change (0.45 m / 6 cm): "drop" or "rise" (the next step's ground
jump) 205 / 34, "drift" (no nearer, nothing blocking the step: sliding along a wall or round a
corner) 323 / 82, "blocked" or "wall" 19 / 3.

Still to do:
- Corner cutting: a walker turns for the next point 0.45 m short of it and walks straight from
  where it is, not along the leg the search checked; along a quay's edge that line runs off the
  edge (most of the gap between the two rows above). Fix in the followers (the pilot's foot goal in
  aegean.jo, the townsfolk's walkers): turn early only when the leg from where one stands is clear.
- Drift: legs pass the search's check when each 0.7 m piece ends within 15 cm of its aim (a wall
  may push that far), and a walker pushed the same way at another stride ends up on a different
  line.
