# Route tools

The campaign route files (`Alliance_Campaign_12_60.lua`, `Horde_Campaign_12_60.lua`) are generated. Don't edit them by hand: change `generate.py` (zones, itineraries, level ranges) or `build_route.py` (how routes are planned), then regenerate.

## Data

Quest, NPC, object and item data comes from [QuestieDB](https://github.com/Questie/QuestieDB)'s Forever tables (GPLv3). The routes use individual facts from it (quest IDs, NPC positions, objective locations); none of its files are copied into this repo. Fetch it next to this repo:

```
git clone --depth 1 --filter=blob:none --no-checkout https://github.com/Questie/QuestieDB
cd QuestieDB
git checkout HEAD -- data/Forever support/Forever/Zones support/Forever/QuestXP/xpDB-classic.lua
```

Needs Python 3 and `pip install lupa`.

## Generate

```
python3 tools/generate.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
```

The planner simulates a character for each guide: it walks between quest givers, objectives and turn-ins (nearest first within the current zone), follows each guide's zone itinerary, tracks XP so level-gated quests appear when they should, and adds flight path, hearthstone and level-up steps. Each guide continues from the one before it.

What goes in:

- **Zone quests**, including chain follow-ups that start in a capital.
- **Group quests** (objectives that are all elite), as optional steps labelled "Group quest (skip if you're solo)".
- **Dungeon quests**: objectives inside a dungeon point to its entrance, as optional steps labelled "Dungeon (name)". The dungeon quests are picked up on the way, and turned in after.
- **Class quests** above level 12 (up to 12 are in the free starter routes, added by `add_class_quests.py`). They're fitted in after the main route is planned, where the route reaches each chain's level, next to the nearest step, and can be anywhere in the world since only that class follows them.
- **Trainer visits**: a TRAIN step when the route passes your class trainer after two or more levels, and an optional detour to the nearest trainer when changing zones after four.

Left out: profession quests, repeatable and holiday quests, and quests whose objectives are outside the guide's zones (other than dungeons).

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

The full check confirms every quest exists and is available to the faction, its prerequisites are turned in earlier in the route, and each ACCEPT and TURNIN is within 1% of the map from where the quest giver stands.
