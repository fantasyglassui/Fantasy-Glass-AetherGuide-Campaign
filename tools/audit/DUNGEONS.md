# Dungeon and raid coverage

Written by `tools/dungeon_coverage.py` (5.0 #71-#73). Don't edit by hand.

Spots and floors come from `tools/data/dungeons/DungeonFloorData.lua`; loot from AllTheThings' dungeon and raid files. Boss order is the walkthrough's (the checked rosters in `tools/data/dungeons/encounters.json` and `tools/packs/endgame_raids.py`): the floor data numbers its stops floor by floor, so it doesn't give the order you kill them in.

| Instance | Kind | Walkthrough | Bosses | Boss steps | Spots on the map | Ways known | Loot checked | Problems |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ragefire Chasm | dungeon | pack_dc_dungeon_ragefire_chasm | 4 | 4/4 | 4/4 | 3/3 | 4/4 | 0 |
| Wailing Caverns | dungeon | pack_dc_dungeon_wailing_caverns | 8 | 8/8 | 8/8 | 7/7 | 8/8 | 0 |
| The Deadmines | dungeon | pack_dc_dungeon_the_deadmines | 8 | 8/8 | 4/8 | 6/7 | 8/8 | 0 |
| Shadowfang Keep | dungeon | pack_dc_dungeon_shadowfang_keep | 8 | 8/8 | 2/8 | 2/7 | 8/8 | 0 |
| Blackfathom Deeps | dungeon | pack_dc_dungeon_blackfathom_deeps | 8 | 8/8 | 7/8 | 4/7 | 8/8 | 0 |
| The Stockade | dungeon | pack_dc_dungeon_the_stockade | 6 | 6/6 | 6/6 | 5/5 | 6/6 | 0 |
| Gnomeregan | dungeon | pack_dc_dungeon_gnomeregan | 6 | 6/6 | 5/6 | 2/5 | 6/6 | 0 |
| Razorfen Kraul | dungeon | pack_dc_dungeon_razorfen_kraul | 6 | 6/6 | 6/6 | 5/5 | 6/6 | 0 |
| Scarlet Monastery | dungeon | pack_dc_dungeon_scarlet_monastery | 8 | 8/8 | 2/8 | 7/7 | 8/8 | 0 |
| Razorfen Downs | dungeon | pack_dc_dungeon_razorfen_downs | 5 | 5/5 | 5/5 | 4/4 | 5/5 | 0 |
| Uldaman | dungeon | pack_dc_dungeon_uldaman | 8 | 8/8 | 6/8 | 5/7 | 8/8 | 0 |
| Zul'Farrak | dungeon | pack_dc_dungeon_zul_farrak | 8 | 8/8 | 8/8 | 7/7 | 8/8 | 0 |
| Maraudon | dungeon | pack_dc_dungeon_maraudon | 8 | 8/8 | 8/8 | 6/7 | 8/8 | 0 |
| The Temple of Atal'Hakkar | dungeon | pack_dc_dungeon_the_temple_of_atal_hakkar | 9 | 9/9 | 8/9 | 6/8 | 9/9 | 0 |
| Blackrock Depths | dungeon | pack_dc_dungeon_blackrock_depths | 16 | 16/16 | 16/16 | 14/15 | 16/16 | 0 |
| Blackrock Spire | dungeon | pack_dc_dungeon_blackrock_spire | 14 | 14/14 | 2/14 | 13/13 | 14/14 | 0 |
| Dire Maul | dungeon | pack_dc_dungeon_dire_maul | 16 | 16/16 | 0/16 | 10/15 | 16/16 | 0 |
| Scholomance | dungeon | pack_dc_dungeon_scholomance | 13 | 13/13 | 8/13 | 7/12 | 12/13 | 0 |
| Stratholme | dungeon | pack_dc_dungeon_stratholme | 12 | 12/12 | 6/12 | 11/11 | 12/12 | 0 |
| Alcaz Prison | Forever dungeon | pack_dc_dungeon_alcaz_prison | 5 | 5/5 | 0/5 | 1/4 | 5/5 | 0 |
| Blackmaw Hold | Forever dungeon | pack_dc_dungeon_blackmaw_hold | 7 | 7/7 | 0/7 | 0/6 | 7/7 | 0 |
| City of Dalaran | Forever dungeon | pack_dc_dungeon_city_of_dalaran | 9 | 9/9 | 0/9 | 5/8 | 8/9 | 0 |
| Excavation Site: Wetlands | Forever dungeon | pack_dc_dungeon_excavation_site_wetlands | 4 | 4/4 | 0/4 | 3/3 | 4/4 | 0 |
| Krol'dok Stronghold | Forever dungeon | pack_dc_dungeon_krol_dok_stronghold | 5 | 5/5 | 0/5 | 4/4 | 5/5 | 0 |
| Ruins of Lordaeron | Forever dungeon | pack_dc_dungeon_ruins_of_lordaeron | 7 | 7/7 | 0/7 | 6/6 | 7/7 | 0 |
| The Drowned City | Forever dungeon | pack_dc_dungeon_the_drowned_city | 6 | 6/6 | 0/6 | 3/5 | 5/6 | 0 |
| The Shaper's Terrace | Forever dungeon | pack_dc_dungeon_the_shaper_s_terrace | 11 | 11/11 | 0/11 | 10/10 | 11/11 | 0 |
| The Hall of Thanes | Forever dungeon | pack_dc_dungeon_hall_of_thanes | 4 | 4/4 | 0/4 | 3/3 | 4/4 | 0 |
| Onyxia's Lair | raid | endgame_raid_onyxia_s_lair | 1 | 1/1 | 0/1 | 0/0 | 1/1 | 0 |
| Molten Core | raid | endgame_raid_molten_core | 10 | 10/10 | 0/10 | 0/9 | 10/10 | 0 |
| Blackwing Lair | raid | endgame_raid_blackwing_lair | 8 | 8/8 | 0/8 | 0/7 | 8/8 | 0 |
| Zul'Gurub | raid | endgame_raid_zul_gurub | 10 | 10/10 | 0/10 | 0/9 | 10/10 | 0 |
| Ruins of Ahn'Qiraj | raid | endgame_raid_ruins_of_ahn_qiraj | 6 | 6/6 | 0/6 | 0/5 | 6/6 | 0 |
| Temple of Ahn'Qiraj | raid | endgame_raid_temple_of_ahn_qiraj | 9 | 9/9 | 0/9 | 0/8 | 9/9 | 0 |
| Naxxramas | raid | endgame_raid_naxxramas | 15 | 15/15 | 0/15 | 0/14 | 15/15 | 0 |

## Ragefire Chasm

Walkthrough `pack_dc_dungeon_ragefire_chasm`, instance 389.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Oggleflint | 11517 | Ragefire Chasm | 213 69.5, 64.8 | - | 3 match; reference list not in AllTheThings: 3 |
| 2 | Taragaman the Hungerer | 11520 | Ragefire Chasm | 213 40.7, 57.4 | same floor (bend step) | 3 match; reference list not in AllTheThings: 4 |
| 3 | Jergosh the Invoker | 11518 | Ragefire Chasm | 213 34.2, 81.7 | same floor (bend step) | 3 match; reference list not in AllTheThings: 4 |
| 4 | Bazzalan | 11519 | Ragefire Chasm | 213 42.0, 86.4 | same floor | 3 match; reference list not in AllTheThings: 5 |

## Wailing Caverns

Walkthrough `pack_dc_dungeon_wailing_caverns`, instance 43.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Lady Anacondra | 3671 | Wailing Caverns | 279 31.2, 44.2 | - | 2 match |
| 2 | Kresh | 3653 | Wailing Caverns | 279 30.6, 35.6 | same floor (bend step) | 3 match; reference list not in AllTheThings: 1 |
| 3 | Lord Pythas | 3670 | Wailing Caverns | 279 85.9, 28.6 | same floor (bend step) | 3 match; reference list not in AllTheThings: 3 |
| 4 | Lord Cobrahn | 3669 | Wailing Caverns | 279 16.1, 56.8 | same floor (bend step) | 3 match; reference list not in AllTheThings: 2 |
| 5 | Skum | 3674 | Wailing Caverns | 279 92.8, 78.6 | same floor (bend step) | 3 match; reference list not in AllTheThings: 2 |
| 6 | Lord Serpentis | 3673 | Wailing Caverns | 279 61.5, 53.6 | same floor (bend step) | 4 match |
| 7 | Verdan the Everliving | 5775 | Wailing Caverns | 279 55.5, 47.3 | same floor | 3 match; reference list not in AllTheThings: 3 |
| 8 | Mutanus the Devourer | 3654 | Wailing Caverns | 279 34.2, 13.3 | same floor (bend step) | 2 match |

## The Deadmines

Walkthrough `pack_dc_dungeon_the_deadmines`, instance 36.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Rhahk'Zor | 644 | Deadmines | 291 36.5, 61.7 | - | 3 match; reference list not in AllTheThings: 5 |
| 2 | Miner Johnson | 3586 | Deadmines | 291 52.7, 50.2 | same floor | 2 match; reference list not in AllTheThings: 2 |
| 3 | Sneed's Shredder | 642 | Deadmines | 291 50.2, 86.6 | same floor | 3 match |
| 4 | Gilnid | 1763 | Deadmines | 291 61.2, 59.6 | same floor (bend step) | 2 match; reference list not in AllTheThings: 6 |
| 5 | Mr. Smite | 646 | Ironclad Cove | floor 292 isn't a known map (no position) | Deadmines > Ironclad Cove (where: not in the data) | 3 match; reference list not in AllTheThings: 4 |
| 6 | Cookie | 645 | Ironclad Cove | floor 292 isn't a known map (no position) | same floor | 2 match; reference list not in AllTheThings: 2 |
| 7 | Captain Greenskin | 647 | Ironclad Cove | floor 292 isn't a known map (no position) | same floor | 3 match |
| 8 | Edwin VanCleef | 639 | Ironclad Cove | floor 292 isn't a known map (no position) | same floor | 4 match; reference list not in AllTheThings: 8 |

Missing in the data:

- Mr. Smite: floor 292 (Ironclad Cove) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Mr. Smite: where Deadmines meets Ironclad Cove isn't in the floor data
- Cookie: floor 292 (Ironclad Cove) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Captain Greenskin: floor 292 (Ironclad Cove) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Edwin VanCleef: floor 292 (Ironclad Cove) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used

## Shadowfang Keep

Walkthrough `pack_dc_dungeon_shadowfang_keep`, instance 33.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Rethilgore | 3914 | The Courtyard | 310 66.4, 72.2 | - | 2 match |
| 2 | Razorclaw the Butcher | 3886 | Dining Hall | floor 311 isn't a known map (no position) | The Courtyard > Dining Hall (where: not in the data) | 3 match; reference list not in AllTheThings: 1 |
| 3 | Baron Silverlaine | 3887 | Dining Hall | floor 311 isn't a known map (no position) | same floor | 2 match; reference list not in AllTheThings: 5 |
| 4 | Commander Springvale | 4278 | The Courtyard | 310 27.9, 60.4 | Dining Hall > The Courtyard (where: not in the data) | 3 match; reference list not in AllTheThings: 3 |
| 5 | Odo the Blindwatcher | 4279 | The Wall Walk | floor 316 isn't a known map (no position) | The Courtyard > The Wall Walk (where: not in the data) | 3 match; reference list not in AllTheThings: 2 |
| 6 | Fenrus the Devourer | 4274 | Lower Observatory | floor 313 isn't a known map (no position) | The Wall Walk > Lower Observatory (where: not in the data) | 3 match; reference list not in AllTheThings: 1 |
| 7 | Wolf Master Nandos | 3927 | Lord Godfrey's Chamber | floor 315 isn't a known map (no position) | Lower Observatory > Lord Godfrey's Chamber (where: not in the data) | 3 match |
| 8 | Archmage Arugal | 4275 | Lord Godfrey's Chamber | floor 315 isn't a known map (no position) | same floor | 3 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Razorclaw the Butcher: floor 311 (Dining Hall) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Razorclaw the Butcher: where The Courtyard meets Dining Hall isn't in the floor data
- Baron Silverlaine: floor 311 (Dining Hall) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Commander Springvale: where Dining Hall meets The Courtyard isn't in the floor data
- Odo the Blindwatcher: floor 316 (The Wall Walk) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Odo the Blindwatcher: where The Courtyard meets The Wall Walk isn't in the floor data
- Fenrus the Devourer: floor 313 (Lower Observatory) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Fenrus the Devourer: where The Wall Walk meets Lower Observatory isn't in the floor data
- Wolf Master Nandos: floor 315 (Lord Godfrey's Chamber) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Wolf Master Nandos: where Lower Observatory meets Lord Godfrey's Chamber isn't in the floor data
- Archmage Arugal: floor 315 (Lord Godfrey's Chamber) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used

## Blackfathom Deeps

Walkthrough `pack_dc_dungeon_blackfathom_deeps`, instance 48.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Ghamoo-ra | 4887 | The Pool of Ask'Ar | 221 33.0, 60.7 | - | 2 match; reference list not in AllTheThings: 4 |
| 2 | Lady Sarevess | 4831 | The Pool of Ask'Ar | 221 11.2, 39.4 | same floor | 3 match; reference list not in AllTheThings: 4 |
| 3 | Gelihast | 6243 | The Pool of Ask'Ar | 221 54.5, 56.9 | same floor (bend step) | 2 match; reference list not in AllTheThings: 12 |
| 4 | Lorgus Jett | 12902 | Moonshrine Sanctum | 222 38.1, 39.6 | The Pool of Ask'Ar > Moonshrine Sanctum (where: not in the data) | 3 match; reference list not in AllTheThings: 5 |
| 5 | Baron Aquanis | 12876 | Moonshrine Sanctum | 222 39.9, 75.1 | same floor | 0 match; reference list not in AllTheThings: 1 |
| 6 | Twilight Lord Kelris | 4832 | Moonshrine Sanctum | 222 52.4, 78.0 | same floor | 3 match; reference list not in AllTheThings: 7 |
| 7 | Old Serra'kis | 4830 | The Forgotten Pool | floor 223 isn't a known map (no position) | Moonshrine Sanctum > The Forgotten Pool (where: not in the data) | 3 match; reference list not in AllTheThings: 3 |
| 8 | Aku'mai | 4829 | Moonshrine Sanctum | 222 85.9, 86.5 | The Forgotten Pool > Moonshrine Sanctum (where: not in the data) | 3 match; reference list not in AllTheThings: 10 |

Missing in the data:

- Lorgus Jett: where The Pool of Ask'Ar meets Moonshrine Sanctum isn't in the floor data
- Old Serra'kis: floor 223 (The Forgotten Pool) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Old Serra'kis: where Moonshrine Sanctum meets The Forgotten Pool isn't in the floor data
- Aku'mai: where The Forgotten Pool meets Moonshrine Sanctum isn't in the floor data

## The Stockade

Walkthrough `pack_dc_dungeon_the_stockade`, instance 34.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Targorr the Dread | 1696 | Stormwind Stockade | 225 50.2, 20.8 | - | 2 match; reference list not in AllTheThings: 5 |
| 2 | Kam Deepfury | 1666 | Stormwind Stockade | 225 69.2, 29.8 | same floor (bend step) | 3 match; reference list not in AllTheThings: 7 |
| 3 | Hamhock | 1717 | Stormwind Stockade | 225 78.3, 45.8 | same floor | 3 match; reference list not in AllTheThings: 3 |
| 4 | Bazil Thredd | 1716 | Stormwind Stockade | 225 85.4, 51.2 | same floor | 4 match; reference list not in AllTheThings: 7 |
| 5 | Dextren Ward | 1663 | Stormwind Stockade | 225 21.9, 25.5 | same floor | 2 match; reference list not in AllTheThings: 8 |
| 6 | Bruegal Ironknuckle | 1720 | Stormwind Stockade | 225 28.7, 44.6 | same floor | 3 match |

## Gnomeregan

Walkthrough `pack_dc_dungeon_gnomeregan`, instance 90.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Grubbis | 7361 | The Hall of Gears | 226 77.5, 67.1 | - | 3 match |
| 2 | Viscous Fallout | 7079 | The Dormitory | 227 75.9, 46.0 | The Hall of Gears > The Dormitory (where: not in the data) | 3 match |
| 3 | Electrocutioner 6000 | 6235 | The Dormitory | 227 24.4, 68.0 | same floor (bend step) | 2 match; reference list not in AllTheThings: 1 |
| 4 | Crowd Pummeler 9-60 | 6229 | Launch Bay | floor 228 isn't a known map (no position) | The Dormitory > Launch Bay (where: not in the data) | 2 match |
| 5 | Dark Iron Ambassador | 6228 | Tinkers' Court | 229 27.7, 62.6 | Launch Bay > Tinkers' Court (where: not in the data) | 3 match; reference list not in AllTheThings: 1 |
| 6 | Mekgineer Thermaplugg | 7800 | Tinkers' Court | 229 31.2, 29.6 | same floor | 3 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Viscous Fallout: where The Hall of Gears meets The Dormitory isn't in the floor data
- Crowd Pummeler 9-60: floor 228 (Launch Bay) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Crowd Pummeler 9-60: where The Dormitory meets Launch Bay isn't in the floor data
- Dark Iron Ambassador: where Launch Bay meets Tinkers' Court isn't in the floor data

## Razorfen Kraul

Walkthrough `pack_dc_dungeon_razorfen_kraul`, instance 47.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Roogug | 6168 | Razorfen Kraul | 301 44.0, 56.2 | - | 2 match; reference list not in AllTheThings: 1 |
| 2 | Aggem Thorncurse | 4424 | Razorfen Kraul | 301 80.7, 51.5 | same floor (bend step) | 3 match; reference list not in AllTheThings: 4 |
| 3 | Death Speaker Jargba | 4428 | Razorfen Kraul | 301 87.4, 41.8 | same floor (bend step) | 3 match; reference list not in AllTheThings: 3 |
| 4 | Overlord Ramtusk | 4420 | Razorfen Kraul | 301 57.2, 30.8 | same floor (bend step) | 3 match; reference list not in AllTheThings: 6 |
| 5 | Agathelos the Raging | 4422 | Razorfen Kraul | 301 8.0, 68.3 | same floor | 3 match; reference list not in AllTheThings: 5 |
| 6 | Charlga Razorflank | 4421 | Razorfen Kraul | 301 21.9, 29.6 | same floor (bend step) | 2 match; reference list not in AllTheThings: 6 |

## Scarlet Monastery

Walkthrough `pack_dc_dungeon_scarlet_monastery`, instance 189.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Interrogator Vishas | 3983 | Graveyard (Scarlet Monastery: Graveyard) | 302 72.4, 59.3 | - | 3 match; reference list not in AllTheThings: 5 |
| 2 | Bloodmage Thalnos | 4543 | Graveyard (Scarlet Monastery: Graveyard) | 302 24.0, 56.4 | same floor (bend step) | 3 match; reference list not in AllTheThings: 4 |
| 3 | Houndmaster Loksey | 3974 | Library (Scarlet Monastery: Library) | floor 303 isn't a known map (no position) | other part: Scarlet Monastery: Library | 3 match; reference list not in AllTheThings: 1 |
| 4 | Arcanist Doan | 6487 | Library (Scarlet Monastery: Library) | floor 303 isn't a known map (no position) | same floor | 6 match |
| 5 | Herod | 3975 | Armory (Scarlet Monastery: Armory) | floor 304 isn't a known map (no position) | other part: Scarlet Monastery: Armory | 4 match; reference list not in AllTheThings: 2 |
| 6 | High Inquisitor Fairbanks | 4542 | Cathedral (Scarlet Monastery: Cathedral) | floor 305 isn't a known map (no position) | other part: Scarlet Monastery: Cathedral | 3 match; reference list not in AllTheThings: 1 |
| 7 | Scarlet Commander Mograine | 3976 | Cathedral (Scarlet Monastery: Cathedral) | floor 305 isn't a known map (no position) | same floor | 4 match |
| 8 | High Inquisitor Whitemane | 3977 | Cathedral (Scarlet Monastery: Cathedral) | floor 305 isn't a known map (no position) | same floor | 2 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Houndmaster Loksey: floor 303 (Library) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Arcanist Doan: floor 303 (Library) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Herod: floor 304 (Armory) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- High Inquisitor Fairbanks: floor 305 (Cathedral) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Scarlet Commander Mograine: floor 305 (Cathedral) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- High Inquisitor Whitemane: floor 305 (Cathedral) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used

## Razorfen Downs

Walkthrough `pack_dc_dungeon_razorfen_downs`, instance 129.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Tuten'kash | 7355 | Razorfen Downs | 300 59.2, 33.8 | - | 3 match; reference list not in AllTheThings: 3 |
| 2 | Plaguemaw the Rotting | 7356 | Razorfen Downs | 300 48.0, 20.1 | same floor (bend step) | 3 match; reference list not in AllTheThings: 2 |
| 3 | Mordresh Fire Eye | 7357 | Razorfen Downs | 300 85.9, 44.9 | same floor (bend step) | 2 match; reference list not in AllTheThings: 2 |
| 4 | Glutton | 8567 | Razorfen Downs | 300 34.7, 67.2 | same floor | 2 match; reference list not in AllTheThings: 2 |
| 5 | Amnennar the Coldbringer | 7358 | Razorfen Downs | 300 44.3, 60.0 | same floor (bend step) | 6 match; reference list not in AllTheThings: 1 |

## Uldaman

Walkthrough `pack_dc_dungeon_uldaman`, instance 70.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Baelog | 6906 | missing | - | - | 2 match; reference list not in AllTheThings: 2 |
| 2 | Revelosh | 6910 | Hall of the Keepers | 230 53.4, 72.4 | missing | 4 match; reference list not in AllTheThings: 3 |
| 3 | Ironaya | 7228 | Hall of the Keepers | 230 37.0, 73.5 | same floor | 4 match; reference list not in AllTheThings: 1 |
| 4 | Obsidian Sentinel | 7023 | Hall of the Keepers | 230 28.9, 60.0 | same floor (bend step) | 4 match; reference list not in AllTheThings: 3 |
| 5 | Ancient Stone Keeper | 7206 | Hall of the Keepers | 230 47.7, 44.3 | same floor | 3 match; reference list not in AllTheThings: 1 |
| 6 | Galgann Firehammer | 7291 | Hall of the Keepers | 230 26.6, 32.0 | same floor | 4 match; reference list not in AllTheThings: 3 |
| 7 | Grimlok | 4854 | Hall of the Keepers | 230 22.0, 26.0 | same floor (bend step) | 3 match; reference list not in AllTheThings: 3 |
| 8 | Archaedas | 2748 | Khaz'Goroth's Seat | floor 231 isn't a known map (no position) | Hall of the Keepers > Khaz'Goroth's Seat (where: not in the data) | 3 match |

Missing in the data:

- Baelog: no spot in the floor data
- Archaedas: floor 231 (Khaz'Goroth's Seat) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Archaedas: where Hall of the Keepers meets Khaz'Goroth's Seat isn't in the floor data

## Zul'Farrak

Walkthrough `pack_dc_dungeon_zul_farrak`, instance 209.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Antu'sul | 8127 | Zul'Farrak | 219 64.4, 27.4 | - | 3 match; reference list not in AllTheThings: 1 |
| 2 | Theka the Martyr | 7272 | Zul'Farrak | 219 54.3, 26.6 | same floor | 2 match |
| 3 | Witch Doctor Zum'rah | 7271 | Zul'Farrak | 219 44.2, 17.6 | same floor | 2 match |
| 4 | Hydromancer Velratha | 7795 | Zul'Farrak | 219 29.5, 38.1 | same floor (bend step) | 3 match |
| 5 | Gahz'rilla | 7273 | Zul'Farrak | 219 31.2, 40.7 | same floor | 3 match; reference list not in AllTheThings: 1 |
| 6 | Nekrum Gutchewer | 7796 | Zul'Farrak | 219 29.7, 16.2 | same floor | 3 match |
| 7 | Shadowpriest Sezz'ziz | 7275 | Zul'Farrak | 219 31.5, 17.8 | same floor | 4 match |
| 8 | Chief Ukorz Sandscalp | 7267 | Zul'Farrak | 219 42.5, 33.4 | same floor | 5 match; reference list not in AllTheThings: 1 |

## Maraudon

Walkthrough `pack_dc_dungeon_maraudon`, instance 349.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Noxxion | 13282 | Caverns of Maraudon (Maraudon - Orange side) | 280 35.8, 9.8 | - | 2 match; reference list not in AllTheThings: 1 |
| 2 | Razorlash | 12258 | Caverns of Maraudon (Maraudon - Orange side) | 280 16.6, 33.9 | same floor (bend step) | 4 match |
| 3 | Lord Vyletongue | 12236 | Caverns of Maraudon (Maraudon - Orange side) | 280 37.7, 70.1 | same floor (bend step) | 4 match |
| 4 | Celebras the Cursed | 12225 | Zaetar's Grave (Maraudon - Orange side) | 281 24.6, 13.8 | Caverns of Maraudon > Zaetar's Grave (where: not in the data) | 3 match |
| 5 | Landslide | 12203 | Zaetar's Grave (Maraudon - Orange side) | 281 41.2, 48.2 | same floor (bend step) | 4 match; reference list not in AllTheThings: 2 |
| 6 | Tinkerer Gizlock | 13601 | Zaetar's Grave (Maraudon - Orange side) | 281 53.8, 66.7 | same floor (bend step) | 3 match |
| 7 | Rotgrip | 13596 | Zaetar's Grave (Maraudon - Orange side) | 281 41.2, 81.4 | same floor (bend step) | 3 match; reference list not in AllTheThings: 3 |
| 8 | Princess Theradras | 12201 | Zaetar's Grave (Maraudon - Orange side) | 281 25.4, 78.9 | same floor | 6 match |

Missing in the data:

- Celebras the Cursed: where Caverns of Maraudon meets Zaetar's Grave isn't in the floor data

## The Temple of Atal'Hakkar

Walkthrough `pack_dc_dungeon_the_temple_of_atal_hakkar`, instance 109.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Atal'alarion | 8580 | Sunken Temple | 220 50.0, 48.3 | - | 3 match |
| 2 | Dreamscythe | 5721 | Sunken Temple | 220 45.7, 40.1 | same floor (bend step) | 7 match; reference list not in AllTheThings: 6 |
| 3 | Weaver | 5720 | Sunken Temple | 220 48.8, 36.0 | same floor | 7 match |
| 4 | Jammal'an the Prophet | 5710 | Sunken Temple | 220 75.9, 45.7 | same floor (bend step) | 3 match; reference list not in AllTheThings: 1 |
| 5 | Ogom the Wretched | 5711 | missing | - | missing | 3 match |
| 6 | Morphaz | 5719 | Sunken Temple | 220 49.3, 84.6 | missing | 7 match; reference list not in AllTheThings: 10 |
| 7 | Hazzas | 5722 | Sunken Temple | 220 49.3, 88.7 | same floor | 7 match |
| 8 | Avatar of Hakkar | 8443 | Sunken Temple | 220 23.9, 45.1 | same floor (bend step) | 7 match |
| 9 | Shade of Eranikus | 5709 | Sunken Temple | 220 66.4, 87.4 | same floor (bend step) | 6 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Ogom the Wretched: no spot in the floor data

## Blackrock Depths

Walkthrough `pack_dc_dungeon_blackrock_depths`, instance 230.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Lord Roccor | 9025 | Detention Block | 242 55.8, 66.9 | - | 3 match |
| 2 | High Interrogator Gerstahn | 9018 | Detention Block | 242 47.6, 92.1 | same floor (bend step) | 4 match |
| 3 | Houndmaster Grebmar | 9319 | Detention Block | 242 52.8, 58.2 | same floor | 4 match; reference list not in AllTheThings: 3 |
| 4 | Bael'Gar | 9016 | Detention Block | 242 25.3, 52.6 | same floor (bend step) | 4 match |
| 5 | Lord Incendius | 9017 | Detention Block | 242 56.4, 30.9 | same floor | 4 match |
| 6 | Fineous Darkvire | 9056 | Detention Block | 242 63.4, 20.7 | same floor | 4 match; reference list not in AllTheThings: 1 |
| 7 | Warder Stilgiss | 9041 | Shadowforge City | 243 60.2, 66.0 | Detention Block > Shadowforge City (where: not in the data) | 4 match |
| 8 | Pyromancer Loregrain | 9024 | Shadowforge City | 243 54.0, 96.8 | same floor | 4 match; reference list not in AllTheThings: 2 |
| 9 | General Angerforge | 9033 | Shadowforge City | 243 36.5, 83.3 | same floor (bend step) | 4 match; reference list not in AllTheThings: 1 |
| 10 | Golem Lord Argelmach | 8983 | Shadowforge City | 243 36.3, 64.6 | same floor | 2 match |
| 11 | Hurley Blackbreath | 9537 | Shadowforge City | 243 51.3, 67.4 | same floor | 4 match; reference list not in AllTheThings: 1 |
| 12 | Plugger Spazzring | 9499 | Shadowforge City | 243 47.8, 65.7 | same floor | 3 match; reference list not in AllTheThings: 2 |
| 13 | Phalanx | 9502 | Shadowforge City | 243 52.8, 62.1 | same floor | 5 match; reference list not in AllTheThings: 1 |
| 14 | Ambassador Flamelash | 9156 | Shadowforge City | 243 54.2, 48.3 | same floor | 4 match; reference list not in AllTheThings: 1 |
| 15 | Magmus | 9938 | Shadowforge City | 243 80.3, 11.6 | same floor | 4 match; reference list not in AllTheThings: 1 |
| 16 | Emperor Dagran Thaurissan | 9019 | Shadowforge City | 243 91.6, 11.4 | same floor | 11 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Warder Stilgiss: where Detention Block meets Shadowforge City isn't in the floor data

## Blackrock Spire

Walkthrough `pack_dc_dungeon_blackrock_spire`, instance 229.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Highlord Omokk | 9196 | Hordemar City (Lower Blackrock Spire) | floor 252 isn't a known map (no position) | - | 6 match |
| 2 | Shadow Hunter Vosh'gajin | 9236 | Skitterweb Tunnels (Lower Blackrock Spire) | floor 251 isn't a known map (no position) | Hordemar City > Skitterweb Tunnels at the drawn join (no step: map not known) | 6 match |
| 3 | War Master Voone | 9237 | Skitterweb Tunnels (Lower Blackrock Spire) | floor 251 isn't a known map (no position) | same floor | 5 match |
| 4 | Mother Smolderweb | 10596 | Skitterweb Tunnels (Lower Blackrock Spire) | floor 251 isn't a known map (no position) | same floor | 3 match |
| 5 | Urok Doomhowl | 10584 | Hall of Blackhand (Lower Blackrock Spire) | 253 45.1, 54.5 | Skitterweb Tunnels > Hordemar City at the drawn join (no step: map not known); Hordemar City > Hall of Blackhand at the drawn join (no step: map not known) | 3 match; reference list not in AllTheThings: 1 |
| 6 | Quartermaster Zigris | 9736 | Halycon's Lair (Lower Blackrock Spire) | floor 254 isn't a known map (no position) | Hall of Blackhand > Halycon's Lair (step at the drawn join) | 2 match |
| 7 | Halycon | 10220 | Halycon's Lair (Lower Blackrock Spire) | floor 254 isn't a known map (no position) | same floor | 3 match |
| 8 | Gizrul the Slavener | 10268 | Halycon's Lair (Lower Blackrock Spire) | floor 254 isn't a known map (no position) | same floor | 4 match |
| 9 | Overlord Wyrmthalak | 9568 | Chamber of Battle (Lower Blackrock Spire) | 255 57.6, 60.9 | Halycon's Lair > Chamber of Battle at the drawn join (no step: map not known) | 4 match |
| 10 | Pyroguard Emberseer | 9816 | Hall of Binding (Upper Blackrock Spire) | approximate (no map) | other part: Upper Blackrock Spire | 3 match |
| 11 | Solakar Flamewreath | 10264 | Hall of Binding (Upper Blackrock Spire) | approximate (no map) | same floor | 5 match |
| 12 | Warchief Rend Blackhand | 10429 | Blackrock Stadium (Upper Blackrock Spire) | approximate (no map) | Hall of Binding > Blackrock Stadium at the drawn join (no step: map not known) | 11 match |
| 13 | The Beast | 10430 | Blackrock Stadium (Upper Blackrock Spire) | approximate (no map) | same floor | 10 match; reference list not in AllTheThings: 1 |
| 14 | General Drakkisath | 10363 | Blackrock Stadium (Upper Blackrock Spire) | approximate (no map) | same floor | 15 match |

Missing in the data:

- Highlord Omokk: floor 252 (Hordemar City) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Shadow Hunter Vosh'gajin: floor 251 (Skitterweb Tunnels) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- War Master Voone: floor 251 (Skitterweb Tunnels) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Mother Smolderweb: floor 251 (Skitterweb Tunnels) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Quartermaster Zigris: floor 254 (Halycon's Lair) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Halycon: floor 254 (Halycon's Lair) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Gizrul the Slavener: floor 254 (Halycon's Lair) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Pyroguard Emberseer: floor diagram only, no map position
- Solakar Flamewreath: floor diagram only, no map position
- Warchief Rend Blackhand: floor diagram only, no map position
- The Beast: floor diagram only, no map position
- General Drakkisath: floor diagram only, no map position

## Dire Maul

Walkthrough `pack_dc_dungeon_dire_maul`, instance 429.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Pusillin | 14354 | Warpwood Quarter (Dire Maul: East) | floor 239 isn't a known map (no position) | - | 3 match |
| 2 | Zevrim Thornhoof | 11490 | The Shrine of Eldretharr (Dire Maul: East) | floor 240 isn't a known map (no position) | Warpwood Quarter > The Shrine of Eldretharr (where: not in the data) | 5 match |
| 3 | Hydrospawn | 13280 | The Shrine of Eldretharr (Dire Maul: East) | floor 240 isn't a known map (no position) | same floor | 4 match |
| 4 | Lethtendris | 14327 | Warpwood Quarter (Dire Maul: East) | floor 239 isn't a known map (no position) | The Shrine of Eldretharr > Warpwood Quarter (where: not in the data) | 3 match |
| 5 | Alzzin the Wildshaper | 11492 | The Shrine of Eldretharr (Dire Maul: East) | floor 240 isn't a known map (no position) | Warpwood Quarter > The Shrine of Eldretharr (where: not in the data) | 8 match |
| 6 | Tendris Warpwood | 11489 | Capital Gardens (Dire Maul: West) | floor 236 isn't a known map (no position) | other part: Dire Maul: West | 4 match |
| 7 | Illyanna Ravenoak | 11488 | Capital Gardens (Dire Maul: West) | floor 236 isn't a known map (no position) | same floor | 4 match |
| 8 | Magister Kalendris | 11487 | Court of the Highborne (Dire Maul: West) | floor 237 isn't a known map (no position) | Capital Gardens > Court of the Highborne (where: not in the data) | 3 match; reference list not in AllTheThings: 1 |
| 9 | Immol'thar | 11496 | Prison of Immol'Thar (Dire Maul: West) | floor 238 isn't a known map (no position) | Court of the Highborne > Prison of Immol'Thar (where: not in the data) | 8 match |
| 10 | Prince Tortheldrin | 11486 | Prison of Immol'Thar (Dire Maul: West) | floor 238 isn't a known map (no position) | same floor | 9 match |
| 11 | Guard Mol'dar | 14326 | Gordok Commons (Dire Maul: North - Full clear) | floor 235 isn't a known map (no position) | other part: Dire Maul: North - Full clear | 5 match; reference list not in AllTheThings: 9 |
| 12 | Stomper Kreeg | 14322 | Gordok Commons (Dire Maul: North - Full clear) | floor 235 isn't a known map (no position) | same floor | 1 match; reference list not in AllTheThings: 5 |
| 13 | Guard Fengus | 14321 | Gordok Commons (Dire Maul: North - Full clear) | floor 235 isn't a known map (no position) | same floor | 0 match; reference list not in AllTheThings: 9 |
| 14 | Guard Slip'kik | 14323 | Gordok Commons (Dire Maul: North - Full clear) | floor 235 isn't a known map (no position) | same floor | 5 match; reference list not in AllTheThings: 9 |
| 15 | Captain Kromcrush | 14325 | Gordok Commons (Dire Maul: North - Full clear) | floor 235 isn't a known map (no position) | same floor | 4 match |
| 16 | King Gordok | 11501 | Gordok Commons (Dire Maul: North - Full clear) | floor 235 isn't a known map (no position) | same floor | 7 match |

Missing in the data:

- Pusillin: floor 239 (Warpwood Quarter) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Zevrim Thornhoof: floor 240 (The Shrine of Eldretharr) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Zevrim Thornhoof: where Warpwood Quarter meets The Shrine of Eldretharr isn't in the floor data
- Hydrospawn: floor 240 (The Shrine of Eldretharr) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Lethtendris: floor 239 (Warpwood Quarter) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Lethtendris: where The Shrine of Eldretharr meets Warpwood Quarter isn't in the floor data
- Alzzin the Wildshaper: floor 240 (The Shrine of Eldretharr) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Alzzin the Wildshaper: where Warpwood Quarter meets The Shrine of Eldretharr isn't in the floor data
- Tendris Warpwood: floor 236 (Capital Gardens) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Illyanna Ravenoak: floor 236 (Capital Gardens) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Magister Kalendris: floor 237 (Court of the Highborne) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Magister Kalendris: where Capital Gardens meets Court of the Highborne isn't in the floor data
- Immol'thar: floor 238 (Prison of Immol'Thar) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Immol'thar: where Court of the Highborne meets Prison of Immol'Thar isn't in the floor data
- Prince Tortheldrin: floor 238 (Prison of Immol'Thar) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Guard Mol'dar: floor 235 (Gordok Commons) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Stomper Kreeg: floor 235 (Gordok Commons) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Guard Fengus: floor 235 (Gordok Commons) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Guard Slip'kik: floor 235 (Gordok Commons) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Captain Kromcrush: floor 235 (Gordok Commons) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- King Gordok: floor 235 (Gordok Commons) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used

## Scholomance

Walkthrough `pack_dc_dungeon_scholomance`, instance 289.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Kirtonos the Herald | 10506 | Chamber of Summoning | 307 48.5, 10.5 | - | 8 match |
| 2 | Jandice Barov | 10503 | The Upper Study | 308 54.2, 13.9 | Chamber of Summoning > The Upper Study (where: not in the data) | 7 match |
| 3 | Rattlegore | 11622 | The Upper Study | 308 32.2, 64.0 | same floor | 7 match |
| 4 | Marduk Blackpool | 10433 | Chamber of Summoning | 307 44.4, 63.2 | The Upper Study > Chamber of Summoning (where: not in the data) | 4 match |
| 5 | Vectus | 10432 | Chamber of Summoning | 307 52.7, 76.1 | same floor | 2 match |
| 6 | Ras Frostwhisper | 10508 | Headmaster's Study | floor 309 isn't a known map (no position) | Chamber of Summoning > Headmaster's Study (where: not in the data) | 13 match |
| 7 | Instructor Malicia | 10505 | The Upper Study | 308 72.7, 70.7 | Headmaster's Study > The Upper Study (where: not in the data) | 1 match; reference list not in AllTheThings: 27 |
| 8 | Doctor Theolen Krastinov | 11261 | The Upper Study | 308 88.9, 46.1 | same floor (bend step) | 1 match; reference list not in AllTheThings: 27 |
| 9 | Lorekeeper Polkelt | 10901 | The Upper Study | 308 72.4, 22.4 | same floor (bend step) | 1 match; reference list not in AllTheThings: 27 |
| 10 | The Ravenian | 10507 | Headmaster's Study | floor 309 isn't a known map (no position) | The Upper Study > Headmaster's Study (where: not in the data) | 1 match; reference list not in AllTheThings: 27 |
| 11 | Lord Alexei Barov | 10504 | Headmaster's Study | floor 309 isn't a known map (no position) | same floor | 1 match; reference list not in AllTheThings: 27 |
| 12 | Lady Illucia Barov | 10502 | Headmaster's Study | floor 309 isn't a known map (no position) | same floor | AllTheThings lists none; reference list not in AllTheThings: 27 |
| 13 | Darkmaster Gandling | 1853 | Headmaster's Study | floor 309 isn't a known map (no position) | same floor | 16 match |

Missing in the data:

- Jandice Barov: where Chamber of Summoning meets The Upper Study isn't in the floor data
- Marduk Blackpool: where The Upper Study meets Chamber of Summoning isn't in the floor data
- Ras Frostwhisper: floor 309 (Headmaster's Study) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Ras Frostwhisper: where Chamber of Summoning meets Headmaster's Study isn't in the floor data
- Instructor Malicia: where Headmaster's Study meets The Upper Study isn't in the floor data
- The Ravenian: floor 309 (Headmaster's Study) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- The Ravenian: where The Upper Study meets Headmaster's Study isn't in the floor data
- Lord Alexei Barov: floor 309 (Headmaster's Study) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Lady Illucia Barov: floor 309 (Headmaster's Study) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Lady Illucia Barov: AllTheThings lists no loot
- Darkmaster Gandling: floor 309 (Headmaster's Study) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used

## Stratholme

Walkthrough `pack_dc_dungeon_stratholme`, instance 329.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Hearthsinger Forresten | 10558 | Crusader's Square (Stratholme - Living side) | 317 60.6, 32.3 | - | 4 match |
| 2 | The Unforgiven | 10516 | Crusader's Square (Stratholme - Living side) | 317 73.1, 17.9 | same floor | 5 match |
| 3 | Timmy the Cruel | 10808 | Crusader's Square (Stratholme - Living side) | 317 35.0, 25.1 | same floor | 5 match |
| 4 | Cannon Master Willey | 10997 | Crusader's Square (Stratholme - Living side) | 317 3.8, 49.5 | same floor (bend step) | 8 match |
| 5 | Archivist Galford | 10811 | Crusader's Square (Stratholme - Living side) | 317 27.7, 74.0 | same floor (bend step) | 5 match; reference list not in AllTheThings: 1 |
| 6 | Balnazzar | 10813 | Crusader's Square (Stratholme - Living side) | 317 20.5, 82.0 | same floor | 10 match; reference list not in AllTheThings: 1 |
| 7 | Magistrate Barthilas | 10435 | The Gauntlet (Stratholme - Undead side) | floor 318 isn't a known map (no position) | other part: Stratholme - Undead side | 5 match |
| 8 | Nerub'enkan | 10437 | The Gauntlet (Stratholme - Undead side) | floor 318 isn't a known map (no position) | same floor | 9 match |
| 9 | Baroness Anastari | 10436 | The Gauntlet (Stratholme - Undead side) | floor 318 isn't a known map (no position) | same floor | 8 match |
| 10 | Maleki the Pallid | 10438 | The Gauntlet (Stratholme - Undead side) | floor 318 isn't a known map (no position) | same floor | 9 match |
| 11 | Ramstein the Gorger | 10439 | The Gauntlet (Stratholme - Undead side) | floor 318 isn't a known map (no position) | same floor | 4 match |
| 12 | Baron Rivendare | 10440 | The Gauntlet (Stratholme - Undead side) | floor 318 isn't a known map (no position) | same floor | 21 match |

Missing in the data:

- Magistrate Barthilas: floor 318 (The Gauntlet) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Nerub'enkan: floor 318 (The Gauntlet) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Baroness Anastari: floor 318 (The Gauntlet) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Maleki the Pallid: floor 318 (The Gauntlet) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Ramstein the Gorger: floor 318 (The Gauntlet) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used
- Baron Rivendare: floor 318 (The Gauntlet) isn't one of the dungeon's maps in QuestieDB, so its spot isn't used

## Alcaz Prison

Walkthrough `pack_dc_dungeon_alcaz_prison`, instance 2994.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Overseer Wrex | 255391 | Alcaz Prison | approximate (no map) | - | 2 match |
| 2 | Tidemistress Ca'zass | 255997 | Alcaz Prison | approximate (no map) | same floor | 3 match; reference list not in AllTheThings: 1 |
| 3 | Katerina the Cleaner | 257016 | Maximum Security | approximate (no map) | Alcaz Prison > Maximum Security (where: not in the data) | 2 match |
| 4 | The Questioner | 256236 | Alcaz Prison | approximate (no map) | Maximum Security > Alcaz Prison (where: not in the data) | 2 match; reference list not in AllTheThings: 1 |
| 5 | Blazeroar | 255702 | Maximum Security | approximate (no map) | Alcaz Prison > Maximum Security (where: not in the data) | 2 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Overseer Wrex: floor diagram only, no map position
- Tidemistress Ca'zass: floor diagram only, no map position
- Katerina the Cleaner: floor diagram only, no map position
- Katerina the Cleaner: where Alcaz Prison meets Maximum Security isn't in the floor data
- The Questioner: floor diagram only, no map position
- The Questioner: where Maximum Security meets Alcaz Prison isn't in the floor data
- Blazeroar: floor diagram only, no map position
- Blazeroar: where Alcaz Prison meets Maximum Security isn't in the floor data

## Blackmaw Hold

Walkthrough `pack_dc_dungeon_blackmaw_hold`, instance 2974.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Withermaw | 247195 | Festering Grotto | approximate (no map) | - | 3 match; reference list not in AllTheThings: 1 |
| 2 | Impaan the Imprisoner | 247206 | Blackmaw Hold | approximate (no map) | Festering Grotto > Blackmaw Hold (where: not in the data) | 3 match |
| 3 | Elder Shaman Bloodmane | 247209 | Depths of the Elders | approximate (no map) | Blackmaw Hold > Depths of the Elders (where: not in the data) | 3 match; reference list not in AllTheThings: 2 |
| 4 | Bonesnout the Unbroken | 247198 | Blackmaw Hold | approximate (no map) | Depths of the Elders > Blackmaw Hold (where: not in the data) | 2 match; reference list not in AllTheThings: 1 |
| 5 | Varrox Bleakhoof | 247234 | Depths of Forbidden Magic | approximate (no map) | Blackmaw Hold > Depths of Forbidden Magic (where: not in the data) | 2 match; reference list not in AllTheThings: 2 |
| 6 | Blackmaw Behemoth | 247207 | Depths of the Burrow | approximate (no map) | Depths of Forbidden Magic > Depths of the Burrow (where: not in the data) | 2 match |
| 7 | Unbound Spirit | 247231 | Depths of the Fallen Grove | approximate (no map) | Depths of the Burrow > Depths of the Fallen Grove (where: not in the data) | 3 match |

Missing in the data:

- Withermaw: floor diagram only, no map position
- Impaan the Imprisoner: floor diagram only, no map position
- Impaan the Imprisoner: where Festering Grotto meets Blackmaw Hold isn't in the floor data
- Elder Shaman Bloodmane: floor diagram only, no map position
- Elder Shaman Bloodmane: where Blackmaw Hold meets Depths of the Elders isn't in the floor data
- Bonesnout the Unbroken: floor diagram only, no map position
- Bonesnout the Unbroken: where Depths of the Elders meets Blackmaw Hold isn't in the floor data
- Varrox Bleakhoof: floor diagram only, no map position
- Varrox Bleakhoof: where Blackmaw Hold meets Depths of Forbidden Magic isn't in the floor data
- Blackmaw Behemoth: floor diagram only, no map position
- Blackmaw Behemoth: where Depths of Forbidden Magic meets Depths of the Burrow isn't in the floor data
- Unbound Spirit: floor diagram only, no map position
- Unbound Spirit: where Depths of the Burrow meets Depths of the Fallen Grove isn't in the floor data

## City of Dalaran

Walkthrough `pack_dc_dungeon_city_of_dalaran`, instance 2959.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Arcane Anomaly | 245999 | City of Dalaran | approximate (no map) | - | 2 match |
| 2 | Fel Ancient | 246003 | City of Dalaran | approximate (no map) | same floor | 3 match |
| 3 | Mana Devourer | 246008 | City of Dalaran | approximate (no map) | same floor | 3 match; reference list not in AllTheThings: 1 |
| 4 | Arcanic Enigma | 246016 | City of Dalaran | approximate (no map) | same floor | 3 match |
| 5 | Unstable Sentinel | 246017 | City of Dalaran | approximate (no map) | same floor | 3 match |
| 6 | Lyn the Ignored | 247032 | The Underbelly | approximate (no map) | City of Dalaran > The Underbelly (where: not in the data) | 3 match |
| 7 | Atrexis the Grave Knight | 247126 | The Underbelly | approximate (no map) | same floor | 2 match |
| 8 | Mana Wraith | - | missing | - | missing | no NPC ID (the pack keys loot by NPC) |
| 9 | Shade of the Archmage | 246020 | City of Dalaran | approximate (no map) | missing | 2 match |

Missing in the data:

- Arcane Anomaly: floor diagram only, no map position
- Fel Ancient: floor diagram only, no map position
- Mana Devourer: floor diagram only, no map position
- Arcanic Enigma: floor diagram only, no map position
- Unstable Sentinel: floor diagram only, no map position
- Lyn the Ignored: floor diagram only, no map position
- Lyn the Ignored: where City of Dalaran meets The Underbelly isn't in the floor data
- Atrexis the Grave Knight: floor diagram only, no map position
- Mana Wraith: no spot in the floor data
- Mana Wraith: no NPC ID, so its loot can't be listed
- Shade of the Archmage: floor diagram only, no map position

## Excavation Site: Wetlands

Walkthrough `pack_dc_dungeon_excavation_site_wetlands`, instance 2998.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Saltspine | 260322 | Excavation Site: Wetlands | approximate (no map) | - | 3 match |
| 2 | Shadetooth | 260325 | Excavation Site: Wetlands | approximate (no map) | same floor | 3 match |
| 3 | Highland Horror | 260808 | Excavation Site: Wetlands | approximate (no map) | same floor | 0 match |
| 4 | Relic Guardian | 260326 | Excavation Site: Wetlands | approximate (no map) | same floor | 2 match |

Missing in the data:

- Saltspine: floor diagram only, no map position
- Shadetooth: floor diagram only, no map position
- Highland Horror: floor diagram only, no map position
- Relic Guardian: floor diagram only, no map position

## Krol'dok Stronghold

Walkthrough `pack_dc_dungeon_krol_dok_stronghold`, instance 3039.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Slavecrusher Grox | 258966 | Krol'dok Stronghold | approximate (no map) | - | 3 match |
| 2 | Twilight Commander Zarmok | 258972 | Krol'dok Stronghold | approximate (no map) | same floor | 2 match; reference list not in AllTheThings: 2 |
| 3 | War Handler Ashka | 259281 | Krol'dok Stronghold | approximate (no map) | same floor | 3 match |
| 4 | Nar'gurk | 258964 | Krol'dok Stronghold | approximate (no map) | same floor | 3 match; reference list not in AllTheThings: 1 |
| 5 | Overlord Mugg | 258968 | Krol'dok Stronghold | approximate (no map) | same floor | 4 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Slavecrusher Grox: floor diagram only, no map position
- Twilight Commander Zarmok: floor diagram only, no map position
- War Handler Ashka: floor diagram only, no map position
- Nar'gurk: floor diagram only, no map position
- Overlord Mugg: floor diagram only, no map position

## Ruins of Lordaeron

Walkthrough `pack_dc_dungeon_ruins_of_lordaeron`, instance 2999.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Witherfang | 250483 | Ruins of Lordaeron | approximate (no map) | - | 3 match |
| 2 | The Abandoned | 250631 | Ruins of Lordaeron | approximate (no map) | same floor | 3 match |
| 3 | The Baron | 250660 | Ruins of Lordaeron | approximate (no map) | same floor | 3 match |
| 4 | Lordaeron Captain | 255699 | Ruins of Lordaeron | approximate (no map) | same floor | 2 match; reference list not in AllTheThings: 4 |
| 5 | Viktor the Vile | 256035 | Ruins of Lordaeron | approximate (no map) | same floor | 3 match |
| 6 | Bjork | 256097 | Ruins of Lordaeron | approximate (no map) | same floor | 3 match |
| 7 | Rath'mael | 250657 | Ruins of Lordaeron | approximate (no map) | same floor | 3 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Witherfang: floor diagram only, no map position
- The Abandoned: floor diagram only, no map position
- The Baron: floor diagram only, no map position
- Lordaeron Captain: floor diagram only, no map position
- Viktor the Vile: floor diagram only, no map position
- Bjork: floor diagram only, no map position
- Rath'mael: floor diagram only, no map position

## The Drowned City

Walkthrough `pack_dc_dungeon_the_drowned_city`, instance 2970.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Zul'Alai | 258905 | The Drowned City | approximate (no map) | - | 3 match; reference list not in AllTheThings: 1 |
| 2 | Var'Taka | 258924 | The Drowned City | approximate (no map) | same floor | 3 match |
| 3 | Captain Dreadrise | 260042 | The Drowned City | approximate (no map) | same floor | 3 match |
| 4 | Deathless Guardians | - | The Drowned City | approximate (no map) | same floor | no NPC ID (the pack keys loot by NPC) |
| 5 | Primeval Elemental | 263886 | Ataal'Byzal | approximate (no map) | The Drowned City > Ataal'Byzal (where: not in the data) | 2 match; reference list not in AllTheThings: 1 |
| 6 | Min'loth the Serpent | 260274 | The Drowned City | approximate (no map) | Ataal'Byzal > The Drowned City (where: not in the data) | 3 match |

Missing in the data:

- Zul'Alai: floor diagram only, no map position
- Var'Taka: floor diagram only, no map position
- Captain Dreadrise: floor diagram only, no map position
- Deathless Guardians: floor diagram only, no map position
- Deathless Guardians: no NPC ID, so its loot can't be listed
- Primeval Elemental: floor diagram only, no map position
- Primeval Elemental: where The Drowned City meets Ataal'Byzal isn't in the floor data
- Min'loth the Serpent: floor diagram only, no map position
- Min'loth the Serpent: where Ataal'Byzal meets The Drowned City isn't in the floor data

## The Shaper's Terrace

Walkthrough `pack_dc_dungeon_the_shaper_s_terrace`, instance 3001.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Titanosaur | 253201 | The Shaper's Terrace | approximate (no map) | - | 2 match |
| 2 | Ravasaur Hunters | - | The Shaper's Terrace | approximate (no map) | same floor | 3 match |
| 3 | Thunderhoof | 261812 | The Shaper's Terrace | approximate (no map) | same floor | 3 match |
| 4 | Venomridge | 261813 | The Shaper's Terrace | approximate (no map) | same floor | 2 match |
| 5 | Direhorn Matriarch | 262127 | The Shaper's Terrace | approximate (no map) | same floor | 3 match |
| 6 | Cinder | 261974 | The Shaper's Terrace | approximate (no map) | same floor | 2 match |
| 7 | King Op | 261993 | The Shaper's Terrace | approximate (no map) | same floor | 2 match |
| 8 | Snowtalon | 262297 | The Shaper's Terrace | approximate (no map) | same floor | 2 match |
| 9 | Bolt | 262081 | The Shaper's Terrace | approximate (no map) | same floor | 1 match |
| 10 | Vitrix | 272561 | The Shaper's Terrace | approximate (no map) | same floor | 5 match |
| 11 | Nanaya | 261809 | The Shaper's Terrace | approximate (no map) | same floor | 3 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Titanosaur: floor diagram only, no map position
- Ravasaur Hunters: floor diagram only, no map position
- Thunderhoof: floor diagram only, no map position
- Venomridge: floor diagram only, no map position
- Direhorn Matriarch: floor diagram only, no map position
- Cinder: floor diagram only, no map position
- King Op: floor diagram only, no map position
- Snowtalon: floor diagram only, no map position
- Bolt: floor diagram only, no map position
- Vitrix: floor diagram only, no map position
- Nanaya: floor diagram only, no map position

## The Hall of Thanes

Walkthrough `pack_dc_dungeon_hall_of_thanes`, instance 3065.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Faldrim Anvilmar | 261306 | The Hall of Thanes | approximate (no map) | - | 2 match |
| 2 | Magmatus | 261316 | The Hall of Thanes | approximate (no map) | same floor | 3 match |
| 3 | Plunder | 261311 | The Hall of Thanes | approximate (no map) | same floor | 3 match |
| 4 | Durgen Dirgehammer | 261319 | The Hall of Thanes | approximate (no map) | same floor | 3 match; reference list not in AllTheThings: 1 |

Missing in the data:

- Faldrim Anvilmar: floor diagram only, no map position
- Magmatus: floor diagram only, no map position
- Plunder: floor diagram only, no map position
- Durgen Dirgehammer: floor diagram only, no map position

## Onyxia's Lair

Walkthrough `endgame_raid_onyxia_s_lair`, instance 249.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Onyxia | 10184 | no floor data | - | - | 19 match (16 unconfirmed) |

Notes:

- Onyxia: 16 listed items are switched off (commented out) in AllTheThings, not confirmed for Forever: [17068, 17075, 17067, 16908, 16939, 16921, 16963, 16947, 16955, 16929, 16914, 16900, 18205, 17078, 18813, 17064]

Missing in the data:

- Onyxia: no spot in the floor data

## Molten Core

Walkthrough `endgame_raid_molten_core`, instance 409.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Lucifron | 12118 | no floor data | - | - | 18 match |
| 2 | Magmadar | 11982 | no floor data | - | missing | 24 match |
| 3 | Gehennas | 12259 | no floor data | - | missing | 17 match |
| 4 | Garr | 12057 | no floor data | - | missing | 25 match |
| 5 | Shazzrah | 12264 | no floor data | - | missing | 17 match |
| 6 | Baron Geddon | 12056 | no floor data | - | missing | 18 match |
| 7 | Golemagg the Incinerator | 11988 | no floor data | - | missing | 24 match |
| 8 | Sulfuron Harbinger | 12098 | no floor data | - | missing | 17 match |
| 9 | Majordomo Executus | 12018 | no floor data | - | missing | 12 match |
| 10 | Ragnaros | 11502 | no floor data | - | missing | 25 match |

Notes:

- AllTheThings has this whole file switched off (not confirmed for Forever); the loot is checked against it all the same.

Missing in the data:

- Lucifron: no spot in the floor data
- Magmadar: no spot in the floor data
- Gehennas: no spot in the floor data
- Garr: no spot in the floor data
- Shazzrah: no spot in the floor data
- Baron Geddon: no spot in the floor data
- Golemagg the Incinerator: no spot in the floor data
- Sulfuron Harbinger: no spot in the floor data
- Majordomo Executus: no spot in the floor data
- Ragnaros: no spot in the floor data

## Blackwing Lair

Walkthrough `endgame_raid_blackwing_lair`, instance 469.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Razorgore the Untamed | 12435 | no floor data | - | - | 15 match |
| 2 | Vaelastrasz the Corrupt | 13020 | no floor data | - | missing | 15 match |
| 3 | Broodlord Lashlayer | 12017 | no floor data | - | missing | 15 match |
| 4 | Firemaw | 11983 | no floor data | - | missing | 23 match |
| 5 | Ebonroc | 14601 | no floor data | - | missing | 21 match |
| 6 | Flamegor | 11981 | no floor data | - | missing | 21 match |
| 7 | Chromaggus | 14020 | no floor data | - | missing | 22 match |
| 8 | Nefarian | 11583 | no floor data | - | missing | 23 match |

Notes:

- AllTheThings has this whole file switched off (not confirmed for Forever); the loot is checked against it all the same.

Missing in the data:

- Razorgore the Untamed: no spot in the floor data
- Vaelastrasz the Corrupt: no spot in the floor data
- Broodlord Lashlayer: no spot in the floor data
- Firemaw: no spot in the floor data
- Ebonroc: no spot in the floor data
- Flamegor: no spot in the floor data
- Chromaggus: no spot in the floor data
- Nefarian: no spot in the floor data

## Zul'Gurub

Walkthrough `endgame_raid_zul_gurub`, instance 309.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | High Priestess Jeklik | 14517 | no floor data | - | - | 7 match |
| 2 | High Priest Venoxis | 14507 | no floor data | - | missing | 7 match |
| 3 | High Priestess Mar'li | 14510 | no floor data | - | missing | 6 match |
| 4 | Bloodlord Mandokir | 11382 | no floor data | - | missing | 14 match |
| 5 | Edge of Madness | 15082 | no floor data | - | missing | 12 match |
| 6 | High Priest Thekal | 14509 | no floor data | - | missing | 8 match |
| 7 | Gahz'ranka | 15114 | no floor data | - | missing | 5 match |
| 8 | High Priestess Arlokk | 14515 | no floor data | - | missing | 6 match |
| 9 | Jin'do the Hexxer | 11380 | no floor data | - | missing | 13 match |
| 10 | Hakkar the Soulflayer | 14834 | no floor data | - | missing | 15 match |

Notes:

- AllTheThings has this whole file switched off (not confirmed for Forever); the loot is checked against it all the same.

Missing in the data:

- High Priestess Jeklik: no spot in the floor data
- High Priest Venoxis: no spot in the floor data
- High Priestess Mar'li: no spot in the floor data
- Bloodlord Mandokir: no spot in the floor data
- Edge of Madness: no spot in the floor data
- High Priest Thekal: no spot in the floor data
- Gahz'ranka: no spot in the floor data
- High Priestess Arlokk: no spot in the floor data
- Jin'do the Hexxer: no spot in the floor data
- Hakkar the Soulflayer: no spot in the floor data

## Ruins of Ahn'Qiraj

Walkthrough `endgame_raid_ruins_of_ahn_qiraj`, instance 509.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Kurinnaxx | 15348 | no floor data | - | - | 7 match |
| 2 | General Rajaxx | 15341 | no floor data | - | missing | 9 match |
| 3 | Moam | 15340 | no floor data | - | missing | 14 match |
| 4 | Buru the Gorger | 15370 | no floor data | - | missing | 7 match |
| 5 | Ayamiss the Hunter | 15369 | no floor data | - | missing | 8 match |
| 6 | Ossirian the Unscarred | 15339 | no floor data | - | missing | 14 match |

Notes:

- AllTheThings has this whole file switched off (not confirmed for Forever); the loot is checked against it all the same.

Missing in the data:

- Kurinnaxx: no spot in the floor data
- General Rajaxx: no spot in the floor data
- Moam: no spot in the floor data
- Buru the Gorger: no spot in the floor data
- Ayamiss the Hunter: no spot in the floor data
- Ossirian the Unscarred: no spot in the floor data

## Temple of Ahn'Qiraj

Walkthrough `endgame_raid_temple_of_ahn_qiraj`, instance 531.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | The Prophet Skeram | 15263 | no floor data | - | - | 14 match |
| 2 | Silithid Royalty | 15511 | no floor data | - | missing | 19 match |
| 3 | Battleguard Sartura | 15516 | no floor data | - | missing | 13 match |
| 4 | Fankriss the Unyielding | 15510 | no floor data | - | missing | 13 match |
| 5 | Viscidus | 15299 | no floor data | - | missing | 9 match |
| 6 | Princess Huhuran | 15509 | no floor data | - | missing | 8 match |
| 7 | Twin Emperors | 15276 | no floor data | - | missing | 17 match |
| 8 | Ouro | 15517 | no floor data | - | missing | 8 match |
| 9 | C'Thun | 15727 | no floor data | - | missing | 17 match |

Notes:

- AllTheThings has this whole file switched off (not confirmed for Forever); the loot is checked against it all the same.

Missing in the data:

- The Prophet Skeram: no spot in the floor data
- Silithid Royalty: no spot in the floor data
- Battleguard Sartura: no spot in the floor data
- Fankriss the Unyielding: no spot in the floor data
- Viscidus: no spot in the floor data
- Princess Huhuran: no spot in the floor data
- Twin Emperors: no spot in the floor data
- Ouro: no spot in the floor data
- C'Thun: no spot in the floor data

## Naxxramas

Walkthrough `endgame_raid_naxxramas`, instance 533.

| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Anub'Rekhan | 15956 | no floor data | - | - | 5 match |
| 2 | Grand Widow Faerlina | 15953 | no floor data | - | missing | 5 match |
| 3 | Maexxna | 15952 | no floor data | - | missing | 8 match |
| 4 | Noth the Plaguebringer | 15954 | no floor data | - | missing | 7 match |
| 5 | Heigan the Unclean | 15936 | no floor data | - | missing | 5 match |
| 6 | Loatheb | 16011 | no floor data | - | missing | 8 match |
| 7 | Instructor Razuvious | 16061 | no floor data | - | missing | 6 match |
| 8 | Gothik the Harvester | 16060 | no floor data | - | missing | 5 match |
| 9 | The Four Horsemen | 16064 | no floor data | - | missing | 10 match |
| 10 | Patchwerk | 16028 | no floor data | - | missing | 5 match |
| 11 | Grobbulus | 15931 | no floor data | - | missing | 5 match |
| 12 | Gluth | 15932 | no floor data | - | missing | 5 match |
| 13 | Thaddius | 15928 | no floor data | - | missing | 8 match |
| 14 | Sapphiron | 15989 | no floor data | - | missing | 14 match |
| 15 | Kel'Thuzad | 15990 | no floor data | - | missing | 22 match |

Notes:

- AllTheThings has this whole file switched off (not confirmed for Forever); the loot is checked against it all the same.

Missing in the data:

- Anub'Rekhan: no spot in the floor data
- Grand Widow Faerlina: no spot in the floor data
- Maexxna: no spot in the floor data
- Noth the Plaguebringer: no spot in the floor data
- Heigan the Unclean: no spot in the floor data
- Loatheb: no spot in the floor data
- Instructor Razuvious: no spot in the floor data
- Gothik the Harvester: no spot in the floor data
- The Four Horsemen: no spot in the floor data
- Patchwerk: no spot in the floor data
- Grobbulus: no spot in the floor data
- Gluth: no spot in the floor data
- Thaddius: no spot in the floor data
- Sapphiron: no spot in the floor data
- Kel'Thuzad: no spot in the floor data
