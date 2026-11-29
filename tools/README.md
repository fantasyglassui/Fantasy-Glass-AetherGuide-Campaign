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

It skips class quests, profession quests, repeatable quests, quests whose objectives are all elite (group quests), and quests whose objectives are outside the guide's zones.

## Verify

```
python3 tools/verify.py                                   # structure only (runs in CI)
python3 tools/verify.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
```

The full check confirms every quest exists and is available to the faction, its prerequisites are turned in earlier in the route, and each ACCEPT and TURNIN is within 1% of the map from where the quest giver stands.
