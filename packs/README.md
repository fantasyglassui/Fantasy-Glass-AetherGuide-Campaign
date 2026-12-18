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
python3 tools/packs/verify_dungeons_classes.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter --att-world tools/data/att_world.json
bash tests/check.sh                                                  # compiles and checks every TOC, packs included
cd ../Fantasy-Glass-AetherGuide && lua5.1 tests/simulate.lua ../Fantasy-Glass-AetherGuide-Campaign/packs/<AddonFolder>/*.lua
```

The simulator plays guides for both factions as each (rows marked "(Horde)"), and dungeon
walkthroughs twice: as a character with none of the quests they list from outside, and as one who
brings them all ("(with its quests)").

Packaging: each pack is its own add-on zip. `.pkgmeta` leaves `packs/` out of the campaign's zip, and on a release tag `.github/workflows/release.yml` runs `tools/package_packs.sh`, which zips `packs/<AddonFolder>/` as `<AddonFolder>-v<Version>.zip` (the version from the pack's TOC, the folder at the top of the zip) and attaches it to the same release. That's the name the download service looks for. When a pack changes, bump `## Version` in its TOC and the `version` in its `RegisterPack` call together (the verifiers check they match).

## Endgame pack (`AetherGuide_Endgame`, id `endgame`)

Level 60 guides, one set per faction (category "Endgame pack"):

- **Raid attunements**: Onyxia's Lair (the Drakefire Amulet chain for each faction), Molten Core (Attunement to the Core plus Duke Hydraxis' Hydraxian Waterlords chain) and Blackwing Lair (Seal of Ascension, then Blackhand's Command). Whole chains, lead-ins included.
- **Scholomance key** (1.1.0): the whole chain to The Key to Scholomance for each faction.
- **Upper Blackrock Spire key** (1.2.0): the Seal of Ascension chain. The two dungeon keys have `purpose = "dungeon_key"`, so the raid readiness score and `/ag attunements` count raids only.
- **Dungeon keys that drop** (1.2.0, `Both_Endgame.lua`): Dire Maul's Crescent Key and Gordok Inner Door Key (ACQUIRE at the entrance, dropped-by from QuestieDB), and the Mallet of Zul'Farrak (the Sacred Mallet from Qiaga the Keeper, used at the Altar of Zul where she stands; QuestieDB has no altar object, so both steps use her spawn).
- **Raid walkthroughs** (1.2.0, `Raids.lua`, `kind = "walkthrough"`): Onyxia's Lair, Molten Core, Blackwing Lair, Zul'Gurub, Ruins and Temple of Ahn'Qiraj, Naxxramas. Boss order, where each boss is and tactics by role (`bosses[i].tactics = { all, tank, healer, damage }`) are our own words in `tools/packs/endgame_raids.py`; loot (`bosses[i].loot`) is read from AllTheThings' raid files. Only Onyxia's file is live in AllTheThings' Forever data: the rest are commented out (not confirmed in game), so those walkthroughs carry a tip saying the loot is the classic list. No encounter IDs (not in the data): kills are matched by NPC ID or encounter name. Temple of Ahn'Qiraj has no instance ID in QuestieDB; it's found by its map.
- **Raid role checklists** (1.3.0, 4.5): each raid walkthrough boss has `bosses[i].checklist = { all, tank, healer, damage }`, short lists of things to do or have ready before the pull, in our own words (`tools/packs/endgame_checklists.py`, keyed by NPC ID). The engine (RaidChecklist.lua, `/ag raidcheck`) shows your role's list to tick, counts it under the step and reminds you of what's open on a ready check.
- **World bosses** (1.2.0): Azuregos and Lord Kazzak at their QuestieDB spawns, the four Emerald Dragon portals at AllTheThings' classic spots (its Forever world boss file is commented out, so the guide says they aren't confirmed), with group size, tactics and epic drops. `worldBosses` lists the NPC IDs for the engine's sighting log; there are no respawn times in the data.
- **Onyxia and Nefarian heads** (1.2.0): the hand-in chains for each faction. Nefarian has no spawn in QuestieDB, so his head's quest starts at the Blackwing Lair entrance (AllTheThings lists the head under Nefarian there). The turn-in notes say how to time the Rallying Cry buff (no durations: not in the data).
- **Zandalar Tribe and Zul'Gurub** (1.2.0): Yojamba Isle, the coin, bijou and head hand-ins, the rewards each standing unlocks (`rep` filter from the quests' required standing) and Rin'wosho's patterns. Zanza the Restless has no outdoor spot in QuestieDB: his steps point at Yojamba Isle and say so. Reputation amounts aren't shown.
- **Tier set collector** (1.2.0): tier 1 and 2 pieces per class (EQUIP steps), matched by set name in the raid loot lists and the client item table's armor slots. Tier 1 belts and bracers (random Molten Core drops) and the class token turn-ins (Ahn'Qiraj, Naxxramas) aren't in it yet.
- **Ahn'Qiraj war effort** (1.2.0): every collector for your faction and what they take. Only useful while the server runs the event.
- **Fresh 60** (1.2.0): a two-week plan, one CHECKLIST per day pointing at the other Endgame guides.
- **Pre-raid gear quests**: quests at 55+ that reward rare or epic weapons or armor (item level 58+), leaving out anything that needs a raid kill, PvP or the dungeon set upgrade. Turn-ins name the rewards.
- **Reputations**: Argent Dawn, Timbermaw Hold, Cenarion Circle and Thorium Brotherhood: every one-time quest that raises it, then optional stops at the NPCs who take repeatable hand-ins. 1.3.0 (4.5) adds the Hydraxian Waterlords (Duke Hydraxis' chain; most of that reputation comes from Molten Core kills, which have no amounts in the data) and turn-in math (`tools/packs/endgame_reps.py`): each hand-in stop carries `repTurnins = { { questId, factionId, rep, items = { { itemId, n } }, from, upTo } }` (the amount from QuestieDB's `reputationReward`, the items and counts from AllTheThings' `cost` or "0/5" objective, the standings it counts between from QuestieDB's `requiredMinRep/MaxRep` or AllTheThings' `min/maxReputation`), and each guide `repQuests = { { questId, rep } }` for its one-time quests. Hand-ins that need a standing first (Abyssal Signets and Scepters, Dark Iron Residue) and Lokhtos Darkbargainer's (filed under Molten Core in QuestieDB, handed in in Blackrock Depths) are now in. Forever's own hand-ins that only AllTheThings has (Ekkal's Blackmaw Pouches, and the Legashi Horns for Alliance, whose lead-in AllTheThings marks Alliance) are added with no amount: the engine's planner (`/ag reps`, RepMath.lua) learns it from your first hand-in.
- **Pre-raid gear planner data** (1.3.0, 4.5, `PreRaid.lua`, `tools/packs/endgame_preraid.py`): `AetherGuide:RegisterPackData("preraid", { [itemId] = { e, src, side, rep } })`, the candidates the engine's `/ag preraid` (PreRaid.lua) ranks. Rare and epic weapons and armor of item level 58+ (or, with no item level, required level 55+): quest rewards (e = 1; quests of level 55+ for the faction, no raid kill, no class or profession quests), 5-player dungeon drops from AllTheThings' Forever dungeon files (e = 2; raid files and files AllTheThings comments out are skipped), Upper Blackrock Spire bosses (e = 3) and reputation rewards (e = 4; faction and standing from AllTheThings' item export, the vendor from QuestieDB where it has one). Quality comes from the client item table, or AllTheThings' export where the table leaves it out. Nothing here says which item is best: the engine scores each one from the game's item stats with the stat weights for your class and endgame role, and says so in the window. Not in it: crafted items (no materials in the data), raid and world boss drops, world drops.
- **Raid consumables data** (1.3.0, 4.5, `Consumables.lua`, `tools/packs/endgame_consumables.py`): `RegisterPackData("consumables", { [raid walkthrough id] = { raid, items = { { id, n, roles, why, src } } } })` for the engine's `/ag consumables` (Consumables.lua). The list and counts per raid are our suggestion for one raid night (shared potions, elixirs, flasks and weapon oils by role, plus the resistance potions each raid calls for); item IDs and where each comes from are from QuestieDB: vendors, the recipe and where it's sold or dropped for crafted things, and for the rest the monsters that drop it with their zones (only when eight or fewer kinds do). Materials aren't in the data: the engine shows them only where the game showed them (ProfessionData's reagents from a profession window).
- **Mount Hyjal at 60**: every Mount Hyjal quest from AllTheThings' data in hub order, with rare rewards named on the turn-ins, then the Barkskin Burrow and Guardians of Hyjal quartermasters with their reputation rewards as optional BUY steps.
- **Raid prep checklist**: keys, resistance gear, enchant items and consumables as BUY steps (item IDs from the data), each pointing at a vendor, the quest that gives it, where it drops, or the city bank for the auction house.

Generate:

```
python3 tools/packs/endgame.py --questiedb ../QuestieDB --att ../AllTheThings --att-world att_world.json
```

`--att` is the AllTheThings checkout from `tools/README.md` (read as text). `--att-world` is `tools/data/att_world.json` from the `att/world-import` branch (PR #8): it fills in quest givers QuestieDB has no position for (Reginald Windsor, the Blackhand's Command drop, Emberstrife's tests).

Not in the data, so not in the pack (yet):

- **Mount Hyjal daily quests.** Neither QuestieDB (no Hyjal quests at all) nor AllTheThings (no daily or repeatable flag on any Hyjal quest, and no reputation amounts) says which Hyjal quests are dailies or how much reputation each gives. Since 4.0 the engine learns both in game (QuestLearn.lua): the reputation each hand-in gave and whether the quest window calls it daily, shown on its steps. The guide routes every Hyjal quest once; "Beads for Brerufa" (8 Deadwood Tribal Beads) looks like a hand-in but isn't marked repeatable. The two Hyjal reputations have no faction IDs in the data either, so those BUY steps say the standing they need in the note instead of a `rep` filter.
- Lothos Riftwaker and Vaelan have no position in either database: their steps point at the Blackrock Mountain entrance and say so.
- QuestieDB has no auctioneers, so auction house items point at the city bank.

## Professions pack (`AetherGuide_Professions`, id `professions`)

Generate with:

```
python3 tools/packs/professions.py --questiedb ../QuestieDB --att ../AllTheThings
```

Version 1.3.0 (4.5). The 1.0 ones, in three categories:

- **Professions**: Mining, Herbalism, Skinning and First Aid (1-300), one guide per faction (`Professions_Alliance.lua`, `Professions_Horde.lua`). Each starts with the trainer (picked from NPC data by faction, nearest the first farm zone; Expert and Artisan in a capital) and the tool to buy (Mining Pick, Skinning Knife, from a vendor in the data), then one farm loop per skill range and a TRAIN step at each rank (Journeyman 50, Expert 125, Artisan 200).
  - Mining and Herbalism: the zone with the most spawns of the nodes for that range (among zones that suit the character level and are safe for the faction), and a loop through its busiest node spots.
  - Skinning: beasts of the right level from NPC data (picked by name, non-elite), in the zone where they're most common.
  - First Aid: mobs that drop each cloth (from the cloth's drop list), the manuals from Deneb Walker or Balai Lok'Wein, and the Triage quest for Artisan.
- **Fishing and cooking** (`FishingCooking_<faction>.lua`, `FishingContest.lua`):
  - Cooking: meat farm, every quest in the data that rewards a cooking recipe (with the quests that lead to it), the Expert Cookbook, vendor recipes for 175-225 with farm loops for their meat, and the Clamlette Surprise chain for Artisan.
  - Fishing: trainer and Fishing Pole, fishing spots by skill (where fishermen and fishing trainers stand at the water, plus fish school spawns), the fishing quests, the Expert book from Old Man Heming and Nat Pagle's Artisan quest.
  - Stranglethorn fishing contest (`repeatable = true`, for the next week's contest): Riggle Bassbait and Jang's quests, a loop through the Tastyfish school spawns, and Fishbot 5000's rare fish.
- **Gathering routes** (`GatheringRoutes.lua`, `repeatable = true`, so the 2.0 engine walks the loop again from stop 1): ore and herb loops for gold and crafting, two zones per faction for each level band (10-20 up to 50-60). Up to 12 stops, ordered into a short closed loop (nearest neighbour then 2-opt) starting near the flight master. Each stop has `minSkill` set to the easiest node there, so stops you can't gather yet are passed over.

Steps use the 2.0 contract fields: `profession` on everything after the "learn it" step, and `minSkill` where a skill is required (quests that need a skill, taken from the quest data, and gathering route stops). Profession leveling loops don't carry `minSkill`: the engine passes over steps that don't apply, so a skill-gated farm step would be skipped instead of waited for.

### Added in 1.2.0

- **Crafting profession quests** (`CRAFT_QUESTS` in `professions.py`): quests a crafting profession gives that no other guide has go in that profession's 1-300 guide (`CraftingStarter.lua`, faction "Both"), as optional steps for the faction that can take them (`faction` on each step, `minSkill` from QuestieDB's required skill), right after the stage that reaches that skill. So far Barbaric Battlements (Horde, Blacksmithing 140, Orokk Omosh in Orgrimmar; rewards Plans: Barbaric Iron Breastplate), which left the elite quest guides with the other profession quests.

### Added in 1.1.0 (`tools/packs/professions_more.py`)

- **Endgame crafts** (`EndgameCrafts.lua`, categories "Endgame crafts: Blacksmithing / Engineering / Leatherworking / Tailoring"): one guide per rare or epic craft worn from level 55 (119; quality and the recipe's spell from AllTheThings, the crafted item matched to the recipe by name). Steps: where the recipe comes from (BUY at a vendor, the quest and its lead-ins, a TRAVEL to the monsters or objects that drop it when eight or fewer kinds do), SKILL_TARGET for the skill the recipe needs (AllTheThings' skill requirements), LEARN_RECIPE (with the specialization it needs) and CRAFT. The materials aren't in either database, so the engine reads them from the game (the profession window or the recipe's tooltip) and lists each with where it comes from and which of your characters has it.
- **Specializations** (`Specializations.lua`, "Specializations"): per faction, Armorsmith or Weaponsmith (with the three master weaponsmith quests as optional steps), Gnomish or Goblin Engineering (the first trainer quest that places for the faction, then the Pledge and Show Your Work), and Dragonscale, Elemental or Tribal Leatherworking, as a route choice (`guide.choices`, steps with `choice`). Quest items nobody sells or drops say to make them. Alchemy has no specialization quests in the data: its guide is the transmute recipes (vendors and drops, with the skill each needs), all optional.
- **Recipe vendors** (`RecipeVendors.lua`, "Recipe vendors"): every recipe a friendly or neutral vendor sells, per profession (the six crafts and Cooking) and faction, in order of the skill it needs. Limited stock and restock times aren't in the data: the engine notes them at the merchant and shows them on the BUY step.
- **Lockpicking** (`Lockpicking.lua`, Rogues, per faction): the footlockers and strongboxes AllTheThings lists with the skill they need (left out: ones for one race, ones that need a key, fewer than three spawns), one loop per skill band through the zone (safe for the faction) with most spawns, each ending in a `GATHER_LOOP` on the Lockpicking skill. The rules in the notes (Pick Lock at 16, skill up to five times your level) are the game's.
- **`ProfessionData.lua`**: `AetherGuide:RegisterProfessionData({...})` for the engine's profession helpers: the 1-300 guides' recipes with reagents per craft (from `tools/offline_checks/CraftingSources.csv`), where every trade good and reagent comes from (vendors, objects, the three most common droppers), recipe vendors with what they sell, recipe items (spell, skill, what they make), world-drop recipes (more than eight kinds of monster), gathering node names with the skill each needs (`nodeSkill`, from `NODE_SKILL`, for the engine's gathering skill map) and items with a cooldown (the Salt Shaker). No prices: the engine only shows prices the player has seen.

### Added in 1.3.0 (4.5, `DISENCHANT` in `tools/packs/professions_45.py`)

- **What to disenchant** in Enchanting (1-300): before each stage that uses a disenchanted material (Strange, Soul, Vision, Dream and Illusion Dust; the rods' Lesser Magic, Greater Astral and Greater Mystic Essence), an optional GATHER for about what the stage takes (one point a craft; counts from the guide's own reagent notes), which ticks off in your bags or at the stage's skill (`stageTarget`). The note says which greens to disenchant (armor for dust, weapons for essence) by required and item level. The table is Classic's (warcraft.wiki.gg's disenchanting tables, and a WoW: Forever guide at wow-professions.com that gives the same table by required level); no source confirms it for Forever, so the notes say so.

### Also in 1.3.0 (4.5, `tools/packs/professions_45.py`)

- **Enchanting: enchants by slot** (`EnchantingEngineering.lua`, `professions_enchanting_slots`, "Crafting professions"): every enchant from AllTheThings' Forever Enchanting files, grouped by slot as a route choice (boots, bracers, chest, cloak, gloves, shield, weapon, two-handed weapon, and rods, oils and wands), in order of Forever's skill level for it (AllTheThings' skill export). Each has a `LEARN_RECIPE` with `minSkill` and where it comes from: any trainer, the specialization's trainer, a vendor (BUY), a quest with its lead-ins, or the monsters and objects that drop the formula (those are optional). 70 formulas have no source in either database: the step says so.
- **Engineering: schematics and gadgets** (`professions_engineering_schematics`): every schematic grouped by what it makes (gadgets and trinkets, explosives, guns, scopes and ammo, goggles and gear, fireworks, pets and toys), plus what Gnomish and Goblin Engineering each unlock (from the specialization AllTheThings gives each recipe), with the same sources and an optional `CRAFT` step. Parts and bars are left out (the engine's `/ag craftqueue` lists them). Which crafts are worth making isn't in the data: the notes point at `/ag crafts`, from the player's own auction scans.
- **First Aid with Forever's skill levels**: Forever's First Aid starts with Minor Healing Potion and teaches Linen Bandage at 30 (AllTheThings' skill export), so both 1-300 guides make potions to 30 before the linen farm. The cloth farms and the Triage quest per faction were already there (1.0).
- `ProfessionData.lua`: each leveling recipe now names the item it makes (`makes`), for the engine's crafting queues.
- Gathering routes and the engine's `/ag routegold` (4.5): loops are ranked by gold an hour from what the player loots on them and their own prices; nothing in the pack.

Not in the data: a disenchanting table (which item levels give which dust, essence or shard isn't in QuestieDB or AllTheThings' Forever data), so What to disenchant uses Classic's table and says it isn't confirmed for Forever; Forever's First Aid poultice and tourniquet manuals (no source in the data).

Not in QuestieDB, so written into the generator as the game's rules: the skill each herb and ore needs, rank skill and level requirements, the skill each vendor recipe needs, and which zones' waters suit which fishing skill. Forever's new zones (Riverglades, Shen'dralas, Mount Hyjal) have no node spawns in the data yet, so they have no loops.

## Dungeons and classes pack

Folder `AetherGuide_DungeonsAndClasses/`, pack id `dungeons_classes`, version 1.3.0 (4.5). Generator
`tools/packs/dungeons_classes.py`; our own words are in `tools/packs/dungeons_classes_dungeons.py`
(boss order, where each boss is, tips), `tools/packs/dungeons_classes_classes.py` (abilities) and
`tools/packs/talent_builds.py` (talent trees and leveling builds).

What's in it:

- **Dungeon walkthroughs** (`Dungeons.lua`, `Dungeons_Forever.lua`): one guide per dungeon with
  `guide.kind = "walkthrough"`. One step points at the entrance (from the data) and gives the
  usual boss order and what to watch out for; the others are one step per quest objective that's
  done inside, in boss order, on the dungeon's instance map. The first step is always one inside, so
  the engine's zone suggestion offers the walkthrough when you enter the dungeon, not while you quest
  in the zone outside. Players bring most of these quests from their route; the engine
  (4.0) passes a walkthrough's objective or turn-in for a quest you don't have, and brings it back
  if you pick the quest up later (an item that drops inside). A quest given inside has its
  objectives and turn-in after its pickup. When a quest has objectives outside the dungeon too (or
  items you buy or craft), the step names the one it covers (`objective`), so it's done when that
  part is, not when the whole quest is. Quests nothing in the game offers (unused copies such as
  1318, beside 7703) are left out. `verify_dungeons_classes.py` checks all three. QuestieDB has no positions inside dungeons, so these
  steps carry the map ID and `gameWaypoint` but no coordinates, and the note says where (which boss,
  or which creatures). Quests picked up or handed in inside get ACCEPT and TURNIN steps there.
  Each guide also lists `bosses` (name, NPC ID when the data has one, where), `tips`, `instanceId`
  (the ID `GetInstanceInfo()` returns), `mapIds` and `entrance`, for the engine to use.
  Forever's new dungeons come from the AllTheThings import (`tools/att_world.py`, PR #8): the data
  has their quests and entrances but no boss lists or instance maps, so those walkthroughs only list
  the quests, on the entrance zone's map.
- **Class guides** (`Class_<Class>.lua`, "<Class>: talents and class quests"): one per class and
  faction (`kind = "class"`, every step has `class = ...`). Only class quests and talents, no trainer
  visits or level waits. The first step (optional) says to pick a spec on the talent window or with
  `/ag spec`. Every class quest chain from QuestieDB's class quests (not raid or set-upgrade quests)
  is placed by level, with Forever's own class quests from AllTheThings (`tools/forever_class_quests.py`,
  see `tools/README.md`: Skyborne druids, Undead paladins, Dwarf shamans and the rest, race-filtered,
  `race = { "Skyborne" }` for the Skyborne); from level 12 on, each chain's pickup also says which campaign part it fits into
  (`x_routeGuide` names that guide: route data of its own, which the engine doesn't read). The abilities worth knowing at a level ride on the first class
  quest of that level ("New around level N: ..."; levels without a class quest get none). Quests whose
  NPCs the data has no position for are left out; the generator prints them. A class and faction
  with no trainer QuestieDB knows (Horde paladins, Alliance shamans) still gets its guide when it has
  quests. When none of a guide's quests is for some races, those races get a first step saying "No
  class quests for your race in this guide yet."
  Each guide carries `talentBuilds`: 2-3 leveling builds per class from `talent_builds.py`
  (`{ id, name, default, role, desc, picks }`, 51 picks, one per level from 10, each `"<Tree>: <Talent>"`), which
  the engine marks on the game's talent window. `role` ("tank", "healer", "damage", or "tank/damage") and
  `desc` (one plain line) come from `SPEC_INFO` in `talent_builds.py` and show where you pick a spec
  (the dashboard's Your build card and the spec picker, AetherGuide 4.5). `talent_builds.py` holds the Classic talent trees
  (tier, max rank, required talent) and `validate()`; the generator stops if a build breaks a tree
  rule, and `tests/talent_builds_test.py` (run by `tests/check.sh`) checks them all. Run
  `python3 tools/packs/talent_builds.py` to list the builds and their point split.
- **Dungeon extras (4.0)** (`DungeonExtras.lua`, from `tools/packs/dungeons_classes_dungeon_extras.py`,
  which `dungeons_classes.py` calls when `--att` is given): `AetherGuide.DungeonExtras` with each
  walkthrough's boss and trash drops (uncommon and better gear, read from AllTheThings' dungeon files by
  `tools/packs/att_loot.py`) and the item records the engine filters them by (quality, required level,
  slot, armor or weapon type, class mask, from AllTheThings' copies of the client's item tables); the
  dungeon set of each class and where each piece drops; boss role cards (tank, healer, damage), tank
  notes and target clear times (our own words and targets, in `tools/packs/dungeons_classes_dungeon_notes.py`;
  targets are 4/6/8 minutes a boss for gold/silver/bronze, rounded up to 5 minutes, at least 15). It
  also adds the Gordok Tribute Chest to the loot panel. The engine's `DungeonGear.lua`, `DungeonSets.lua`,
  `RoleCards.lua` and `SpeedChallenge.lua` read it.
- **Dire Maul tribute run (4.0)** (`Dungeons_Tribute.lua`): a walkthrough of the North wing that kills
  only King Gordok: the frost trap for Guard Slip'kik, the ogre suit for Captain Kromcrush, which guards to
  leave alive, and Mizzle and the chest after the king. Its bosses are the North wing's; the chest's loot
  shows in the loot panel.

Generate (about five minutes):

```
python3 tools/packs/dungeons_classes.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter \
    --att-world tools/data/att_world.json --att ../AllTheThings
```

`--att` (the AllTheThings checkout, read as text) adds each boss's `encounterId` where AllTheThings' Forever dungeon files have it (85 of the classic bosses), so the engine can match bosses on non-English clients. Without it the bosses keep name and NPC ID only.

Class extras (`tools/packs/class_extras.py`, our words in `tools/packs/class_extras_words.py`;
`kind = "class_extra"`, category "Class guides", one set per faction). `dungeons_classes.py` calls its
`write()`, and running it on its own (`--questiedb --att --att-world`, about two minutes) rewrites only
its six files and adds them to `Pack.lua` and the TOC:

- **Epic class quests** (`ClassEpic.lua`): Rhok'delar, Benediction, the Dreadsteed, the Charger
  (Alliance) and Quel'Serrar, whole chains through `packlib.Router`. AllTheThings' Forever files fill
  the gaps: the four demons for Stave of the Ancients, and the NPCs QuestieDB has no spawn for (Dreadsteed
  Spirit and Ancient Equine Spirit in Dire Maul, Darkreaver's Fallen Charger in Scholomance) point at
  the dungeon's entrance. Steps whose position isn't a QuestieDB spawn carry `gameWaypoint`.
- **Grinding routes** (`ClassGrind.lua`): a GRIND step every two levels (10-60), at a spot from
  QuestieDB's hostile spawns on your side or contested land. Mages from 22 get packs close together
  (AoE); everyone else plenty of monsters spread out; hunters and warlocks a level higher.
- **Hunter pets** (`ClassPets.lua`): for each rank of every pet ability, the lowest level beast that
  teaches it (AllTheThings' beast training file, Forever's new abilities included), and the rare
  tameable beasts. `guide.tameables` (NPC ID -> "Bite 3", ...) feeds the engine's tooltip line.
  Not in the data: beasts' looks (skins), rare respawn times.
- **Weapon skills** (`ClassWeapons.lua`): each weapon master (AllTheThings, with Forever's changes such
  as rogue axes and druid polearms) per class, with `weaponSkills` and `npcId` on the step.
- **Class services** (`ClassServices.lua`): Mage portals (portal trainer, Rune of Portals vendor),
  Warlock summons, Rogue lockpicking (Thieves' Tools vendor), then each capital's bank. No prices:
  the data has none.
- **Hardcore escapes** (`ClassEscapes.lua`): each class's escapes by level, racial ones and potions;
  `guide.escapes` (spell ID of rank 1, or item ID) feeds the engine's low-health hint.

Check:

```
python3 tools/packs/verify_dungeons_classes.py                     # structure only (runs in CI)
python3 tools/packs/verify_dungeons_classes.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter \
    --att-world tools/data/att_world.json
bash tests/check.sh
```

Added in 1.3.0 (4.5):

- **Class quest rewards**: each class quest's pickup ends with "Rewards listed: ..." (item names and
  kind, such as "mail chest" or "staff"), from QuestieDB's item rewards, or AllTheThings' quest entries
  for Forever's own quests (`tools/packs/class_quest_rewards.py`, used by `dungeons_classes.py` with
  `--att`). Neither source says which rewards are a choice, so the note says "listed".
  `tools/class_walkthroughs.py` keeps that sentence last.
- **Rotation cards and macro sets** (`ClassCards.lua`, `tools/packs/class_cards.py`, our words in
  `class_cards_words.py`): `RegisterPackData("classCards", ...)` with, per class, the spells the cards
  name (rank 1 spell ID, trainer level, talent flag), a card for 1-19 and one per spec (the
  `talent_builds` build IDs) for 20-39 and 40-60, and three macros (plus one for everyone). The
  generator stops on a spell ID that isn't in the client's SkillLineAbility table under that class
  (AllTheThings' `.wago` copy), a talent that isn't in its tree at that tier or isn't in the spec's
  build by the card's top level, and a macro that isn't plain 1.12 (`/cast`, `/p`, `/say`,
  `/assist`, `/petattack`, `/petfollow`; no conditions, 255 characters, 16 for the name). Trainer
  levels are Classic 1.12's; the engine (`ClassCards.lua`, `/ag rotation`, `/ag macros`) asks the game
  which spells you know.
- **Class trial** (`ClassTrial.lua`, same generator): "<Class>: the first 20 levels" per class and
  faction: a TRAIN step per training level (waits for the level) at the class trainer nearest the inn
  in each race's home zone (QuestieDB), quest-taught abilities named as such, the first talent of the
  default build, the 1-19 card, the macros and the class quests to 20 from the class guide. Horde
  paladins and Alliance shamans have no trainer in a home zone in the data, so no trial; Zephra's Isle
  trainers aren't in the data either, so Skyborne get a note instead of training steps.
- **Dungeon master** (`DungeonMaster.lua`, `tools/packs/dungeon_master.py`): `DungeonExtras.master`
  per instance: the highest boss level (QuestieDB) and a solo rule of thumb (15+ levels under 60: easy,
  8-14: with care, less: group), the bosses worth killing (named in a walkthrough objective, dropping a
  dungeon set piece or an epic) and the rest ("skip when you farm, if the way past is open": the data
  doesn't say which bosses open doors). General pull tips and a solo line per class are our words.
  No skip routes or positions: the data has none. Forever's new dungeons have no boss levels in
  QuestieDB, so they get no solo line.

Added in 5.0:

- **Boss by boss** (#71, #72): every walkthrough now has a `BOSS` step per boss (`bossIndex`,
  `stepId = "boss:<n>"`), in the roster's order, done when that boss dies. Quest steps tied to a
  boss come before its step, turn-ins there after it. Where each boss is comes from the floor
  data (`tools/data/dungeons/DungeonFloorData.lua`, read by `tools/packs/dungeon_routes.py`): the
  step's note names the floor, the way from the boss before it (the floors in between, or the
  other part of the dungeon, such as Scarlet Monastery's Library), and the step carries the
  boss's spot as its position when the floor is one of the dungeon's maps in QuestieDB. Optional
  `TRAVEL` steps mark where you leave a floor when the drawn paths show it (Blackrock Spire) and
  the main bend of a long winding way on one floor. Optional bosses and rares in the floor data
  get optional steps. A boss the floor data doesn't name, a floor QuestieDB doesn't have as a map,
  and Forever's new dungeons (approximate floors on stand-in IDs) get no position and no
  invented way; `tools/dungeon_coverage.py` lists them. The floor data numbers its stops floor
  by floor, so the boss order stays the checked roster's (`encounters.json`).
- **Boss loot** (#73): `DungeonExtras.lua` now gives a shared encounter's drops to each roster
  boss in it (the Sunken Temple's dragons) and takes an encounter's drops for a roster boss
  AllTheThings files under another creature, by encounter ID only then (AllTheThings' Maraudon
  encounter numbers are off by one).
- **Leveling advice** (#91, #92): each class guide has `guide.advice = { all = { { kind, text }, ... },
  [<build id>] = { ... } }` from `tools/data/class_advice.json` (our words for 1.12): `kind` is
  `skip` (what to leave out), `group` (what to find a group for) or `play` (how to play it). The
  generator stops if a line names a talent its spec's build doesn't take, or any talent in `all`.
- **Coverage** (`tools/dungeon_coverage.py --att ../AllTheThings`, `--check` in `tests/check.sh`
  when `ATT` is set): `tools/audit/DUNGEONS.md`, every 5-man dungeon and raid with its walkthrough,
  bosses, boss steps, spots, ways and each boss's loot against AllTheThings.

Run on their own: `python3 tools/packs/class_cards.py --questiedb ../QuestieDB --att ../AllTheThings`
and `python3 tools/packs/dungeon_master.py --questiedb ../QuestieDB` (after the dungeon extras).

Play it in the engine's simulator (from the engine repo). `tests/sim_as.lua` from this repo makes the
simulator play as another class, race or faction:

```
P=../Fantasy-Glass-AetherGuide-Campaign/packs/AetherGuide_DungeonsAndClasses
SIM_CLASS=MAGE SIM_RACE_ALLIANCE=Gnome SIM_RACE_HORDE=Troll lua5.1 tests/simulate.lua \
    ../Fantasy-Glass-AetherGuide-Campaign/tests/sim_as.lua $P/Dungeons.lua $P/Dungeons_Forever.lua $P/Class_*.lua $P/Pack.lua
```

## Bounties and elite quests (4.0, part of Treasure and rare hunter)

A free update to the Treasure and rare hunter pack (1.1.0). The guides are built by `tools/packs/bounties.py`, which `tools/packs/treasure.py` calls (it needs `--att-world`), into `AetherGuide_Treasure/Bounties_Alliance.lua` and `Bounties_Horde.lua`. Two guides per level band (10-19 up to 50-60):

- **Bounties**: every quest started from a WANTED poster (an object whose name starts with "Wanted") or titled "Wanted: ...", with the quests leading up to it. Bounties on elite monsters say so on the pickup.
- **Elite quests**: quests outside dungeons, raids and battlegrounds with an objective only elite monsters give (every monster named for it, or dropping its item, is rank 1 or 2 in QuestieDB: one elite among many wolves that drop Sharp Claws doesn't count). Class and profession quests are left out (the class guides and the Professions pack have them). Pickups and objectives carry `groupSize` (3, or 5 when the monster is 5+ levels over the quest) and objectives a `warn` naming the monster and its level.

## Zone completionist (4.0, part of Explorer and achievements)

A free update to the Explorer and achievements pack (1.1.0). The guides are built by `tools/packs/completionist.py`, which `tools/packs/explorer.py` calls (it needs `--questiedb` and `--att-world`), into `AetherGuide_Explorer/Completionist_Alliance.lua` and `Completionist_Horde.lua`. For each faction and zone, one guide with every quest QuestieDB files under that zone that the faction can do (no class quests, repeatable hand-ins or profession quests), with the quests leading up to them, planned nearest first. Zones with fewer than 8 quests for a faction get no guide. Guides sit under "Zone completionist: Kalimdor" or "...: Eastern Kingdoms" in the guide menu. Forever's new zones aren't in QuestieDB yet: they have their own guides (Forever completionist, below).

## Forever completionist (4.0, part of Explorer and achievements, 1.2.0)

Every quest in Forever's new zones: the Riverglades, Shen'dralas and Mount Hyjal. Built by `tools/packs/forever_completionist.py`, which `tools/packs/explorer.py` calls, into `AetherGuide_Explorer/Completionist_Forever_Alliance.lua` and `Completionist_Forever_Horde.lua`. The quests come from the AllTheThings import (`tools/data/new_zones.json` with corrections) and are planned hub by hub by `build_new_zones.ZoneRoute`, as the campaign does. One guide per zone and faction, under "Zone completionist: Forever's new zones", chained with `nextGuideId` (Riverglades, Shen'dralas, Mount Hyjal) so the three are one route. Next to what the campaign's parts have:

- the Krol'dok Stronghold quests that start in the Riverglades (optional `dungeon` steps);
- Shen'dralas' centaur clan quests, a section per clan after the main route, every step marked `rep` (`generate.rep_sections`);
- quests that follow a prerequisite the route can't send you to (one in another zone, such as Rot and Regret or Stolen Power, or one with no giver position, which starts from something you find): planned as if it were done, every step optional, and the pickup says what has to be done first (`pre` on the step keeps it from being offered in game until it is);
- a prerequisite of the other faction is dropped when the quest has others (Smuggler's Paradise follows either faction's trader quest); quests only the other faction can unlock are left out.

Left out: class quests and repeatable hand-ins. Zephras Isle has no guide here: its quests are Skyborne only and the free starter guide does all of them.

## Secret quests (4.0, part of Explorer and achievements, 1.2.0)

Built by `tools/packs/secret_quests.py`, which `tools/packs/explorer.py` calls, into `AetherGuide_Explorer/Secret_Alliance.lua` and `Secret_Horde.lua`: quests no quest giver offers, the ones QuestieDB says start only from items or objects (a looted letter, a corpse, a footlocker). Per faction, one guide per continent and level band (1-29, 30-60), planned nearest first with the Router, lead-ins included, under "Secret quests". Left out: dungeon and raid quests, class, repeatable and profession quests, wanted posters (the Treasure pack's bounty guides have them) and item starts with no known monster or spot. Drop chances aren't in the data, so the notes don't give one.

## Places: unexplored areas and zone notes (4.0, part of Explorer and achievements, 1.2.0)

`tools/packs/explorer.py` also writes `AetherGuide_Explorer/Places.lua`: each zone's exploration areas with a point inside each (the same AllTheThings positions the explore guides use) through `AetherGuide:RegisterExplorationAreas(uiMapID, {...})`, and a short history note per zone through `AetherGuide:RegisterPlaceNotes({...})`. The notes are our own writing, in `tools/data/explorer_lore.json` (never copy text from the game or websites). Forever's new zones have no note yet: their story is Forever's own. The pack's `.toc` says `## X-AetherGuide-Places: 1`, so the engine (`Places.lua`, 4.0) loads the pack when it needs the data: the world map marks areas you haven't explored (the game says which you have), and entering a zone the first time shows its note, read aloud if the player wants. Older engines skip the file.

## Explorer and achievements 1.3.0 (4.5)

Free updates built by `tools/packs/explorer_more.py`, which `tools/packs/explorer.py` calls. Every position, item and quest ID is read from AllTheThings by ID (the generator stops if one is missing); the notes are our own words.

- **Skyborne after the journey** (`Skyborne_<faction>.lua`, category "Skyborne"): *The Dawn Waker*, Forever's secret chain from AllTheThings' `secrets/the dawn waker.lua`, one ACQUIRE step per item (the Ancient Heirloom, Ancient Hilt, Eluvi'ana, the water globe, which differs by faction, the Azsharan Key, Narassin's Tome, the three cleansing items and the Cleansed Water Globe) and TRAVEL steps for the people you show them to. The end isn't known yet: the last step (Prince Tortheldrin in Dire Maul) is optional and says so. *Skyborne after the journey*: River Ends (a fallen Skyborne in the Western Plaguelands, level 53), Your First Riding Galestrider (Horde Skyborne only in the data; `race = { "Skyborne" }`) and where the swift Galestriders stand for An Epic Ride (its giver isn't in the data). The racial quests up to 30 stay in the free Skyborne journey.

- **Lore chains** (`Lore_<faction>.lua`, category "Lore chains"): thirteen well-known quest chains, one guide per chain and faction, from `tools/data/lore_chains.json` (the last quest of each chain, an intro, notes on some pickups and an ending, all our own words: never copy quest text). The quests and their story order come from QuestieDB through packlib's Router (`closure` then `route`), lead-ins included; the generator stops if a chain can't be routed for a faction it names.

- **World secrets** (`Secrets_<faction>.lua`, category "World secrets", and `Secrets.lua`): hidden spots from `tools/data/map_secrets.json`, each read from AllTheThings by ID (or from the coordinates AllTheThings writes in a description or a hidden-trigger comment): the Scarlet Banner's four echoes (three graves outside, one in the Scarlet Monastery Graveyard, used at the Library statues), the Brittle Key and the Traveler's Cache, the Old Key and the Old Chest, the Undercity sewer knife, the hidden path up to Skonk and the climb into the Wailing Caverns' eye, three hidden quest triggers nobody has explained and the Dawn Waker's hidden places. One guide per faction (the Undercity spot is optional with a warning for the Alliance), and `Secrets.lua` registers the same spots with `AetherGuide:RegisterMapSecrets` for the engine's world map pins (4.5 `MapSecrets.lua`, `/ag secrets`; older engines skip the file). Unused zones and jump spots aren't in either database, so there are none.

- **Forever zones deep dive** (`ForeverSecrets_<faction>.lua`, ids `forever_secrets_<zone>_<faction>`, under "Zone completionist: Forever's new zones"): for the Riverglades, Shen'dralas and Mount Hyjal, read from each zone's AllTheThings file: its flight masters and trainers (faction-filtered), its reputations, the quests that start from a dropped item (QS!), with an ACCEPT where AllTheThings gives a spot for a monster that drops it (Tattered Journal; `verify_packs.py` lets an item start in a new zone point at its drop instead of a giver) and the rest named in the intro with who drops them, and the zone drops worth looting (the Corrupted Kitten, recipes, weapons) by monster. The Treasure pack's new-zones loop gets a stop each for Shen'dralas and Mount Hyjal saying the same (they have no rares or treasures in the data yet; the Riverglades' four rares were already in the loop).

## Treasure and rare hunter 1.3.0 (4.5)

Free updates built by `tools/packs/treasure_more.py`, which `tools/packs/treasure.py` calls.

- **Chest routes** (`Chests.lua`, category "Chest routes", ids `chests_<uiMapID>`, faction "Both", `repeatable = true`): for each zone with 6 or more, every spot QuestieDB has a world chest spawn (Battered, Solid and the Large chests; dungeons and raids left out), spots within 1 map unit merged, ordered into a short closed loop (`common.tour`). 33 zones. Respawn times aren't in the data, so the notes don't give one.

- **Rare spawn alerts across zones** (`Rares.lua`): `AetherGuide:RegisterPackData("rareSpawns", { [npc] = { name, map, x, y, level } })`, every rare of AllTheThings' zone files with its first spawn point (and QuestieDB's level when it has one). The engine's 4.5 `RareAlerts.lua` (`/ag rarewatch`) uses it to name the zone of a watched rare and to point at it before anyone has seen it; respawn times come only from your own and your guild's sightings (`RareWatch.lua`), never from the data.

## Forever extras (`forever_extras`, `packs/AetherGuide_ForeverExtras/`)

Guides for three WoW: Forever systems (added in Forever 1.60.1), one guide per
faction each, in the "Forever extras" category:

| Guide | What it does | How complete |
|---|---|---|
| Waylaid Crates | Explains where crates come from, what each sealed crate pays in Merchant's Favor, and takes you to your faction's Inventory Intake NPC (Marcy Baker, Redridge / Dokimi, the Barrens) to hand them in. Turn-in steps only show for crates you're carrying. | Partial. Crates drop from any creature level 10+, so there are no spots to route to. Missing: the bundles each label asks for, any turn-in for artisan crates, and the rare and elite sealed crates. |
| Craftsman's Writs | Every writ delivery, zone by zone through the world, nearest first. Steps only show for writs you've started; a "make it" step shows for writs your professions can craft (needs the 2.0 professions filter). | 129 of 150 writs have a customer position (one is a Battered Trunk in Duskwood). 20 artisan writs and 1 expert writ (Dark Iron Bomb) have no known customer: they're at the end of the guide and point at the customer the game marks on your map. Apprentice writs aren't known at all, and 6 writs are known for one faction only. |
| Library books | All books in level bands (10-20, 20-30, 30-40, 40-50, 50-60), zone by zone, then back to the librarian (Garion Wendell, Stormwind / Owen Thadd, Undercity) to hand them in, with the Friend of the Library rewards as soon as you have enough books. | All 38 books have a position. Alliance can reach 35 books, Horde 34: the last reward (Greater Friend of the Library 3/3) needs 35, so Horde never gets it. Probably a Horde book is missing from the data. |

Data: AllTheThings' contributor database (MIT; notice in the pack folder),
imported to `tools/data/forever_extras.json`. QuestieDB gives the Wailing
Caverns entrance and cross-checks writ customers it also knows (two disagree:
Quartermaster Miranda Breechlock and Bath'rah the Windwatcher; the guide uses
AllTheThings' positions).

Regenerate:

```
python3 -I tools/packs/forever_extras_import.py --att ../AllTheThings --out tools/data/forever_extras.json
python3 -I tools/packs/forever_extras.py --questiedb ../QuestieDB
```

The generator prints every gap it knows about.

### Crate farm loops (1.2.0, 4.5)

`fx_crate_loop_<faction>_<level>` ("Crate farm: levels 10-19" ... "50-60", repeatable, in `WaylaidCrates.lua`). Waylaid Crates drop from any creature level 10 and up, so AllTheThings has no crate spawn points and neither does this pack: each loop goes through the busiest spots (up to eight, `common.clusters` then `common.tour` from the flight master) of plain, non-elite monsters at that level in the zone safe for the faction with the most of them (QuestieDB spawns, `class_extras.hostile_spawns`). Every stop carries `luck` for the Waylaid Crate (248549), so the engine counts kills until one drops. No drop rate (not in the data) and no crate tier per level (still a gap, see below).

### Filling the gaps in game

Facts recorded in game go in `tools/data/forever_extras_overrides.json`, then
regenerate.

- **Writ customers.** Start a writ that has no customer, open the map to find
  them, then `/ag rec start writs` and hand in the writ. The recorder writes a
  TURNIN step with the quest ID, map and position; `/ag rec stop`, `/ag export`
  and add `"<questId>": { "point": [map, x, y], "name": "<customer>" }` under
  `writCustomers`.
- **Waylaid Crates.** Read each label (`Waylaid Crate: Apprentice Herbs` and so
  on) and write down the bundles it lists. Hand in an artisan crate with the
  recorder running to catch its quest ID. Note which crate tier drops at which
  level.
- **Library books.** Check that a book's tooltip says it begins a quest (the
  guide assumes so and gives a use button). As Horde, look for a 35th book:
  record its pickup with `/ag rec mark <book name>` at the spot.

### Known limits

- The writ and crate guides set `repeatable = true`: the 2.0 engine starts them
  again from step 1 when you finish or pick them again ("Start over",
  `/ag restart`). Older engines resume them at their last step.
- Waylaid Crates and Craftsman's Writs are daily/repeatable; the guide doesn't
  know how many you hold, only which quests are in your log.

## Short sessions (part of the campaign since 3.2)

Code only, no guides: `ShortSessions.lua` in the campaign's root add-on plans an inn stop about an hour ahead (`/ag short <minutes>`) on whichever route the player is on, from the steps that apply to them and the tools/packs/estimate.py time model, and points at the inn when they reach it. Off until the player turns on "Short sessions" in settings (Quests) or types `/ag short on`. In 3.0 this was the paid Short sessions pack (`AetherGuide_ShortSessions`). Test: `cd ../Fantasy-Glass-AetherGuide && lua5.1 ../Fantasy-Glass-AetherGuide-Campaign/tests/short_sessions_test.lua`.

4.0: the stops are tuned to the player's class when the engine has learned how fast that class really goes against the model (engine `ClassTime.lua`, `/ag eta`).

## Route data (4.0, part of the campaign)

Data only: `RouteData.lua` in the campaign's root add-on gives the engine's grinding spots, quest chain maps and tricky-spot pictures their data (`tools/route_data.py`, see `tools/README.md`). The other 4.0 route features (quest banking, back from a break, reward planner, rested XP plan, busy area detours, class time estimates) are engine features that read the routes and the game.

## Group routes (part of the campaign since 3.1)

```
python3 tools/packs/group.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
```

The 12-60 campaign as a route variant (tools/packs/routes.py) for friends leveling together, in the campaign's `AetherGuide_Campaign_Group` family: group quests and dungeon quests on the route rather than optional, each with `groupSize` (3 for elite quests, 5 for dungeons) so the engine's `/ag lfg` can offer a message, level-up stops turned into dungeon runs, and flights and hearthstones between zones as in the speed route. Players switch to it with the "Leveling with friends" setting (`Group.lua`, `/ag group on|off`), which swaps each `campaign_*` guide for its `group_*` twin. In 3.0 this was the paid Group and duo pack. Test: `cd ../Fantasy-Glass-AetherGuide && lua5.1 ../Fantasy-Glass-AetherGuide-Campaign/tests/group_test.lua`.


## Duo, hardcore duo, healer, PvP realm and quiet routes (part of the campaign since 4.1)

Five more 12-60 route variants (tools/packs/routes.py), each its own load-on-demand family: `AetherGuide_Campaign_Duo` (`duo.py`), `_Hardcoreduo` (`hardcore_duo.py`), `_Healer` (`healer.py`), `_Pvp` (`pvp.py`) and `_Quiet` (`quiet.py`). Melee and caster routes were built for 4.1 and dropped before release: only 3 or 4 quests per faction differed from the speed route. Their rules are in [tools/README.md](../tools/README.md#duo-hardcore-duo-and-healer-routes-41). Players pick them in the guide menu; nothing switches to them by itself. The PvP realm and quiet routes pair with the engine's busy-zone line (`ZoneCrowds.lua`, setting "Learn when zones are busy"), which learns busy hours from nameplates in game. The Alliance PvP realm and quiet routes take longer than the campaign (about 96 hours to 60 against about 84 by the time model) because they go through the eastern zones at 48-55; their first step says so, and the campaign's Kalimdor zones are still in the path picker. Horde's versions take as long as the campaign.

## Dungeon leveling, no-grind and gathering routes (part of the campaign since 4.1)

Three more families: `AetherGuide_Campaign_Runs` (`runs.py`: level mostly through dungeons, with each dungeon's quests picked up before the run), `AetherGuide_Campaign_Nogrind` (`nogrind.py`: quests only, no level-up stops) and `AetherGuide_Campaign_Gather` (`gather.py`: Mining or Herbalism worked into the campaign, from the Professions pack's node data and plan). Rules in [tools/README.md](../tools/README.md#dungeon-leveling-no-grind-and-gathering-routes-41). Players pick them in the guide menu.

## Gold, treasure and Forever extras planners (4.0)

Free updates that pair pack data with engine features (engine 4.0: `PackData.lua`, `AuctionPrices.lua`, `VendorStock.lua`, `CraftProfit.lua`, `RareWatch.lua`, `GoldPlanner.lua`, `ForeverPlanner.lua`). A pack hands data over with `AetherGuide:RegisterPackData(kind, table)`; prices, stock, restock and respawn times are never in the data: the engine learns them in game (auction pages the player browses, vendors they talk to, rares they see), saved per account.

- **Gold maker 1.1.0** (`gold.py`): a "Gold: neutral auction houses" guide per faction (Booty Bay, Gadgetzan, Everlook auctioneers from QuestieDB, by the auctioneer NPC flag) for `/ag prices trade`, and `Plan.lua` (`spendPlan`: what pays off at each level, advice only; `bags`: tailor-made and general-goods bags with where to get them) for `/ag spend` and `/ag bagplan`. `/ag prices` and `/ag crafts` need no pack data.
- **Gold maker 1.2.0** (4.1, `gold.py`): the first mount's row says it costs 100 gold in all at 40 (90 with the 10% discount at Honored), confirmed in game, and carries `cost` so `/ag spend` says how much of it you have.
- **Gold maker 1.3.0** (4.5, `gold.py`, now with `--att-world tools/data/att_world.json`): *Questing for gold at 60* (`Quests_<faction>.lua`, `gold_<faction>_quests_ek|k`): per continent, the 14 quests of level 55+ with the most experience in QuestieDB's XP table (the game pays a quest's experience as money at 60), solo and outdoors (no dungeon, raid, battleground, group, class, profession or reputation quests; every item asked for drops outdoors or is sold), with at most two lead-ins each, routed by packlib's Router. QuestieDB has no money rewards: the engine (QuestLearn.lua, 4.5) saves what each hand-in paid and shows it on the step. *Flipping between auction houses* (`gold_flip_<faction>`, `flips = true`): your capital's auctioneer, the nearest neutral one, and back; the engine lists the best flips from your scans under each step (`/ag prices flip`). *Daily gold loop at 60* (`gold_daily_<faction>`, repeatable): the level 53-60 zone with the most Runecloth humanoids and Thorium and 230+ herb nodes (Burning Steppes for both), one closed loop trimmed to about 30 minutes by our time model (riding at estimate.py's speed, two minutes a stop), node stops with `profession` and `minSkill`, then the bank. The engine's RouteProfit.lua records what you loot on it and shows gold an hour (`/ag routegold`).
- **Gold maker 1.3.0** also (`gold.py`, `EPIC_MOUNT_COST`): a spending plan row from 55 to 60 for the epic mount, `cost` 1,200 gold (1,000 epic riding + 200 swift mount, as WoW: Forever guide sites give it; ConquestCapped says from the live servers). Not confirmed in game by us, and the text says so; discounts are left out because the sites disagree (Honored, or Skyborne). The Mounts and pets epic mount guide's first step says the same.
- **Treasure and rare hunter 1.2.0** (`treasure.py`): `Drops.lua` (`rareDrops`: each rare's drops from AllTheThings) for `/ag want` alerts, and "Vendor treasures" guides per continent and faction (`Vendors_*.lua`, ids `treasure_vendors_<faction>_<ek|k|new>`): every vendor AllTheThings marks with an `isLimited` item; each step's `item` is the best of them, and the engine shows its last seen stock and learned restock under the step. Learned rare timers and guild sightings (`/ag raretimes`) need no pack data, but guild sharing only runs between players who have this pack.
- **Forever extras 1.1.0** (`forever_extras.py`): `Planner.lua` (`writs`: item, count, customer and position, rank, coin pouch; `crates`: each label's sealed crate and Merchant's Favor) for `/ag writs` and `/ag crates`. A crate's fill cost is learned when the player seals one.

Not built: class-by-class solo dungeon farms (#138). Nothing in QuestieDB or AllTheThings says which class can solo what or what a run earns; `/ag farmrecord` and `/ag farms` already compare farms a player has run.

## The other 3.0 packs

Each has its generator in `tools/packs/` (see the docstring at the top for what it builds and from which data):

| Pack | Folder | Generate |
|---|---|---|
| Gold maker | `AetherGuide_Gold` | `python3 tools/packs/gold.py --questiedb ../QuestieDB --att-world tools/data/att_world.json` |
| Battlegrounds | `AetherGuide_Battlegrounds` | `python3 tools/packs/battlegrounds.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json` |
| Mounts and pets | `AetherGuide_MountsPets` | `python3 tools/packs/mounts_pets.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json` |
| Explorer and achievements | `AetherGuide_Explorer` | `python3 tools/packs/explorer.py --att ../AllTheThings --questiedb ../QuestieDB --att-world tools/data/att_world.json` |
| Treasure and rare hunter | `AetherGuide_Treasure` | `python3 tools/packs/treasure.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json` |
| World events | `AetherGuide_WorldEvents` | `python3 tools/packs/events.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json` |

4.0 additions (each pack 1.1.0; the engine features they use are in AetherGuide 4.0 and older engines just ignore the new fields):

- **Battlegrounds**: *Alterac Valley reputation* (Stormpike Guard or Frostwolf Clan to exalted: the one-time quests, a stop per repeatable hand-in with QuestieDB's reputation for it, the insignia quests at each standing with `rep` filters, and the supply officer's wares from AllTheThings; every step has `repGoal`, so the engine shows a reputation bar), *World PvP objectives* (the Eastern Plaguelands towers and the Silithyst quests from AllTheThings' Forever data; when they're busiest depends on the realm, so it isn't given), and `Plans.lua` (a plan per battleground by role, our own words, registered with `AetherGuide:RegisterBattlegroundPlan`; the TOC's `X-AetherGuide-BattlegroundPlans: 1` lets the engine load the pack when you enter a battleground, `/ag plan`). Not in the data: the standing each supply officer item needs (the game's tooltip says it) and world PvP quest rewards.
- **World events**: event guides carry `eventTitle` and `rewards` (rare-or-better quest rewards and pets of the quests routed), which the engine's `/ag events` shows next to the game calendar's countdown; dates only ever come from the game's calendar. New *Darkmoon Faire decks* guide: each deck, where its Ace drops, the level range of the monsters the other cards drop from, the trinket and Darkmoon Faire reputation each gives (the Portals and Elementals decks give the most reputation), and the turn-in. Gold value isn't in the data.
- **Mounts and pets**: *Other races' mounts* (each other home city of the faction to exalted: cloth donations, the repeatable runecloth hand-in, and the mount vendor; `repGoal` on every step, your own race's city left out; which vendor belongs to which city is written into the generator as a game rule) and *Rare mount drops* (bosses whose mounts drop, at the dungeon or raid entrance). Pet and mount drop stops carry `luck = { itemId, name, mobIds }` so the engine counts attempts and notes rare sightings (`/ag luck`). No drop chances or respawn times: the data has none, so the engine learns sightings as you play.
- **Mounts and pets 1.2.0 (4.5)**: *rare mount farm routes* (`mounts_<faction>_farm_<mount>`): per rare mount drop (mounts sharing the same droppers share a guide, such as the four Qiraji crystals), the nearest friendly flight master, the entrance with the bosses on the way (our own words from `dungeons_classes_dungeons.py` and `endgame_raids.py`), and an ACQUIRE step per mount with `luck`, which stays until the mount is in your bags. Dungeons say to reset and run again, raids one try per lockout. No drop chances: neither database has them, so the notes say "rare drop". Drops from raids whose AllTheThings Forever file is commented out (Zul'Gurub, Temple of Ahn'Qiraj) say they aren't confirmed on WoW: Forever.
- **Mounts and pets 1.2.0**: *Matching looks while leveling* (`looks_<faction>`): armor that shares a name stem and armor type ("Blackened Defias ...", "... of the Fang") in three or more slots, worn from level 10 to 59, uncommon or better, piece by piece in level order: an optional ACQUIRE with `luck` at the dungeon entrance (or a spawn, for rare-quality outdoor drops) or a BUY at a vendor of your faction. The item set table isn't in the data, so families are found by name and no set bonus is claimed; outdoor uncommon pieces are random world drops and left out, and so are pieces with no known source and the dungeon sets (Dungeons and classes pack). From the names alone the data gives two looks, Blackened Defias and of the Fang; the real item sets below come first. The PvP vendor families (Defiler's, Highlander's) have only two slots each, and Forever's transmog sets in the client tables have no source in the data.
- **Mounts and pets 1.2.0** (sources: Wowhead's WoW: Forever database, see `ITEM_SETS` in `mounts_pets.py`): the looks guide now has four real item sets ahead of the name families: Defias Leather, Embrace of the Viper (with Belt of the Fang from Lady Anacondra, which QuestieDB has with no zone), Chain of the Scarlet Crusade (each piece with the monster its Wowhead Forever page names, plus QuestieDB's other droppers for the attempt counter) and The Gladiator (Ring of Law, including Forever's new Savage Gladiator Shoulders from Grizzle). Set bonuses differ on Forever, so the guide points to the tooltip.
- **World events 1.2.0 (4.5)**: *speed routes* (`events_<faction>_<event>_speed`, "<event>: speed route") beside the event guides that spread over four or more zones: the event's quests without the ones that go into dungeons or enemy cities (and whatever leads to them), planned again, with a FLY step wherever the route changes zone on one continent and both zones have a friendly flight master ("No flight path there yet? Ride instead."). The intro compares both times from `estimate.py`'s model at level 60; a speed route that saves under ten minutes isn't written. Today: Lunar Festival, Darkmoon Faire and Midsummer for both factions, and the Ahn'Qiraj war effort for the Horde.
- `packlib.py`: guides can now carry `repeatable`, `eventTitle` and `rewards`, steps `repGoal` and `luck` (before, `repeatable` on the event guides was dropped).
- 7.0 (engine's reputation reward explorer and collection planners): steps can carry `repReward = { factionId or name, standing }` (what a vendor sells needs that standing), `sells = { itemIds }` (the items a vendor stop is about) and `rewardItems = { itemIds }` (the collectible a turn-in gives). Mounts and pets: the city mount vendors get `sells` and `repReward` (exalted), quest pets' turn-ins get `rewardItems`. Endgame: Mount Hyjal's quartermaster wares get `repReward` by faction name (the data has no faction id for Barkskin Burrow and the Guardians of Hyjal). Battlegrounds: the Alterac Valley supply officer gets `sells` (still no standing per item in the data).

Battlegrounds 1.2.0 adds **Darkspear Islands**, WoW: Forever's own battleground (from level 30), from AllTheThings' Forever file for it and the DB2 tables it ships (QuestieDB has none of its quests; its zone tables give the instance id, 2997, and the place names). The bracket guides from 30-39 to 60 get *The Battle for Darkspear Islands!* (Nizook Boof or Brelinda McFarry in the Barrens; the objective, a win, comes from the quest's objective tree) and the Marks of Honor hand-in (*Conflict at Darkspear Islands* or *Darkspear Islands Clash*: the giver's spot nearest the Barrens, the other places named). New *Darkspear Islands reputation* guide per faction (Darkspear Raiders or Theramore Expeditionary Force, `repGoal` on every step): the quartermaster's wares, the Friendly-only rations and bandages behind a `rep` filter, *Conquering the Island* for the Horde (win holding three bases; turned in to Nizook Boof, giver not in the data) and the exalted achievement. `Plans.lua` gets a Darkspear Islands plan (`instanceId = 2997`): four bases, the statistics the game keeps (bases assaulted and defended, flags captured), the place names and the general base tips. Not in the data: reputation amounts, quest rewards, the care package quests' givers and which copy of each same-named hand-in repeats (the guides use the first; only the level 30 Alliance one is marked repeatable).

Battlegrounds 1.3.0 (4.5): **premade plans**. Each battleground's plan in `Plans.lua` gets two more roles, "Premade setup" (who does what in a group of ten) and "Premade call-outs" (the short calls to agree on), so `/ag plan premade` shows both. Our own words, general on purpose: the data says nothing about team sizes on WoW: Forever or where players fight.

Battlegrounds 1.3.0 also adds **objective drills** (`bg_<faction>_drill_wsg`, `_ab`, `_av`, repeatable, category Battlegrounds): practice routes walked during a battle, on spots from QuestieDB (the spirit guides only one faction has mark each side's own graveyard; Arathi Basin's five banners; Alterac Valley's captains, Snowfall banner and generals). Warsong Gulch has no flag room spots in the data, so its drill runs between the two graveyards and says the map shows the flags. Darkspear Islands has no spots at all (QuestieDB has no spawns there and AllTheThings no coordinates on its map), so it gets a "Defense drill" line in its plan, not a guide.

All need engine 3.0 (`X-AetherGuide-MinEngine: 30000`). Known gaps, from the data: the Dreadsteed and Charger chains end inside dungeons with no turn-in position; Children's Week only covers adopting the orphan (the orphan's outings need the whistle and aren't routed), and Hallow's End leaves out the tricks and the quests the data can't place. Events drop only the quests they can't take to a hand-in, not the whole event. The engine matches the `Skyborne` race token against any race file starting with it, so it works whatever WoW: Forever calls the race; `/ag bug` shows the race file.

The free Skyborne routes in the engine repo are generated here too: the Skyborne journey after the island with `python3 tools/packs/skyborne.py --att ../AllTheThings --att-world tools/data/att_world.json --out ../Fantasy-Glass-AetherGuide/AetherGuide_Starter`, and Zephras Isle itself with `python3 tools/starter_zephras.py --att ../AllTheThings --out ../Fantasy-Glass-AetherGuide/AetherGuide_Starter/Skyborne_ZephrasIsle.lua`.
