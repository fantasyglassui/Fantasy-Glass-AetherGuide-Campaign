# Objective clusters: baseline against legal alternatives

Written by `tools/cluster_pass.py`. For each route file: the "split" hints the audit finds (two
objective steps a few map units apart with a walk away between), the moves applied because they save
walking and keep every order rule, and for every split left, the best alternative's saving (minutes,
the time model) and the rule it would break.

| Route file | Splits before | Moves applied | Minutes saved | Splits left |
| --- | ---: | ---: | ---: | ---: |
| AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Campaign/Horde_Campaign_12_60.lua | 6 | 0 | 0.00 | 6 |
| AetherGuide_Campaign_Speed/Speed_Alliance.lua | 5 | 0 | 0.00 | 5 |
| AetherGuide_Campaign_Speed/Speed_Horde.lua | 6 | 0 | 0.00 | 6 |
| AetherGuide_Campaign_Alt/Alt_Alliance.lua | 3 | 0 | 0.00 | 3 |
| AetherGuide_Campaign_Alt/Alt_Horde.lua | 6 | 0 | 0.00 | 6 |
| AetherGuide_Campaign_Hardcore/Hardcore_Alliance.lua | 6 | 1 | 1.52 | 5 |
| AetherGuide_Campaign_Hardcore/Hardcore_Horde.lua | 9 | 0 | 0.00 | 9 |
| AetherGuide_Campaign_Group/Group_Alliance.lua | 3 | 0 | 0.00 | 3 |
| AetherGuide_Campaign_Group/Group_Horde.lua | 6 | 10 | 19.35 | 8 |
| AetherGuide_Campaign_Duo/Duo_Alliance.lua | 7 | 6 | 10.83 | 5 |
| AetherGuide_Campaign_Duo/Duo_Horde.lua | 6 | 9 | 18.22 | 5 |
| AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Alliance.lua | 7 | 9 | 16.93 | 5 |
| AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Horde.lua | 8 | 5 | 10.35 | 9 |
| AetherGuide_Campaign_Healer/Healer_Alliance.lua | 5 | 6 | 10.83 | 3 |
| AetherGuide_Campaign_Healer/Healer_Horde.lua | 6 | 9 | 19.66 | 5 |
| AetherGuide_Campaign_Pvp/PvP_Alliance.lua | 9 | 6 | 10.83 | 7 |
| AetherGuide_Campaign_Pvp/PvP_Horde.lua | 6 | 9 | 19.66 | 5 |
| AetherGuide_Campaign_Quiet/Quiet_Alliance.lua | 9 | 6 | 10.83 | 7 |
| AetherGuide_Campaign_Quiet/Quiet_Horde.lua | 6 | 9 | 19.66 | 5 |
| AetherGuide_Campaign_Runs/Runs_Alliance.lua | 2 | 2 | 5.87 | 0 |
| AetherGuide_Campaign_Runs/Runs_Horde.lua | 1 | 2 | 2.34 | 0 |
| AetherGuide_Campaign_Nogrind/NoGrind_Alliance.lua | 6 | 7 | 11.89 | 3 |
| AetherGuide_Campaign_Nogrind/NoGrind_Horde.lua | 4 | 13 | 23.84 | 3 |
| AetherGuide_Campaign_Gather/Mining_Alliance.lua | 7 | 6 | 10.83 | 5 |
| AetherGuide_Campaign_Gather/Mining_Horde.lua | 6 | 9 | 19.66 | 5 |
| AetherGuide_Campaign_Gather/Herbalism_Alliance.lua | 7 | 6 | 10.83 | 5 |
| AetherGuide_Campaign_Gather/Herbalism_Horde.lua | 6 | 9 | 19.66 | 5 |

## AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua

- left in campaign_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in campaign_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in campaign_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in campaign_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in campaign_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Campaign/Horde_Campaign_12_60.lua

- left in campaign_horde_riverglades_37_42: COMPLETE 94480 and COMPLETE 95955: best alternative saves 0.00 min; your own route edit places this step: it stays where you put it
- left in campaign_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in campaign_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in campaign_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in campaign_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in campaign_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Speed/Speed_Alliance.lua

- left in speed_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in speed_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in speed_alliance_endgame_48_55: COMPLETE 7044 and COMPLETE 7028: best alternative saves 4.48 min; an objective would come before its quest's pickup (quest 7067)
- left in speed_alliance_endgame_48_55: COMPLETE 7046 and COMPLETE 7028: best alternative saves 4.35 min; an objective would come before its quest's pickup (quest 7067)
- left in speed_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Speed/Speed_Horde.lua

- left in speed_horde_riverglades_37_42: COMPLETE 94480 and COMPLETE 95955: best alternative saves 0.00 min; your own route edit places this step: it stays where you put it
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

- left in alt_horde_riverglades_37_42: COMPLETE 94480 and COMPLETE 95955: best alternative saves 0.00 min; your own route edit places this step: it stays where you put it
- left in alt_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in alt_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in alt_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in alt_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in alt_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Hardcore/Hardcore_Alliance.lua

- applied in hardcore_alliance_riverglades_37_42: moved COMPLETE 94617, saving 1.52 min
- left in hardcore_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in hardcore_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcore_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcore_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcore_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Hardcore/Hardcore_Horde.lua

- left in hardcore_horde_endgame_48_55: COMPLETE 7029 and COMPLETE 7044: best alternative saves 4.47 min; an objective would come before its quest's pickup (quest 7067)
- left in hardcore_horde_endgame_48_55: COMPLETE 7064 and COMPLETE 7044: best alternative saves 4.47 min; an objective would come before its quest's pickup (quest 7067)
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

- applied in group_horde_riverglades_37_42: moved COMPLETE 93788, saving 5.73 min
- applied in group_horde_riverglades_37_42: moved COMPLETE 95955, saving 0.46 min
- applied in group_horde_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in group_horde_riverglades_37_42: moved COMPLETE 95124, saving 2.23 min
- applied in group_horde_scarlet_42_48: moved COMPLETE 2987, TURNIN 2987, saving 1.34 min
- applied in group_horde_endgame_48_55: moved COMPLETE 3127, TURNIN 3127, saving 2.24 min
- applied in group_horde_endgame_48_55: moved COMPLETE 7029, TURNIN 7029, saving 0.71 min
- applied in group_horde_endgame_48_55: moved COMPLETE 7064, TURNIN 7064, saving 1.17 min
- applied in group_horde_finish_60: moved COMPLETE 5282, TURNIN 5282, saving 1.14 min
- applied in group_horde_finish_60: moved COMPLETE 93406, saving 0.83 min
- left in group_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in group_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in group_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in group_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in group_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in group_horde_finish_60: COMPLETE 5212 and COMPLETE 5282: best alternative saves 0.96 min; None
- left in group_horde_finish_60: COMPLETE 5243 and COMPLETE 5282: best alternative saves 0.96 min; None
- left in group_horde_finish_60: COMPLETE 5251 and COMPLETE 5282: best alternative saves 0.96 min; None

## AetherGuide_Campaign_Duo/Duo_Alliance.lua

- applied in duo_alliance_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in duo_alliance_riverglades_37_42: moved COMPLETE 95122, saving 4.59 min
- applied in duo_alliance_riverglades_37_42: moved COMPLETE 95124, saving 1.61 min
- applied in duo_alliance_endgame_48_55: moved COMPLETE 7041, TURNIN 7041, saving 0.14 min
- applied in duo_alliance_hyjal_55_60: moved COMPLETE 92449, TURNIN 92449, saving 0.91 min
- applied in duo_alliance_hyjal_55_60: moved ACCEPT 96674, COMPLETE 96674, TURNIN 96674, saving 0.08 min
- left in duo_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in duo_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in duo_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in duo_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in duo_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Duo/Duo_Horde.lua

- applied in duo_horde_riverglades_37_42: moved COMPLETE 93788, saving 5.73 min
- applied in duo_horde_riverglades_37_42: moved COMPLETE 95955, saving 0.46 min
- applied in duo_horde_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in duo_horde_riverglades_37_42: moved COMPLETE 95124, saving 2.23 min
- applied in duo_horde_scarlet_42_48: moved COMPLETE 2987, TURNIN 2987, saving 1.34 min
- applied in duo_horde_endgame_48_55: moved COMPLETE 3127, TURNIN 3127, saving 2.24 min
- applied in duo_horde_endgame_48_55: moved COMPLETE 7029, TURNIN 7029, saving 0.71 min
- applied in duo_horde_endgame_48_55: moved COMPLETE 7064, TURNIN 7064, saving 1.17 min
- applied in duo_horde_finish_60: moved COMPLETE 93406, saving 0.83 min
- left in duo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in duo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in duo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in duo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in duo_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Alliance.lua

- applied in hardcoreduo_alliance_riverglades_37_42: moved COMPLETE 94617, saving 0.68 min
- applied in hardcoreduo_alliance_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in hardcoreduo_alliance_riverglades_37_42: moved COMPLETE 95122, saving 4.59 min
- applied in hardcoreduo_alliance_riverglades_37_42: moved COMPLETE 95124, saving 1.61 min
- applied in hardcoreduo_alliance_endgame_48_55: moved COMPLETE 7041, TURNIN 7041, saving 0.14 min
- applied in hardcoreduo_alliance_endgame_48_55: moved COMPLETE 7041, TURNIN 7041, saving 5.09 min
- applied in hardcoreduo_alliance_endgame_48_55: moved ACCEPT 7044, COMPLETE 7044, TURNIN 7044, saving 0.32 min
- applied in hardcoreduo_alliance_hyjal_55_60: moved COMPLETE 92449, TURNIN 92449, saving 0.91 min
- applied in hardcoreduo_alliance_hyjal_55_60: moved ACCEPT 96674, COMPLETE 96674, TURNIN 96674, saving 0.08 min
- left in hardcoreduo_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in hardcoreduo_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Hardcoreduo/HardcoreDuo_Horde.lua

- applied in hardcoreduo_horde_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in hardcoreduo_horde_riverglades_37_42: moved COMPLETE 95124, saving 2.23 min
- applied in hardcoreduo_horde_scarlet_42_48: moved COMPLETE 2987, TURNIN 2987, saving 1.34 min
- applied in hardcoreduo_horde_endgame_48_55: moved COMPLETE 3127, TURNIN 3127, saving 2.24 min
- applied in hardcoreduo_horde_endgame_48_55: moved COMPLETE 7044, TURNIN 7044, saving 1.04 min
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 7029 and COMPLETE 7044: best alternative saves 4.47 min; an objective would come before its quest's pickup (quest 7067)
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 7064 and COMPLETE 7044: best alternative saves 4.47 min; an objective would come before its quest's pickup (quest 7067)
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 97198 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 92066 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in hardcoreduo_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Healer/Healer_Alliance.lua

- applied in healer_alliance_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in healer_alliance_riverglades_37_42: moved COMPLETE 95122, saving 4.59 min
- applied in healer_alliance_riverglades_37_42: moved COMPLETE 95124, saving 1.61 min
- applied in healer_alliance_endgame_48_55: moved COMPLETE 7041, TURNIN 7041, saving 0.14 min
- applied in healer_alliance_hyjal_55_60: moved COMPLETE 92449, TURNIN 92449, saving 0.91 min
- applied in healer_alliance_hyjal_55_60: moved ACCEPT 96674, COMPLETE 96674, TURNIN 96674, saving 0.08 min
- left in healer_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in healer_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in healer_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Healer/Healer_Horde.lua

- applied in healer_horde_riverglades_37_42: moved COMPLETE 93788, saving 5.73 min
- applied in healer_horde_riverglades_37_42: moved COMPLETE 95955, saving 0.46 min
- applied in healer_horde_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in healer_horde_riverglades_37_42: moved COMPLETE 95124, saving 2.23 min
- applied in healer_horde_scarlet_42_48: moved COMPLETE 2987, TURNIN 2987, saving 1.34 min
- applied in healer_horde_endgame_48_55: moved COMPLETE 3127, TURNIN 3127, saving 2.24 min
- applied in healer_horde_endgame_48_55: moved COMPLETE 7029, TURNIN 7029, saving 0.71 min
- applied in healer_horde_endgame_48_55: moved COMPLETE 7064, TURNIN 7064, saving 1.17 min
- applied in healer_horde_finish_60: moved COMPLETE 93406, saving 2.27 min
- left in healer_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in healer_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in healer_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in healer_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in healer_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Pvp/PvP_Alliance.lua

- applied in pvp_alliance_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in pvp_alliance_riverglades_37_42: moved COMPLETE 95122, saving 4.59 min
- applied in pvp_alliance_riverglades_37_42: moved COMPLETE 95124, saving 1.61 min
- applied in pvp_alliance_endgame_48_55: moved COMPLETE 7041, TURNIN 7041, saving 0.14 min
- applied in pvp_alliance_hyjal_55_60: moved COMPLETE 92449, TURNIN 92449, saving 0.91 min
- applied in pvp_alliance_hyjal_55_60: moved ACCEPT 96674, COMPLETE 96674, TURNIN 96674, saving 0.08 min
- left in pvp_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in pvp_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in pvp_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in pvp_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in pvp_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_alliance_endgame_48_55: COMPLETE 92066 and COMPLETE 92344: best alternative saves 48.00 min; an objective would come before its quest's pickup (quest 92344)
- left in pvp_alliance_endgame_48_55: COMPLETE 92069 and COMPLETE 92344: best alternative saves 48.00 min; an objective would come before its quest's pickup (quest 92344)

## AetherGuide_Campaign_Pvp/PvP_Horde.lua

- applied in pvp_horde_riverglades_37_42: moved COMPLETE 93788, saving 5.73 min
- applied in pvp_horde_riverglades_37_42: moved COMPLETE 95955, saving 0.46 min
- applied in pvp_horde_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in pvp_horde_riverglades_37_42: moved COMPLETE 95124, saving 2.23 min
- applied in pvp_horde_scarlet_42_48: moved COMPLETE 2987, TURNIN 2987, saving 1.34 min
- applied in pvp_horde_endgame_48_55: moved COMPLETE 3127, TURNIN 3127, saving 2.24 min
- applied in pvp_horde_endgame_48_55: moved COMPLETE 7029, TURNIN 7029, saving 0.71 min
- applied in pvp_horde_endgame_48_55: moved COMPLETE 7064, TURNIN 7064, saving 1.17 min
- applied in pvp_horde_finish_60: moved COMPLETE 93406, saving 2.27 min
- left in pvp_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in pvp_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Quiet/Quiet_Alliance.lua

- applied in quiet_alliance_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in quiet_alliance_riverglades_37_42: moved COMPLETE 95122, saving 4.59 min
- applied in quiet_alliance_riverglades_37_42: moved COMPLETE 95124, saving 1.61 min
- applied in quiet_alliance_endgame_48_55: moved COMPLETE 7041, TURNIN 7041, saving 0.14 min
- applied in quiet_alliance_hyjal_55_60: moved COMPLETE 92449, TURNIN 92449, saving 0.91 min
- applied in quiet_alliance_hyjal_55_60: moved ACCEPT 96674, COMPLETE 96674, TURNIN 96674, saving 0.08 min
- left in quiet_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in quiet_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in quiet_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in quiet_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in quiet_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_alliance_endgame_48_55: COMPLETE 92066 and COMPLETE 92344: best alternative saves 48.00 min; an objective would come before its quest's pickup (quest 92344)
- left in quiet_alliance_endgame_48_55: COMPLETE 92069 and COMPLETE 92344: best alternative saves 48.00 min; an objective would come before its quest's pickup (quest 92344)

## AetherGuide_Campaign_Quiet/Quiet_Horde.lua

- applied in quiet_horde_riverglades_37_42: moved COMPLETE 93788, saving 5.73 min
- applied in quiet_horde_riverglades_37_42: moved COMPLETE 95955, saving 0.46 min
- applied in quiet_horde_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in quiet_horde_riverglades_37_42: moved COMPLETE 95124, saving 2.23 min
- applied in quiet_horde_scarlet_42_48: moved COMPLETE 2987, TURNIN 2987, saving 1.34 min
- applied in quiet_horde_endgame_48_55: moved COMPLETE 3127, TURNIN 3127, saving 2.24 min
- applied in quiet_horde_endgame_48_55: moved COMPLETE 7029, TURNIN 7029, saving 0.71 min
- applied in quiet_horde_endgame_48_55: moved COMPLETE 7064, TURNIN 7064, saving 1.17 min
- applied in quiet_horde_finish_60: moved COMPLETE 93406, saving 2.27 min
- left in quiet_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in quiet_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Runs/Runs_Alliance.lua

- applied in runs_alliance_maraudon: moved COMPLETE 7067, TURNIN 7067, saving 1.56 min
- applied in runs_alliance_maraudon: moved COMPLETE 7028, COMPLETE 7065, COMPLETE 7070, saving 4.31 min

## AetherGuide_Campaign_Runs/Runs_Horde.lua

- applied in runs_horde_maraudon: moved COMPLETE 7029, TURNIN 7029, saving 0.83 min
- applied in runs_horde_maraudon: moved COMPLETE 7028, COMPLETE 7064, COMPLETE 7068, saving 1.52 min

## AetherGuide_Campaign_Nogrind/NoGrind_Alliance.lua

- applied in nogrind_alliance_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in nogrind_alliance_riverglades_37_42: moved COMPLETE 95122, saving 4.59 min
- applied in nogrind_alliance_riverglades_37_42: moved COMPLETE 95124, saving 1.61 min
- applied in nogrind_alliance_endgame_48_55: moved COMPLETE 7041, TURNIN 7041, saving 0.14 min
- applied in nogrind_alliance_hyjal_55_60: moved COMPLETE 92449, TURNIN 92449, saving 0.91 min
- applied in nogrind_alliance_hyjal_55_60: moved ACCEPT 96674, COMPLETE 96674, TURNIN 96674, saving 0.08 min
- applied in nogrind_alliance_finish_60: moved COMPLETE 5282, TURNIN 5282, saving 1.06 min
- left in nogrind_alliance_finish_60: COMPLETE 5212 and COMPLETE 5243: best alternative saves 0.05 min; every alternative walks as far or farther
- left in nogrind_alliance_finish_60: COMPLETE 5251 and COMPLETE 5243: best alternative saves 0.05 min; every alternative walks as far or farther
- left in nogrind_alliance_finish_60: COMPLETE 5848 and COMPLETE 5243: best alternative saves 0.05 min; every alternative walks as far or farther

## AetherGuide_Campaign_Nogrind/NoGrind_Horde.lua

- applied in nogrind_horde_riverglades_37_42: moved COMPLETE 93788, saving 5.73 min
- applied in nogrind_horde_riverglades_37_42: moved COMPLETE 95955, saving 0.46 min
- applied in nogrind_horde_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in nogrind_horde_riverglades_37_42: moved COMPLETE 95124, saving 2.23 min
- applied in nogrind_horde_scarlet_42_48: moved COMPLETE 209, saving 0.39 min
- applied in nogrind_horde_scarlet_42_48: moved TURNIN 2932, COMPLETE 209, saving 0.63 min
- applied in nogrind_horde_scarlet_42_48: moved COMPLETE 209, saving 0.54 min
- applied in nogrind_horde_scarlet_42_48: moved COMPLETE 2987, TURNIN 2987, saving 1.34 min
- applied in nogrind_horde_endgame_48_55: moved COMPLETE 3127, TURNIN 3127, saving 2.24 min
- applied in nogrind_horde_endgame_48_55: moved COMPLETE 7029, TURNIN 7029, saving 0.71 min
- applied in nogrind_horde_endgame_48_55: moved COMPLETE 7064, TURNIN 7064, saving 1.17 min
- applied in nogrind_horde_endgame_48_55: moved TURNIN 1445, COMPLETE 4146, saving 2.32 min
- applied in nogrind_horde_finish_60: moved COMPLETE 97490, TURNIN 97490, saving 2.59 min
- left in nogrind_horde_endgame_48_55: COMPLETE 97198 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther
- left in nogrind_horde_endgame_48_55: COMPLETE 92066 and COMPLETE 92069: best alternative saves 0.00 min; every alternative walks as far or farther
- left in nogrind_horde_finish_60: COMPLETE 93406 and COMPLETE 977: best alternative saves 0.84 min; a pickup would come before its prerequisite's hand-in (quest 93269)

## AetherGuide_Campaign_Gather/Mining_Alliance.lua

- applied in mining_alliance_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in mining_alliance_riverglades_37_42: moved COMPLETE 95122, saving 4.59 min
- applied in mining_alliance_riverglades_37_42: moved COMPLETE 95124, saving 1.61 min
- applied in mining_alliance_endgame_48_55: moved COMPLETE 7041, TURNIN 7041, saving 0.14 min
- applied in mining_alliance_hyjal_55_60: moved COMPLETE 92449, TURNIN 92449, saving 0.91 min
- applied in mining_alliance_hyjal_55_60: moved ACCEPT 96674, COMPLETE 96674, TURNIN 96674, saving 0.08 min
- left in mining_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in mining_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in mining_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in mining_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in mining_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Gather/Mining_Horde.lua

- applied in mining_horde_riverglades_37_42: moved COMPLETE 93788, saving 5.73 min
- applied in mining_horde_riverglades_37_42: moved COMPLETE 95955, saving 0.46 min
- applied in mining_horde_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in mining_horde_riverglades_37_42: moved COMPLETE 95124, saving 2.23 min
- applied in mining_horde_scarlet_42_48: moved COMPLETE 2987, TURNIN 2987, saving 1.34 min
- applied in mining_horde_endgame_48_55: moved COMPLETE 3127, TURNIN 3127, saving 2.24 min
- applied in mining_horde_endgame_48_55: moved COMPLETE 7029, TURNIN 7029, saving 0.71 min
- applied in mining_horde_endgame_48_55: moved COMPLETE 7064, TURNIN 7064, saving 1.17 min
- applied in mining_horde_finish_60: moved COMPLETE 93406, saving 2.27 min
- left in mining_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in mining_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in mining_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in mining_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in mining_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Gather/Herbalism_Alliance.lua

- applied in herbalism_alliance_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in herbalism_alliance_riverglades_37_42: moved COMPLETE 95122, saving 4.59 min
- applied in herbalism_alliance_riverglades_37_42: moved COMPLETE 95124, saving 1.61 min
- applied in herbalism_alliance_endgame_48_55: moved COMPLETE 7041, TURNIN 7041, saving 0.14 min
- applied in herbalism_alliance_hyjal_55_60: moved COMPLETE 92449, TURNIN 92449, saving 0.91 min
- applied in herbalism_alliance_hyjal_55_60: moved ACCEPT 96674, COMPLETE 96674, TURNIN 96674, saving 0.08 min
- left in herbalism_alliance_westfall_12_20: COMPLETE 958 and COMPLETE 953: best alternative saves 0.04 min; every alternative walks as far or farther
- left in herbalism_alliance_westfall_12_20: COMPLETE 963 and COMPLETE 953: best alternative saves 0.00 min; every alternative walks as far or farther
- left in herbalism_alliance_westfall_12_20: COMPLETE 96394 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in herbalism_alliance_westfall_12_20: COMPLETE 96403 and COMPLETE 96395: best alternative saves 0.00 min; every alternative walks as far or farther
- left in herbalism_alliance_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

## AetherGuide_Campaign_Gather/Herbalism_Horde.lua

- applied in herbalism_horde_riverglades_37_42: moved COMPLETE 93788, saving 5.73 min
- applied in herbalism_horde_riverglades_37_42: moved COMPLETE 95955, saving 0.46 min
- applied in herbalism_horde_riverglades_37_42: moved COMPLETE 95120, TURNIN 95120, saving 3.50 min
- applied in herbalism_horde_riverglades_37_42: moved COMPLETE 95124, saving 2.23 min
- applied in herbalism_horde_scarlet_42_48: moved COMPLETE 2987, TURNIN 2987, saving 1.34 min
- applied in herbalism_horde_endgame_48_55: moved COMPLETE 3127, TURNIN 3127, saving 2.24 min
- applied in herbalism_horde_endgame_48_55: moved COMPLETE 7029, TURNIN 7029, saving 0.71 min
- applied in herbalism_horde_endgame_48_55: moved COMPLETE 7064, TURNIN 7064, saving 1.17 min
- applied in herbalism_horde_finish_60: moved COMPLETE 93406, saving 2.27 min
- left in herbalism_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in herbalism_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in herbalism_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in herbalism_horde_endgame_48_55: COMPLETE 8410 and COMPLETE 8411: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in
- left in herbalism_horde_endgame_48_55: COMPLETE 8419 and COMPLETE 8420: best alternative saves 0.00 min; a class, race or reputation step: it stays where it was fitted in

