# Beach rescue survey

## Baseline at c20399df

Seed 12345, 80 accepted points, nearest launch berth. For each beach the degree probe checks every possible lattice predecessor inside the router’s 2.2-cell goal radius at 7 m spacing across all three hull tracks. It checks from the goal outwards, so floating-point boundary ties may differ from the forward validator. All ten zero-degree cases use the 1,500 m grid. A berth-to-goal shortcut is separate from the lattice.

| Sample | X | Z | Target water | Clear 300 m grid approaches |
|---:|---:|---:|---|---:|
| 1 | 8164 | -35536 | ocean | 1 |
| 16 | -115487 | -146763 | river | 1 |
| 21 | -30541 | 82595 | ocean | 0 |
| 44 | -93863 | -151869 | river | 1 |
| 47 | 42123 | 1582 | ocean | 0 |
| 50 | -91185 | -152925 | river | 1 |
| 53 | -14770 | 51598 | ocean | 1 |
| 63 | -98932 | -150553 | river | 1 |
| 71 | -114435 | -147962 | river | 2 |
| 79 | -114307 | -147952 | river | 1 |

The heap already orders by path length plus 1.2 times Euclidean distance to the fixed endpoint, breaking ties by node index. A frame preserves the heap, current node, neighbor, and sounding cursor. A 7 m validation failure blacklists an edge and restarts the search. The route finder can therefore spend its budget exploring or re-exploring the sea when its chosen deep point has no approach on the graph. At 64 soundings per call the probe permits 2.56 million soundings per harbour and resolution.

The original probe's dry-land criterion is based on elevation above sea level. A raised river or lake requires comparing the pilot and the entire walk with local water level. The crew walk also begins at the first dry point anywhere on a ray toward the pilot. It can cross open water before the walk even starts. A successful dry-way check alone is insufficient.

The production caller supplies a real harbour ID, enabling harbour-mouth edges omitted by the probe. It surveys the selected launch and can substitute port 0 after checking the return dock. The probe tries four harbours and a fine grid on two. Test the production selection and the physical return journey in addition to the chart.

The forward-direction check (lattice to target, identical sample order to production) confirmed degree zero on the coarse lattice for all ten. A separate 20 m local flood reached the edge of a 3 km square centred on each target with every traversed edge checked at 7 m. These ten targets have locally navigable water. The flood does not establish a through-route to a berth. The six river endpoints are on main-stem segments 314, 461, 478, 424, 324 and 325, with channel half-widths of 50–84 m. All ten pilot positions are dry relative to the local water surface.

## Nearest-harbour baseline

Every coarse attempt stopped at the 12,000-node capacity. One call advances up to 64 soundings. The simulated survey time in seconds at 60 calls/s is calls divided by 60, assuming exclusive access to the survey. In shared play, queued lanes also consume turns. Fine-grid counts below are discovered nodes still retained when the harness stopped. The router frees its working set when a lane becomes ready or blocked.

| Sample | Coarse calls | Coarse validation retries | Fine calls | Fine discovered | Fine expanded | Fine status |
|---:|---:|---:|---:|---:|---:|---|
| 1 | 36188 | 1 | 40000 | 4255 | 3947 | searching |
| 16 | 36358 | 0 | 40000 | 4126 | 3981 | searching |
| 21 | 36161 | 0 | 40000 | 4245 | 3950 | searching |
| 44 | 36454 | 0 | 40000 | 4127 | 3982 | searching |
| 47 | 36627 | 4 | 40000 | 4209 | 3952 | searching |
| 50 | 36476 | 0 | 40000 | 4127 | 3982 | searching |
| 53 | 37197 | 3 | 3356 | released | released | ready |
| 63 | 36422 | 0 | 40000 | 4125 | 3982 | searching |
| 71 | 36366 | 0 | 40000 | 4125 | 3981 | searching |
| 79 | 36366 | 0 | 40000 | 4125 | 3981 | searching |

## Frame budget

On desktop-msi-redfox, release build, Callgrind counted 437,630,137 inclusive guest instructions in the first 256 calls to step_sea_navigation on sample 1. This is 1,709,493 instructions per 64-sounding call on average, including a validation retry. The count excludes startup, drawing, and the rest of the simulation. The symbol address from nm was 0x4d78a0, and the matching Callgrind call arc records 256 invocations. It is a baseline, not a maximum.

At an assumed 60 survey calls per simulated second, 40,000 calls represent 666.7 s. At 60 fps and 32 soundings per frame, the 90 s timeout permits at most 172,800 soundings before queue contention. At 30 fps that falls to 86,400. A single 210 km lane already needs at least 90,003 soundings for its final three-track, 7 m validation. A time guarantee across frame tiers needs validated chart edges reusable at runtime, a budget tied to simulation progress, or an explicitly stated survey-call bound.

## Full original probe and independent seed

On this base, 71/80 obtained real surveyed lanes and nine exhausted all harbour/grid attempts. Sample 53 obtained a fine route in 3,356 calls. Of the nine failures, the original crew predicate accepts five. Each of the following totals spans four coarse and two fine attempts in the probe. The time column converts calls at 60 frames per simulated second and excludes other lanes. The probe returns success as a process even when beaches fail.

| Sample | Total survey calls | Simulated minutes at 60 fps |
|---:|---:|---:|
| 1 | 225,714 | 62.7 |
| 16 | 225,434 | 62.6 |
| 21 | 224,587 | 62.4 |
| 44 | 225,693 | 62.7 |
| 47 | 230,006 | 63.9 |
| 50 | 225,761 | 62.7 |
| 63 | 225,593 | 62.7 |
| 71 | 225,442 | 62.6 |
| 79 | 225,442 | 62.6 |

Fresh seed 81719: 29 of 200 had zero validated coarse-lattice approaches, including 17 river targets and 12 ocean-class targets. Four of the 29 also exhausted their entire 20 m local graph inside a 3 km square (samples 38, 129, 170 and 187). These counts describe the original fixed water targets.

A finer independent flood on the four pocket candidates used a 5 m grid, a 900 m radius, and the same three hull tracks. All four exhausted their local component before reaching the boundary. The largest straight-line distances reached from the selected target were 731 m, 45 m, 155 m and 25 m respectively. This is a resolution-specific result. It establishes why uniform refinement alone is an inadequate acceptance criterion. Sample 187 is 18.3 km from its nearest launch berth.

## Rescue chart and landing

The launch checks three hull tracks on each edge. The river chart follows the main stem to its mouth and joins the same offshore chart the boat uses at sea. This keeps the narrow navigable reaches without paying for a fine grid over the whole map. Routes and their reverses are validated in sailing order.

The shore survey checks up to 64 bearings at four-metre intervals out to 4,096 m. It advances in distance order. A candidate needs room to turn, water the launch can reach and a walking approach checked with the same collision routine the pilot uses. A failed lane advances the saved shore survey to the next candidate. Each bearing offers at most one landing after turning clearance succeeds. Each launch lane has a ceiling of 345,600 soundings and 2,764,800 search iterations, including iterations that discard a neighbour without sounding. The pilot's shore search performs up to 64 checks per frame. The separate quay crew survey performs up to 32 walking checks per frame. Harbours are tried in a deterministic order. A surveyed lane can still be blocked by a vessel or wreck during travel.

The pilot walks to the chosen landing, boards there, and returns along the sailed lane before the launch approaches its quay. Fast-forward advances the same walk and passage. The probe measures the rendered passenger's position during boarding and sailing and the walker's position ashore.

The fixed live cases include a river bank 35.9 m above sea level, a legacy timed-search checkpoint, a quay where the working berth is on the other pier face, and a crew-only call 80 m from its quay. The shore recovery input waits for the launch after the landing survey, walks to its new boarding point and gives the physical journey time to finish. The flight to the islet and the four other recovery tapes retain their original inputs.

To run the full samples use the release build of `tools/beach_rescue_probe.jo` with the same headless environment as the Recovery replay workflow. Set `BEACH_SEED=12345 BEACH_COUNT=80` for the original and `BEACH_SEED=81719 BEACH_COUNT=200` for the fresh sample. Each receipt records the actual dispatch harbour, arrival quay, survey frames, sea soundings, largest pilot step and a digest over the ready route points. With no sample count the program runs the fixed CI cases.

## Dispatch measurements

The original ten problem targets use the dispatch harbour chosen by the live call. A dispatch frame runs up to 32 sea soundings, then advances the shore survey if it needs another landing.

| Original sample | Dispatch frames | Sea soundings during dispatch |
|---:|---:|---:|
| 1 | 669 | 7,235 |
| 16 | 498 | 15,030 |
| 21 | 2,612 | 48,707 |
| 44 | 158 | 4,089 |
| 47 | 1,141 | 14,595 |
| 50 | 94 | 2,754 |
| 53 | 7,133 | 226,840 |
| 63 | 252 | 6,909 |
| 71 | 477 | 14,298 |
| 79 | 452 | 14,256 |

On desktop-msi-redfox, the same 256 calls at 64 soundings used 152,059,489 inclusive Callgrind instructions after the routing change, averaging 593,982 per call against 1,709,493 on the base. The separate shore survey for sample 1 used 827,214,702 instructions across 442 calls at 64 checks, averaging 1,871,526 per call. These measurements exclude process startup and rendering. The shore and sea measurements describe separate phases. They are averages, rather than a worst-case frame cost.

| Live sample | Pilots at a dock | Median dispatch frames | Maximum dispatch frames | Maximum sea soundings during dispatch | Largest step per frame |
|---|---:|---:|---:|---:|---:|
| Original seed 12345 | 80/80 | 288.5 | 7,133 | 226,840 | 2.259 m |
| Fresh seed 81719 | 200/200 | 391.5 | 8,816 | 281,684 | 2.264 m |

The sample bound is 300,000 simulated frames for the complete rescue, including sailing and disembarkation. The largest complete rescue in these samples took 65,716 frames at the fixture’s quarter-second timestep. Actual play uses its normal timestep.
