# Route tools

The campaign route files (`Alliance_Campaign_12_60.lua`, `Horde_Campaign_12_60.lua`) are generated. Don't edit them by hand: change `generate.py` (zones, itineraries, level ranges) or `build_route.py` (how routes are planned), then regenerate.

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

The importer reads ATT's Lua files as text; nothing in them is executed. ATT records each quest's giver and position, minimum level and chain, but not the turn-in NPC or where objectives are, so `build_new_zones.py` routes these zones hub by hub: turn-ins go to the next quest's giver when a chain continues (otherwise back to the giver), and objective steps point at the area where the quest was given (WoW: Forever doesn't give add-ons quest objective markers; steps keep `gameWaypoint` in case it ever does). Quests that need a centaur clan's reputation (much of Shen'dralas) come after the main route through the zone, in a section per clan, with every step marked `rep` (see below). Re-run the import when ATT updates, then regenerate.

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

What goes in:

- **Zone quests**, including chain follow-ups that start in a capital.
- **Group quests** (objectives that are all elite), as optional steps labelled "Group quest (skip if you're solo)".
- **Dungeon quests**: objectives inside a dungeon point to its entrance (battlegrounds don't count) (dungeon quests stay in a bracket up to 8 levels under it), as optional steps labelled "Dungeon (name)". The dungeon quests are picked up on the way, and turned in after. Whole dungeon chains come along: the quests leading to a dungeon quest and the ones after it get the same level grace (up to 12 under, 5 over), talk-to steps are picked up whenever the route passes, and their pickups and turn-ins back in a zone already visited count as errands. Turn-in NPCs only met inside a dungeon (Celebras the Redeemed in Maraudon) point at the entrance, with "inside <dungeon>" in the note.
- **Class quests** above level 12 (up to 12 are in the free starter routes, added by `add_class_quests.py`). They're fitted in after the main route is planned, where the route reaches each chain's level, next to the nearest step, and can be anywhere in the world since only that class follows them.
- **Trainer visits**: a TRAIN step when the route passes your class trainer after two or more levels, and an optional detour to the nearest trainer when changing zones after four.

Left out: profession quests, repeatable, holiday and world-event quests (Ahn'Qiraj war effort, Scourge invasion), the level-60 dungeon set upgrade chain, and quests whose objectives are outside the guide's zones (other than dungeons).

### Route choices

Some parts of the route offer another way through the same levels (`choices` in `GUIDES`): Darkshore or Loch Modan instead of Westfall and Redridge at 12-20 (Alliance), Hillsbrad and Alterac instead of Stranglethorn at 30-37, and the Hinterlands, Searing Gorge, Burning Steppes and Blasted Lands instead of Kalimdor at 48-55. The guide gets `guide.choices` and each option's steps get `choice = "<id>"` (the contract in the engine's `docs/2.0-CONTRIBUTING.md`).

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
  lua5.1 tests/simulate.lua ../Campaign/tests/sim_choices.lua ../Campaign/Alliance_Campaign_12_60.lua ../Campaign/Horde_Campaign_12_60.lua
```

## Starter route class quests

```
python3 tools/add_class_quests.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
```

Adds class quests up to level 12 to the free starter routes in the public repo (lines marked `-- class`; running it again replaces them). Commit the result there.

## Verify

```
python3 tools/verify.py                                   # structure only (runs in CI)
python3 tools/verify.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
```

Both check each route choice as its own path through its guide, that every alternative option hands in what it picks up, and the shape of the `rep` and `vendor` fields. The full check confirms every quest exists and is available to the faction, its prerequisites are turned in earlier in the route, and each ACCEPT and TURNIN is within 1% of the map from where the quest giver stands.
