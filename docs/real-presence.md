# Real presence: what changes only when nobody is looking

Nothing in the world should appear, vanish or jump into place without someone in the world doing it. A change is drawn as it happens, by whoever does it, whether the pilot is watching or not. A "camera gate" is code that waits for the pilot to look away (or be far off) before it changes what is there, or that puts someone or something in place at once. A distant level of detail is fine beyond a stated range, as long as the far state matches what someone would have done.

This is the sweep of the ordinary game: no quake. The quake's own gates are in the quake plan (`~/dev/tmp/aegean-skies/quake-plan/PLAN.md`, "Remaining camera gates").

The list is ranked by how likely a player is to see each one in their first hours. Status is **fixed**, **open**, or **LOD**: a distant level of detail, acceptable as it stands.

## Fixed

1. **Townsfolk going in for the night** (src/townsfolk.jo `update_folk`, the hide branches).
   - Was: once someone was home for the night (asleep or resting at home or in a shelter), they vanished where they stood the moment they were out of sight. If watched, they walked off away from the camera and vanished once out of it. Seen every evening in every town.
   - Now: within 300 m of the view (`FOLK_DOOR_NEAR`), they walk on from their place in the street to the front door of the nearest house (`folk_door`) and are hidden there, watched or not. Farther off, they go in at once.
2. **Townsfolk coming out in the morning** (src/townsfolk.jo `update_folk`, the emerge branches).
   - Was: anyone coming out of doors in view started from a point 18–42 m off along the street, out of sight, and walked in (`_entry_out_of_sight`).
   - Now: whoever went in at a door (`Folk.indoors`) comes out of the same door and walks to where their day takes them.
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

## Open

7. **The hotel's terrace and room** (src/bar_room.jo `room_step`).
   - The whole company (patrons, band, waiter's places) moves between terrace and room in one frame whenever the camera is more than 70 m from the hotel.
   - Easily seen from the harbour when rain comes on or the evening comes in.
   - Wants: each to get up and walk in through a door (src/bar_room.jo `room_way_in` already has the doors), with the room's places taken as they arrive.
8. **The crowd in towns built from the registry** (src/ambient_crowd.jo `ambient_step_presence`).
   - These towns have no houses with doors in reach of `_amb_site_door`, so their crowd keeps the old in-view walk-off and the out-of-sight appearing and vanishing.
   - Wants: a door from the district's own houses.
9. **Full-quay buoys** (aegean.jo `refresh_buoys`, `buoy_watched`).
   - A buoy is put out only where the pilot isn't looking.
   - Wants: the harbour launch taking one out and dropping it.
10. **Townsfolk first coming on the scene** (src/townsfolk.jo `sync_folk_person`, the `_entry_out_of_sight` starts).
    - Someone who arrives in a town without a boat or aircraft that was seen (a far person coming into detail, a world move) starts at an out-of-sight street point and walks in.
    - Wants: their way in (a road, a door, the quay).
11. **The tender transfer's skipper** (aegean.jo `tender_xfer_step`).
    - At the ladder, idle, the transfer (and the skipper drawn there) is dropped once the ladder is off-screen or 400 m off.
    - Wants: the skipper going below, or rowing off.
12. **Townsfolk after a time skip** (src/townsfolk.jo, hidden with a jump over 16 m).
    - Shown again at an out-of-sight point near where the world has them.
    - After a skip the world has moved on, so this is close to acceptable. A door or a way in would be better.

## LOD (acceptable)

13. **Townsfolk far off** (src/townsfolk.jo, the `plausible_offscreen` jump). Put where the world has them only with both ends more than 1.6 km from the view, after being unseen for as long as the walk would take.
14. **NPC aircraft departures far off** (src/boat_boarding.jo `update_air_boarders`). The pilot starts already seated when more than 650 m off.
15. **Coasters out at sea** (src/far_transport_scene.jo, `FAR_SCENE_REACH` 12 km). A hull is taken on inside 12 km, beyond what the haze shows.
16. **Cats far off** (src/cats.jo). Out of sight and far, they keep to their spot as the world remembers it.
17. **The lighthouse keeper** (aegean.jo keeper, src/sea_marks.jo). Set as the hour has it when a game begins or time is skipped; watched, he walks it.
