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

## Route variants: speed, alt and hardcore-safe

The campaign add-on also carries three other ways through 12-60, each in its own category so players can pick one: **Speed route (12-60)** (`Speed_Alliance.lua`, `Speed_Horde.lua`), **Alt route (12-60)** (`Alt_*.lua`) and **Hardcore-safe route (12-60)** (`Hardcore_*.lua`). Their guide ids start with `speed_`, `alt_` and `hardcore_`. Like the campaign files they're generated, so don't edit them by hand:

```
python3 tools/packs/speed.py    --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
python3 tools/packs/alt.py      --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
python3 tools/packs/hardcore.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
python3 tools/packs/routes.py   --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter   # self-check
python3 tools/packs/estimate.py --questiedb ../QuestieDB --detail                                                   # time to 60
```

`tools/packs/routes.py` plans each variant exactly like `generate.py` (same zones, same planner in `build_route.py`, same new-zone router) with hooks for the rules below; its self-check confirms that, with no rules, it rebuilds the campaign files byte for byte. Run `alt.py` and `speed.py` after regenerating the campaign: they time the campaign's zones.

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

### Checks

`python3 tools/verify.py` checks every route file the campaign TOC loads: structure, known categories, unique guide ids across files, `warn` and `dungeon` are text. With `--questiedb` it also checks every quest against the database and, for the hardcore files, that no escort or all-elite quest got in, every pickup has the level margin, and warnings are present. Play every file with the engine's simulator (from an engine checkout): `lua5.1 tests/simulate.lua ../campaign/Speed_*.lua ../campaign/Alt_*.lua ../campaign/Hardcore_*.lua`.
