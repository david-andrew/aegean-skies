# Daily life and conversations

`living_world.jo` is the UI entry point. Inspecting content never consumes a line or alters a
relationship. Speaking is an explicit saved action.

| API/data | Contract |
| --- | --- |
| `talk_topics(w,speaker,listener=0)` | Available topic labels, with optional job/event/subject IDs. Same settlement only. |
| `talk_preview(w,speaker,topic,listener=0)` | Pure next-turn preview. |
| `talk(w,speaker,topic,listener=0,private=false)` | Commit a turn: words, question, replies, source event/person, confidence, privacy and job ID. |
| `reply(w,speaker,answer,listener=0)` | Consume one pending question, at most once, within 30 game minutes. A kind answer promises no money or work. |
| `daily_intent(w,person)` | Saved venue, activity, walking/bicycle, mood, reason, companion/meeting, target, route, movement ownership and arrival. |
| `w.people[person].pose` | Actual authoritative adult position/orientation. Never move decorative duplicates. |
| `w.households` | Named children with guardian, age, actual pose/target and routine. They share existing background population; no extra wallets, goods or production. |
| `personal_story_notes(w,person)` | Participant's own story journal. Private content: do not expose arbitrary NPC journals as player knowledge. |
| `heard_notes(w,person)` | Public accounts actually carried by that person, no global event lookup. Raw provenance remains in `Person.news`. |
| `town_regard(w,place,person=0)` | Existing evidence-driven reputation, -1000..1000. Different towns may disagree. |
| `venues_at(w,place)` | Semantic anchors for the actual core Town or the sparse far registry, without duplicate authority. |
| `place_context(w,sparse_id)`, `place_name(w,sparse_id)` | Saved settlement/country/region/landmark/neighbour context. Registry IDs are not array slots. |

Topic and reply selection, transcript layout, source/date/confidence cues and notebook presentation
remain coordinator UI work. Existing T contact, the existing news action and proximity barks use
committed speech already. A bark commits during update, not during drawing. Silence after a topic
is exhausted is intentional. If the spoken body already asks a question, `question` is empty and `replies` still supplies
the response choices; render the body once. Keep the NPC's name separately; the spoken line does not announce it.

A conversation has a speaker-wide four-hour use window, including questions and replies. Its
bounded journal holds 64 lines; incessant requests reach silence instead of evicting fresh lines.
This prevents repeating the same statement to the player immediately after saying it to a neighbour.
Committing a news/market turn transfers the selected saved account/quote into the listener's
bounded knowledge, retaining the original occurrence/observation date and the immediate speaker's
attribution. Source quotations are dated beliefs, not current omniscient prices. Debts/private courtship are
only disclosed in an explicitly private conversation with a trusted listener and nobody else near.
News may be incomplete or stale; the game does not quietly refresh its occurrence date.

`living_life_seed.set_life_venues(w,core_place,venues)` publishes stable semantic anchors.
`life_scene.configure_life_scene` publishes the merged settlement registry, uses real original
quays/house frontages for core routines and grounds targets. New places use `place_landmarks`.
The registry gives each outlying settlement a stable identity. Its residents, markets,
journeys and military activity are described in [Living logistics](living-logistics.md).
Kalyra and Orenthia have capital IDs independent of the optional detailed authority seats.

An eyewitness speaks from memory. An account passed from person to person names
the last speaker. A name on a printed harbour account identifies who said it,
without implying a personal meeting. A public order names the work and destination
when it was issued. Even if a ship turns back, an old paper aboard another boat
still describes the original sailing. Older saves with only an order number yield
the general news until a newer report comes in.

Only free people follow routines. Delivery, repair, paid shifts, injury and actual trips have
priority. Nearby walking leases use the player's collision checks. A blocked route remains blocked
when folded; the next different goal or geometry publication can replan it. Actual meetings have
bounded size/duration and transmit carried accounts/prices only within earshot. Merely living in
the same settlement is not a meeting or proof that somebody heard a private conversation.

In the six original ports a household keeps the same house number through a move into a
tent, rebuilding and a reload. The occupants, their visitors and local deliveries use the
steps of that house. The family can meet someone one pace outside or alongside them on a
steep stair. The older yard marks still serve open spaces such as the schoolyard. Loading
an older game adds the steps without moving anyone or redirecting a signed delivery.

When the nurse posts a house call, the child goes home to rest. The passenger
fare is paid on landing. The visit clock starts when the nurse finishes the
walk and finds the child at home. If the guardian comes home too, they meet
and exchange news once. A guardian who missed the visit can describe how
the child is doing without claiming to have seen the nurse.

With medicine the nurse stays half an hour and the child rests two more hours.
Without it she stays an hour and the child rests until the following morning.
If no one takes the job, the family looks after the child until three the next
afternoon. The nurse uses the ordinary return ferry after the visit. A move or
evacuation can interrupt the call. [The walking test](../tests/house_call_scene_test.jo)
follows the flight's last leg with the streets in view.

`life_scene.step_life_scene` returns path searches used; traffic allows one new search per render
frame, including catch-up ticks. Regular motion stays at fixed 60 Hz. `life_view.set_life_density`
reduces background children (0 disables children); attached bicycles/instruments and named adults remain authoritative.
There are no new shaders/textures. `life_audio` plays only the nearest arrived musician within
70 m; `SLOPPY_NO_AUDIO` skips all synthesis and playback.

Acceptance tools, headless and silent:

```
SLOPPY_THREADS=1 SLOPPY_NO_AUDIO=1 sloppy --release tools/lifelog.jo
LIFE_CAPTURE=morning SLOPPY_FRAMES=33 SLOPPY_SCREENSHOT=morning.png sloppy --release tools/lifelab.jo
LIFE_CAPTURE=evening SLOPPY_FRAMES=33 SLOPPY_SCREENSHOT=evening.png sloppy --release tools/lifelab.jo
```

Unset DISPLAY/WAYLAND_DISPLAY on the shared desktop and isolate SLOPPY_SAVE_DIR in scratch.
Lifelog advances a real month, checks conservation hourly, canonical save round-trips daily,
records physically nearby conversations and carried public news, and checks recent-line uniqueness.
Lifelab advances normal routines from startup and walks them under scene leases; it never moves
people for the camera. Evening captures the second day's dusk square, when the mechanic plays.

## A day at the market

A presser, miller, farmer, fisher or merchant with the afternoon free can
take a small consignment across the water. They compare prices they have
actually heard with the local surplus. Both fares, the duty at each end
and a cushion for old news have to fit. They leave household money behind.
A parent needs someone they know and trust in town to have the children
in the evening. A visitor, an urgent promise or an unfinished job can
keep a would-be trader at home.

The walk to the counter gives somebody else time to buy first. After
checking again, the trader pays, buys an outward seat and sets aside the
fare home. The normal passenger service can take several people together.
There is no sale until they walk up to the other counter. The price may
have fallen and the market can run out of cash between two customers.
Someone who waits in vain takes the same goods back by boat. Neither a
poor sale nor an empty purse strands a passenger.

`World.market_visits` keeps one plan or receipt per traveller. The carrier
holds up to two ten-kilo packages of oil, wine or parts. The contents
remain lot-tracked personal cargo until sold. Each occupied place at the
bench has a saved bay and time of contact. A tray left behind represents
the actual portions that changed hands or went back into storage. Moving
or using them up clears that display. The scene, including the sound of
the wood touching the bench, makes no transfers of its own.

Talk to a passenger about the load on board or ask them ashore how the
day went. They can tell you where they heard the price and what they
actually made after the round trip. The traveller's evidence of a short
till comes from their own failed sale.

The pilot can pass on a price too. Look for a remark such as “Oil sold
well at Hotel Selene” among the questions at home or after saying hello
on deck. A full bag at the remembered price must plausibly cover both
fares. A trader who knows as much already has no need of the news.
The pilot says where and when, and distinguishes a price seen personally
from one heard secondhand. The trader learns that one price, with the
original date and reduced confidence. A rumour carries no stock figures.

The conversation leaves the decision to the trader. If they go and
make a profit after duty and both fares, the sale adds a little trust
in the pilot. They can tell the pilot how it went on the way home or
when they meet the following day. See `tests/price_tip_test.jo` for
the same two flights and river of market prices with and without a word
to the miller.

## Questions and speech particulars

The four talk facade signatures and original topic/reply ordinals are unchanged. `TalkReply`
appends **`open_topic` (6)**: dispatch it through `reply` just like any other supplied option.
`ConversationTurn.question_kind` is optional semantic metadata. Render `turn.replies` verbatim;
there are three or four options for ordinary questions, without a duplicate goodbye option.
A reciprocal option echoes the actual question. Work offers have three different options:
request the terms, decline, or open another topic. None claims a job; acceptance uses the validated
work transaction. The farewell is short enough for a departure toast and never asks a follow-up.

New speech candidates carry a `TalkQuestion` domain, wording, reciprocal wording and related topic.
Punctuation and substrings cannot select replies. Legacy saved questions use exact registered
wording only; an unrecognized old pending question expires without a guessed answer. The saved
ledger preserves the domain/wording, so a reload keeps the same answer choices. Asking back a
route/company question gives the speaker's route/planned stop, not a stock acknowledgement.

`living_talk_context` composes the speaker's own carriage, promises, repair bills, shifts, fuel,
household, observed nearby moored aircraft, actual wind direction/strength and audible musician.
Market/news quotes retain saved source and observation dates. An uninformed speaker reaches a
refusal or silence. There is no invented individual meal history and new banks do not ask about it.

Run `tools/lifelog.jo` to record a deterministic month; then
`python3 tools/speech_critic.py transcript.txt` reports literal particulars, deliberate social
moves, repetition, distinct 3/5-grams, common phrases and samples. Review samples as well as the
heuristic score: a named place alone cannot establish whether a claim was truthful.

`ask_for_work(w,speaker,listener=0) -> ConversationTurn` is the person-to-person work action.
It returns their own open offer (`turn.job`), a personally heard dated referral, or a voiced no.
It never opens or projects the general board. `work_offers(w,speaker,listener=0) -> WorkOffer[]`
is the pure list for follow-up offer buttons; `own`, `source_person` and `heard_minute` distinguish
a live personal offer from quoted referral terms. A referral is an introduction, not a claim
that a remote job is still available. Use existing job validation on acceptance. Actual nearby
meetings exchange at most one own offer in each direction; residence alone transmits nothing.
Hearing a referral never refreshes its original date; leads expire after three game days and
are bounded to twelve per speaker. Merely asking for work neither claims cargo nor spends money.

## Judging regression gates

`tests/living_delivery_month.jo` counts only actual aircraft deliveries, requiring successes in
all six five-day windows, a delivery in the final two days and no three-day stall. A month total
including foot errands cannot pass this gate. Completed jobs with no cargo remaining do not
schedule return handling; a real berth queue can ask an idle NPC to taxi to the buoy using owned
fuel. Player berths, active loads/repairs/passengers and current scene leases are protected.

`living_schedule.jo` is the single recurring labor schedule used for work credit and current
shift speech. Opening absolute shift-obligation dates do not describe a current shift. Speech
names use speaker/listener/source roles; first-person supplies, the player's own craft and a
source's report of their own attack are rendered in that perspective. Asking a person for work
excludes referring the listener to their own offer. Named family facts remain; shared sentences
that merely commented on those facts were cut. The eight voices have separate question, greeting,
farewell, acknowledgement, price, relationship and music phrases. No hash-based phrase ownership
or automatic paraphrasing suppresses an otherwise relevant fact.

`python3 tools/speech_critic.py transcript.txt --strict` reports/gates seven judged semantic
classes, the retired question/moored-aircraft banks, and exact sentences shared across voices
(at least six words, so routine two-word courtesies do not fail it). It still reports lexical
specificity, n-gram diversity and exact recent repetitions separately. The semantic regexes are
heuristics; inspect their examples (notably `The Pilot` must not alias the word `The`). A zero
count is evidence for the generated corpus, not proof about all possible world states.

Yesterday's board facts are deduplicated by their printable reason before selecting three.
Distinct event IDs, confidence, reputation receipts and occurrence dates are retained. The board
projection also handles duplicate Reason snapshots already present in older saves.
