# Route tools

The campaign route files (`AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua`, `.../Horde_Campaign_12_60.lua`) are generated. Don't edit them by hand: change `generate.py` (zones, itineraries, level ranges) or `build_route.py` (how routes are planned), then regenerate.

## Layout: one catalog add-on and six route families

The campaign ships as seven add-on folders in one zip (`tools/layout.py` says which file goes where):

| Folder | What's in it | Loads |
| --- | --- | --- |
| `AetherGuide_Campaign/` (the repo root) | `EngineCheck.lua`, `Manifest.lua`, `Group.lua` (the "Leveling with friends" setting) | with AetherGuide |
| `AetherGuide_Campaign_Campaign/` | `Alliance_Campaign_12_60.lua`, `Horde_Campaign_12_60.lua` | on demand (family `campaign`) |
| `AetherGuide_Campaign_Speed/` | `Speed_Alliance.lua`, `Speed_Horde.lua` | on demand (`speed`) |
| `AetherGuide_Campaign_Alt/` | `Alt_Alliance.lua`, `Alt_Horde.lua` | on demand (`alt`) |
| `AetherGuide_Campaign_Hardcore/` | `Hardcore_Alliance.lua`, `Hardcore_Horde.lua` | on demand (`hardcore`) |
| `AetherGuide_Campaign_Group/` | `Group_Alliance.lua`, `Group_Horde.lua` (`tools/packs/group.py`) | on demand (`group`) |
| `AetherGuide_Campaign_Dungeon/` | `Alliance_Dungeon_Quests.lua`, `Horde_Dungeon_Quests.lua` | on demand (`dungeon`) |
| `AetherGuide_Campaign_Duo/` | `Duo_Alliance.lua`, `Duo_Horde.lua` (`tools/packs/duo.py`) | on demand (`duo`) |
| `AetherGuide_Campaign_Hardcoreduo/` | `HardcoreDuo_Alliance.lua`, `HardcoreDuo_Horde.lua` (`tools/packs/hardcore_duo.py`) | on demand (`hardcoreduo`) |
| `AetherGuide_Campaign_Healer/` | `Healer_Alliance.lua`, `Healer_Horde.lua` (`tools/packs/healer.py`) | on demand (`healer`) |
| `AetherGuide_Campaign_Pvp/` | `PvP_Alliance.lua`, `PvP_Horde.lua` (`tools/packs/pvp.py`) | on demand (`pvp`) |
| `AetherGuide_Campaign_Quiet/` | `Quiet_Alliance.lua`, `Quiet_Horde.lua` (`tools/packs/quiet.py`) | on demand (`quiet`) |
| `AetherGuide_Campaign_Runs/` | `Runs_Alliance.lua`, `Runs_Horde.lua` (`tools/packs/runs.py`) | on demand (`runs`) |
| `AetherGuide_Campaign_Nogrind/` | `NoGrind_Alliance.lua`, `NoGrind_Horde.lua` (`tools/packs/nogrind.py`) | on demand (`nogrind`) |
| `AetherGuide_Campaign_Gather/` | `Mining_*.lua`, `Herbalism_*.lua` (`tools/packs/gather.py`) | on demand (`gather`) |

`Manifest.lua` is the catalog: it sets `AetherGuide.CampaignCatalog = { families, byId, addons, order }` (each family's guide ids, the family of each guide, the add-on of each family, `AetherGuide_Campaign_<Family>`, and the load order) and calls `RegisterPack` with every guide id, `families` and `routeSchema` (no `minimumEngine`: `EngineCheck.lua` tests for `EnsureGuideLoaded` and `LoadCampaignCatalog` instead of a version number). AetherGuide 2.0 loads the catalog, then a family's add-on when a player picks or resumes one of its guides (`EnsureGuideLoaded`; `/ag campaign <family>` or `/ag campaign all` loads them by hand). Older versions of AetherGuide load every AetherGuide add-on at login, so the routes still work there; `EngineCheck.lua` asks those players to update.

Every generator writes its route files into the family folder and then rewrites `Manifest.lua` and the six family TOCs from the guides in the route files (`layout.write_catalog`; `python3 tools/layout.py` does the same on its own). Don't edit them by hand. `python3 tools/layout.py --check`, `tools/verify.py` and `tests/check.sh` fail when they're out of date. The family TOCs take their version from `AetherGuide_Campaign.toc`.

## Corrections

`tools/data/corrections.json` fixes quest givers the AllTheThings imports put in the wrong spot. `tools/corrections.py` applies it whenever a tool loads `new_zones.json` or `att_world.json`, so the campaign, the speed, alt and hardcore-safe routes, the dungeon quest guides and the packs all get the fix. Only add a correction QuestieDB confirms (the NPC is the quest's giver in the import and QuestieDB has it within 1% of the map of the new position, on that map); `tools/verify.py --questiedb` checks each one is still true. Level and position fixes for QuestieDB's own quests don't go here: those come from QuestieDB.

Reviewed so far (the 21 proposed in the 2.0.0-DEV5 test build, checked against QuestieDB only):

- Applied: Unsealing Blackthorne Pact (96676), Master Mathias Shaw (NPC 332) in Stormwind at 78.3, 70.7 (AllTheThings had 75.8, 59.8; QuestieDB has him at 78.31, 70.74). This also moves the A Shaw Deal (96529) turn-in, which goes to him. In the campaign, speed, alt and hardcore-safe Alliance routes and the Endgame pack.
- Not applied: the seven minimum level raises (Uldaman Reagent Run 17 to 38, Knowledge in the Deeps 971 to 18, Shadowshard Fragments 7068 and 7070 to 39). QuestieDB's required levels are 36, 10 and 38, which is what the routes already use.
- The ten giver and turn-in moves in the free starter routes (Elwynn, Dun Morogh, Tirisfal, Mulgore) match QuestieDB; those files are in the public repo's `AetherGuide_Starter/`, so they're fixed there, not here.

## Reference records: overrides with their sources

`tools/refdb.py` (8.0) looks after the quest records the generators read and says where each fact came from. Three layers: the AllTheThings imports (`att_world.json`, `new_zones.json`), the QuestieDB-confirmed fixes in `corrections.json` (above), and `tools/data/reference_overrides.json`, field-by-field fixes that each carry their source, who made them and the date. `tools/corrections.py` applies the overrides whenever a tool loads an import, so every route and pack built from it gets the fix. Every change is also added to `tools/data/reference_log.json`, which only grows: who changed what, when, from what to what, and why.

```
python3 tools/refdb.py show quest 96676 [--questiedb ../QuestieDB]   # each layer's record, and which one wins
python3 tools/refdb.py set quest 96676 minLevel 54 --source "QuestieDB questDB requiredLevel, checked in game" [--by NAME]
python3 tools/refdb.py unset quest 96676 minLevel --source "Fixed in the AllTheThings import"
python3 tools/refdb.py log [quest 96676]
python3 tools/refdb.py check        # tests/check.sh runs it
```

Fields an override can change: `name`, `giverName`, `minLevel`, `faction`, `repeatable`, `breadcrumb`, `pre`, `preNeeded`. Positions stay in `corrections.json`, where `tools/verify.py --questiedb` checks each one against QuestieDB. An override changes only a quest the imports have, needs a source of at least a few words, and is refused if the value has the wrong type. `check` fails on a hand edit: a value the log doesn't record, a field that can't be overridden, a missing source or a quest the imports don't have. Only override from a source you can name (QuestieDB, the game, a report you checked), never from memory, then regenerate what uses it.

In game, `/ag studio source quest <id>` shows the same idea for the records the add-on merges at runtime (the 8.0 data layer): each field, the source it came from, how far that source is trusted, and where sources disagree. It only reads.

## Data

Quest, NPC, object and item data comes from [QuestieDB](https://github.com/Questie/QuestieDB)'s Forever tables (GPLv3), used with the Questie team's permission (credited in `THIRD_PARTY_NOTICES.txt`). The routes use individual facts from it (quest IDs, NPC positions, objective locations); none of its files are copied into this repo. Fetch it next to this repo:

```
git clone --depth 1 --filter=blob:none --no-checkout https://github.com/Questie/QuestieDB
cd QuestieDB
git checkout HEAD -- data/Forever support/Forever/Zones support/Forever/QuestXP/xpDB-classic.lua
```

Needs Python 3 and `pip install lupa`.

### Forever's new zones

QuestieDB has no quests yet for Riverglades, Shen'dralas or Mount Hyjal. Those come from the [AllTheThings](https://github.com/ATTWoWAddon/AllTheThings) contributor database (MIT; its notice ships in `THIRD_PARTY_NOTICES.txt`), imported once into `tools/data/new_zones.json`:

```
git clone --depth 1 --filter=blob:none --sparse https://github.com/ATTWoWAddon/AllTheThings
cd AllTheThings && git sparse-checkout set --no-cone '/LICENSE' '/.contrib/.db/forever/'
cd - && python3 -I tools/att_import.py --att ../AllTheThings --out tools/data/new_zones.json
```

The importer reads ATT's Lua files as text; nothing in them is executed. ATT records each quest's giver and position, minimum level and chain, but not the turn-in NPC or where objectives are, so `build_new_zones.py` routes these zones hub by hub: turn-ins go to the next quest's giver when a chain continues (otherwise back to the giver), and objective steps point at the area where the quest was given (WoW: Forever doesn't give add-ons quest objective markers; steps keep `gameWaypoint` in case it ever does). Quests that need a centaur clan's reputation (much of Shen'dralas) come after the main route through the zone, in a section per clan, with every step marked `rep` (see below). Re-run the import when ATT updates, then regenerate. The Explorer pack's Forever completionist guides (`tools/packs/forever_completionist.py`) use the same import and router, so regenerate that pack too.

### Forever's new dungeons

QuestieDB has the entrances of Forever's new dungeons (The Hall of Thanes, Ruins of Lordaeron, City of Dalaran, Excavation Site: Wetlands, The Drowned City, Krol'dok Stronghold, Alcaz Prison, Blackmaw Hold, The Shaper's Terrace) but none of their quests. Those come from the same AllTheThings checkout:

```
python3 -I tools/att_import.py --att ../AllTheThings --out tools/data/new_zones.json --dungeons-out tools/data/new_dungeons.json
```

`att_dungeons.py` adds them to the loaded QuestieDB data (giver positions from ATT, or QuestieDB's for NPCs it already has), so they're routed like the classic dungeon chains: picked up on the way, objectives at the entrance, turned in after. A giver ATT gives no position for is met inside the dungeon (the step points at the entrance and says "inside"); a quest that starts from an item drops inside, so the pickup is at the entrance with `item = <itemId>`. ATT doesn't record turn-in NPCs: a quest goes to the next quest's giver when a chain continues, otherwise back to its giver, and those turn-ins carry `gameWaypoint`. Talk-to quests with no follow-up, quests ATT has no giver for, ones not in the game yet, repeatable and reputation-gated ones are left out. Each guide lists the dungeons it routes (`dungeons` in `generate.py`); `dungeon_only` zones are there only for a dungeon's entrance or givers. Krol'dok Stronghold is inside the Riverglades, so `build_new_zones.py` routes it with that zone.

### Step fields for 2.0

Quest steps get `dungeon = "<name>"` for dungeon quests, `warn` on group quests, `item`/`itemName` on pickups from an item and `object`/`objectName` on pickups from an object (wanted posters and the like). The dungeon keys are on the way too: an optional step at the entrance for The Scarlet Key and the Workshop Key (Gnomeregan), with `item`, once the character is level enough, and the Shadowforge Key's quest, Dark Iron Legacy (Franclorn Forgewright has no position in QuestieDB; the steps point at the Blackrock Depths entrance). QuestieDB has no suggested group size, so `groupSize` isn't written.

## Generate

```
python3 tools/generate.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
```

The planner simulates a character for each guide: it walks between quest givers, objectives and turn-ins (nearest first within the current zone), follows each guide's zone itinerary, tracks XP so level-gated quests appear when they should, and adds flight path, hearthstone and level-up steps. Each guide continues from the one before it.

After planning, the whole route gets two passes (`Hooks.after_route`):

- **Fewer trips between zones** (`zone_regroup.py`, run first by `route_polish.polish`): a short visit to a zone (up to six quest steps, along the default path) moves as a whole into another visit to the same zone, in the same guide or, between guides without route choices, the guide before or after, where it adds the least walking: an errand into Elwynn between two stretches of Westfall waits until the route is in Elwynn anyway. A move is kept only when it saves time (each border crossed costs 6 minutes, XP lost to a later hand-in costs the time to kill monsters for it) and the whole default path still keeps the order rules below, the quest log limit (20) and the guide's level (a pickup isn't moved into a guide whose top level is more than 3 under the quest's required level). Class, race, reputation, travel, flight, training and level-up steps stay put.
- **Shorter walks** (`route_polish.py`): inside each zone visit, steps move, alone or in blocks of up to three, to wherever they make the walk shorter, as long as every quest is still accepted before its objectives and handed in after them, prerequisites (QuestieDB's, and `pre` on new-zone steps) are handed in first, and an accept with `minLevel` still comes after enough turn-ins to reach it by the time model. The first and last step of a visit, and class, race, reputation and route-choice steps, stay where they are.
- **Nearby objectives together** (`objective_group.py`, run last by `route_polish.polish`): where two objective steps are a few map units apart with a long walk away between them (the audit's `split` hint), along the default path and each route choice, the later one (with up to two steps after it) moves next to the earlier one, or the earlier one (with up to two steps before it, and its own hand-in if it would pass it) next to the later one. A move is kept only when no path through the guide gets a longer walk and the moved steps' paths get a shorter one in all, and the whole chain still keeps the order rules above, the quest log limit and item pickups never earlier. Steps stay in their guide and zone; class, race, reputation, travel, flight and training steps stay put.
- **Flights and hearthstones** (`packs/routes.py: tighten_travel`): a "Fly to (zone)" step whenever the route changes zone and has learned a flight path in both zones on the same continent, and a hearthstone back to an inn the route returns to.

Level-up stops at the end of a part only go as far as the next part starts (`grind_to`), since the next part's quests level you faster than killing monsters. Quests up to five levels under a part (`TOO_LOW` in `build_route.py`) are still taken: they give full XP.

### Zone travel

```
python3 tools/zone_travel.py
```

Counts, for every route family file and guide, the zone changes along the default path, the borders crossed on foot or by boat (`ZONE_LINKS`), the flights and hearthstones, and the minutes they take, and writes `tools/audit/ZONE_TRAVEL.md`. With the zone visit pass (5.0, #42), the campaign went from:

| Route | Zone changes | Borders crossed | Flights | Travel minutes | Estimated hours to 60 |
| --- | --- | --- | --- | --- | --- |
| Alliance campaign | 204 to 154 | 545 to 403 | 47 to 33 | 3433 to 2534 | 84.1 to 81.2 |
| Horde campaign | 212 to 152 | 414 to 322 | 77 to 49 | 2745 to 2098 | 84.0 to 81.0 |

### 3.2 route tuning

Measured with `tools/packs/estimate.py` (the same model for before and after):

| Route | Before | After |
| --- | --- | --- |
| Alliance campaign | 112.7 h | 91.2 h |
| Horde campaign | 97.5 h | 83.6 h |
| Alliance speed / alt / group | 99.3 / 99.9 / 100.3 h | 86.8 / 87.3 / 87.2 h |
| Horde speed / alt / group | 91.2 / 91.2 / 91.7 h | 80.1 / 82.3 / 82.9 h |
| Alliance / Horde hardcore-safe | 148.5 / 139.1 h | 136.6 / 125.7 h |

What changed: the passes above; Tanaris and Feralas's 41-47 quests at the end of 42-48 (both factions, `visits`), on the way to Shen'dralas; Azshara in 48-55; Mount Hyjal from 54 and the Riverglades from 36 (each zone's own range on Forever), so nobody grinds to a level the next zone doesn't need.

What goes in:

- **Zone quests**, including chain follow-ups that start in a capital.
- **Group quests** (objectives that are all elite), as optional steps labelled "Group quest (skip if you're solo)".
- **Dungeon quests**: objectives inside a dungeon point to its entrance (battlegrounds don't count) (dungeon quests stay in a bracket up to 8 levels under it), as optional steps labelled "Dungeon (name)". The dungeon quests are picked up on the way, and turned in after. Whole dungeon chains come along: the quests leading to a dungeon quest and the ones after it get the same level grace (up to 12 under, 5 over), talk-to steps are picked up whenever the route passes, and their pickups and turn-ins back in a zone already visited count as errands. Turn-in NPCs only met inside a dungeon (Celebras the Redeemed in Maraudon) point at the entrance, with "inside <dungeon>" in the note.
- **Class quests** above level 12 (up to 12 are in the free starter routes, added by `starter_routes.py`). A giver QuestieDB has no position for (the Minor Manifestation of Water, summoned for Call of Water) takes AllTheThings' position. They're fitted in after the main route is planned, where the route reaches each chain's level, next to the nearest step, and can be anywhere in the world since only that class follows them.
- **Trainer visits**: a TRAIN step when the route passes your class trainer after two or more levels, and an optional detour to the nearest trainer when changing zones after four.

Left out: profession quests, repeatable, holiday and world-event quests (Ahn'Qiraj war effort, Scourge invasion), the level-60 dungeon set upgrade chain, and quests whose objectives are outside the guide's zones (other than dungeons).

### Rare-drop quest starters

Quests that start from an item monsters drop only now and then aren't routed. Instead, `drop_notes.py` adds a line to the note of the step where the route already sends you to kill monsters that drop such an item: "If a <item> drops, it starts <quest>; it's worth taking." From QuestieDB's item and quest data: the item drops from two or more kinds of monster (one named monster's drop is usually certain), the quest is for every race of the faction (no class, profession, repeatable or event quests, nothing already on the route), the character's level at that step is at least the quest's required level with the quest at most 4 levels over or 5 under, and its prerequisites are handed in earlier. Only monsters living within 10 map units of the step count. Each item gets at most one note per guide on each path through its route choices, on a step everyone on that path sees if there is one (then optional steps, then class steps). The variants get the same notes; the hardcore-safe route leaves out quests its rules would (escorts, elite-only objectives, monsters well over the quest's level, the level margin), through `Hooks.drop_note_ok`.

### Route choices

Some parts of the route offer another way through the same levels (`choices` in `GUIDES`): Darkshore only, or Loch Modan and the Wetlands, instead of Westfall, Redridge and Darkshore at 12-20 (Alliance), Hillsbrad and Alterac instead of Stranglethorn at 30-37, and the Hinterlands, Searing Gorge, Burning Steppes and Blasted Lands instead of Kalimdor at 48-55. The 30-37 Hillsbrad options have far fewer quests than the default (Alliance 35 against 70, Horde 55 against 81, class quests not counted) and leave more levels to grind, so their text in the path picker ends with "(fewer quests, more grinding)". The guide gets `guide.choices` and each option's steps get `choice = "<id>"` (the contract in the engine's `docs/2.0-CONTRIBUTING.md`).

- The first option is the route as it was: planned exactly as before, and the next part of the route follows on from it. Players who never choose see no change.
- The other options are planned from the same starting point once the whole route is known. Each one hands in every quest it picks up, and leaves alone every quest a later part of the route does (the add-on treats a finished quest as "you've been through here", so doing one early would make it skip ahead). Quests that would break either rule are dropped and the option is planned again.
- Chain follow-ups in later parts whose start was only in the first option are offered only to players who did it (their pickups carry `pre`).

Add a choice by giving a guide `choices=dict(group=..., text=..., options=[dict(id=..., text=...), dict(id=..., text=..., visits=... or areas=..., extra=...), ...])`; an option's own keys replace the guide's for its plan.

### Reputation quests

Shen'dralas (`rep_quests=True`): the Gelkis and Magram clan quests need Honored with that clan. Each clan gets its own section after the main route, every step marked `rep = { factionId = 92 (Gelkis) or 93 (Magram), standing = 6 }`, so only players with that standing see it. The Desolace quests that lead into these chains aren't on the route; the pickups keep them as `pre`, so the add-on offers them only to players who did them. In AllTheThings' data the first Magram quests are Alliance-only, so Horde gets the Gelkis section only.

### Shopping stops

`vendors.py` marks steps where the route passes a food, water, ammo or reagent vendor: `vendor = { food = true, water = true, ammo = true, reagents = true }` (only the kinds that town sells). What each NPC sells comes from QuestieDB's item data (the everyday food and drink, arrows and shot, and class reagents). Friendly vendors standing close together make a town; the first step of each visit gets the tag, and a quick trip out and back (a few steps) is the same visit. Forever's new zones have no vendor data yet.

## Keeping up with Forever

When QuestieDB updates its Forever data, refresh the routes:

```
tools/refresh.sh ../QuestieDB ../Fantasy-Glass-AetherGuide/AetherGuide_Starter ../Fantasy-Glass-AetherGuide
```

It fetches the latest QuestieDB, moves the checkout to it (only the data files the generator reads), regenerates both route files, runs the full `verify.py`, `tests/check.sh` and (with the engine path) the engine's route simulator, then prints which QuestieDB data files changed and, per guide, the steps and quests that came in or went out (`route_diff.py`). Set `QDB_REF=<commit>` to use a given commit instead of the latest. Then review the diff, play the changed parts in game, and commit with the QuestieDB commit in the message. If the ATT data changed as well, re-run the import above first.

The routes use QuestieDB's raw Forever tables (`data/Forever`). QuestieDB keeps many Forever fixes in separate correction and trace files (`src/corrections/Forever`) that its own build folds in; those are Lua programs, which we don't run, so fixes that only exist there don't reach the routes until they land in the raw tables.

To play one path through the choices and reputations in the simulator, load `tests/sim_choices.lua` before the route files (from the engine repo):

```
SIM_CHOICES=darkshore,hillsbrad,eastern SIM_REP=92:6,93:6 \
  lua5.1 tests/simulate.lua ../Campaign/tests/sim_choices.lua ../Campaign/AetherGuide_Campaign_Campaign/*_Campaign_12_60.lua
```

## Dungeon quests

```
python3 tools/dungeon_quests.py --questiedb ../QuestieDB --att-world att_world.json
```

Writes `Alliance_Dungeon_Quests.lua` and `Horde_Dungeon_Quests.lua` in `AetherGuide_Campaign_Dungeon/` (the `dungeon` family, category "Dungeon quests"): for each classic dungeon, a short guide that picks up every quest for it before you go in, then the objectives (pointing at the entrance) and the turn-ins after. Quick lead-ins (talk-to quests, and quests of the same dungeon) come along; a quest that needs a longer outdoor chain first keeps its pickup with `pre`, so the add-on passes it by if you haven't done that chain. `--att-world` is `tools/data/att_world.json` from the `att/world-import` branch; it fills in quest givers QuestieDB has no position for. Checked by `tools/packs/verify_packs.py` (see `packs/README.md`).

## Starter route class quests

```
python3 tools/starter_routes.py --questiedb ../QuestieDB --out ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
python3 tools/class_walkthroughs.py ../Fantasy-Glass-AetherGuide/AetherGuide_Starter/*.lua
```

10.0: the engine's files are the one copy of the starter routes. `starter_routes.py` and `starter_zephras.py` keep every step line the engine's file already has as it's written there (notes, section names, spots: `tools/starter_keep.py`) and only add the steps the plan adds; `--check` writes nothing and fails if a run would change a file (`tests/check.sh` runs it with ENGINE and QUESTIEDB set). The free starter routes are planned by `starter_routes.py`, which also adds their class quests up to level 12 (`build_route.insert_class_quests`), for the zone's own races. A class chain that starts in the zone or its capital is followed to its end wherever it leads (Call of Fire into the Barrens, The Shade of Elura into Darkshore, Veteran Uzzek, The Tome of Divinity); a quest started from an item an earlier quest gives (the Tome of Divinity) is picked up where that quest is handed in, and an objective found everywhere (Linen Cloth) is placed in the starting zone. Then run the walkthroughs and commit the result in the public repo; regenerate the campaign and its variants after, since they count the starter's quests as done. (`add_class_quests.py` is the older script that patched class quests into hand-written starter routes; don't run it on the generated ones.)

### Forever's own class quests

```
python3 tools/forever_class_quests.py --att ../AllTheThings --questiedb ../QuestieDB
```

QuestieDB's Forever data has the classic class quests only. Forever added its own for its new race and class pairs (Skyborne druids, hunters, shamans and warriors, Undead paladins, Dwarf shamans, Gnome priests, Orc mages, Troll warlocks, Human hunters) and a few chains for every class; AllTheThings has them. This writes `tools/data/forever_class_quests.json`: the ones kept, the ones left out (`excluded`, with the reason, for checking by hand) and the kept ones that can't be routed yet (`notRouted`). The rule (also in the file):

- kept: a class quest QuestieDB doesn't have, that AllTheThings marks (or the zone or header it's filed under) as added in Forever 1.60.1 (`TIMELINE.ADDED_1_60_1`);
- left out: hidden tracking entries ("Completed by spell ...", "<NYI> ...", "REUSE ME", "(Before 2015)", "(Original: ...)", `.hqt` files), ones only created (`CREATED_1_60_1`) or removed, classic or Classic Era quests with no Forever timeline that QuestieDB's Forever data doesn't have either (the Incubus quests, Darnassus's Desperate Prayer), profession quests (`requireSkill`), library research entries, and repeatable ones no chain needs (the Saptas);
- races: AllTheThings' (its race groups such as `HORDE_PALADINS` read from its `races.lua`; `SKYBORNE_ALLIANCE`/`SKYBORNE_HORDE` become the race name `Skyborne`, which the engine matches against any Skyborne race file); Zephras Isle's are for the Skyborne; a quest with no races takes its chain's; a prerequisite only other races can take is dropped (AllTheThings' The Great Windborne Cat Spirit lists the Tauren The Great Cat Spirit);
- a quest without a class that a kept chain needs (The Great Windborne Cat Spirit, 98404) comes along for that class, as the class guides do with QuestieDB's.

`forever_class_quests.inject(db)` adds them to the loaded QuestieDB data in its own shape (like `att_dungeons.py`), so the class guides, the campaign (`insert_class_quests`), its variants and the starter routes place them like any other class quest. Givers stand where QuestieDB has them, or at AllTheThings' position (a stand-in when QuestieDB has the NPC or object only on another map: the Brazier of the Dormant Flame is in Durotar there, Loch Modan here). Objectives go to the first spot AllTheThings gives, otherwise to the giver with `gameWaypoint`. AllTheThings doesn't record turn-ins: a quest goes to the next quest's giver when its chain continues, otherwise its turn-in says "the game's quest marker shows where"; both carry `gameWaypoint`. A quest with no level takes its prerequisites', else the lowest of its giver's other quests. `generate.py`, `starter_routes.py`, `routes.py` (speed, alt, hardcore, group), `dungeons_classes.py`, `estimate.py` and `verify.py` inject them. In the starter routes, they're only taken when they start in the zone or its capital (or follow a chain that does). Re-run the import when AllTheThings updates, then regenerate everything.

To see which class quests nobody routes:

```
python3 tools/class_coverage.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
```

## Class quest walkthroughs

```
python3 tools/class_walkthroughs.py            # campaign routes and the Dungeons and classes pack
python3 tools/class_walkthroughs.py --check    # tests/check.sh runs this
```

The generators' class quest notes only say what to accept and hand in. `tools/data/class_walkthroughs.json` holds a walkthrough for each class quest with an objective: where to go, what to do there (use an item, beat an NPC until it gives up, Pick Pocket rather than kill, a timer, an emote) and what to watch out for, plus a line on what a chain leads to. Where a generator could only put an objective at the quest giver, the entry moves it to the real spot (`at`, an NPC or object resolved to map coordinates from QuestieDB). Steps of the dungeon quest guides keep their own notes. Editing the JSON and running the tool again replaces what it added before.


## Owner edits on top of the generators (DEV14.132)

```
python3 tools/route_overlay.py              # put the edits and counts on every route file
python3 tools/route_overlay.py --check      # tests/check.sh runs this: fails on a stale edit
python3 tools/objective_counts.py --questiedb ../QuestieDB --refresh   # reread the counts after a QuestieDB update
python3 tools/route_overlay.py derive OLD/AetherGuide_Content NEW/AetherGuide_Content --out edits.json
python3 tools/route_overlay.py add edits.json   # 10.0: into the overlay and the route files, then checked
```

Step by step, with a worked example: `docs/OWNER-ROUTE-EDITS.md`.

The owner's DEV14.132 build edited the generated content modules by hand. Those edits are data now, put back on top of every generator run by `layout.write_route` (`route_overlay.finish`), in this order: the class quest walkthroughs (above), objective counts, the level goal, the overlay.

- **Objective counts** (`tools/objective_counts.py`, `tools/data/objective_counts.json`): a plain objective note says how many, "The People's Militia: Kill 15 × Defias Trapper.", with the number from QuestieDB's objective text. Only plain notes, not optional steps, more than one; the dungeon leveling routes and dungeon quest guides keep their notes.
- **Level goal**: the last part of each 12-60 route gets `campaignLevelGoal = 60`.
- **The overlay** (`tools/data/dev14_overlay.json`): his travel directions in notes, the 12-20 route choice prompt, position fixes, prerequisites and level gates for Forever's new-zone quests, the Riverglades, Shen'dralas and Mount Hyjal step order, and the step fields `arrivalMapId`, `bindNearStep` and `manualEntrance`. Each edit names its guide without the family prefix, the families it is for, the step by what it is (`TURNIN:q64#1`, `HEARTH:m1436:set/westfall#1`), and what the step held before: a step that has changed since is left alone and reported. `rejected` lists the edits that are not made and why (none now).
- **Owner-confirmed values** (`tools/data/owner_confirmed.json`, `tools/owner_confirmed.py`): where the owner checked a value in game and QuestieDB or AllTheThings says otherwise, his value is used. Each entry names the quest, the value, what the reference data says and "confirmed in game by the owner, Dec 2026". `objective_counts.py` writes the listed counts in place of QuestieDB's; `verify.py --questiedb` accepts the listed step positions for exactly those steps at exactly those positions (no wider tolerance). Add an entry only for a value checked in game.

What was checked against QuestieDB, and what was left out: `docs/DEV14-CONTENT-REVIEW.md`. To take in later hand edits, build both versions and run `derive`, then review the result the same way before it goes into the overlay. The dungeon leveling routes copy the campaign's first part (`tools/packs/runs.py lead_in`), so a regeneration of them takes the campaign's directions and counts along.

## Guide sections and chapter descriptions

```
python3 tools/section_names.py --refresh-places   # reread the Explorer pack's areas into tools/data/section_names.json
python3 tools/section_names.py                    # put sections and descriptions on every route file
python3 tools/section_names.py --check            # tests/check.sh runs this
```

The engine's Today page lists a guide's sections by place and the Guides page shows a sentence under each chapter. In every 12-60 leveling family (not the dungeon quest guides), `layout.write_route` adds, after the overlay:

- `section = "<place>"` on the first step of each section (a section runs until the next step with one). Places are the zone (the game's name, `zones` in the JSON) or an area in it: the Explorer pack's exploration areas (`packs/AetherGuide_Explorer/Places.lua`: AllTheThings' exploration positions and the game's area names, `areas` in the JSON), the nearest area point within 7 map units of the step (areas sharing a point with another are left out), or the dungeon of a dungeon objective step. QuestieDB has a zone for each spawn but no subzone, so it names nothing here. A new zone or route choice starts a section, except an errand (under 3 steps in another zone and back, or up to 6 in a town or capital between two stays in the same zone); inside a zone visit, parts of at least 5 steps are named after the area at least half their steps are in, otherwise after the zone; splits get dearer until the default path has 8 sections, and if that isn't enough the smallest section joins its smaller neighbour under the bigger one's name (zone changes too), so every default path has at most 8. Two neighbouring sections never share a name. Steps for one class, race or profession move no boundary and never carry the field.
- `description`: "Alliance leveling, 12-20: Westfall, Redridge Mountains and Darkshore, then on to Ashenvale, Wetlands and Duskwood (20-30)." from the guide's faction, family, levels, the zones with 8% or more of its default path's steps, and the places in the next chapter's title not named already, with its levels; 200 characters at most.

`review` in the JSON lists every guide's sections (step number, place, route choice) and description, for checking by hand.

### Guide audit

```
python3 tools/audit_guides.py --questiedb ../Questie --engine ../Fantasy-Glass-AetherGuide
```

Goes through every guide (the route families, every pack and the engine's starter routes) step by step and writes `tools/audit/REPORT.md`: notes that name a different quest than the step, objectives far from anything the quest needs, quests picked up and never handed in (or handed in without a pickup), class- or race-only quests without a class or race on the step, quests far above the guide's level, map IDs the game doesn't have, repeated steps and placeholders left in notes. Since 5.0 it also finds objective steps that come after their quest's turn-in, two quests the game only lets you take one of picked up on the same path, pickups set to a lower level than the game asks for, and notes that don't say what to do; and, as a hint about the walk rather than a mistake, objectives side by side with a long walk between them ("split"). It writes `docs/GUIDE_REVIEW.md` too: every guide on one line with what the checks found in it and the QuestieDB commit. Findings looked at and left as they are go in `tools/audit/known.json` with the reason. `tests/check.sh` runs it when ENGINE and QUESTIEDB are set.

### Dungeon and raid coverage

```
python3 tools/dungeon_coverage.py --att ../AllTheThings           # writes tools/audit/DUNGEONS.md
python3 tools/dungeon_coverage.py --att ../AllTheThings --check
```

For every 5-man dungeon and raid (1.12 and Forever's new dungeons): the walkthrough, every boss in
order with its `BOSS` step, its floor and spot (`tools/data/dungeons/DungeonFloorData.lua`), the way
from the boss before it, and its loot in the pack against AllTheThings' dungeon and raid files
(switched-off loot, such as Onyxia's, is noted). What the data doesn't have is listed as missing.
`--check` fails when the report is out of date, a boss step is missing or out of order, or the
pack's loot and AllTheThings' differ. Run it after the Dungeons and classes and Endgame packs.

### Website guide catalog

```
python3 tools/site_catalog.py --questiedb ../Questie --engine ../Fantasy-Glass-AetherGuide \
    --out ../Fantasy-Glass-AetherGuide/site/guides/guides.json
python3 ../Fantasy-Glass-AetherGuide/site-src/guides/build.py
```

It also writes `GuideChecks.lua` here and in the engine's starter routes: the badges, and where each guide's steps come from (the generator named in the file's header, the QuestieDB commit, when the file was built and when it was checked; the quests whose notes come from `tools/data/class_walkthroughs.json` are marked as written by hand). The add-on shows it on the guide check page. Writes the list behind the website's Guides page: every guide's name, where it comes from, faction, levels, steps, quests, zones and tags. No step text, positions or notes leave this repo. Each guide gets the "Checked" badge when the guide audit above finds nothing in it, and the "Played" badge when it's in `tools/data/played.json` (kept by hand: `{"guide_id": {"date": "2026-12-10", "by": "DustyMouse"}}`, for guides someone played from start to finish). Run it before each release, after the routes and packs are regenerated, and commit `guides.json` and the page in the engine repo.

### Quest names

```
python3 tools/quest_names.py --questiedb ../Questie --engine ../Fantasy-Glass-AetherGuide
python3 tools/quest_names.py --questiedb ../Questie --engine ../Fantasy-Glass-AetherGuide --check
```

The game only knows a quest's name once it has seen it, so a step for a quest you haven't picked up, or one of Forever's own (writs, new zones), would show "Quest #94214". This writes `AetherGuide_QuestNames` in the engine repo: the name of every quest the campaign, the packs and the starter routes point at, from QuestieDB and `tools/data/*.json`. The engine asks the game first, then this table. Run it after regenerating routes or packs, then `python3 tools/build_modules.py` in the engine repo, and commit there. `--check` fails if a quest has no name or the engine's file is out of date.

## Verify

```
python3 tools/verify.py                                   # structure only (runs in CI)
python3 tools/verify.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
```

`--starter` is the engine repo or its `AetherGuide_Starter` folder (every tool's `--starter` takes either, and stops on a folder without the starter routes); `--questiedb` needs it, since the campaign counts the starter routes' quests as done.

Both check each route choice as its own path through its guide, that every alternative option hands in what it picks up, and the shape of the `rep` and `vendor` fields. The full check confirms every quest exists and is available to the faction, its prerequisites are turned in earlier in the route, and each ACCEPT and TURNIN is within 1% of the map from where the quest giver stands.

## Reference data report

```
python3 tools/reference_report.py conflicts [--questiedb ../QuestieDB]   # where routes and sources disagree on a pickup or hand-in spot
python3 tools/reference_report.py missing [--questiedb ../QuestieDB]     # quests with no name, or a pickup/hand-in nobody can place
python3 tools/reference_report.py coverage [--questiedb ../QuestieDB]    # named, placed and confirmed quests, per zone map
python3 tools/reference_report.py snapshot OUT.json                      # the reference fields of every route quest, for later
python3 tools/reference_report.py compare OLD.json                       # what changed since a snapshot, and the guides it touches
python3 tools/reference_report.py affected quest|object|item|zone ID     # guides and steps that use one entity
python3 tools/reference_report.py corrections PASTE.txt                  # read players' "AGFIX 1" lines (/ag studio data export)
```

The repo side of the engine's 8.0 data screens (`/ag studio data`, `DataSources.lua` and `DataIntel.lua` in the engine repo). The sources are the route files of every family (trust 0.9), the givers in `att_world.json` and `new_zones.json` (with `corrections.json` applied, 0.6) and, with `--questiedb`, the giver's and the ender's spawn when that NPC stands in one spot (0.6). Spots more than 1.0 map unit apart disagree, the engine's rule. Each side's routes are compared among themselves, since a quest both sides share can be given by a different NPC to each (class quests). Add `--json` for machine-readable output and `--limit N` to cut a long list.

Keep a snapshot from each release (`snapshot`) and `compare` the next one against it before shipping: the changes list says which quests moved or were renamed and which guides use them. `corrections` only lists what players sent as candidates; a giver move still goes through `tools/data/corrections.json` and QuestieDB as above, and a field fix through `python3 tools/refdb.py set ... --source` (which keeps where it came from); `python3 tools/refdb.py show quest ID` shows one quest as each import has it. `tests/reference_report_test.py` covers it without QuestieDB.

## Route variants: speed, alt and hardcore-safe

The campaign also carries three other ways through 12-60, each in its own category so players can pick one, and each its own route family add-on: **Speed route (12-60)** (`AetherGuide_Campaign_Speed/Speed_*.lua`), **Alt route (12-60)** (`AetherGuide_Campaign_Alt/Alt_*.lua`) and **Hardcore-safe route (12-60)** (`AetherGuide_Campaign_Hardcore/Hardcore_*.lua`). Their guide ids start with `speed_`, `alt_` and `hardcore_`. Like the campaign files they're generated, so don't edit them by hand:

```
python3 tools/packs/speed.py    --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
python3 tools/packs/alt.py      --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
python3 tools/packs/hardcore.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
python3 tools/packs/routes.py   --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter   # self-check
python3 tools/packs/estimate.py --questiedb ../QuestieDB --detail                                                   # time to 60
```

`tools/packs/routes.py` plans each variant with `generate.py`'s own builder (`generate.build_parts`, through the hooks in `generate.Hooks`), so the variants get everything the campaign has: Forever's new dungeons and the key steps, the route choices, the centaur reputation sections and the shopping stops. Its self-check confirms that, with no rules, it rebuilds the campaign files byte for byte. Whole-route passes (flights and hearthstones, the hardcore level margin and warnings) run once along each path through the route choices and reputation sections (`routes.per_path`), so one option's steps never move another option's clock. Run `alt.py` and `speed.py` after regenerating the campaign: they time the campaign's zones (default path only). The Shadowforge Key chain is left out of the hardcore route (you have to die to see Franclorn) and out of the alt and speed routes (a key chain).

**Time model** (`tools/packs/estimate.py`): one simple model for every route, good for comparing them, not a promise of play time. Walking between steps (map distance; faster once mounted at 40), 6 minutes for changing zone on foot, 3 for a flight, 4 per kill or collect objective, 0.3 per talk, and level-up stops at one same-level kill a minute ((5 x level + 45) XP), 1.5 times that in a dungeon plus 10 minutes to find a group. Turn-ins give QuestieDB's quest XP, doubled for the monsters killed on the way (as the planner assumes).

### Alt route rules (for a second character and beyond)

1. **One way through**: no side branches (Horde's Silverpine part is left out).
2. **No one-time chains.** A chain is every quest linked by prerequisites. A chain is skipped when it holds a raid attunement or dungeon key quest (a quest that rewards a key item in QuestieDB, a quest named "Attunement...", or one of Dragonkin Menace, Warlord's Command, Seal of Ascension, Attunement to the Core, The Key to Scholomance), or when it's a long story chain: 5 or more quests, givers in 3 or more zones, and fewer XP a minute (the chain on its own, by the time model) than a dungeon run at its level.
3. **Quickest zones.** Using the campaign's own steps timed by the model, a zone visit is dropped when it earns fewer XP a minute than a dungeon run at that part's level; a new-zone part (Shen'dralas) is dropped the same way. Zones with no turn-ins of their own (the way into Gnomeregan or the Scarlet Monastery) stay.
4. **Dungeon runs for levels**: a level-up stop becomes "Run (dungeon) with a group until level N" (with `dungeon` set) when a dungeon for that level is on the same continent, nearest entrance first. Solo players can still kill monsters instead.
5. **Flights and hearthstones**: a "Fly to (zone)" step whenever the route changes zone and it has already learned a flight path in both zones (same continent); the optional "make this inn your home" steps are kept only where the route comes back to that zone later, and then a "Use your Hearthstone" step replaces the trip back (at most once an hour by the model's clock).

### Speed route rules (the fastest way to 60)

Everything in the alt route, plus:

1. **Fewer small quests**: a quest stays only if, on its own (walk from the giver past its objectives to the turn-in, by the time model), it earns at least as much XP a minute as killing monsters of its level alone, or if it leads to a quest that stays. Dungeon quests, steps toward them and group quests (optional anyway) aren't judged this way.
2. **More dungeons**: dungeon quests are planned as done in full (the campaign counts them at half, for players who skip them), so the level-up stops that remain become dungeon runs.

### Hardcore-safe route rules

1. **Left out**: escort quests (QuestieDB's party-accept flag), quests whose kill or loot monsters are all elite, rare elite or bosses (QuestieDB NPC rank), open-world group quests, quests whose monsters start more than 2 levels above the quest, Forever new-zone quests known to be group quests, and class quests that are escorts or have elite objectives (with everything that follows them).
2. **Level margin**: every quest is taken at its level minus 2 or higher (no orange or red quests). The ACCEPT step's `minLevel` says so, and when the model character is too low a "Reach level N before taking the next quest" stop comes first.
3. **Warnings** (`warn = "..."`) on the step that sends you to a danger spot: hostile elites (level at most 3 under yours) or rares (your level or higher) within 5 map units, kill or loot monsters 2 or more levels over you, and dungeon objectives. The same warning isn't repeated on the next step. New zones have no monster data yet, so their first step says so instead.
4. Dungeon quests stay optional, as in the campaign, with a warning.

### Duo, hardcore duo and healer routes (4.1)

QuestieDB has no suggested group size, so these go by the levels of the elites a group quest needs (QuestieDB NPC levels and ranks), against the quest's own level.

- **Duo route** (`duo.py`, guide ids `duo_*`): the campaign for two, tuned for a strong pair (a tank and a healer). A group quest whose elites are at most 1 level over the quest, with no boss, is on the route (not optional) with `groupSize = 2` and counts in full in the level model; one whose elites are 2-4 over stays optional with `groupSize = 3`, 5 or more over with `groupSize = 5`. Forever's new zones have no monster levels: their group quests stay optional with `groupSize = 3`. Dungeon quests stay optional with `groupSize = 5`. The first step says which pairs are strong (a general rule).
- **Hardcore duo route** (`hardcore_duo.py`, `hardcoreduo_*`): the hardcore-safe route's rules, except that a group quest comes back when every elite it needs is a plain elite (rank 1: no rare elites or bosses) at or under the quest's level and it isn't an escort; then it's on the route with `groupSize = 2`, a warning, and `minLevel` at the elites' top level (instead of the quest's level minus 2). `verify.py` checks every pickup against these rules.
- **Healer route** (`healer.py`, `healer_*`): the campaign with group quest timing. In each zone visit (on each path through the route choices), the group quests' objectives move to just after the last group quest pickup of the visit, as long as each is still handed in after them, and the first says how many there are and which: one group for all of them. Group quests get `groupSize` (3, or 5 for elites 5 or more levels over the quest), dungeon quests 5, and level-up stops become dungeon runs (`routes.FastTravel`). The first step has a few general healer tips.

### PvP realm and quiet routes (4.1)

QuestieDB has no player counts and nothing about times of day, so neither route says anything about busy hours. The engine's `ZoneCrowds.lua` learns those in game (players seen on nameplates, by zone and hour) and says so under the step. What the routes use (`contested.py`):

- **Quests per faction in a zone at your levels** (a part's level range, 2 either side), not counting class, profession or repeatable quests: quests given there by an NPC friendly to that faction alone, plus quests from NPCs both factions use, objects, or filed under the zone, only where that faction has a flight master or innkeeper of its own in the zone.
- **Route choices**: the option whose zones have the fewest of the other faction's quests for each of yours becomes the default, when it's at least 0.15 fewer than the campaign's default (`SWITCH_MARGIN`); the old default stays as an option, and the option with the fewest is marked in the path picker. Today that moves the Alliance 48-55 part to the Hinterlands, Searing Gorge, Burning Steppes and Blasted Lands (Horde: 57 quests there against 169 in the Kalimdor zones). The PvP realm and quiet routes make the same pick: the players you share each quest with grow with (both factions' quests) / (yours) = 1 + that ratio.
- **PvP realm route** (`pvp.py`, `pvp_*`): a warning on the first step in a zone in each part when the other faction has 5 or more quests there at your levels (with both counts), and on steps within 6 map units of one of the other faction's flight masters or innkeepers (its town; not in a neutral town, where an innkeeper both factions use stands nearby).
- **Cost**: by the time model the Alliance PvP realm and quiet routes take about 95.5 hours to 60, against about 84 for the campaign's other variants: the eastern 48-55 option has fewer quests and more level-up stops. The Kalimdor option is still in the path picker. Horde's picks don't change (about 84 hours). The first step of each route says so, with both figures from the time model and the zones that cost the time, whenever a route takes 3 or more hours longer than the campaign (`contested.slower_note`, `SLOWER_HOURS`).
- **Quiet route** (`quiet.py`, `quiet_*`): objectives whose monsters or object have a single spawn point in QuestieDB (a named monster) say so on their step: when it's busy, players queue for them.

### Dungeon leveling, no-grind and gathering routes (4.1)

Hours by `tools/packs/estimate.py` (same model as every route; the campaign is about 84.1 hours for Alliance and 83.7 for Horde).

- **Dungeon leveling route** (`runs.py`, guide ids `runs_*`, category "Dungeon leveling route (12-60)"): finishes the dungeon family. One guide per dungeon of `routes.DUNGEONS` the faction reaches easily, in level order (a dungeon you're already past is skipped): its quests you can take at that level (the dungeon quest guides' selection, nothing whose earlier quests aren't on the route, nothing started from a dropped item or from someone only found by the way in), the way in, "Run X with a group until level N" (`GRIND` with `dungeon`; N from the time model so the turn-ins after it reach the next dungeon's level; the last runs to 60), the objectives inside and the turn-ins after. Before the first dungeon (Ragefire Chasm at 13, the Deadmines at 17), the campaign's first part, cut at the turn-in that reaches that level, quests not handed in by then left out. About 170 hours by the model for each faction: it counts a run at only 1.5 times killing monsters alone (plus 10 minutes to find a group), so it's no promise; with a steady group runs go faster.
- **No-grind route** (`nogrind.py`, `nogrind_*`): the campaign with no level-up stops. A part doesn't end with "reach level N" and the next part starts at the level the character really has; where the planner would stop for levels, it adds the zone with the most quest XP at that level (quests up to 5 under and 4 over; a zone the part doesn't visit yet first, the same continent first, then a second visit to one it does for the quests that were too high), up to 10 per part, and plans the part again. A part before one of Forever's new zones has to reach that zone's level this way. One way through each part (the route choices' other options are the "fewer quests, more grinding" ones). 0 level-up stops; about 89.1 hours (Alliance) and 89.7 (Horde).
- **Gathering routes** (`gather.py`; Mining `mining_*`, Herbalism `herbalism_*`, categories "Mining route (12-60)" and "Herbalism route (12-60)"): the campaign, plus: learn the profession from the trainer nearest the first step (`LEARN_PROFESSION`; ticks itself off if you have it) and, for Mining, buy a Mining Pick; for each skill range of the Professions pack's plan (`professions.py` MINING_PLAN, HERB_PLAN), a gathering loop at the end of the zone stay at those levels with the most nodes of that range (QuestieDB spawn points, at least 12): up to 8 `GATHER_LOOP` stops, round again until the skill (`skillTarget`; `loopStart` on the last stop); each rank (`TRAIN_RANK`, Journeyman, Expert, Artisan) after the loop that reaches its skill, once the character has Forever's level for it, at a trainer in a zone the route reaches soon after or the capital; and on the first step of every zone stay, which nodes to gather on the way. Profession steps carry `profession`, so without the profession the route is the campaign. Horde's Silverpine branch gets its own. The time model walks each loop round until its skill, one node per stop each time round, 0.1 minutes a node, not counting what you gather on the way: Mining about 95.4 hours (Alliance) and 95.7 (Horde), Herbalism 95.7 and 93.9.

### 4.5 notes in the existing families

Free updates for Campaign owners, built into the families above rather than new ones (`tools/packs/mastery.py` holds the shared monster-data helpers; distances in yards use the map sizes in the engine's `GuideMapDimensions.lua`, next to `--starter`). QuestieDB has no respawn times, patrol paths, social aggro or objective counts, so no note says anything about them.

- **Hardcore-safe pulls** (`hardcore.py`, so the hardcore duo route too): a kill or collect step gets "Pulls: ..." when its objective monsters (normal rank, spawn points within 150 yards of the step) stand closer together than a same-level monster's aggro range (about 20 yards; median distance from each spawn point to its nearest neighbour), go over your level by the time model, or share the spot with other hostile monsters at your level or higher. The "Monsters here go up to level N" warning now counts only objective monsters spawning near the step (an item many monsters drop, such as Linen Cloth, used to warn about level 45 monsters in Redridge).
- **Hardcore mastery** (`hardcore.py`): the first step of each zone visit names up to three danger spots near the route's steps there: a 5-map-unit cell (as the grinding spots) within 150 yards of a step that holds hostile elites (at most 3 levels under you) or rares (your level or higher), or 6 or more spawn points of monsters 3 or more levels over you; elites count most. Not in the capitals. Level-up stops move to the nearest safe grinding spot on the map (`route_data.grind_spots`: no elites or rares in it, monsters at or under your level and at most 4 under). The first step points to the Dungeons and classes pack's escape guides (`/ag escape`); class escape plans live there.
- **Speedrun** (`speed.py`, speed family only, not the melee and caster routes built on it): a step whose quest gives you an item to use (the quest's source item, when an objective is a kill credit or object objective with its own text, or an item nothing drops or sells) gets `itemId` and `useItem` (the engine's item button) and a line saying so; runs of kill or collect objectives of different quests, one after another within 60 yards, get a pull plan on the first of them. Split times come from the engine's route review (below).
- **Alt army** (`alt.py`, alt family only): each part's first step lists the trade goods (QuestieDB item class 7) its quests ask you to collect, for a bank alt or the Auction House to supply ahead; quest items (class 12) are left out. No counts: QuestieDB doesn't have them.
- **Raid-group leveling** (`group.py`, group family only): in the classic game quest kills and loot don't count in a raid group, so the first step says to split into parties of five; the first step of each zone visit with four or more quests' objectives splits them into up to four areas by position (k-means, deterministic) so each party starts in a different one; objectives with five or fewer spawn points of their monsters within 150 yards say parties take turns (the engine learns respawn times in game).
- **Zone mastery tips and time estimates** (`route_data.py`, in `RouteData.lua` for every family): see "Route data for the 4.0 features" below.

### Checks

`python3 tools/verify.py` checks every 12-60 route file (the campaign, speed, alt and hardcore families): that `Manifest.lua` and the family TOCs are up to date, structure, known categories, unique guide ids across files, `warn` and `dungeon` are text. With `--questiedb` it also checks every quest against the database and, for the hardcore files, that no escort or all-elite quest got in, every pickup has the level margin, and warnings are present. Play every file with the engine's simulator (from an engine checkout): `lua5.1 tests/simulate.lua ../campaign/AetherGuide_Campaign_*/*.lua`.

## Guide packs

Paid guide packs live in `packs/`, with their generators in `tools/packs/`. See [packs/README.md](../packs/README.md).

## Content workflow: tools/studio.py

One command for making, checking and playing guides outside the game (8.0). It runs the repo's own tools and the engine's simulator; it adds no rule the game doesn't have.

```
python3 tools/studio.py new my_route --title "Westfall loop" --faction Alliance --levels 12-16   # tools/drafts/my_route.lua
python3 tools/studio.py validate FILE... [--engine ../Fantasy-Glass-AetherGuide]
python3 tools/studio.py simulate FILE... --engine ../Fantasy-Glass-AetherGuide [--strict] [-v]
python3 tools/studio.py build [--check] [--full --questiedb $Q --att $ATT --starter $S] [--dry-run]
python3 tools/studio.py diff [--since v7.0.0] [FILE...]
```

- **new** writes a guide skeleton (id, title, side, levels and one placeholder step) to `tools/drafts/` (or `--out`). `tools/` isn't shipped, so a draft can't reach a release by accident; to ship a guide, give it a generator or put it in a pack.
- **validate** loads each file (Lua is read by the same stand-in the generators use, nothing else runs) and checks every guide: the engine's import rules (`RouteCodec.lua`'s `ValidateRouteData`, what the game runs on an imported route, when an engine checkout is found: `--engine`, `ENGINE`, or `../Fantasy-Glass-AetherGuide`), unique ids, a next guide in the files given, known actions, and no quest finished or handed in before the step that takes it. Campaign route files also get `tools/verify.py`'s structure checks. Exits 1 on any problem.
- **simulate** plays the files with the engine's `tests/simulate.lua` (from the engine checkout) and fails on a stuck step or a Lua error. `--strict` plays in strict route order.
- **build** rewrites `Manifest.lua` and the family TOCs (`tools/layout.py`) and runs `tests/check.sh`; `--full` first runs every generator in the order of "Regenerate everything" below (read from this file, so there is one list). `--dry-run` prints the commands.
- **diff** compares every guide in the campaign families and the packs (or the files given) with the newest `v*` release tag (or `--since`): guides new or gone, steps before and after, quests in and out, steps that differ.

In game, `/ag studio workbench [route]` is the same idea for a route you are making: its quality score from the guide checks, the route check, what it names that the data doesn't know, test players, saved versions, its published revision and whether the community library reviewed it, with buttons for the test run, the route check, the summary and publishing.

## Regenerate everything

After a change to the tools or the data, regenerate every file from its generator, in this order (the alt and speed routes time the campaign's zones, and the class guides place their pickups against the campaign):

```
Q=../QuestieDB; S=../Fantasy-Glass-AetherGuide/AetherGuide_Starter; ATT=../AllTheThings; AW=tools/data/att_world.json
python3 tools/starter_routes.py --questiedb $Q --out $S
python3 tools/starter_zephras.py --att $ATT --out $S/Skyborne_ZephrasIsle.lua
python3 tools/packs/skyborne.py --att $ATT --att-world $AW --out $S
python3 tools/generate.py --questiedb $Q --starter $S
python3 tools/packs/speed.py --questiedb $Q --starter $S
python3 tools/packs/alt.py --questiedb $Q --starter $S
python3 tools/packs/hardcore.py --questiedb $Q --starter $S
python3 tools/packs/duo.py --questiedb $Q --starter $S
python3 tools/packs/hardcore_duo.py --questiedb $Q --starter $S
python3 tools/packs/healer.py --questiedb $Q --starter $S
python3 tools/packs/pvp.py --questiedb $Q --starter $S
python3 tools/packs/quiet.py --questiedb $Q --starter $S
python3 tools/packs/group.py --questiedb $Q --starter $S
python3 tools/packs/nogrind.py --questiedb $Q --starter $S
python3 tools/packs/gather.py --questiedb $Q --starter $S
python3 tools/packs/runs.py --questiedb $Q --starter $S
python3 tools/dungeon_quests.py --questiedb $Q --att-world $AW
python3 tools/packs/endgame.py --questiedb $Q --att $ATT --att-world $AW
python3 tools/packs/professions.py --questiedb $Q --att $ATT
python3 tools/packs/dungeons_classes.py --questiedb $Q --starter $S --att-world $AW --att $ATT
python3 tools/packs/forever_extras.py --questiedb $Q
python3 tools/packs/gold.py --questiedb $Q --att-world tools/data/att_world.json
python3 tools/packs/battlegrounds.py --questiedb $Q --att $ATT --att-world $AW
python3 tools/packs/mounts_pets.py --questiedb $Q --att $ATT --att-world $AW
python3 tools/packs/explorer.py --att $ATT --questiedb $Q --att-world $AW
python3 tools/packs/treasure.py --questiedb $Q --att $ATT --att-world $AW
python3 tools/packs/events.py --questiedb $Q --att $ATT --att-world $AW
python3 tools/class_walkthroughs.py
python3 tools/class_walkthroughs.py ../Fantasy-Glass-AetherGuide/AetherGuide_Starter/*.lua
python3 tools/route_data.py --questiedb $Q
```

The two `class_walkthroughs.py` lines add the class quest walkthroughs (below) to the starter routes; the campaign route files get them, the objective counts and the owner's reviewed edits as they are written (`tools/route_overlay.py`, above). After the route generators, run `python3 tools/cluster_pass.py --questiedb $Q` too. The starter routes (the first three lines) are in the engine repo: commit them there, with `tools/quest_names.py` (below).

### Checks against the data

CI has no QuestieDB or AllTheThings checkout, so it runs the structure checks only. Before committing generated files, run the checks against the data locally:

```
ENGINE=../Fantasy-Glass-AetherGuide QUESTIEDB=../QuestieDB ATT=../AllTheThings bash tests/check.sh
```

With ENGINE and QUESTIEDB set (ATT is optional), `tests/check.sh` also runs `tools/verify.py --questiedb` (every route family), `tools/packs/verify_dungeons_classes.py --questiedb`, `tools/packs/verify_packs.py --questiedb`, `tools/quest_names.py --check`, `tools/route_data.py --check` and the guide audit. Then run the engine's simulator on every route family, the starter routes and every pack (0 stuck).

`tools/data/att_world.json` is the AllTheThings world import (`tools/att_world.py`); the dungeon quest guides, the Endgame pack and the Dungeons and classes pack read it.

## Route data for the 4.0 features

```
python3 tools/route_data.py --questiedb ../QuestieDB           # writes RouteData.lua
python3 tools/route_data.py --questiedb ../QuestieDB --check   # tests/check.sh runs this with QUESTIEDB set
```

`RouteData.lua` (in the campaign's root add-on, so every route family has it) hands the engine's 4.0 route features their data through `AetherGuide:RegisterRouteData` (engine `RouteData.lua`); on an older engine it does nothing. Run it last, after the route files: it reads them.

- **Grinding spots** (engine `GrindSpots.lua`, `/ag grind`): in every zone the routes visit, QuestieDB spawn points of hostile or neutral normal-rank monsters (no elites, rares, bosses, quest givers, vendors or critters) on a 5-map-unit grid; a cell is a spot with at least 8 spawn points of monsters within 3 levels and no elite or rare spawn in it, at the middle of those spawns; the busiest 3 per map and level are kept. QuestieDB has no respawn times, so a spot is only as good as its spawn count; the engine learns each class's real XP an hour at each spot while players grind there.
- **Quest chains** (engine `QuestChains.lua`, `/ag chain`): route quests linked by QuestieDB's prerequisites and `nextQuestInChain`, four or more together, ordered so each quest follows what it needs; named after the last quest.
- **Zone mastery tips** (engine `ZoneTips.lua`, 4.5): per zone of each campaign guide, the three things that save the most time by the time model: monsters that count for two quests, a quest item that drops from monsters another quest has you kill (items fewer than ten kinds of monster drop), and the slowest quest (less XP a minute than killing monsters of its level, and no later route quest needs it). Only monsters living on that map count. The engine shows a tip only on guides that have all its quests.
- **Time estimates** (engine `RouteReview.lua`, 4.5, `/ag review`): the time model's minutes, steps and starting level per zone of every guide of every family (default path, model character), keyed like the engine's pace log, so the review can compare your time in each zone with the route's.
- **Quest experience** (engine `LevelingLab.lua`, 8.0, `/ag lab`): for every quest any route family has a step for, QuestieDB's XP table entry as `{ quest level, full XP }` (`questXP`). The engine's leveling lab plays routes forward with it (strategy comparison, route benchmark, campaign simulator, zone advice); a quest the table doesn't have is left out and the engine counts it as unknown or estimates it from the player's own hand-ins, saying so.
- **Tricky-spot pictures** (engine `SpotPictures.lua`, `/ag picture`): the engine shows a picture for a step when this add-on has one. Pictures go in `Art/Spots/<key>.tga` (256x128, a power-of-two size the game can load); `tools/data/spot_pictures.json` holds an optional hint line per key (`{"dungeon_wailing_caverns": "..."}`, only things checked in game). The keys the routes can use, with the map and position of each spot, are in `tools/data/spot_pictures_wanted.json` (dungeon entrances, objects a quest starts from, objectives that are objects); `"have"` says which have art. None are made yet: they have to be screenshots from the game. In game, `/ag picture key` prints the keys of the current step.

## Packaging

Each product ships as its own add-on zip, attached to the same GitHub release by `.github/workflows/release.yml` when a `v*` tag is pushed:

- `AetherGuide_Campaign-<tag>-forever.zip` from the BigWigs packager: the repo root minus what `.pkgmeta` ignores (`packs/`, `tools/`, `tests/` and the repo files), with `.pkgmeta`'s `move-folders` lifting the six `AetherGuide_Campaign_<Family>/` folders to the top of the zip beside `AetherGuide_Campaign/`. `tools/check_campaign_zip.sh` checks the zip holds exactly those seven folders, each with its TOC (the release and check workflows run it). The download service matches `AetherGuide_Campaign-*.zip`, so players get all seven from the one download.
- `<AddonFolder>-v<Version>.zip` for each `packs/<AddonFolder>/`, made by `tools/package_packs.sh` with the version from that pack's own TOC. The download service (`worker/src/products.js` in the public repo) finds each pack by that name on the latest release.

Bump a pack's `## Version` in its TOC (and in its `RegisterPack` call) when it changes; the campaign's version is `AetherGuide_Campaign.toc`'s (the family TOCs and `Manifest.lua` copy it when regenerated: run `python3 tools/layout.py` after changing it), and the tag should match it.

### Content releases (9.0)

`tools/build_content.py` also writes, beside the parts, `content-lock-<version>.json` (every input and output with its SHA-256; `--verify OLD_LOCK` rebuilds and fails when the same inputs give different bytes, and names inputs that changed), `guide-manifest-<version>.json` (every packaged guide: stable step ids, hashes, dependencies) and `content-licenses-<version>.json` (each module's datasets and terms, from `tools/data/content_licenses.json`; a module not listed there, or using a dataset with an unknown licence, isn't packaged). The release workflow attaches all three.

```
python3 tools/content_release.py compare OLD_MANIFEST NEW_MANIFEST
python3 tools/content_release.py migrate check OLD_MANIFEST NEW_MANIFEST     # steps that went away need a mapping
python3 tools/content_release.py migrate set GUIDE OLD_STEP NEW_STEP         # or: migrate retire GUIDE OLD_STEP
python3 tools/content_release.py digest OLD_MANIFEST NEW_MANIFEST --names ../engine/AetherGuide_QuestNames/QuestNames.lua
python3 tools/content_release.py scenarios --characters chars.json [--covered covered.json]
python3 tools/content_release.py minimize FILE.lua GUIDE_ID --out small.lua
python3 tools/refdb.py pending                                               # corrections nobody has approved
python3 tools/refdb.py approve KEY --reviewer NAME --evidence "what was checked, where"
```

Every accepted correction (`corrections.json`, the overrides) needs an approval in `tools/data/approvals.json` with a named reviewer and evidence; `tools/refdb.py check` fails without one. Datasets marked `pendingReview` in `content_licenses.json` (forever-xp, the Wowhead guides, the talent calculators, warcraft.wiki.gg) shipped before the list: the build warns about them until their terms are recorded.

## Guide drafts (8.0)

```
python3 tools/draft_guides.py KIND --questiedb ../QuestieDB [--att-world tools/data/att_world.json] [--faction Horde] ...
```

One entry point for drafting guides from the verified data, with the same planners the packs use (`packs/packlib.py`'s Router, `dungeon_quests.py`, the hardcore rules, `packs/estimate.py`):

| Kind | Options | What it drafts |
| --- | --- | --- |
| `quests` | `--quests 123,456` | those quests and the quests they need first |
| `leveling` | `--class MAGE --race Gnome --from 10 --to 14` | a class, race and level route; quests more than two levels under `--from` count as done (pickups keep them as `pre`) |
| `zone` | `--zone 1436` (or a zone name) | every quest QuestieDB files under the zone |
| `rep` | `--rep-faction 59` | the quests that give a faction's reputation |
| `dungeon` | `--dungeon deadmines` | the dungeon's quests: pick up, run, hand in (bosses come from the Dungeons and classes pack in game) |
| `variant` | `--style hardcore\|speed\|complete --route FILE --guide ID` | a Hardcore (the hardcore pack's rules), speed (no optional steps, no quests far under the level) or completionist (optional steps kept, the zones' other quests added) version of a route |
| `bench` | `FILE [FILE ...] [--guide ID] [--questiedb ...]` | the same measures for routes and drafts side by side: steps, quests, zones, zone changes, walking in map units, and with QuestieDB the estimate model's XP and minutes (estimates, for comparing) |

Drafts are never finished routes. Each file goes to `tools/drafts/` (ignored by git, in no TOC), starts with `-- DRAFT, NOT REVIEWED.`, and every guide in it has an id starting `draft_`, a title starting `Draft: `, category `Drafts` and `generated = { kind, tool, reviewed = false, sources }`. A `.md` review list next to it says what was left out and why, which places are guesses (`gameWaypoint`) and which objective places came from AllTheThings. `tests/check.sh` fails if a shipped file holds a `generated` guide or anything under `tools/drafts/` is committed. To ship part of a draft, review it and move it into a generator. The engine reads the same label: an unreviewed `generated` guide can't be published from the studio.

Professions and collections are drafted in the game (`/ag studio gen profession`, `/ag studio gen collect`), where the player's skill, known recipes and goals are.

