# Guide packs (private)

Guide packs are separate paid add-ons that play in the free AetherGuide engine. Each pack lives in its own folder here, `packs/<AddonFolder>/`, with:

- `<AddonFolder>.toc`: `## Interface: 16001`, `## Dependencies: AetherGuide`, `## X-Part-Of: AetherGuide`, `## LoadOnDemand: 1` (like the campaign TOC) and its own `## Version`.
- Route `.lua` files that call `AetherGuide:RegisterGuide`, each guide with `pack = "<pack id>"` and a guide ID no other pack or the campaign uses.
- One `AetherGuide:RegisterPack({ id, title, version, kind = "pack", guides = { ... } })` listing every guide in the pack (guarded with `if not AetherGuide.RegisterPack then return end` for engines before 2.0).

Route files are generated: change the generator in `tools/packs/<pack_id>.py` and regenerate, don't edit them by hand. Generators reuse `tools/questdata.py` to read QuestieDB (and `tools/build_route.py` where they plan quest routes); shared helpers for loops, farm spots and writing Lua are in `tools/packs/common.py`.

`.pkgmeta` leaves `packs/` out of the campaign's release zip, so packs aren't shipped to campaign buyers by accident.

Check every pack:

```
python3 tools/packs/verify_pack.py                                   # structure only
python3 tools/packs/verify_pack.py --questiedb ../QuestieDB          # plus every step against the data
bash tests/check.sh                                                  # Lua syntax, TOCs list every file
cd ../Fantasy-Glass-AetherGuide && lua5.1 tests/simulate.lua ../Fantasy-Glass-AetherGuide-Campaign/packs/<AddonFolder>/*.lua
```

The data check makes sure each step stands on a real spawn point from the data (quest givers for pickups and turn-ins, vendors that sell the item for BUY steps, trainers for TRAIN steps), so no coordinate is made up.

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
