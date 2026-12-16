# Objective clusters: baseline against legal alternatives

Written by `tools/cluster_pass.py`. For each route file: the "split" hints the audit finds (two
objective steps a few map units apart with a walk away between), the moves applied because they save
walking and keep every order rule, and for every split left, the best alternative's saving (minutes,
the time model) and the rule it would break.

| Route file | Splits before | Moves applied | Minutes saved | Splits left |
| --- | ---: | ---: | ---: | ---: |
| AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Campaign/Horde_Campaign_12_60.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Speed/Speed_Alliance.lua | 4 | 1 | 0.51 | 3 |
| AetherGuide_Campaign_Speed/Speed_Horde.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Alt/Alt_Alliance.lua | 3 | 0 | 0.00 | 3 |
| AetherGuide_Campaign_Alt/Alt_Horde.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Hardcore/Hardcore_Alliance.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Hardcore/Hardcore_Horde.lua | 7 | 1 | 0.84 | 7 |
| AetherGuide_Campaign_Group/Group_Alliance.lua | 3 | 0 | 0.00 | 3 |
| AetherGuide_Campaign_Group/Group_Horde.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Duo/Duo_Alliance.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Duo/Duo_Horde.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Alliance.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Horde.lua | 7 | 1 | 0.84 | 7 |
| AetherGuide_Campaign_Healer/Healer_Alliance.lua | 3 | 0 | 0.00 | 3 |
| AetherGuide_Campaign_Healer/Healer_Horde.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Pvp/PvP_Alliance.lua | 7 | 0 | 0.00 | 7 |
| AetherGuide_Campaign_Pvp/PvP_Horde.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Quiet/Quiet_Alliance.lua | 7 | 0 | 0.00 | 7 |
| AetherGuide_Campaign_Quiet/Quiet_Horde.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Runs/Runs_Alliance.lua | 0 | 0 | 0.00 | 0 |
| AetherGuide_Campaign_Runs/Runs_Horde.lua | 2 | 1 | 12.00 | 0 |
| AetherGuide_Campaign_Nogrind/NoGrind_Alliance.lua | 4 | 1 | 0.51 | 3 |
| AetherGuide_Campaign_Nogrind/NoGrind_Horde.lua | 2 | 0 | 0.00 | 2 |
| AetherGuide_Campaign_Gather/Mining_Alliance.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Gather/Mining_Horde.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Gather/Herbalism_Alliance.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Gather/Herbalism_Horde.lua | 5 | 0 | 0.00 | 5 |

## AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua

- left in campaign_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in campaign_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in campaign_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in campaign_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in campaign_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Campaign/Horde_Campaign_12_60.lua

- left in campaign_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in campaign_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in campaign_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in campaign_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in campaign_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Speed/Speed_Alliance.lua

- applied in speed_alliance_scarlet_42_48: moved COMPLETE 613, saving 0.51 min
- left in speed_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in speed_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in speed_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Speed/Speed_Horde.lua

- left in speed_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in speed_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in speed_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in speed_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in speed_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Alt/Alt_Alliance.lua

- left in alt_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in alt_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in alt_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Alt/Alt_Horde.lua

- left in alt_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in alt_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in alt_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in alt_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in alt_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Hardcore/Hardcore_Alliance.lua

- left in hardcore_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in hardcore_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcore_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcore_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcore_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Hardcore/Hardcore_Horde.lua

- applied in hardcore_horde_riverglades_37_42: moved COMPLETE 94975, TURNIN 94975, saving 0.84 min
- left in hardcore_horde_endgame_48_55: COMPLETE 97198 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcore_horde_endgame_48_55: COMPLETE 92066 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcore_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcore_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcore_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcore_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcore_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Group/Group_Alliance.lua

- left in group_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in group_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in group_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Group/Group_Horde.lua

- left in group_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in group_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in group_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in group_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in group_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Duo/Duo_Alliance.lua

- left in duo_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in duo_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in duo_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in duo_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in duo_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Duo/Duo_Horde.lua

- left in duo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in duo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in duo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in duo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in duo_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Alliance.lua

- left in hardcoreduo_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in hardcoreduo_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Horde.lua

- applied in hardcoreduo_horde_riverglades_37_42: moved COMPLETE 94975, TURNIN 94975, saving 0.84 min
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 97198 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 92066 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Healer/Healer_Alliance.lua

- left in healer_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in healer_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in healer_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Healer/Healer_Horde.lua

- left in healer_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in healer_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in healer_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in healer_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in healer_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Pvp/PvP_Alliance.lua

- left in pvp_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in pvp_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in pvp_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in pvp_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in pvp_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_alliance_endgame_48_55: COMPLETE 92066 and COMPLETE 92344: best alternative saves 48.00 min; an objective would come before its quest's pickup (quest 92344)
- left in pvp_alliance_endgame_48_55: COMPLETE 92069 and COMPLETE 92344: best alternative saves 48.00 min; an objective would come before its quest's pickup (quest 92344)

## AetherGuide_Campaign_Pvp/PvP_Horde.lua

- left in pvp_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Quiet/Quiet_Alliance.lua

- left in quiet_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in quiet_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in quiet_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in quiet_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in quiet_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_alliance_endgame_48_55: COMPLETE 92066 and COMPLETE 92344: best alternative saves 48.00 min; an objective would come before its quest's pickup (quest 92344)
- left in quiet_alliance_endgame_48_55: COMPLETE 92069 and COMPLETE 92344: best alternative saves 48.00 min; an objective would come before its quest's pickup (quest 92344)

## AetherGuide_Campaign_Quiet/Quiet_Horde.lua

- left in quiet_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Runs/Runs_Horde.lua

- applied in runs_horde_ragefire_chasm: moved COMPLETE 5725, saving 12.00 min

## AetherGuide_Campaign_Nogrind/NoGrind_Alliance.lua

- applied in nogrind_alliance_scarlet_42_48: moved COMPLETE 613, saving 0.51 min
- left in nogrind_alliance_finish_60: COMPLETE 5212 and COMPLETE 5243: best alternative saves 0.00 min; every alternative walks as far or farther
- left in nogrind_alliance_finish_60: COMPLETE 5251 and COMPLETE 5243: best alternative saves 0.00 min; every alternative walks as far or farther
- left in nogrind_alliance_finish_60: COMPLETE 5848 and COMPLETE 5243: best alternative saves 0.00 min; every alternative walks as far or farther

## AetherGuide_Campaign_Nogrind/NoGrind_Horde.lua

- left in nogrind_horde_endgame_48_55: COMPLETE 97198 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther
- left in nogrind_horde_endgame_48_55: COMPLETE 92066 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther

## AetherGuide_Campaign_Gather/Mining_Alliance.lua

- left in mining_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in mining_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in mining_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in mining_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in mining_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Gather/Mining_Horde.lua

- left in mining_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in mining_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in mining_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in mining_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in mining_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Gather/Herbalism_Alliance.lua

- left in herbalism_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in herbalism_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in herbalism_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in herbalism_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in herbalism_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Gather/Herbalism_Horde.lua

- left in herbalism_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in herbalism_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in herbalism_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in herbalism_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in herbalism_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## DEV14.132 (after the owner's Riverglades order)

The owner's DEV14.132 order for the Horde Riverglades part (tools/data/dev14_overlay.json) left the Krol'dok Stronghold objectives apart again. `tools/cluster_pass.py` applied 3 moves in campaign_horde_riverglades_37_42 and the same part of every Horde route built from it (speed, alt, group, duo, healer, pvp, quiet, nogrind, mining, herbalism; the hardcore routes leave Krol'dok out): COMPLETE and TURNIN 94975 (A Token of Vengeance) and COMPLETE and TURNIN 94968 (Eye of Mugg) next to the other Krol'dok objectives, saving 2.18 min per route. The moves are kept in the overlay (marked `"by": "tools/cluster_pass.py"`), so the overlay and this pass agree. The splits left are as above (5 per Horde route, 2 in no-grind Horde).
