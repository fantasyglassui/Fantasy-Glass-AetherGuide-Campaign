# Guide packs (private)

Guide packs are separate paid add-ons that play in the free AetherGuide engine. Each pack lives in its own folder here, `packs/<AddonFolder>/`, with:

- `<AddonFolder>.toc`: `## Interface: 16001`, `## Dependencies: AetherGuide`, `## X-Part-Of: AetherGuide`, `## LoadOnDemand: 1` (like the campaign TOC) and its own `## Version`.
- Route `.lua` files that call `AetherGuide:RegisterGuide`, each guide with `pack = "<pack id>"` and a guide ID no other pack or the campaign uses.
- One `AetherGuide:RegisterPack({ id, title, version, kind = "pack", guides = { ... } })` listing every guide in the pack (guarded, so older engines just load the guides).
- A `THIRD_PARTY_NOTICES.txt` crediting the data the pack is built from.

Route files are generated: change the generator in `tools/packs/<pack_id>.py` and regenerate, don't edit them by hand. Generators reuse `tools/questdata.py` and `tools/build_route.py` (through `tools/packs/packlib.py` or `tools/packs/common.py`).

Check every pack:

```
python3 tools/packs/verify_packs.py                                  # every pack's structure, and the dungeon quest guides (runs in CI)
python3 tools/packs/verify_packs.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json
python3 tools/packs/verify_pack.py --questiedb ../QuestieDB packs/AetherGuide_Professions   # every step on a real spawn point
bash tests/check.sh                                                  # compiles and checks every TOC, packs included
cd ../Fantasy-Glass-AetherGuide && lua5.1 tests/simulate.lua ../Fantasy-Glass-AetherGuide-Campaign/packs/<AddonFolder>/*.lua
```

PACKAGING_PLACEHOLDER

## Endgame pack (`AetherGuide_Endgame`, id `endgame`)

Level 60 guides, one set per faction (category "Endgame pack"):

- **Raid attunements**: Onyxia's Lair (the Drakefire Amulet chain for each faction), Molten Core (Attunement to the Core plus Duke Hydraxis' Hydraxian Waterlords chain) and Blackwing Lair (Seal of Ascension, then Blackhand's Command). Whole chains, lead-ins included.
- **Pre-raid gear quests**: quests at 55+ that reward rare or epic weapons or armor (item level 58+), leaving out anything that needs a raid kill, PvP or the dungeon set upgrade. Turn-ins name the rewards.
- **Reputations**: Argent Dawn, Timbermaw Hold, Cenarion Circle and Thorium Brotherhood: every one-time quest that raises it, then optional stops at the NPCs who take repeatable hand-ins.
- **Mount Hyjal at 60**: every Mount Hyjal quest from AllTheThings' data in hub order, with rare rewards named on the turn-ins, then the Barkskin Burrow and Guardians of Hyjal quartermasters with their reputation rewards as optional BUY steps.
- **Raid prep checklist**: keys, resistance gear, enchant items and consumables as BUY steps (item IDs from the data), each pointing at a vendor, the quest that gives it, where it drops, or the city bank for the auction house.

Generate:

```
python3 tools/packs/endgame.py --questiedb ../QuestieDB --att ../AllTheThings --att-world att_world.json
```

`--att` is the AllTheThings checkout from `tools/README.md` (read as text). `--att-world` is `tools/data/att_world.json` from the `att/world-import` branch (PR #8): it fills in quest givers QuestieDB has no position for (Reginald Windsor, the Blackhand's Command drop, Emberstrife's tests).

Not in the data, so not in the pack (yet):

- **Mount Hyjal daily quests.** Neither QuestieDB (no Hyjal quests at all) nor AllTheThings (no daily or repeatable flag on any Hyjal quest, and no reputation amounts) says which Hyjal quests are dailies or how much reputation each gives. The guide routes every Hyjal quest once; "Beads for Brerufa" (8 Deadwood Tribal Beads) looks like a hand-in but isn't marked repeatable. The two Hyjal reputations have no faction IDs in the data either, so those BUY steps say the standing they need in the note instead of a `rep` filter.
- Lothos Riftwaker and Vaelan have no position in either database: their steps point at the Blackrock Mountain entrance and say so.
- QuestieDB has no auctioneers, so auction house items point at the city bank.

## Professions pack (`AetherGuide_Professions`, id `professions`)

Generate with:

```
python3 tools/packs/professions.py --questiedb ../QuestieDB
```

It writes 39 guides in three categories:

- **Professions**: Mining, Herbalism, Skinning and First Aid (1-300), one guide per faction (`Professions_Alliance.lua`, `Professions_Horde.lua`). Each starts with the trainer (picked from NPC data by faction, nearest the first farm zone; Expert and Artisan in a capital) and the tool to buy (Mining Pick, Skinning Knife, from a vendor in the data), then one farm loop per skill range and a TRAIN step at each rank (Journeyman 50, Expert 125, Artisan 200).
  - Mining and Herbalism: the zone with the most spawns of the nodes for that range (among zones that suit the character level and are safe for the faction), and a loop through its busiest node spots.
  - Skinning: beasts of the right level from NPC data (picked by name, non-elite), in the zone where they're most common.
  - First Aid: mobs that drop each cloth (from the cloth's drop list), the manuals from Deneb Walker or Balai Lok'Wein, and the Triage quest for Artisan.
- **Fishing and cooking** (`FishingCooking_<faction>.lua`, `FishingContest.lua`):
  - Cooking: meat farm, every quest in the data that rewards a cooking recipe (with the quests that lead to it), the Expert Cookbook, vendor recipes for 175-225 with farm loops for their meat, and the Clamlette Surprise chain for Artisan.
  - Fishing: trainer and Fishing Pole, fishing spots by skill (where fishermen and fishing trainers stand at the water, plus fish school spawns), the fishing quests, the Expert book from Old Man Heming and Nat Pagle's Artisan quest.
  - Stranglethorn fishing contest: Riggle Bassbait and Jang's quests, a loop through the Tastyfish school spawns, and Fishbot 5000's rare fish.
- **Gathering routes** (`GatheringRoutes.lua`): ore and herb loops for gold and crafting, two zones per faction for each level band (10-20 up to 50-60). Up to 12 stops, ordered into a short closed loop (nearest neighbour then 2-opt) starting near the flight master. Each stop has `minSkill` set to the easiest node there, so stops you can't gather yet are passed over.

Steps use the 2.0 contract fields: `profession` on everything after the "learn it" step, and `minSkill` where a skill is required (quests that need a skill, taken from the quest data, and gathering route stops). Profession leveling loops don't carry `minSkill`: the engine passes over steps that don't apply, so a skill-gated farm step would be skipped instead of waited for.

Not in QuestieDB, so written into the generator as the game's rules: the skill each herb and ore needs, rank skill and level requirements, the skill each vendor recipe needs, and which zones' waters suit which fishing skill. Forever's new zones (Riverglades, Shen'dralas, Mount Hyjal) have no node spawns in the data yet, so they have no loops.
