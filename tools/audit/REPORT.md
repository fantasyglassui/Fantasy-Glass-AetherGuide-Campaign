# Guide audit

860 guides, 135484 steps in 110 files.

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
| split | 178 |

Known, looked at by hand (tools/audit/known.json):
- objective 1654 (1 steps): The Test of Righteousness: Jordan's materials come from several zones; the step's note lists where each one is.
- orphan 2201 (1 steps): Find the Gems: handed in to Talvash in Ironforge, whose position QuestieDB doesn't have.
- orphan 94946 (1 steps): The Magical City of Dalaran: the last pickup on Zephras Isle, handed in on the Skyborne journey that follows.
- stray 109 (14 steps): Report to Gryan Stoutmantle: a breadcrumb some players pick up in Elwynn; the tracker passes over the turn-in when you don't have it.

## AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua
9 guides, 4073 steps, 7 findings.
- **split** (7)
  - campaign_alliance_westfall_12_20 #373: COMPLETE 958 and COMPLETE 953 (#387) are side by side, with a walk away between
  - campaign_alliance_westfall_12_20 #374: COMPLETE 963 and COMPLETE 953 (#387) are side by side, with a walk away between
  - campaign_alliance_westfall_12_20 #552: COMPLETE 96394 and COMPLETE 96395 (#564) are side by side, with a walk away between
  - campaign_alliance_westfall_12_20 #553: COMPLETE 96403 and COMPLETE 96395 (#564) are side by side, with a walk away between
  - campaign_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - campaign_alliance_endgame_48_55 #38: COMPLETE 7041 and COMPLETE 7028 (#40) are side by side, with a walk away between
  - campaign_alliance_endgame_48_55 #594: COMPLETE 8419 and COMPLETE 8420 (#597) are side by side, with a walk away between

## AetherGuide_Campaign_Campaign/Horde_Campaign_12_60.lua
10 guides, 3968 steps, 6 findings.
- **split** (6)
  - campaign_horde_scarlet_42_48 #417: COMPLETE 2987 and COMPLETE 2975 (#427) are side by side, with a walk away between
  - campaign_horde_endgame_48_55 #694: COMPLETE 8410 and COMPLETE 8411 (#700) are side by side, with a walk away between
  - campaign_horde_endgame_48_55 #695: COMPLETE 8410 and COMPLETE 8411 (#702) are side by side, with a walk away between
  - campaign_horde_endgame_48_55 #696: COMPLETE 8410 and COMPLETE 8411 (#701) are side by side, with a walk away between
  - campaign_horde_endgame_48_55 #697: COMPLETE 8410 and COMPLETE 8411 (#700) are side by side, with a walk away between
  - campaign_horde_endgame_48_55 #708: COMPLETE 8419 and COMPLETE 8420 (#711) are side by side, with a walk away between

## AetherGuide_Campaign_Speed/Speed_Alliance.lua
9 guides, 3916 steps, 4 findings.
- **split** (4)
  - speed_alliance_westfall_12_20 #336: COMPLETE 958 and COMPLETE 953 (#350) are side by side, with a walk away between
  - speed_alliance_westfall_12_20 #337: COMPLETE 963 and COMPLETE 953 (#350) are side by side, with a walk away between
  - speed_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - speed_alliance_endgame_48_55 #579: COMPLETE 8419 and COMPLETE 8420 (#582) are side by side, with a walk away between

## AetherGuide_Campaign_Speed/Speed_Horde.lua
9 guides, 3593 steps, 7 findings.
- **split** (7)
  - speed_horde_scarlet_42_48 #393: COMPLETE 2987 and COMPLETE 2975 (#403) are side by side, with a walk away between
  - speed_horde_endgame_48_55 #675: COMPLETE 8410 and COMPLETE 8411 (#681) are side by side, with a walk away between
  - speed_horde_endgame_48_55 #676: COMPLETE 8410 and COMPLETE 8411 (#683) are side by side, with a walk away between
  - speed_horde_endgame_48_55 #677: COMPLETE 8410 and COMPLETE 8411 (#682) are side by side, with a walk away between
  - speed_horde_endgame_48_55 #678: COMPLETE 8410 and COMPLETE 8411 (#681) are side by side, with a walk away between
  - speed_horde_endgame_48_55 #689: COMPLETE 8419 and COMPLETE 8420 (#692) are side by side, with a walk away between
  - speed_horde_finish_60 #239: COMPLETE 93406 and COMPLETE 977 (#251) are side by side, with a walk away between

## AetherGuide_Campaign_Alt/Alt_Alliance.lua
9 guides, 4030 steps, 5 findings.
- **split** (5)
  - alt_alliance_westfall_12_20 #366: COMPLETE 958 and COMPLETE 953 (#380) are side by side, with a walk away between
  - alt_alliance_westfall_12_20 #367: COMPLETE 963 and COMPLETE 953 (#380) are side by side, with a walk away between
  - alt_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - alt_alliance_endgame_48_55 #38: COMPLETE 7041 and COMPLETE 7028 (#40) are side by side, with a walk away between
  - alt_alliance_endgame_48_55 #579: COMPLETE 8419 and COMPLETE 8420 (#582) are side by side, with a walk away between

## AetherGuide_Campaign_Alt/Alt_Horde.lua
9 guides, 3718 steps, 7 findings.
- **split** (7)
  - alt_horde_scarlet_42_48 #406: COMPLETE 2987 and COMPLETE 2975 (#416) are side by side, with a walk away between
  - alt_horde_endgame_48_55 #682: COMPLETE 8410 and COMPLETE 8411 (#688) are side by side, with a walk away between
  - alt_horde_endgame_48_55 #683: COMPLETE 8410 and COMPLETE 8411 (#690) are side by side, with a walk away between
  - alt_horde_endgame_48_55 #684: COMPLETE 8410 and COMPLETE 8411 (#689) are side by side, with a walk away between
  - alt_horde_endgame_48_55 #685: COMPLETE 8410 and COMPLETE 8411 (#688) are side by side, with a walk away between
  - alt_horde_endgame_48_55 #696: COMPLETE 8419 and COMPLETE 8420 (#699) are side by side, with a walk away between
  - alt_horde_finish_60 #253: COMPLETE 93406 and COMPLETE 977 (#268) are side by side, with a walk away between

## AetherGuide_Campaign_Hardcore/Hardcore_Alliance.lua
9 guides, 3559 steps, 8 findings.
- **split** (8)
  - hardcore_alliance_westfall_12_20 #347: COMPLETE 958 and COMPLETE 953 (#357) are side by side, with a walk away between
  - hardcore_alliance_westfall_12_20 #348: COMPLETE 963 and COMPLETE 953 (#357) are side by side, with a walk away between
  - hardcore_alliance_westfall_12_20 #499: COMPLETE 96394 and COMPLETE 96395 (#508) are side by side, with a walk away between
  - hardcore_alliance_westfall_12_20 #500: COMPLETE 96403 and COMPLETE 96395 (#508) are side by side, with a walk away between
  - hardcore_alliance_riverglades_37_42 #164: COMPLETE 95123 and COMPLETE 95122 (#167) are side by side, with a walk away between
  - hardcore_alliance_endgame_48_55 #39: COMPLETE 7041 and COMPLETE 7028 (#41) are side by side, with a walk away between
  - hardcore_alliance_endgame_48_55 #324: COMPLETE 1446 and COMPLETE 3528 (#346) are side by side, with a walk away between
  - hardcore_alliance_endgame_48_55 #518: COMPLETE 8419 and COMPLETE 8420 (#521) are side by side, with a walk away between

## AetherGuide_Campaign_Hardcore/Hardcore_Horde.lua
10 guides, 3457 steps, 8 findings.
- **split** (8)
  - hardcore_horde_scarlet_42_48 #344: COMPLETE 2987 and COMPLETE 2975 (#354) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #353: COMPLETE 97198 and COMPLETE 92069 (#367) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #354: COMPLETE 92066 and COMPLETE 92069 (#367) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #570: COMPLETE 8410 and COMPLETE 8411 (#576) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #571: COMPLETE 8410 and COMPLETE 8411 (#578) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #572: COMPLETE 8410 and COMPLETE 8411 (#577) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #573: COMPLETE 8410 and COMPLETE 8411 (#576) are side by side, with a walk away between
  - hardcore_horde_endgame_48_55 #584: COMPLETE 8419 and COMPLETE 8420 (#587) are side by side, with a walk away between

## AetherGuide_Campaign_Group/Group_Alliance.lua
9 guides, 4086 steps, 4 findings.
- **split** (4)
  - group_alliance_westfall_12_20 #376: COMPLETE 958 and COMPLETE 953 (#390) are side by side, with a walk away between
  - group_alliance_westfall_12_20 #377: COMPLETE 963 and COMPLETE 953 (#390) are side by side, with a walk away between
  - group_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - group_alliance_endgame_48_55 #586: COMPLETE 8419 and COMPLETE 8420 (#589) are side by side, with a walk away between

## AetherGuide_Campaign_Group/Group_Horde.lua
10 guides, 3987 steps, 6 findings.
- **split** (6)
  - group_horde_scarlet_42_48 #417: COMPLETE 2987 and COMPLETE 2975 (#427) are side by side, with a walk away between
  - group_horde_endgame_48_55 #681: COMPLETE 8410 and COMPLETE 8411 (#687) are side by side, with a walk away between
  - group_horde_endgame_48_55 #682: COMPLETE 8410 and COMPLETE 8411 (#689) are side by side, with a walk away between
  - group_horde_endgame_48_55 #683: COMPLETE 8410 and COMPLETE 8411 (#688) are side by side, with a walk away between
  - group_horde_endgame_48_55 #684: COMPLETE 8410 and COMPLETE 8411 (#687) are side by side, with a walk away between
  - group_horde_endgame_48_55 #695: COMPLETE 8419 and COMPLETE 8420 (#698) are side by side, with a walk away between

## AetherGuide_Campaign_Duo/Duo_Alliance.lua
9 guides, 4075 steps, 7 findings.
- **split** (7)
  - duo_alliance_westfall_12_20 #373: COMPLETE 958 and COMPLETE 953 (#387) are side by side, with a walk away between
  - duo_alliance_westfall_12_20 #374: COMPLETE 963 and COMPLETE 953 (#387) are side by side, with a walk away between
  - duo_alliance_westfall_12_20 #552: COMPLETE 96394 and COMPLETE 96395 (#564) are side by side, with a walk away between
  - duo_alliance_westfall_12_20 #553: COMPLETE 96403 and COMPLETE 96395 (#564) are side by side, with a walk away between
  - duo_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - duo_alliance_endgame_48_55 #38: COMPLETE 7041 and COMPLETE 7028 (#40) are side by side, with a walk away between
  - duo_alliance_endgame_48_55 #584: COMPLETE 8419 and COMPLETE 8420 (#587) are side by side, with a walk away between

## AetherGuide_Campaign_Duo/Duo_Horde.lua
10 guides, 3969 steps, 6 findings.
- **split** (6)
  - duo_horde_scarlet_42_48 #417: COMPLETE 2987 and COMPLETE 2975 (#427) are side by side, with a walk away between
  - duo_horde_endgame_48_55 #681: COMPLETE 8410 and COMPLETE 8411 (#687) are side by side, with a walk away between
  - duo_horde_endgame_48_55 #682: COMPLETE 8410 and COMPLETE 8411 (#689) are side by side, with a walk away between
  - duo_horde_endgame_48_55 #683: COMPLETE 8410 and COMPLETE 8411 (#688) are side by side, with a walk away between
  - duo_horde_endgame_48_55 #684: COMPLETE 8410 and COMPLETE 8411 (#687) are side by side, with a walk away between
  - duo_horde_endgame_48_55 #695: COMPLETE 8419 and COMPLETE 8420 (#698) are side by side, with a walk away between

## AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Alliance.lua
9 guides, 3648 steps, 7 findings.
- **split** (7)
  - hardcoreduo_alliance_westfall_12_20 #351: COMPLETE 958 and COMPLETE 953 (#361) are side by side, with a walk away between
  - hardcoreduo_alliance_westfall_12_20 #352: COMPLETE 963 and COMPLETE 953 (#361) are side by side, with a walk away between
  - hardcoreduo_alliance_westfall_12_20 #506: COMPLETE 96394 and COMPLETE 96395 (#515) are side by side, with a walk away between
  - hardcoreduo_alliance_westfall_12_20 #507: COMPLETE 96403 and COMPLETE 96395 (#515) are side by side, with a walk away between
  - hardcoreduo_alliance_riverglades_37_42 #164: COMPLETE 95123 and COMPLETE 95122 (#167) are side by side, with a walk away between
  - hardcoreduo_alliance_endgame_48_55 #39: COMPLETE 7041 and COMPLETE 7028 (#41) are side by side, with a walk away between
  - hardcoreduo_alliance_endgame_48_55 #515: COMPLETE 8419 and COMPLETE 8420 (#518) are side by side, with a walk away between

## AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Horde.lua
10 guides, 3562 steps, 8 findings.
- **split** (8)
  - hardcoreduo_horde_scarlet_42_48 #353: COMPLETE 2987 and COMPLETE 2975 (#363) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #372: COMPLETE 97198 and COMPLETE 92069 (#387) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #373: COMPLETE 92066 and COMPLETE 92069 (#387) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #598: COMPLETE 8410 and COMPLETE 8411 (#604) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #599: COMPLETE 8410 and COMPLETE 8411 (#606) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #600: COMPLETE 8410 and COMPLETE 8411 (#605) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #601: COMPLETE 8410 and COMPLETE 8411 (#604) are side by side, with a walk away between
  - hardcoreduo_horde_endgame_48_55 #612: COMPLETE 8419 and COMPLETE 8420 (#615) are side by side, with a walk away between

## AetherGuide_Campaign_Healer/Healer_Alliance.lua
9 guides, 4071 steps, 5 findings.
- **split** (5)
  - healer_alliance_westfall_12_20 #373: COMPLETE 958 and COMPLETE 953 (#387) are side by side, with a walk away between
  - healer_alliance_westfall_12_20 #374: COMPLETE 963 and COMPLETE 953 (#387) are side by side, with a walk away between
  - healer_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - healer_alliance_endgame_48_55 #38: COMPLETE 7041 and COMPLETE 7028 (#40) are side by side, with a walk away between
  - healer_alliance_endgame_48_55 #594: COMPLETE 8419 and COMPLETE 8420 (#597) are side by side, with a walk away between

## AetherGuide_Campaign_Healer/Healer_Horde.lua
10 guides, 3974 steps, 6 findings.
- **split** (6)
  - healer_horde_scarlet_42_48 #417: COMPLETE 2987 and COMPLETE 2975 (#427) are side by side, with a walk away between
  - healer_horde_endgame_48_55 #694: COMPLETE 8410 and COMPLETE 8411 (#700) are side by side, with a walk away between
  - healer_horde_endgame_48_55 #695: COMPLETE 8410 and COMPLETE 8411 (#702) are side by side, with a walk away between
  - healer_horde_endgame_48_55 #696: COMPLETE 8410 and COMPLETE 8411 (#701) are side by side, with a walk away between
  - healer_horde_endgame_48_55 #697: COMPLETE 8410 and COMPLETE 8411 (#700) are side by side, with a walk away between
  - healer_horde_endgame_48_55 #708: COMPLETE 8419 and COMPLETE 8420 (#711) are side by side, with a walk away between

## AetherGuide_Campaign_Pvp/PvP_Alliance.lua
9 guides, 4090 steps, 9 findings.
- **split** (9)
  - pvp_alliance_westfall_12_20 #373: COMPLETE 958 and COMPLETE 953 (#387) are side by side, with a walk away between
  - pvp_alliance_westfall_12_20 #374: COMPLETE 963 and COMPLETE 953 (#387) are side by side, with a walk away between
  - pvp_alliance_westfall_12_20 #552: COMPLETE 96394 and COMPLETE 96395 (#564) are side by side, with a walk away between
  - pvp_alliance_westfall_12_20 #553: COMPLETE 96403 and COMPLETE 96395 (#564) are side by side, with a walk away between
  - pvp_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - pvp_alliance_endgame_48_55 #374: COMPLETE 7041 and COMPLETE 7028 (#376) are side by side, with a walk away between
  - pvp_alliance_endgame_48_55 #502: COMPLETE 8419 and COMPLETE 8420 (#505) are side by side, with a walk away between
  - pvp_alliance_endgame_48_55 #630: COMPLETE 92066 and COMPLETE 92344 (#648) are side by side, with a walk away between
  - pvp_alliance_endgame_48_55 #631: COMPLETE 92069 and COMPLETE 92344 (#648) are side by side, with a walk away between

## AetherGuide_Campaign_Pvp/PvP_Horde.lua
10 guides, 3968 steps, 6 findings.
- **split** (6)
  - pvp_horde_scarlet_42_48 #417: COMPLETE 2987 and COMPLETE 2975 (#427) are side by side, with a walk away between
  - pvp_horde_endgame_48_55 #694: COMPLETE 8410 and COMPLETE 8411 (#700) are side by side, with a walk away between
  - pvp_horde_endgame_48_55 #695: COMPLETE 8410 and COMPLETE 8411 (#702) are side by side, with a walk away between
  - pvp_horde_endgame_48_55 #696: COMPLETE 8410 and COMPLETE 8411 (#701) are side by side, with a walk away between
  - pvp_horde_endgame_48_55 #697: COMPLETE 8410 and COMPLETE 8411 (#700) are side by side, with a walk away between
  - pvp_horde_endgame_48_55 #708: COMPLETE 8419 and COMPLETE 8420 (#711) are side by side, with a walk away between

## AetherGuide_Campaign_Quiet/Quiet_Alliance.lua
9 guides, 4090 steps, 9 findings.
- **split** (9)
  - quiet_alliance_westfall_12_20 #373: COMPLETE 958 and COMPLETE 953 (#387) are side by side, with a walk away between
  - quiet_alliance_westfall_12_20 #374: COMPLETE 963 and COMPLETE 953 (#387) are side by side, with a walk away between
  - quiet_alliance_westfall_12_20 #552: COMPLETE 96394 and COMPLETE 96395 (#564) are side by side, with a walk away between
  - quiet_alliance_westfall_12_20 #553: COMPLETE 96403 and COMPLETE 96395 (#564) are side by side, with a walk away between
  - quiet_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - quiet_alliance_endgame_48_55 #374: COMPLETE 7041 and COMPLETE 7028 (#376) are side by side, with a walk away between
  - quiet_alliance_endgame_48_55 #502: COMPLETE 8419 and COMPLETE 8420 (#505) are side by side, with a walk away between
  - quiet_alliance_endgame_48_55 #630: COMPLETE 92066 and COMPLETE 92344 (#648) are side by side, with a walk away between
  - quiet_alliance_endgame_48_55 #631: COMPLETE 92069 and COMPLETE 92344 (#648) are side by side, with a walk away between

## AetherGuide_Campaign_Quiet/Quiet_Horde.lua
10 guides, 3968 steps, 6 findings.
- **split** (6)
  - quiet_horde_scarlet_42_48 #417: COMPLETE 2987 and COMPLETE 2975 (#427) are side by side, with a walk away between
  - quiet_horde_endgame_48_55 #694: COMPLETE 8410 and COMPLETE 8411 (#700) are side by side, with a walk away between
  - quiet_horde_endgame_48_55 #695: COMPLETE 8410 and COMPLETE 8411 (#702) are side by side, with a walk away between
  - quiet_horde_endgame_48_55 #696: COMPLETE 8410 and COMPLETE 8411 (#701) are side by side, with a walk away between
  - quiet_horde_endgame_48_55 #697: COMPLETE 8410 and COMPLETE 8411 (#700) are side by side, with a walk away between
  - quiet_horde_endgame_48_55 #708: COMPLETE 8419 and COMPLETE 8420 (#711) are side by side, with a walk away between

## AetherGuide_Campaign_Runs/Runs_Alliance.lua
17 guides, 450 steps, 2 findings.
- **split** (2)
  - runs_alliance_maraudon #8: COMPLETE 7041 and COMPLETE 7067 (#10) are side by side, with a walk away between
  - runs_alliance_maraudon #10: COMPLETE 7067 and COMPLETE 7028 (#12) are side by side, with a walk away between

## AetherGuide_Campaign_Runs/Runs_Horde.lua
16 guides, 285 steps, 1 findings.
- **split** (1)
  - runs_horde_maraudon #8: COMPLETE 7067 and COMPLETE 7029 (#10) are side by side, with a walk away between

## AetherGuide_Campaign_Nogrind/NoGrind_Alliance.lua
9 guides, 3343 steps, 6 findings.
- **split** (6)
  - nogrind_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - nogrind_alliance_endgame_48_55 #26: COMPLETE 7041 and COMPLETE 7028 (#28) are side by side, with a walk away between
  - nogrind_alliance_finish_60 #144: COMPLETE 5212 and COMPLETE 5243 (#168) are side by side, with a walk away between
  - nogrind_alliance_finish_60 #145: COMPLETE 5251 and COMPLETE 5243 (#168) are side by side, with a walk away between
  - nogrind_alliance_finish_60 #146: COMPLETE 5848 and COMPLETE 5243 (#168) are side by side, with a walk away between
  - nogrind_alliance_finish_60 #153: COMPLETE 5282 and COMPLETE 5243 (#168) are side by side, with a walk away between

## AetherGuide_Campaign_Nogrind/NoGrind_Horde.lua
10 guides, 3477 steps, 4 findings.
- **split** (4)
  - nogrind_horde_scarlet_42_48 #406: COMPLETE 2987 and COMPLETE 2975 (#416) are side by side, with a walk away between
  - nogrind_horde_endgame_48_55 #409: COMPLETE 97198 and COMPLETE 92069 (#425) are side by side, with a walk away between
  - nogrind_horde_endgame_48_55 #410: COMPLETE 92066 and COMPLETE 92069 (#425) are side by side, with a walk away between
  - nogrind_horde_finish_60 #215: COMPLETE 93406 and COMPLETE 977 (#229) are side by side, with a walk away between

## AetherGuide_Campaign_Gather/Mining_Alliance.lua
9 guides, 4126 steps, 7 findings.
- **split** (7)
  - mining_alliance_westfall_12_20 #393: COMPLETE 958 and COMPLETE 953 (#407) are side by side, with a walk away between
  - mining_alliance_westfall_12_20 #394: COMPLETE 963 and COMPLETE 953 (#407) are side by side, with a walk away between
  - mining_alliance_westfall_12_20 #572: COMPLETE 96394 and COMPLETE 96395 (#584) are side by side, with a walk away between
  - mining_alliance_westfall_12_20 #573: COMPLETE 96403 and COMPLETE 96395 (#584) are side by side, with a walk away between
  - mining_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - mining_alliance_endgame_48_55 #38: COMPLETE 7041 and COMPLETE 7028 (#40) are side by side, with a walk away between
  - mining_alliance_endgame_48_55 #602: COMPLETE 8419 and COMPLETE 8420 (#605) are side by side, with a walk away between

## AetherGuide_Campaign_Gather/Mining_Horde.lua
10 guides, 4046 steps, 6 findings.
- **split** (6)
  - mining_horde_scarlet_42_48 #426: COMPLETE 2987 and COMPLETE 2975 (#436) are side by side, with a walk away between
  - mining_horde_endgame_48_55 #702: COMPLETE 8410 and COMPLETE 8411 (#708) are side by side, with a walk away between
  - mining_horde_endgame_48_55 #703: COMPLETE 8410 and COMPLETE 8411 (#710) are side by side, with a walk away between
  - mining_horde_endgame_48_55 #704: COMPLETE 8410 and COMPLETE 8411 (#709) are side by side, with a walk away between
  - mining_horde_endgame_48_55 #705: COMPLETE 8410 and COMPLETE 8411 (#708) are side by side, with a walk away between
  - mining_horde_endgame_48_55 #716: COMPLETE 8419 and COMPLETE 8420 (#719) are side by side, with a walk away between

## AetherGuide_Campaign_Gather/Herbalism_Alliance.lua
9 guides, 4149 steps, 7 findings.
- **split** (7)
  - herbalism_alliance_westfall_12_20 #383: COMPLETE 958 and COMPLETE 953 (#397) are side by side, with a walk away between
  - herbalism_alliance_westfall_12_20 #384: COMPLETE 963 and COMPLETE 953 (#397) are side by side, with a walk away between
  - herbalism_alliance_westfall_12_20 #570: COMPLETE 96394 and COMPLETE 96395 (#582) are side by side, with a walk away between
  - herbalism_alliance_westfall_12_20 #571: COMPLETE 96403 and COMPLETE 96395 (#582) are side by side, with a walk away between
  - herbalism_alliance_riverglades_37_42 #165: COMPLETE 95123 and COMPLETE 95122 (#168) are side by side, with a walk away between
  - herbalism_alliance_endgame_48_55 #38: COMPLETE 7041 and COMPLETE 7028 (#40) are side by side, with a walk away between
  - herbalism_alliance_endgame_48_55 #618: COMPLETE 8419 and COMPLETE 8420 (#621) are side by side, with a walk away between

## AetherGuide_Campaign_Gather/Herbalism_Horde.lua
10 guides, 4070 steps, 6 findings.
- **split** (6)
  - herbalism_horde_scarlet_42_48 #418: COMPLETE 2987 and COMPLETE 2975 (#428) are side by side, with a walk away between
  - herbalism_horde_endgame_48_55 #726: COMPLETE 8410 and COMPLETE 8411 (#732) are side by side, with a walk away between
  - herbalism_horde_endgame_48_55 #727: COMPLETE 8410 and COMPLETE 8411 (#734) are side by side, with a walk away between
  - herbalism_horde_endgame_48_55 #728: COMPLETE 8410 and COMPLETE 8411 (#733) are side by side, with a walk away between
  - herbalism_horde_endgame_48_55 #729: COMPLETE 8410 and COMPLETE 8411 (#732) are side by side, with a walk away between
  - herbalism_horde_endgame_48_55 #740: COMPLETE 8419 and COMPLETE 8420 (#743) are side by side, with a walk away between

## AetherGuide_Campaign_Dungeon/Alliance_Dungeon_Quests.lua
17 guides, 753 steps, 4 findings.
- **split** (4)
  - campaign_alliance_dungeon_zul_farrak #13: COMPLETE 2991 and COMPLETE 2768 (#19) are side by side, with a walk away between
  - campaign_alliance_dungeon_maraudon #4: COMPLETE 7041 and COMPLETE 7065 (#6) are side by side, with a walk away between
  - campaign_alliance_dungeon_maraudon #15: COMPLETE 7067 and COMPLETE 7028 (#20) are side by side, with a walk away between
  - campaign_alliance_dungeon_the_temple_of_atal_hakkar #6: COMPLETE 3528 and COMPLETE 1446 (#16) are side by side, with a walk away between

## AetherGuide_Campaign_Dungeon/Horde_Dungeon_Quests.lua
17 guides, 739 steps, 3 findings.
- **split** (3)
  - campaign_horde_dungeon_maraudon #10: COMPLETE 7029 and COMPLETE 7028 (#18) are side by side, with a walk away between
  - campaign_horde_dungeon_maraudon #14: COMPLETE 7067 and COMPLETE 7028 (#18) are side by side, with a walk away between
  - campaign_horde_dungeon_the_temple_of_atal_hakkar #10: COMPLETE 3528 and COMPLETE 1446 (#20) are side by side, with a walk away between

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
2 guides, 227 steps, 0 findings.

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
8 guides, 171 steps, 0 findings.

## packs/AetherGuide_MountsPets/MountsPets_Horde.lua
8 guides, 163 steps, 0 findings.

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

