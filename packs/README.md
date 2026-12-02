# Guide packs

Guide packs are separate paid add-ons that play in the free AetherGuide engine. Each pack lives in its own folder here and follows the same layout:

- `packs/<AddonFolder>/<AddonFolder>.toc`: `## Dependencies: AetherGuide`, `## LoadOnDemand: 1` (like the campaign TOC) and its own `## Version`.
- Route `.lua` files, generated; don't edit them by hand.
- One `AetherGuide:RegisterPack({ id, title, version, kind = "pack", guides = { ... } })`, listing every guide id the pack registers.
- Each guide sets `pack = "<pack id>"` and uses an id no other pack or campaign file uses.
- The generator is `tools/packs/<pack_id>.py`; it reuses `tools/questdata.py` and `tools/build_route.py` through `tools/packs/packlib.py`.

Check every pack (and the campaign's dungeon quest guides) with:

```
python3 tools/packs/verify_packs.py                                  # structure only (runs in CI)
python3 tools/packs/verify_packs.py --questiedb ../QuestieDB --att ../AllTheThings --att-world att_world.json
lua5.1 tests/simulate.lua <pack .lua files>                           # from the engine repo
bash tests/check.sh                                                   # compiles and checks every TOC, packs included
```

Packaging: the campaign's `.pkgmeta` packages this whole repo as `AetherGuide_Campaign`, so until packs get their own packaging, `packs/` would ship inside the campaign zip. The release workflow is left as it is for the owner to decide.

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
