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

The importer reads ATT's Lua files as text; nothing in them is executed. ATT records each quest's giver and position, minimum level and chain, but not the turn-in NPC or where objectives are, so `build_new_zones.py` routes these zones hub by hub: turn-ins go to the next quest's giver when a chain continues (otherwise back to the giver), and objective steps point at the area where the quest was given (WoW: Forever doesn't give add-ons quest objective markers; steps keep `gameWaypoint` in case it ever does). Quests that need centaur reputation (most of Shen'dralas) are left out. Re-run the import when ATT updates, then regenerate.

## Generate

```
python3 tools/generate.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
```

The planner simulates a character for each guide: it walks between quest givers, objectives and turn-ins (nearest first within the current zone), follows each guide's zone itinerary, tracks XP so level-gated quests appear when they should, and adds flight path, hearthstone and level-up steps. Each guide continues from the one before it.

What goes in:

- **Zone quests**, including chain follow-ups that start in a capital.
- **Group quests** (objectives that are all elite), as optional steps labelled "Group quest (skip if you're solo)".
- **Dungeon quests**: objectives inside a dungeon point to its entrance (dungeon quests stay in a bracket up to 8 levels under it), as optional steps labelled "Dungeon (name)". The dungeon quests are picked up on the way, and turned in after. Whole dungeon chains come along: the quests leading to a dungeon quest and the ones after it get the same level grace (up to 12 under, 5 over), talk-to steps are picked up whenever the route passes, and their pickups and turn-ins back in a zone already visited count as errands. Turn-in NPCs only met inside a dungeon (Celebras the Redeemed in Maraudon) point at the entrance, with "inside <dungeon>" in the note.
- **Class quests** above level 12 (up to 12 are in the free starter routes, added by `add_class_quests.py`). They're fitted in after the main route is planned, where the route reaches each chain's level, next to the nearest step, and can be anywhere in the world since only that class follows them.
- **Trainer visits**: a TRAIN step when the route passes your class trainer after two or more levels, and an optional detour to the nearest trainer when changing zones after four.

Left out: profession quests, repeatable, holiday and world-event quests (Ahn'Qiraj war effort, Scourge invasion), the level-60 dungeon set upgrade chain, and quests whose objectives are outside the guide's zones (other than dungeons).

## Dungeon quests

```
python3 tools/dungeon_quests.py --questiedb ../QuestieDB --att-world att_world.json
```

Writes `Alliance_Dungeon_Quests.lua` and `Horde_Dungeon_Quests.lua` (listed in the campaign TOC, category "Dungeon quests"): for each classic dungeon, a short guide that picks up every quest for it before you go in, then the objectives (pointing at the entrance) and the turn-ins after. Quick lead-ins (talk-to quests, and quests of the same dungeon) come along; a quest that needs a longer outdoor chain first keeps its pickup with `pre`, so the add-on passes it by if you haven't done that chain. `--att-world` is `tools/data/att_world.json` from the `att/world-import` branch; it fills in quest givers QuestieDB has no position for. Checked by `tools/packs/verify_packs.py` (see `packs/README.md`).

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
