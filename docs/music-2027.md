# Music for the islands · 1 January 2027

[Browse the requests](../data/music/requests-2027.tsv) · [All game music](music-status.md) · [Score policy](../data/music/SOURCES.md)

The first place I’d listen is the hotel terrace. A violin and piano could play Frederick Hall while the last launch ties up. A little later, from a window over the water, the same piano could accompany a singer. Keep the small groups within earshot of the building. Save the full orchestras for the radio.

## First scores to look for

| Setting | Work | What to listen for |
|---|---|---|
| Terrace, two players | Frederick Hall · [Four Melodious Pieces](https://imslp.org/wiki/4_Melodious_Pieces_%28Hall,_Frederick%29) | Let a violin answer an audible pianist. Both dates meet in this row, 1931 and 1956. |
| Early ferry | Roy Agnew · [Drifting Mists](https://imslp.org/wiki/Drifting_Mists_%28Agnew,_Roy%29) | Try the unaccompanied piano while there is still space between footsteps. |
| Café after dinner | Amanda Aldridge · [Three African Dances](https://imslp.org/wiki/3_African_Dances_%28Aldridge,_Amanda_Christina_Elizabeth%29) | A second use for the same piano, with a different pulse. Check the early print under Montague Ring. |
| Upstairs recital | Gustave Charpentier · [Chanson d’automne](https://imslp.org/wiki/Chanson_d%27automne_%28Charpentier,_Gustave%29) | A voice close to the microphone. Find the original voice and piano version with Verlaine’s French text. |
| Island quartet | Reinhold Glière · [String Quartet No. 3](https://imslp.org/wiki/String_Quartet_No.3,_Op.67_%28Gli%C3%A8re,_Reinhold%29) | Four distinct bow attacks. A good check on whether the inner parts can be followed. |
| Concert broadcast | Maurice Ravel · [Piano Concerto for the Left Hand](https://imslp.org/wiki/Piano_Concerto_for_the_Left_Hand,_M.82_%28Ravel,_Maurice%29) | Keep the low instruments legible in a radio speaker. Check the original piano part against later versions. |
| Late programme | Carl Nielsen · [Clarinet Concerto](https://imslp.org/wiki/Clarinet_Concerto,_Op.57_%28Nielsen,_Carl%29) | The exchange between the clarinet and the snare would give the night station a distinct sound. |
| A longer search | Michio Miyagi · [Haru no Umi](https://imslp.org/wiki/Haru_no_Umi_%28Miyagi,_Michio%29) | Listen for space between breath and plucked strings. Find the first publication of the shakuhachi and koto score. A 1929 catalogue date alone leaves this open. |

## How to use the requests

```sh
python3 tools/music_status.py --2027 gliere quartet
python3 tools/music_status.py --2027 score orchestra
python3 tools/music_status.py --2027 credits voice
```

Search terms are cumulative and ignore accents and case. Opening the TSV directly also works. Start with **next**.

| Next | Research task |
|---|---|
| score | The recorded dates fit the project’s first screen. Locate an eligible edition and check the attribution. |
| credits | Check a text, a stage work, a collaborator or an arrangement. A later arrangement on a page may be avoidable. |
| dates | Establish first publication, identity or death date, or resolve conflicting records. |
| later | At least one supplied date falls outside the screen. Check the precise version and countries before reconsidering. |
| reference | Methods and writings that appeared alongside music. Kept for the index audit. |

**Via** records what brought the item to this list. **1931** is a publication lead. **1956** is a composer’s death. **texts** is a lyricist or librettist who died in 1956. A row can have several. **Publication** is the first-publication field of the score catalogue. A question mark marks an approximate or multiple date. **Wikidata date** is an independent lead, often the year of composition, performance or another edition. **Died** covers known composer dates. **Words** can include other credited authors, with dates where available. **Arrangement** flags a separate arranger listed on a page. Blank fields mean the information still needs checking. Form and forces are broad search aids inferred from catalogue tags.

When a lead becomes a specific project, put the chosen version and its evidence in [the regular requests](music-status.md#adding-a-piece) with its source link. Keep this snapshot available for subsequent research.

## Scope and evidence

The snapshot covers the [IMSLP 1931 first-publication index](https://imslp.org/wiki/Category%3AWorks_first_published_in_1931) (425 entries) and the works filed under 90 composer categories linked from Wikidata and dated 1956 in IMSLP (899 entries). Seven appear in both. The index preserves the page revision for each. These are catalogue records, so a set, opera or anthology can occupy one row.

A second pass through [Wikidata](https://query.wikidata.org/) used composer (P86) with publication date (P577) in 1931, or death (P570) in 1956 of a composer, lyricist (P676) or librettist (P942). It keeps 645 relevant item IDs including alternate names and separate entries for versions. It excludes films as such. The item IDs, including matches on IMSLP pages, are in the **wikidata** column. Resolve them at `https://www.wikidata.org/wiki/Q…`. [Wikidata’s structured data are CC0](https://www.wikidata.org/wiki/Wikidata:Licensing).

The list includes concert and stage music, dances, popular songs and choral works. The scan can miss unindexed music, unpublished manuscripts, unlinked composers, people with uncertain dates and individual movements. Some translations, arrangements and differently titled versions may refer to the same music. The two catalogues also disagree. For example, [Nielsen’s *Commotio*](https://imslp.org/wiki/Commotio,_Op.58_%28Nielsen,_Carl%29) appears in a 1931 search but the score page gives 1932. [Finzi’s *Eclogue*](https://imslp.org/wiki/Eclogue,_Op.10_%28Finzi,_Gerald%29) is a 1956 composer lead with a 1957 publication. Both stay visible.

For the US starting point see [Duke’s Public Domain Day 2027](https://cspd.law.duke.edu/publicdomainday/2027). For the EU see [Directive 2006/116/EC, especially Articles 1, 3, 7 and 8](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A02006L0116-20111031). The ordinary 70-year term involves the last relevant author, including the words where applicable. The game checks both territories. The dates alone cannot decide joint authorship, national exceptions, posthumous publication or the rights in a particular edition. A work may already have been free in one country for years. Check the actual note source separately under [the project rule](../data/music/SOURCES.md).

## Voices on old discs

These are leads for a later listening session. I’d start with a single old disc on a café gramophone. That puts natural breathing, room noise and shellac wear in a place where they belong.

| Disc to investigate | Intended use | What to verify |
|---|---|---|
| Marika Papagika · *Smyrneikos Balos* | A Greek voice near the water, with the dance audible around the corner | Look for the November 1922 Victor 68611-A take. The [Library of Congress account](https://www.loc.gov/static/programs/national-recording-preservation-board/documents/Smyrneikos-Balos_Bucuvalas.pdf#page=2) distinguishes it from the later 1928 performance. Check the original label, players, arrangement and issue. |
| Lucy Isabelle Marsh and Marguerite Dunlap · [Offenbach’s Barcarolle](https://www.loc.gov/item/jukebox-132677/) | Two singers rocking together, from the hotel on a still night | The 1913 Victor duet. Check which text and translation the two women sing, and who made the orchestral arrangement. |
| Enrico Caruso · [*Fenesta che lucive*](https://www.loc.gov/item/jukebox-133064/) | A single Neapolitan voice as shutters come down | Check the 1913 Victor issue against later transfers and identify the arrangement. |

The US milestone for sound recordings this year is **first publication in 1926**. Earlier discs are useful too. The recording session date printed in a catalogue can precede release. See the [US Copyright Office](https://www.copyright.gov/music-modernization/pre1972-soundrecordings/) and the [EU rules for performers and producers](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A02006L0116-20111031). Verify the performance, issue, composition, text, arrangement and transfer independently. Prefer a documented transfer of the original side. No recordings were added.
