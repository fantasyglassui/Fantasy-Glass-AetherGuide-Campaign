# Guide audit

832 guides, 134540 steps in 108 files.

| Kind | Found |
| --- | --- |
| name | 0 |
| objective | 0 |
| class | 0 |
| race | 0 |
| stray | 0 |
| orphan | 0 |
| level | 0 |
| zone | 0 |
| dupe | 0 |
| text | 0 |
| after | 0 |
| excl | 0 |
| reqlevel | 0 |
| vague | 0 |
| split | 137 |

Known, looked at by hand (tools/audit/known.json):
- objective 1654 (1 steps): The Test of Righteousness: Jordan's materials come from several zones; the step's note lists where each one is.
- orphan 2201 (1 steps): Find the Gems: handed in to Talvash in Ironforge, whose position QuestieDB doesn't have.
- orphan 94946 (1 steps): The Magical City of Dalaran: the last pickup on Zephras Isle, handed in on the Skyborne journey that follows.
- stray 109 (14 steps): Report to Gryan Stoutmantle: a breadcrumb some players pick up in Elwynn; the tracker passes over the turn-in when you don't have it.

## AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua
9 guides, 4088 steps, 6 findings.
- **split** (6)
  - campaign_alliance_westfall_12_20 #376: COMPLETE 958 and COMPLETE 953 (#390) are side by side, with a walk away between
  - campaign_alliance_westfall_12_20 #377: COMPLETE 963 and COMPLETE 953 (#390) are side by side, with a walk away between
  - campaign_alliance_westfall_12_20 #555: COMPLETE 96394 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - campaign_alliance_westfall_12_20 #556: COMPLETE 96403 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - campaign_alliance_stv_30_37 #464: COMPLETE 684 and COMPLETE 682 (#471) are side by side, with a walk away between
  - campaign_alliance_endgame_48_55 #594: COMPLETE 8419 and COMPLETE 8420 (#597) are side by side, with a walk away between

## AetherGuide_Campaign_Campaign/Horde_Campaign_12_60.lua
10 guides, 3998 steps, 5 findings.
- **split** (5)
  - campaign_horde_endgame_48_55 #699: COMPLETE 8410 and COMPLETE 8411 (#705) are side by side, with a walk away between
  - campaign_horde_endgame_48_55 #700: COMPLETE 8410 and COMPLETE 8411 (#707) are side by side, with a walk away between
  - campaign_horde_endgame_48_55 #701: COMPLETE 8410 and COMPLETE 8411 (#706) are side by side, with a walk away between
  - campaign_horde_endgame_48_55 #702: COMPLETE 8410 and COMPLETE 8411 (#705) are side by side, with a walk away between
  - campaign_horde_endgame_48_55 #713: COMPLETE 8419 and COMPLETE 8420 (#716) are side by side, with a walk away between

## AetherGuide_Campaign_Speed/Speed_Alliance.lua
9 guides, 3932 steps, 6 findings.
- **split** (6)
  - speed_alliance_westfall_12_20 #338: COMPLETE 958 and COMPLETE 953 (#352) are side by side, with a walk away between
  - speed_alliance_westfall_12_20 #339: COMPLETE 963 and COMPLETE 953 (#352) are side by side, with a walk away between
  - speed_alliance_westfall_12_20 #509: COMPLETE 96394 and COMPLETE 96395 (#521) are side by side, with a walk away between
  - speed_alliance_westfall_12_20 #510: COMPLETE 96403 and COMPLETE 96395 (#521) are side by side, with a walk away between
  - speed_alliance_stv_30_37 #437: COMPLETE 684 and COMPLETE 682 (#444) are side by side, with a walk away between
  - speed_alliance_endgame_48_55 #580: COMPLETE 8419 and COMPLETE 8420 (#583) are side by side, with a walk away between

## AetherGuide_Campaign_Speed/Speed_Horde.lua
9 guides, 3622 steps, 5 findings.
- **split** (5)
  - speed_horde_endgame_48_55 #681: COMPLETE 8410 and COMPLETE 8411 (#687) are side by side, with a walk away between
  - speed_horde_endgame_48_55 #682: COMPLETE 8410 and COMPLETE 8411 (#689) are side by side, with a walk away between
  - speed_horde_endgame_48_55 #683: COMPLETE 8410 and COMPLETE 8411 (#688) are side by side, with a walk away between
  - speed_horde_endgame_48_55 #684: COMPLETE 8410 and COMPLETE 8411 (#687) are side by side, with a walk away between
  - speed_horde_endgame_48_55 #695: COMPLETE 8419 and COMPLETE 8420 (#698) are side by side, with a walk away between

## AetherGuide_Campaign_Alt/Alt_Alliance.lua
9 guides, 4047 steps, 6 findings.
- **split** (6)
  - alt_alliance_westfall_12_20 #368: COMPLETE 958 and COMPLETE 953 (#382) are side by side, with a walk away between
  - alt_alliance_westfall_12_20 #369: COMPLETE 963 and COMPLETE 953 (#382) are side by side, with a walk away between
  - alt_alliance_westfall_12_20 #547: COMPLETE 96394 and COMPLETE 96395 (#559) are side by side, with a walk away between
  - alt_alliance_westfall_12_20 #548: COMPLETE 96403 and COMPLETE 96395 (#559) are side by side, with a walk away between
  - alt_alliance_stv_30_37 #461: COMPLETE 684 and COMPLETE 682 (#468) are side by side, with a walk away between
  - alt_alliance_endgame_48_55 #581: COMPLETE 8419 and COMPLETE 8420 (#584) are side by side, with a walk away between

## AetherGuide_Campaign_Alt/Alt_Horde.lua
9 guides, 3747 steps, 5 findings.
- **split** (5)
  - alt_horde_endgame_48_55 #688: COMPLETE 8410 and COMPLETE 8411 (#694) are side by side, with a walk away between
  - alt_horde_endgame_48_55 #689: COMPLETE 8410 and COMPLETE 8411 (#696) are side by side, with a walk away between
  - alt_horde_endgame_48_55 #690: COMPLETE 8410 and COMPLETE 8411 (#695) are side by side, with a walk away between
  - alt_horde_endgame_48_55 #691: COMPLETE 8410 and COMPLETE 8411 (#694) are side by side, with a walk away between
  - alt_horde_endgame_48_55 #702: COMPLETE 8419 and COMPLETE 8420 (#705) are side by side, with a walk away between

## AetherGuide_Campaign_Hardcore/Hardcore_Alliance.lua
9 guides, 3560 steps, 5 findings.
- **split** (5)
  - hardcore_alliance_westfall_12_20 #347: COMPLETE 958 and COMPLETE 953 (#357) are side by side, with a walk away between
  - hardcore_alliance_westfall_12_20 #348: COMPLETE 963 and COMPLETE 953 (#357) are side by side, with a walk away between
  - hardcore_alliance_westfall_12_20 #499: COMPLETE 96394 and COMPLETE 96395 (#508) are side by side, with a walk away between
  - hardcore_alliance_westfall_12_20 #500: COMPLETE 96403 and COMPLETE 96395 (#508) are side by side, with a walk away between
  - hardcore_alliance_endgame_48_55 #519: COMPLETE 8419 and COMPLETE 8420 (#522) are side by side, with a walk away between

## AetherGuide_Campaign_Hardcore/Hardcore_Horde.lua
10 guides, 3457 steps, 5 findings.
- **split** (5)
  - hardcore_horde_endgame_48_55 #570: COMPLETE 8410 and COMPLETE 8411 (#576) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #571: COMPLETE 8410 and COMPLETE 8411 (#578) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #572: COMPLETE 8410 and COMPLETE 8411 (#577) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #573: COMPLETE 8410 and COMPLETE 8411 (#576) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #584: COMPLETE 8419 and COMPLETE 8420 (#587) are side by side, with a walk away between

## AetherGuide_Campaign_Group/Group_Alliance.lua
9 guides, 4101 steps, 6 findings.
- **split** (6)
  - group_alliance_westfall_12_20 #379: COMPLETE 958 and COMPLETE 953 (#393) are side by side, with a walk away between
  - group_alliance_westfall_12_20 #380: COMPLETE 963 and COMPLETE 953 (#393) are side by side, with a walk away between
  - group_alliance_westfall_12_20 #558: COMPLETE 96394 and COMPLETE 96395 (#570) are side by side, with a walk away between
  - group_alliance_westfall_12_20 #559: COMPLETE 96403 and COMPLETE 96395 (#570) are side by side, with a walk away between
  - group_alliance_stv_30_37 #465: COMPLETE 684 and COMPLETE 682 (#474) are side by side, with a walk away between
  - group_alliance_endgame_48_55 #588: COMPLETE 8419 and COMPLETE 8420 (#591) are side by side, with a walk away between

## AetherGuide_Campaign_Group/Group_Horde.lua
10 guides, 4018 steps, 5 findings.
- **split** (5)
  - group_horde_endgame_48_55 #686: COMPLETE 8410 and COMPLETE 8411 (#692) are side by side, with a walk away between
  - group_horde_endgame_48_55 #687: COMPLETE 8410 and COMPLETE 8411 (#694) are side by side, with a walk away between
  - group_horde_endgame_48_55 #688: COMPLETE 8410 and COMPLETE 8411 (#693) are side by side, with a walk away between
  - group_horde_endgame_48_55 #689: COMPLETE 8410 and COMPLETE 8411 (#692) are side by side, with a walk away between
  - group_horde_endgame_48_55 #700: COMPLETE 8419 and COMPLETE 8420 (#703) are side by side, with a walk away between

## AetherGuide_Campaign_Duo/Duo_Alliance.lua
9 guides, 4090 steps, 6 findings.
- **split** (6)
  - duo_alliance_westfall_12_20 #376: COMPLETE 958 and COMPLETE 953 (#390) are side by side, with a walk away between
  - duo_alliance_westfall_12_20 #377: COMPLETE 963 and COMPLETE 953 (#390) are side by side, with a walk away between
  - duo_alliance_westfall_12_20 #555: COMPLETE 96394 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - duo_alliance_westfall_12_20 #556: COMPLETE 96403 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - duo_alliance_stv_30_37 #462: COMPLETE 684 and COMPLETE 682 (#471) are side by side, with a walk away between
  - duo_alliance_endgame_48_55 #584: COMPLETE 8419 and COMPLETE 8420 (#587) are side by side, with a walk away between

## AetherGuide_Campaign_Duo/Duo_Horde.lua
10 guides, 3998 steps, 5 findings.
- **split** (5)
  - duo_horde_endgame_48_55 #686: COMPLETE 8410 and COMPLETE 8411 (#692) are side by side, with a walk away between
  - duo_horde_endgame_48_55 #687: COMPLETE 8410 and COMPLETE 8411 (#694) are side by side, with a walk away between
  - duo_horde_endgame_48_55 #688: COMPLETE 8410 and COMPLETE 8411 (#693) are side by side, with a walk away between
  - duo_horde_endgame_48_55 #689: COMPLETE 8410 and COMPLETE 8411 (#692) are side by side, with a walk away between
  - duo_horde_endgame_48_55 #700: COMPLETE 8419 and COMPLETE 8420 (#703) are side by side, with a walk away between

## AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Alliance.lua
9 guides, 3648 steps, 5 findings.
- **split** (5)
  - hardcoreduo_alliance_westfall_12_20 #351: COMPLETE 958 and COMPLETE 953 (#361) are side by side, with a walk away between
  - hardcoreduo_alliance_westfall_12_20 #352: COMPLETE 963 and COMPLETE 953 (#361) are side by side, with a walk away between
  - hardcoreduo_alliance_westfall_12_20 #506: COMPLETE 96394 and COMPLETE 96395 (#515) are side by side, with a walk away between
  - hardcoreduo_alliance_westfall_12_20 #507: COMPLETE 96403 and COMPLETE 96395 (#515) are side by side, with a walk away between
  - hardcoreduo_alliance_endgame_48_55 #515: COMPLETE 8419 and COMPLETE 8420 (#518) are side by side, with a walk away between

## AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Horde.lua
10 guides, 3562 steps, 5 findings.
- **split** (5)
  - hardcoreduo_horde_endgame_48_55 #598: COMPLETE 8410 and COMPLETE 8411 (#604) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #599: COMPLETE 8410 and COMPLETE 8411 (#606) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #600: COMPLETE 8410 and COMPLETE 8411 (#605) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #601: COMPLETE 8410 and COMPLETE 8411 (#604) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #612: COMPLETE 8419 and COMPLETE 8420 (#615) are side by side, with a walk away between

## AetherGuide_Campaign_Healer/Healer_Alliance.lua
9 guides, 4089 steps, 6 findings.
- **split** (6)
  - healer_alliance_westfall_12_20 #376: COMPLETE 958 and COMPLETE 953 (#390) are side by side, with a walk away between
  - healer_alliance_westfall_12_20 #377: COMPLETE 963 and COMPLETE 953 (#390) are side by side, with a walk away between
  - healer_alliance_westfall_12_20 #555: COMPLETE 96394 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - healer_alliance_westfall_12_20 #556: COMPLETE 96403 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - healer_alliance_stv_30_37 #464: COMPLETE 684 and COMPLETE 682 (#471) are side by side, with a walk away between
  - healer_alliance_endgame_48_55 #596: COMPLETE 8419 and COMPLETE 8420 (#599) are side by side, with a walk away between

## AetherGuide_Campaign_Healer/Healer_Horde.lua
10 guides, 4004 steps, 5 findings.
- **split** (5)
  - healer_horde_endgame_48_55 #699: COMPLETE 8410 and COMPLETE 8411 (#705) are side by side, with a walk away between
  - healer_horde_endgame_48_55 #700: COMPLETE 8410 and COMPLETE 8411 (#707) are side by side, with a walk away between
  - healer_horde_endgame_48_55 #701: COMPLETE 8410 and COMPLETE 8411 (#706) are side by side, with a walk away between
  - healer_horde_endgame_48_55 #702: COMPLETE 8410 and COMPLETE 8411 (#705) are side by side, with a walk away between
  - healer_horde_endgame_48_55 #713: COMPLETE 8419 and COMPLETE 8420 (#716) are side by side, with a walk away between

## AetherGuide_Campaign_Pvp/PvP_Alliance.lua
9 guides, 4106 steps, 8 findings.
- **split** (8)
  - pvp_alliance_westfall_12_20 #376: COMPLETE 958 and COMPLETE 953 (#390) are side by side, with a walk away between
  - pvp_alliance_westfall_12_20 #377: COMPLETE 963 and COMPLETE 953 (#390) are side by side, with a walk away between
  - pvp_alliance_westfall_12_20 #555: COMPLETE 96394 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - pvp_alliance_westfall_12_20 #556: COMPLETE 96403 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - pvp_alliance_stv_30_37 #464: COMPLETE 684 and COMPLETE 682 (#471) are side by side, with a walk away between
  - pvp_alliance_endgame_48_55 #505: COMPLETE 8419 and COMPLETE 8420 (#508) are side by side, with a walk away between
  - pvp_alliance_endgame_48_55 #633: COMPLETE 92066 and COMPLETE 92344 (#651) are side by side, with a walk away between
  - pvp_alliance_endgame_48_55 #634: COMPLETE 92069 and COMPLETE 92344 (#651) are side by side, with a walk away between

## AetherGuide_Campaign_Pvp/PvP_Horde.lua
10 guides, 3998 steps, 5 findings.
- **split** (5)
  - pvp_horde_endgame_48_55 #699: COMPLETE 8410 and COMPLETE 8411 (#705) are side by side, with a walk away between
  - pvp_horde_endgame_48_55 #700: COMPLETE 8410 and COMPLETE 8411 (#707) are side by side, with a walk away between
  - pvp_horde_endgame_48_55 #701: COMPLETE 8410 and COMPLETE 8411 (#706) are side by side, with a walk away between
  - pvp_horde_endgame_48_55 #702: COMPLETE 8410 and COMPLETE 8411 (#705) are side by side, with a walk away between
  - pvp_horde_endgame_48_55 #713: COMPLETE 8419 and COMPLETE 8420 (#716) are side by side, with a walk away between

## AetherGuide_Campaign_Quiet/Quiet_Alliance.lua
9 guides, 4106 steps, 8 findings.
- **split** (8)
  - quiet_alliance_westfall_12_20 #376: COMPLETE 958 and COMPLETE 953 (#390) are side by side, with a walk away between
  - quiet_alliance_westfall_12_20 #377: COMPLETE 963 and COMPLETE 953 (#390) are side by side, with a walk away between
  - quiet_alliance_westfall_12_20 #555: COMPLETE 96394 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - quiet_alliance_westfall_12_20 #556: COMPLETE 96403 and COMPLETE 96395 (#567) are side by side, with a walk away between
  - quiet_alliance_stv_30_37 #464: COMPLETE 684 and COMPLETE 682 (#471) are side by side, with a walk away between
  - quiet_alliance_endgame_48_55 #505: COMPLETE 8419 and COMPLETE 8420 (#508) are side by side, with a walk away between
  - quiet_alliance_endgame_48_55 #633: COMPLETE 92066 and COMPLETE 92344 (#651) are side by side, with a walk away between
  - quiet_alliance_endgame_48_55 #634: COMPLETE 92069 and COMPLETE 92344 (#651) are side by side, with a walk away between

## AetherGuide_Campaign_Quiet/Quiet_Horde.lua
10 guides, 3998 steps, 5 findings.
- **split** (5)
  - quiet_horde_endgame_48_55 #699: COMPLETE 8410 and COMPLETE 8411 (#705) are side by side, with a walk away between
  - quiet_horde_endgame_48_55 #700: COMPLETE 8410 and COMPLETE 8411 (#707) are side by side, with a walk away between
  - quiet_horde_endgame_48_55 #701: COMPLETE 8410 and COMPLETE 8411 (#706) are side by side, with a walk away between
  - quiet_horde_endgame_48_55 #702: COMPLETE 8410 and COMPLETE 8411 (#705) are side by side, with a walk away between
  - quiet_horde_endgame_48_55 #713: COMPLETE 8419 and COMPLETE 8420 (#716) are side by side, with a walk away between

## AetherGuide_Campaign_Runs/Runs_Alliance.lua
17 guides, 447 steps, 0 findings.

## AetherGuide_Campaign_Runs/Runs_Horde.lua
16 guides, 285 steps, 2 findings.
- **split** (2)
  - runs_horde_ragefire_chasm #8: COMPLETE 5723 and COMPLETE 5725 (#14) are side by side, with a walk away between
  - runs_horde_ragefire_chasm #10: COMPLETE 5761 and COMPLETE 5725 (#14) are side by side, with a walk away between

## AetherGuide_Campaign_Nogrind/NoGrind_Alliance.lua
9 guides, 3368 steps, 0 findings.

## AetherGuide_Campaign_Nogrind/NoGrind_Horde.lua
10 guides, 3515 steps, 0 findings.

## AetherGuide_Campaign_Gather/Mining_Alliance.lua
9 guides, 4141 steps, 6 findings.
- **split** (6)
  - mining_alliance_westfall_12_20 #396: COMPLETE 958 and COMPLETE 953 (#410) are side by side, with a walk away between
  - mining_alliance_westfall_12_20 #397: COMPLETE 963 and COMPLETE 953 (#410) are side by side, with a walk away between
  - mining_alliance_westfall_12_20 #575: COMPLETE 96394 and COMPLETE 96395 (#587) are side by side, with a walk away between
  - mining_alliance_westfall_12_20 #576: COMPLETE 96403 and COMPLETE 96395 (#587) are side by side, with a walk away between
  - mining_alliance_stv_30_37 #481: COMPLETE 684 and COMPLETE 682 (#488) are side by side, with a walk away between
  - mining_alliance_endgame_48_55 #602: COMPLETE 8419 and COMPLETE 8420 (#605) are side by side, with a walk away between

## AetherGuide_Campaign_Gather/Mining_Horde.lua
10 guides, 4076 steps, 5 findings.
- **split** (5)
  - mining_horde_endgame_48_55 #707: COMPLETE 8410 and COMPLETE 8411 (#713) are side by side, with a walk away between
  - mining_horde_endgame_48_55 #708: COMPLETE 8410 and COMPLETE 8411 (#715) are side by side, with a walk away between
  - mining_horde_endgame_48_55 #709: COMPLETE 8410 and COMPLETE 8411 (#714) are side by side, with a walk away between
  - mining_horde_endgame_48_55 #710: COMPLETE 8410 and COMPLETE 8411 (#713) are side by side, with a walk away between
  - mining_horde_endgame_48_55 #721: COMPLETE 8419 and COMPLETE 8420 (#724) are side by side, with a walk away between

## AetherGuide_Campaign_Gather/Herbalism_Alliance.lua
9 guides, 4164 steps, 6 findings.
- **split** (6)
  - herbalism_alliance_westfall_12_20 #386: COMPLETE 958 and COMPLETE 953 (#400) are side by side, with a walk away between
  - herbalism_alliance_westfall_12_20 #387: COMPLETE 963 and COMPLETE 953 (#400) are side by side, with a walk away between
  - herbalism_alliance_westfall_12_20 #573: COMPLETE 96394 and COMPLETE 96395 (#585) are side by side, with a walk away between
  - herbalism_alliance_westfall_12_20 #574: COMPLETE 96403 and COMPLETE 96395 (#585) are side by side, with a walk away between
  - herbalism_alliance_stv_30_37 #481: COMPLETE 684 and COMPLETE 682 (#488) are side by side, with a walk away between
  - herbalism_alliance_endgame_48_55 #618: COMPLETE 8419 and COMPLETE 8420 (#621) are side by side, with a walk away between

## AetherGuide_Campaign_Gather/Herbalism_Horde.lua
10 guides, 4092 steps, 5 findings.
- **split** (5)
  - herbalism_horde_endgame_48_55 #723: COMPLETE 8410 and COMPLETE 8411 (#729) are side by side, with a walk away between
  - herbalism_horde_endgame_48_55 #724: COMPLETE 8410 and COMPLETE 8411 (#731) are side by side, with a walk away between
  - herbalism_horde_endgame_48_55 #725: COMPLETE 8410 and COMPLETE 8411 (#730) are side by side, with a walk away between
  - herbalism_horde_endgame_48_55 #726: COMPLETE 8410 and COMPLETE 8411 (#729) are side by side, with a walk away between
  - herbalism_horde_endgame_48_55 #737: COMPLETE 8419 and COMPLETE 8420 (#740) are side by side, with a walk away between

## packs/AetherGuide_Battlegrounds/Battlegrounds_Alliance.lua
15 guides, 1194 steps, 0 findings.

## packs/AetherGuide_Battlegrounds/Battlegrounds_Horde.lua
15 guides, 911 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/ClassEpic.lua
9 guides, 160 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/ClassEscapes.lua
16 guides, 139 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/ClassGrind.lua
18 guides, 450 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/ClassPets.lua
4 guides, 236 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/ClassServices.lua
6 guides, 24 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/ClassTrial.lua
16 guides, 404 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/ClassWeapons.lua
2 guides, 86 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Class_Druid.lua
2 guides, 220 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Class_Hunter.lua
2 guides, 166 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Class_Mage.lua
2 guides, 219 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Class_Paladin.lua
2 guides, 271 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Class_Priest.lua
2 guides, 196 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Class_Rogue.lua
2 guides, 230 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Class_Shaman.lua
2 guides, 216 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Class_Warlock.lua
2 guides, 394 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Class_Warrior.lua
2 guides, 255 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Dungeons.lua
19 guides, 584 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Dungeons_Forever.lua
9 guides, 129 steps, 0 findings.

## packs/AetherGuide_DungeonsAndClasses/Dungeons_Tribute.lua
1 guides, 10 steps, 0 findings.

## packs/AetherGuide_Endgame/Alliance_Endgame.lua
17 guides, 1141 steps, 0 findings.

## packs/AetherGuide_Endgame/Both_Endgame.lua
4 guides, 136 steps, 0 findings.

## packs/AetherGuide_Endgame/Horde_Endgame.lua
17 guides, 1130 steps, 0 findings.

## packs/AetherGuide_Endgame/Raids.lua
7 guides, 66 steps, 0 findings.

## packs/AetherGuide_Explorer/Completionist_Alliance.lua
35 guides, 3917 steps, 0 findings.

## packs/AetherGuide_Explorer/Completionist_Forever_Alliance.lua
3 guides, 780 steps, 0 findings.

## packs/AetherGuide_Explorer/Completionist_Forever_Horde.lua
3 guides, 686 steps, 0 findings.

## packs/AetherGuide_Explorer/Completionist_Horde.lua
29 guides, 3581 steps, 0 findings.

## packs/AetherGuide_Explorer/Explorer_Alliance.lua
5 guides, 630 steps, 0 findings.

## packs/AetherGuide_Explorer/Explorer_Horde.lua
5 guides, 630 steps, 0 findings.

## packs/AetherGuide_Explorer/ForeverSecrets_Alliance.lua
3 guides, 17 steps, 0 findings.

## packs/AetherGuide_Explorer/ForeverSecrets_Horde.lua
3 guides, 19 steps, 0 findings.

## packs/AetherGuide_Explorer/Lore_Alliance.lua
9 guides, 228 steps, 0 findings.

## packs/AetherGuide_Explorer/Lore_Horde.lua
7 guides, 155 steps, 0 findings.

## packs/AetherGuide_Explorer/Secret_Alliance.lua
4 guides, 650 steps, 0 findings.

## packs/AetherGuide_Explorer/Secret_Horde.lua
4 guides, 499 steps, 0 findings.

## packs/AetherGuide_Explorer/Secrets_Alliance.lua
1 guides, 19 steps, 0 findings.

## packs/AetherGuide_Explorer/Secrets_Horde.lua
1 guides, 19 steps, 0 findings.

## packs/AetherGuide_Explorer/Skyborne_Alliance.lua
2 guides, 21 steps, 0 findings.

## packs/AetherGuide_Explorer/Skyborne_Horde.lua
2 guides, 23 steps, 0 findings.

## packs/AetherGuide_ForeverExtras/CraftsmansWrits.lua
2 guides, 588 steps, 0 findings.

## packs/AetherGuide_ForeverExtras/LibraryBooks.lua
2 guides, 221 steps, 0 findings.

## packs/AetherGuide_ForeverExtras/WaylaidCrates.lua
12 guides, 96 steps, 0 findings.

## packs/AetherGuide_Gold/Gold_Alliance.lua
8 guides, 53 steps, 0 findings.

## packs/AetherGuide_Gold/Gold_Horde.lua
8 guides, 53 steps, 0 findings.

## packs/AetherGuide_Gold/Quests_Alliance.lua
2 guides, 123 steps, 0 findings.

## packs/AetherGuide_Gold/Quests_Horde.lua
2 guides, 107 steps, 0 findings.

## packs/AetherGuide_MountsPets/MountsPets_Alliance.lua
11 guides, 189 steps, 0 findings.

## packs/AetherGuide_MountsPets/MountsPets_Horde.lua
11 guides, 181 steps, 0 findings.

## packs/AetherGuide_Professions/CraftingStarter.lua
7 guides, 196 steps, 0 findings.

## packs/AetherGuide_Professions/EnchantingEngineering.lua
2 guides, 547 steps, 0 findings.

## packs/AetherGuide_Professions/EndgameCrafts.lua
4 guides, 406 steps, 0 findings.

## packs/AetherGuide_Professions/FishingContest.lua
1 guides, 19 steps, 0 findings.

## packs/AetherGuide_Professions/FishingCooking_Alliance.lua
2 guides, 151 steps, 0 findings.

## packs/AetherGuide_Professions/FishingCooking_Horde.lua
2 guides, 85 steps, 0 findings.

## packs/AetherGuide_Professions/GatheringRoutes.lua
26 guides, 306 steps, 0 findings.

## packs/AetherGuide_Professions/Lockpicking.lua
2 guides, 45 steps, 0 findings.

## packs/AetherGuide_Professions/Professions_Alliance.lua
4 guides, 200 steps, 0 findings.

## packs/AetherGuide_Professions/Professions_Horde.lua
4 guides, 200 steps, 0 findings.

## packs/AetherGuide_Professions/RecipeVendors.lua
14 guides, 481 steps, 0 findings.

## packs/AetherGuide_Professions/Specializations.lua
8 guides, 154 steps, 0 findings.

## packs/AetherGuide_Treasure/Bounties_Alliance.lua
9 guides, 717 steps, 0 findings.

## packs/AetherGuide_Treasure/Bounties_Horde.lua
10 guides, 725 steps, 0 findings.

## packs/AetherGuide_Treasure/Chests.lua
33 guides, 895 steps, 0 findings.

## packs/AetherGuide_Treasure/Treasure_Alliance.lua
5 guides, 430 steps, 0 findings.

## packs/AetherGuide_Treasure/Treasure_Horde.lua
5 guides, 432 steps, 0 findings.

## packs/AetherGuide_Treasure/Vendors_Alliance.lua
3 guides, 124 steps, 0 findings.

## packs/AetherGuide_Treasure/Vendors_Horde.lua
3 guides, 108 steps, 0 findings.

## packs/AetherGuide_WorldEvents/WorldEvents_Alliance.lua
16 guides, 857 steps, 0 findings.

## packs/AetherGuide_WorldEvents/WorldEvents_Horde.lua
17 guides, 900 steps, 0 findings.

## engine:Alliance_DunMorogh.lua
1 guides, 253 steps, 0 findings.

## engine:Alliance_Elwynn.lua
1 guides, 231 steps, 0 findings.

## engine:Alliance_Teldrassil.lua
1 guides, 214 steps, 0 findings.

## engine:GuideChecks.lua
0 guides, 0 steps, 0 findings.

## engine:Horde_Durotar.lua
1 guides, 232 steps, 0 findings.

## engine:Horde_Mulgore.lua
1 guides, 193 steps, 0 findings.

## engine:Horde_Tirisfal.lua
1 guides, 251 steps, 0 findings.

## engine:Journey_Skyborne.lua
2 guides, 44 steps, 0 findings.

## engine:Skyborne_ZephrasIsle.lua
2 guides, 435 steps, 1 findings.
- **split** (1)
  - starter_skyborne_zephras_horde_1_12 #160: COMPLETE 94896 and COMPLETE 94897 (#162) are side by side, with a walk away between

