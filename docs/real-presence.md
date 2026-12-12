# Real presence: what changes only when nobody is looking

Nothing in the world should appear, vanish or jump into place without someone in the world doing it. A change is drawn as it happens, by whoever does it, whether the pilot is watching or not. A "camera gate" is code that waits for the pilot to look away (or be far off) before it changes what is there, or that puts someone or something in place at once. A distant level of detail is fine beyond a stated range, as long as the far state matches what someone would have done.

This is the sweep of the ordinary game: no quake. The quake's own gates are in the quake plan (`~/dev/tmp/aegean-skies/quake-plan/PLAN.md`, "Remaining camera gates").

The list is ranked by how likely a player is to see each one in their first hours. Status is **fixed**, **open**, or **LOD**: a distant level of detail, acceptable as it stands.

## Fixed

1. **Townsfolk going in for the night** (src/townsfolk.jo `update_folk`, the hide branches).
   - Was: once someone was home for the night (asleep or resting at home or in a shelter), they vanished where they stood the moment they were out of sight. If watched, they walked off away from the camera and vanished once out of it. Seen every evening in every town.
   - Now: within 300 m of the view (`FOLK_DOOR_NEAR`), they walk on from their place in the street to the front door of their own house (`house_door`), else the nearest (`folk_door`), and are hidden there, watched or not. Farther off, they go in at once.
   - Their own house: each "legacy:<place>:scene:home:<k>" venue is laid out from house k (src/life_scene.jo), and each person's home venue is always the same one (src/living_life_seed.jo `choose_life_venue`, by their id among the venues sorted by key). So the house is fixed by the saved world already and nothing new is saved. Children go in at the door of the grown-up who has them.
2. **Townsfolk coming out in the morning** (src/townsfolk.jo `update_folk`, the emerge branches).
   - Was: anyone coming out of doors in view started from a point 18–42 m off along the street, out of sight, and walked in (`_entry_out_of_sight`).
   - Now: whoever went in at a door (`Folk.indoors`) comes out of the same door and walks to where their day takes them. A bicycle follows the rider’s visible position and heading, including a departure after sleep when the simulation’s street position can be well away from the house.
3. **The crowd in the original towns** (src/ambient_crowd.jo `ambient_step_presence`).
   - Was: as the hours changed, people appeared in place or vanished in place whenever their spot was out of view. Those walking off vanished as soon as they left the view.
   - Now: within 260 m (`AMB_DOOR_NEAR`) they come out of, and go in at, the door of the nearest house (`_amb_site_door`), watched or not.
4. **Children going home, or to school** (src/life_view.jo `update_life_children`).
   - Was: a child was hidden the moment they reached the spot in the street for their home or school, in plain view, and reappeared there.
   - Now: they walk to the nearest house's door and are hidden there, and come out of it again.
5. **The band's evening clothes** (src/townsfolk.jo, the `f.evening` swap).
   - Was: a player could change clothes in the street if more than 80 m from the view.
   - Now: they change only out of sight, indoors or on the stand, or across a jump in time.
6. **A rescued passenger walking off** (aegean.jo, the rescued rider's walk; src/rescued_rider.jo `rider_step`).
   - Was: walking inland from the quay, they were taken out of the world once off-screen or 120 m off, or after a set time even while watched.
   - Now: once ashore they're handed to their own townsfolk figure where they stand, and go on about their day.

7. **The hotel's terrace and room** (src/bar_room.jo `room_step`, aegean.jo `rain_move_step`).
   - Was: the whole company moved between terrace and room in one frame whenever the camera was over 70 m off (visible from the harbour), and only walked in when nearer. Going back out was always the one-frame swap.
   - Now: within 450 m (`HOTEL_SEEN`) they walk in through the room's doors, a few at a time, with the band carrying their instruments. When the rain stops they walk back out the same way. Farther than that, in or out at once.
8. **The crowd in towns built from the registry** (src/ambient_crowd.jo `_amb_site_door`). Their districts' house sites near the view now give doors, where the close kit hangs them, so the crowd goes in and out there as in the original towns.
9. **Full-quay buoys** (aegean.jo `refresh_buoys`, `buoy_run_step`).
   - Was: put out only where the pilot wasn't looking.
   - Now: the harbour's launch takes one out from its steps with the buoy aboard, lays it, and comes back, watched or not. Until then the quay hand says to come round again.
10. **The tender's boat at the ladder** (aegean.jo `tender_xfer_step`, `tender_boat_model`).
    - Was: dropped once the ladder was off-screen or 400 m off.
    - Now: the skipper goes below on his own feet, and 25 s later the boat that brought him is hoisted in on its falls over 8 s, watched or not.

11. **Registry residents going home** (`src/townsfolk.jo`, `src/town_sites.jo`). Their saved home key names a settlement and parcel seed. The last few steps use the fitted door on that parcel, even before the drawing of the district is ready. If it is missing, they try a nearby house in that settlement.
12. **The hotel's pianos** (`aegean.jo`, `src/band_stage.jo`). Each stand has its own upright. The unused one keeps its keys and closed lid while the players move between the room and the terrace.
13. **Shelter in a storm** (`src/townsfolk.jo`). If the street route to the public shelter is blocked, look for a house within 30 m with a clear walk from where the person stands. They walk to that door and come out there when the weather clears. This leaves the public shelter journey blocked in the simulation. Someone without a clear walk remains outside and tries again every two seconds.
14. **Stallholders walking into place** (`src/ambient_crowd.jo`). In a district laid out in view after startup, people walk in. Those with a fixed spot now walk the last metre too. Looking directly at the seller still selects them when the ray just clips a passer-by’s bounding box (`src/world_actions.jo`).

## Open

- **First appearance and return after a time skip** (`src/townsfolk.jo`). Residents emerging in sight use a door within 8 m if the walk from it is clear. People who slept indoors leave by their own door. Travellers without a witnessed arrival, and locals without a usable door, can still start from an out-of-sight street point. They need an actual route into town.
- **Strollers rejoining their path** (`src/ambient_crowd.jo`). Their moving target can get ahead of them, so the last 0.9 m of this transition still needs work.

## LOD (acceptable)

15. **Townsfolk far off** (src/townsfolk.jo, the `plausible_offscreen` jump). Put where the world has them only with both ends more than 1.6 km from the view, after being unseen for as long as the walk would take.
16. **NPC aircraft departures far off** (src/boat_boarding.jo `update_air_boarders`). The pilot starts already seated when more than 650 m off.
17. **Coasters out at sea** (src/far_transport_scene.jo, `FAR_SCENE_REACH` 12 km). A hull is taken on inside 12 km, beyond what the haze shows.
18. **Cats far off** (src/cats.jo). Out of sight and far, they keep to their spot as the world remembers it.
19. **The lighthouse keeper** (aegean.jo keeper, src/sea_marks.jo). Set as the hour has it when a game begins or time is skipped; watched, he walks it.
20. **The hotel beyond 450 m.** In or out at once (above).
