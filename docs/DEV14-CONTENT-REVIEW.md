# DEV14.132 content review

The owner's DEV14.132 build ("leveling campaign library", AetherGuide_Content 9.0.0-test14-DEV14.132) edited 14 generated content modules of the 9.0.0-test14 build by hand: AetherGuide_Campaign_{Campaign, Gather, Duo, Quiet, Pvp, Healer, Group, Alt, Speed, Nogrind, Hardcoreduo, Hardcore, Dungeon, Runs}. This is what changed, how the repo now makes it, and what was checked against QuestieDB (data/Forever, the authority). Every one of his edits is now applied: the 175 instances first held back because QuestieDB or AllTheThings disagreed were confirmed in game by the owner (Dec 2026) and are listed under "Owner-confirmed values" below.

How it is made now: `tools/route_overlay.py` (the overlay, `tools/data/dev14_overlay.json`, and the level goal), `tools/objective_counts.py` (counts, `tools/data/objective_counts.json`), both run by `layout.write_route` on every generator's output, so a regeneration keeps them (tools/README.md, "Owner edits on top of the generators"). The overlay was made with `python3 tools/route_overlay.py derive <test14>/AetherGuide_Content <DEV14.132>/AetherGuide_Content`, then reviewed as below.

## What changed (step instances over the 14 modules)

No step was added or removed. 269 guides changed.

| Kind | Instances | Where | Now made by |
| --- | ---: | --- | --- |
| Objective counts in notes ("Kill 15 × Defias Trapper") | 1,112 | every route family but Runs and Dungeon | `objective_counts.py`, from QuestieDB's objective text |
| Notes rewritten or extended (travel directions, hand-in NPCs, water warnings) | 572 | 462 in Campaign; 9 or 18 per other family; 2 in Dungeon | overlay (`set.note`) |
| Positions (x, y; 39 with a new zone) | 5,418 | all 14 | overlay, reviewed below |
| `pre` / `preNeed` added | 1,571 | all route families (121 quests) | overlay |
| `minLevel` raised | 104 | all route families (4 quests) | overlay |
| Steps moved | 4,620 | 106 guides: Riverglades, Shen'dralas, Mount Hyjal, plus 3 travel steps | overlay (`moves`) |
| `arrivalMapId` (FLY / HEARTH: the map you land on) | 80 | Campaign | overlay |
| `bindNearStep = true` (HEARTH SET) | 43 | Campaign | overlay |
| `manualEntrance = true` | 36 | Campaign | overlay |
| A step that changed kind (FLY to Stormwind became a TRAVEL with directions, westfall choice) | 1 | Campaign | overlay (`becomes`) |
| Route choice prompt ("Choose a 12-20 route. Westfall has the most quest XP in the bundled data.") | 1 | Campaign | overlay (`lines`) |
| `campaignLevelGoal = 60` on the last part of each 12-60 route | 26 guides | every family but Runs and Dungeon | level goal pass (no nextGuideId, maxLevel 60) |

The overlay holds 1,261 step edits, 399 moves and 1 line edit (7,497, 4,643 and 1 instances: one edit names every family it is for).

## Checks against QuestieDB

### Objective counts

His counts were compared with the number QuestieDB's objective text gives for the same objective (`objective_counts.quest_counts`: figures or words, plural or singular, by the full name or its last words when no other objective could be meant). His rule, as the data shows it: a plain note (`<Quest>: Kill|Collect <objective>[ from ...].`), not optional, count over one, families other than Runs and Dungeon. The pass makes the same notes everywhere but in the 36 instances below.

- Agree: 1,076 instances.
- **Owner-confirmed, 36 instances** (QuestieDB's text gives another number; first held back, now his count, confirmed in game by the owner, Dec 2026; the pass writes it from `tools/data/owner_confirmed.json`):

| Quest | Objective | His (applied) | QuestieDB objective text | Instances |
| --- | --- | ---: | --- | ---: |
| Army of the Black Dragon (1168) | Firemane Scout | 15 | "kill 10 Firemane Scouts, 10 Firemane Ash Tails, and 5 Firemane Scalebanes" | 13 |
| Stalking the Stalkers (7828) | Silvermane Howler | 15 | "kill 10 Silvermane Stalkers and 10 Silvermane Howlers" | 23 |

Notes whose quest name has a colon ("JOB OPPORTUNITY: Culling the Competition", "WANTED: Syndicate Personnel") got no count in his build; the pass leaves them alone too.

### Positions

Each changed position was compared with the quest's giver (pickups), ender (hand-ins) or objective spawns in QuestieDB, in the step's zone.

| Result | Instances | Kept |
| --- | ---: | --- |
| His position within 0.15 map units of a QuestieDB spawn | 4,019 | his |
| Farther from QuestieDB than the old one, but within 1 unit (64 places, all 0.4 or closer) | 1,079 | his (within the 1-unit tolerance `tools/verify.py` uses) |
| More than 1 unit from QuestieDB's only spawn | 39 | his (**owner-confirmed**, below) |
| Quest not in QuestieDB (Forever's new quests): giver found by name in QuestieDB, within 1 unit | 65 | his |
| Quest and NPC not in QuestieDB | 216 | his (100 of them owner-confirmed, below) |

Farthest of the accepted "within 1 unit" moves (old, his, QuestieDB):

| Step | NPC | Old | His | QuestieDB | His distance |
| --- | --- | --- | --- | --- | ---: |
| ACCEPT 617 | Privateer Bloads (2494) | 26.8, 76.4 | 27.0, 76.7 | 26.76, 76.38 | 0.40 |
| ACCEPT 712 | Lotwil Veriatus (2921) | 25.9, 44.9 | 25.9, 45.2 | 25.95, 44.87 | 0.33 |
| ACCEPT 3565, TURNIN 3561 | Archmage Xylem (8379) | 29.2, 40.2 | 29.5, 40.3 | 29.25, 40.21 | 0.27 |
| ACCEPT 7481 | Sage Korolusk (14373) | 75.2, 43.8 | 75.0, 43.8 | 75.24, 43.76 | 0.24 |
| ACCEPT 159, TURNIN 156, 158 | Tavernkeep Smitts (273) | 73.8, 44.5 | 73.9, 44.7 | 73.78, 44.49 | 0.24 |

**Owner-confirmed positions** (139 instances; first held back in the overlay's `rejected`, now applied, confirmed in game by the owner, Dec 2026):

| Step | His (applied) | Was generated | Evidence for his | What the reference data says |
| --- | --- | --- | --- | --- |
| Priest: TURNIN Devouring Plague 5644, 5646, 5679 (Horde, Stonetalon part, 13 families) | Undercity 49.1, 18.3 | 49.3, 17.1 | confirmed in game by the owner, Dec 2026 | QuestieDB: Aelthalyste (4606), the ender of all three, has one spawn, 49.26, 17.12; his point is 1.19 away |
| ACCEPT Barkskin Breakout 91698, Open Season 91696, TURNIN 91698 (Mount Hyjal, both sides, 13 families) | 31.4, 58.7 | 29.0, 58.4 | confirmed in game by the owner, Dec 2026 | QuestieDB has neither the quests nor the Barkskin Matriarch (244425); AllTheThings has her at 29.0, 58.4, 2.4 away, and `tools/verify.py` holds givers to 1 unit of it. His build also left the TURNIN of 91696 at 29.0, 58.4 |
| TURNIN Unending Torment (2/5) 97289, ACCEPT (3/5) 97290 (Horde, Silverpine part, 11 families) | Undercity 45.9, 61.8 | 46.2, 63.0 | confirmed in game by the owner, Dec 2026 | QuestieDB has neither quest nor the Unfinished Abomination (271613); AllTheThings has it at 46.2, 63.0, 1.2 away |

### Owner-confirmed values

The owner checked the 36 counts and 139 positions above in game (Dec 2026) and decided his values stand. How the repo holds them:

- The overlay applies them like his other edits (`tools/data/dev14_overlay.json`, each marked `"confirmed"`; `rejected` is empty).
- `tools/data/owner_confirmed.json` lists each value with what QuestieDB or AllTheThings says and "confirmed in game by the owner, Dec 2026" (`tools/owner_confirmed.py` reads it):
  - counts: Army of the Black Dragon (1168) Firemane Scout 15 (QuestieDB 10); Stalking the Stalkers (7828) Silvermane Howler 15 (QuestieDB 10). `tools/objective_counts.py` writes these over QuestieDB's, so a regenerated route says 15 too, and `--check` agrees with the files;
  - positions: TURNIN 5644, 5646, 5679 at Undercity (1458) 49.1, 18.3; ACCEPT 91698, ACCEPT 91696, TURNIN 91698 at Mount Hyjal (2482) 31.4, 58.7; TURNIN 97289, ACCEPT 97290 at Undercity (1458) 45.9, 61.8. `tools/verify.py --questiedb` accepts exactly these steps at exactly these positions (0.05 for rounding); every other step keeps the 1-unit rule, and these steps are checked as usual again if they move.
- They are not in `tools/data/corrections.json`: that file only takes fixes QuestieDB confirms, and `verify.py` checks each against it.
- Still worth sending upstream: Aelthalyste's position to QuestieDB; the Barkskin Matriarch and the Unfinished Abomination to AllTheThings.

The engine: its quest facts (`tools/quest_facts.py`, `AetherGuide_QuestFacts/Data.lua`) give `ic` counts for objective items only. Both quests' objectives are creatures ([1168]={k={4329,4331,4328}}, [7828]={k={2926,2925}}), so no `ic` count exists for them and the buy lists aren't affected; the game's quest log gives the live count. Nothing in the engine needs changing for these values.

**Accepted, QuestieDB has no data, to confirm in game** (hand-in NPCs; AllTheThings records no turn-in NPC, so the generators sent these back to the giver):

| Quest | Generated hand-in | His hand-in | QuestieDB |
| --- | --- | --- | --- |
| Unsealing Blackthorne Pact (96676, Alliance) | Master Mathias Shaw, Stormwind 78.3, 70.7 | Johun Dillas, Mount Hyjal 43.8, 37.3 | no quest; no NPC of that name (Shaw's own position, 78.31, 70.74, stays right for the pickup, tools/data/corrections.json) |
| Grain of Memory (97000, Horde) | Abigail Sawyer, Undercity 54.8, 38.0 | Old Wardrobe, Mount Hyjal 33.3, 41.0 | no quest; no object of that name |
| Sawyer's Legacy (97001, Horde) | Mount Hyjal 33.3, 41.0 | Abigail Sawyer, Undercity 54.8, 38.2 | Abigail Sawyer (4604) at 54.7, 38.76: 0.57 away |
| Notarized Claim (97006, Horde) | Abigail Sawyer 54.8, 38.0 | Royal Overseer Bauhaus, Undercity 69.6, 43.6 | Bauhaus (10781) at 69.79, 43.16: 0.48 away |
| Wood Remains (97007, Horde) | Royal Overseer Bauhaus 69.4, 43.4 | Abigail Sawyer 54.8, 38.2 | Abigail Sawyer at 54.7, 38.76: 0.57 away |

### Positions written in his notes

His notes name 136 places as "<name> at x, y". 107 name a QuestieDB NPC: every one is within 1 unit of its spawn. 24 use a short name ("Lyria", "Dungar") and 5 name a place ("Hammerfall", "Tarren Mill", "Darrowshire", "the Fallen Hero"), so they weren't checked; they are text, kept as he wrote them.

### Prerequisites and level gates (Forever's new quests)

QuestieDB has none of these quests, so his values are kept; they are the owner's own reading of the game, to confirm in game.

- `pre` / `preNeed` on 121 quests (116 in Riverglades, Shen'dralas and Mount Hyjal from `tools/data/new_zones.json`, 5 more from `tools/data/att_world.json`), 1,571 instances. AllTheThings has no prerequisite for 120 of them; for Tome of Twilight (94984) it has the same one (94907). Every quest named exists in the imports, and `tools/verify.py` finds every one handed in before the pickup that needs it. His step order in those zones follows these prerequisites: the engine's guide census counts 993 pickups before a prerequisite's hand-in, down from 1,921.
- `minLevel` raised, against AllTheThings' level: Meeting the Magister (93394) 35 to 37 (AllTheThings 35); Herbs of the Hollow (93828), Water of Hyjal (93830), Burrow Beetles (93834) 54 to 59 (AllTheThings 54).

### Other text

- "The terrain reference places this object at water; check for a safe approach before interacting." on It's a Secret to Everybody (3844, 3845), from his engine's terrain data, kept.
- The westfall FLY to Stormwind became a TRAVEL step with directions (identity change: the overlay entry has `becomes`).

## Changes made by the repo's own passes on top of his

- `tools/cluster_pass.py`: his Horde Riverglades order left the Krol'dok Stronghold objectives apart; 3 moves (A Token of Vengeance 94975, Eye of Mugg 94968) in 11 Horde families, 2.18 min each (docs/CLUSTER_REVIEW.md). They are in the overlay, marked `"by": "tools/cluster_pass.py"`.
- `RouteData.lua` (module AetherGuide_Campaign): the pace estimates are rebuilt from the changed routes (`tools/route_data.py`); his build kept the test14 ones.

## Result

`ENGINE=../9.0 python3 tools/build_content.py --version 9.0.0-owner` against his install, per module, leaving out the guide sections and chapter descriptions added since (`tools/section_names.py`): Dungeon, Runs, Hardcore and Hardcoreduo identical; Campaign, Alt, Duo, Group, Healer, Nogrind, Pvp, Quiet and Speed differ only by the 3 Krol'dok cluster moves in the Horde file (8 lines), Gather by the same in Mining and Herbalism (16); AetherGuide_Campaign only by RouteData.lua's pace estimates (above). Every owner-confirmed value is as he wrote it.

## What the engine has to read

The 9.0 engine (`../9.0`) reads none of the new fields; they are ignored there and nothing breaks. His engine (DEV14.132) reads them, and the Glass branch (agent9/glass) has them in its working tree: `campaignLevelGoal` (Core.lua, QuestXP.lua: where a route ends when there is no next guide, for the level forecast), `arrivalMapId` (Core.lua: a FLY or HEARTH step is done once you are off the taxi on that map, a HEARTH within 150 yards of the marker; opening the flight map no longer ticks such a FLY; Travel.lua names the destination), `bindNearStep` (Core.lua: binding your hearthstone ticks the HEARTH SET step only near its marker; Travel.lua says to bind at that inn), `manualEntrance` (Travel.lua, CampaignContinuity.lua: no computed entrance; the note gives the approach). Neither engine lists them in GuideFormat.lua's STEP_FIELDS and GUIDE_FIELDS, so a guide check there would call them fields AetherGuide doesn't read; they should be added when the Glass engine lands.
