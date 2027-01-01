# Owned cargo and carrying

A job reserves goods that already exist. Its quantity is split into loads of at most 25 kg,
with stable cargo IDs, beneficial owners, original source IDs and source quantities recorded
at posting. Opening stock, named production and actual arriving imports are the only sources
of goods. Dispatches reserve existing correspondence; a completed import produces its receipt
before offering a report job. Posting and claiming never issue goods.

`World.cargo` describes the physical load. The existing market, personal, aircraft, salvage,
lost-property and boat inventories remain accounting projections, partitioned by these lots.
Custody can stay with an origin store while a porter carries its reserved load; it changes
when the load is actually stowed. Likewise, aircraft custody persists during collection until
the receiver signs. This keeps capacity, reservations, ledger totals and title separate from
physical position without counting the same goods twice. A consignee can sign at the aircraft
and continue walking home with the same crate. A hired collector completes the walk to the
agreed destination first. The conversation, notebook, dockside handover and delivery event
all use the same consignee. A named drop holder takes precedence over the default beneficiary
or market owner. Returned loads go to their original sender.

The board and sender conversation offer sender-arranged carrying, a sender-paid licensed
porter, or player fetching. Local errands explicitly need no aircraft. Porters are named
residents with a secondary dock trade, not temporary spawned people. Selection checks their
actual location, injuries, other duties, existing carriage and affordability. Each portable
load has a funded fee (40 cents plus 2 cents/kg) reserved from its payer, paid exactly once at
handover, or refunded if cancelled. An explicit porter request waits if nobody can be hired.
Player fetching earns a funded bonus of up to 80 cents and a small relationship improvement.
At the destination the pilot can arrange collection in conversation or on the quay. The receiver names a porter if busy. The pilot can also carry the lot to the delivery address before anyone starts fetching it.

On foot, F picks up a permitted load in reach. With full hands, walking is 1 m/s and boarding
is disabled. F at the aircraft's actual quay loading point stows it; elsewhere F puts it down
at the player's saved position. At a delivery marker it hands over the load. Purchased player
stock waits at the warehouse and follows these same controls. Personal goods have to return
to their market's handover spot before sale. Cargo aboard is inside the hold; cargo on the quay
and in a person's arms is drawn from saved records. One visible warehouse stack may represent
several restocking lots of the same owner and good. The old anonymous goods decorations and
scene-only Pending crates are removed; lamp posts, bollards and empty architectural fixtures
remain scenery.

At the counter, pick a line, adjust the number of loads with − and +, then choose Buy or
Sell. On a keyboard use Up and Down for goods, Left and Right for loads, and B or S to
trade. Tab switches the marked button and Enter presses it. A controller uses the D-pad,
the bumpers and A. The two-page book on a short screen has arrows for further goods.

Stock excludes reservations. Yours counts unpromised loads at this warehouse. Buying
doesn't require space aboard, since the purchase stays ashore until carried. Prices on
the rows are for one load each way. The buttons show the whole order with duty rounded
once, as on the receipt. A queued order lapses if the price changes before it settles.

The geometry adapter reads the actual Town quays, houses, moorings and boats. Boat deliveries
use a walkable handover point next to an actual moored boat and draw the received goods aboard
that boat. A foot delivery between same-island settlements updates the person's settlement
without moving their parked aircraft. Working fishers' production stays aboard their saved
workboat while at sea. Existing wholesale production, imports and NPC trading remain abstract
economic transactions; promised deliveries and player purchases use physical handling.

Near the observer, the one saved carriage action leases its person to the scene. Navigation
runs on a new leg using the player's `walk_step` sea, slope, quay and building collisions; frame
steps only follow that path. Far away, the same action advances by distance and walking speed.
Scene folding preserves the current pose, route, carried identity and tick, with no catch-up
or second movement owner. A blocked scene route cannot finish abstractly by leaving view.
Aircraft absence and full holds wait and retry; cancellation drops the actual load, refunds
unused porter escrow and preserves its owner. Terminal loaded cargo requires a real return
handover. Theft and ditching affect cargo actually aboard; a crate in dockside hands stays
there. A player wreck records the actual cargo left aboard, including stowed loads still
in origin custody, before the scene's rescue or tow. Salvage preserves each client's title
and source, with the loss retained historically. A job with no surviving load closes and
refunds its unpaid reward. A partial delivery pays only for the surviving share.

Decisions, worker selection, economic rules and world ticks run per game minute (4 seconds at normal speed).
The existing 60 Hz scene clock advances walking and aircraft physics. The notebook's live
entries name the worker, cargo location or blockage; it is a projection, not another scheduler.

Some jobs are errands of the islands (`src/errands.jo`, glossary "Errands of the islands"): the
mail bag, the morning papers, ice, sponges and the nurse, posted by the one whose work it is at
its hour as ordinary sealed or passenger jobs, with `cause.beneficiary` naming who meets the
aircraft, so the dock handover above applies unchanged. `World.errands` keeps what each is.

At five, the printer seals Porto Vecchio's local lead story and that morning's legal market
prices into the bundle. The island keeps publishing its own news. Copies there include the
Porto sheet only after the receiver signs, even if someone has already bought the local paper.
It gives the time of printing and the time and name on the receipt. An unsigned or lost
bundle never reaches the tables.

The receiver reads it at handover. A visitor can read it at the café, and the pilot at the
café or a paper stand. A reader can mention one quotation in conversation. It keeps the
press time when passed on, can inform a pilot's choice of a return cargo, and never promises
stock or a sale at that price. The sheets come off the tables at midnight. The usual rules
for remembered prices still apply. See [the delivery tests](../tests/errands_test.jo) and
[the tests of what readers learn](../tests/courier_test.jo).

The Agios nurse takes one packet (50 of a box's 1000 units) when she boards for
a sick child. It has to come from unpromised medicine she owns at the clinic.
The visit keeps the lot and the production source separately. If a pilot flew
the medicine in, she can remember using that particular delivery on her rounds.
Promising a flight, cancelling before boarding or missing the notice spends
nothing. See [house calls](../tests/house_call_test.jo).

## Accessors and save contract

- `living_portage.cargo_status(world, job)` gives the current named handling/waiting line.
- `World.cargo[id]` gives owner, source, job, contents, custody and physical location.
- `cargo_view.cargo_position(world, lot)` resolves people/aircraft/boat references for rendering.
- `World.people[id].name/pose/carrying/carriage` identifies the real carrier and load.
- `World.carriage[id]` gives task phase, walking path, payer, fee, escrow and blockage.
- `cargo_pick_up`, `cargo_person_pose` and `cargo_put_down` are the shared player hand commands.
- `request_handover` checks the selected lot, receiver and berth and returns the assigned carrier.
  Repeating a request preserves a fetch or carry already in progress.
- `configure_cargo_scene` adapts geometry; `step_cargo_scene` uses the shared fixed clock;
  `fold_living_scene_for_save` also folds carriage before writing a save.

Cargo schema 1 is saved with the world. Canonical serialization orders all cargo/provenance,
index, task, boat and local-tender maps. Validation checks stock partitions, sources, custody
indexes, IDs, people, locations and tasks. Pre-cargo headers/worlds are explicitly rejected
with a migration message. Reads and writes preserve both old slots; there is no silent new
game or conversion that issues extra goods.

## Verification driver

Run `sloppy check aegean.jo` and `sloppy test tests` with isolated `SLOPPY_SAVE_DIR`. On this
machine always unset DISPLAY/WAYLAND_DISPLAY and set SLOPPY_NO_AUDIO=1. The two existing scalar
wear/part-health failures in `living_scene_flight.jo` are independent of cargo.

`tools/cargolab.jo` is a deterministic scene acceptance driver. It agrees to Porto's existing
medicine job, walks the load with an actual funded resident, stows it, flies the existing
physics/autopilot, commits a real arrival and waits for collection/payment. `CARGO_PLAYER=1`
also walks the player to the load, picks up/drops/restores/stows it and completes a local boat
errand before the same flight. Physics and the world both advance at 60 Hz; batching steps
only reduces rendered frames. `CARGO_CAPTURE=quay|porter|player|collection` freezes a real stage
for `SLOPPY_SCREENSHOT=... SLOPPY_FRAMES=...`. Without capture it quits after asserting success.

The opening grain shipment now occupies its actual unloading berth, with Marta waiting;
patrol starts at the buoy. The dated pirate manifest includes handling time. These authored
opening conditions replace assumptions that unloading could complete remotely at a buoy.
Tests that formerly expected instant load/payment now wait for the physical receipt; the
occupied-berth fixture explicitly fills the desired docks.

Art is deliberately plain. Large crowds do not yet avoid each other's bodies, obstructed
routes need player intervention or cancellation, and real combat remains a separate task.
