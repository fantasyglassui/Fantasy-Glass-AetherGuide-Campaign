# Editing the routes yourself

How to change a campaign route by hand (a note, a spot, the order of a few steps, a prerequisite) without the next generator run throwing it away, and how to check it before it ships. Written for 10.0 (10-806).

The route files in `AetherGuide_Campaign_*/` are written by the generators (`tools/generate.py`, `tools/packs/*.py`), and every generator run writes them from scratch. Your edits survive because they are kept as data, `tools/data/dev14_overlay.json` (the overlay), and put back on top of every run by `tools/route_overlay.py`. So you never keep an edit in a route file alone: you make it in a built module, and the tools turn it into an overlay entry.

## Where each kind of edit goes

| You want to change | Where it goes | How |
| --- | --- | --- |
| A note, a spot (x, y, map), `pre`, `minLevel`, a step field the engine reads, the order of steps, a guide's title | the overlay | edit a built module, then `derive` and `add` (below) |
| A value QuestieDB or AllTheThings says otherwise (an objective count, a giver who stands elsewhere) | the overlay **and** `tools/data/owner_confirmed.json` | as above, plus one entry per value (below) |
| A section name or a short title on a campaign guide | made by `tools/section_names.py` on every build | see "Section names and short titles" |
| A free starter route (Elwynn, Durotar, ...) | the engine repo's `AetherGuide_Starter/*.lua` | edit the file there and commit it there (below) |

## Before you start (once)

Turn on the hooks that refuse a commit or push with a merge-conflict marker in it:

    git config core.hooksPath tools/hooks

Do the same in the engine repo.

## The steps

1. **Build the current content** (the "old" folder):

        python3 tools/build_content.py --version v10.0.0-edit --out /tmp/old

   This writes `/tmp/old/AetherGuide_Content/`, the folder the game loads.

2. **Copy it and make your edits in the copy.** Edit the modules in `/tmp/new/AetherGuide_Content/Modules/` (one per route family, `AetherGuide_Campaign_Campaign.lua` and so on), or copy the folder into your game's `Interface/AddOns`, play it, change it there and copy it back. Change step lines in place; keep one step a line. Don't add or remove steps: `derive` only takes changes to existing steps, moves and changed lines outside the steps (a guide's title).

        cp -r /tmp/old /tmp/new
        # edit /tmp/new/AetherGuide_Content/Modules/AetherGuide_Campaign_Campaign.lua

3. **Turn the differences into edits:**

        python3 tools/route_overlay.py derive /tmp/old/AetherGuide_Content /tmp/new/AetherGuide_Content --out /tmp/edits.json

   It names each step by what it is, not by its line (`ACCEPT:q64/westfall#1`: the first pickup of quest 64 on the Westfall choice), records what the step held before (`was`) and what it holds now (`set`), and lists the families the edit is for (`in`). It ends with "every file reproduced" when the edits, put on the old build, give exactly your new one. Read `/tmp/edits.json` before going on: it should hold your edits and nothing else.

4. **Check the edits against the data.** A spot more than one map unit from where QuestieDB has the NPC, or an objective count other than the quest text's, fails `tools/verify.py` and the objective count pass. If you checked the value in the game, add it to `tools/data/owner_confirmed.json` (below). Otherwise fix the edit.

5. **Add them:**

        python3 tools/route_overlay.py add /tmp/edits.json

   This puts the edits into `tools/data/dev14_overlay.json` (an edit to a step the overlay already changes updates that edit and keeps the generator's value as `was`, so it still applies to a fresh generator run; a new move of a step replaces its old move), writes them into the route files, makes the guide sections again and checks that every route file is exactly what the generators plus the overlay give. It takes a few minutes. If an edit doesn't fit the route files (they changed since you built), nothing is added: build again from step 1.

6. **Run the checks:**

        bash tests/check.sh
        ENGINE=../Fantasy-Glass-AetherGuide QUESTIEDB=../QuestieDB bash tests/check.sh   # with the data checks

   The second line adds the checks against QuestieDB (`verify.py`, the guide audit) and the engine's own guide-format check (`tools/guide_format.lua`), which fails on a field the engine doesn't read or a value it can't use.

7. **Commit** the route files and `tools/data/dev14_overlay.json` (and `owner_confirmed.json` if you added to it) together, and say in the message what you changed and why.

## A worked example

Two edits to the Alliance campaign's Westfall chapter: Farmer Furlbrow's pickup a little to the west (the overlay already moved it from 60.0 to 59.8), and a clearer note for the pocket watch. Plus a section renamed, to show what happens to that.

In `/tmp/new/AetherGuide_Content/Modules/AetherGuide_Campaign_Campaign.lua`:

    { action = "ACCEPT", questId = 64, zoneMapId = 1436, x = 59.7, y = 19.4, choice = "westfall", ... }        (was x = 59.8)
    { action = "COMPLETE", questId = 64, ..., note = "The Forgotten Heirloom: the pocket watch is in the wardrobe upstairs in the Jansen Stead farmhouse." }
    { action = "TRAVEL", zoneMapId = 1433, ..., section = "Off to Redridge", note = ... }                       (was "Redridge Mountains")

`derive` says:

    left out (tools/section_names.py makes these): campaign_alliance_westfall_12_20: TRAVEL:m1433/westfall#1 section = Off to Redridge
    2 edits in 1 guides; every file reproduced (but the left-out section edits)

and `/tmp/edits.json` holds:

    {"guides": {"alliance_westfall_12_20": {"steps": [
      {"in": ["campaign"], "step": "ACCEPT:q64/westfall#1", "was": {"x": 59.8}, "set": {"x": 59.7}},
      {"in": ["campaign"], "step": "COMPLETE:q64/westfall#1",
       "was": {"note": "The Forgotten Heirloom: Collect Furlbrow's Pocket Watch from Furlbrow's Wardrobe."},
       "set": {"note": "The Forgotten Heirloom: the pocket watch is in the wardrobe upstairs in the Jansen Stead farmhouse."}}]}}}

`add` writes `AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua`, and the overlay's edit of that pickup splits in two: the other families keep 59.8, the campaign gets 59.7, and both still start from the generator's 60.0:

    {"in": ["alt", "duo", "group", "hardcore", "hardcoreduo", "healer", "herbalism", "mining", "pvp", "quiet", "speed"], "step": "ACCEPT:q64/westfall#1", "was": {"x": 60.0}, "set": {"x": 59.8}},
    {"in": ["campaign"], "step": "ACCEPT:q64/westfall#1", "was": {"x": 60.0}, "set": {"x": 59.7}},

and the note edit is added at the end of the chapter's list. `python3 tools/route_overlay.py --check` and `python3 tools/section_names.py --check` pass afterwards. The renamed section is not kept (next section).

To make the same edit in every family, edit the step in each family's module (or run `derive` once per family's build and `add` each).

## Section names and short titles

The places a campaign guide's sections are named after (`section = "Sentinel Hill"`), the chapter's description and its short title are made by `tools/section_names.py` on every build, from the guide's steps and the game's area data (`tools/data/section_names.json`). An edit to them in a module would be lost on the next build, so `derive` leaves those edits out and lists them.

- **Short title**: the first place in the chapter's title, plus the route kind ("Westfall campaign"). To change it, change the chapter's `title` in the module: that's an ordinary edit, kept by the overlay, and the short title follows.
- **Section names**: a section is named after the area most of its steps are in, from the area points in `tools/data/section_names.json`. A wrong name means a wrong or missing area point there: fix the point (`--refresh-places` reads them from the Explorer pack) and run `python3 tools/section_names.py`. Moving steps moves the sections with them.
- **Starter routes** are different: their section names are written by hand in the engine's files and kept (next section).

## The free starter routes

The engine repo's `AetherGuide_Starter/*.lua` are the one copy of the starter routes. Edit them there, in place, and commit them in the engine repo: notes, spots, section names (`section = "Goldshire"` on the first step of a section, at most 40 letters), anything on a step line. `tools/starter_routes.py` (and `tools/starter_zephras.py` for Zephras Isle) only plan which steps come in which order; when they run they keep every step line the engine's file already has exactly as it's written (`tools/starter_keep.py`), add only steps the plan has and the file doesn't, and keep steps you added. To see that nothing would change:

    python3 tools/starter_routes.py --questiedb ../QuestieDB --out ../Fantasy-Glass-AetherGuide --check

`tests/check.sh` runs it when ENGINE and QUESTIEDB are set. After changing which quests a starter route hands in, regenerate the campaign: it counts those quests as done.

## owner_confirmed.json

Where you checked a value in the game and QuestieDB or AllTheThings says otherwise, add one entry for it to `tools/data/owner_confirmed.json`, with what the reference data says:

    "positions": [
      {"questId": 5644, "action": "TURNIN", "zoneMapId": 1458, "x": 49.1, "y": 18.3,
       "npc": "Aelthalyste (4606)", "reference": "QuestieDB: 49.26, 17.12 (1.19 away)",
       "confirmed": "confirmed in game by the owner, Dec 2026"}
    ],
    "counts": [
      {"questId": 1168, "quest": "Army of the Black Dragon", "objective": "Firemane Scout", "count": 15,
       "reference": "QuestieDB objective text: kill 10 Firemane Scouts, ...",
       "confirmed": "confirmed in game by the owner, Dec 2026"}
    ]

`verify.py` accepts a listed position for exactly that step at exactly that spot (no wider tolerance), and the objective count pass writes a listed count in place of QuestieDB's. Every entry needs `reference` and a `confirmed` line that says "confirmed in game by the owner" (`python3 tools/owner_confirmed.py` lists them). Add one only for a value you checked in the game.

## When something goes wrong

- **`derive` says "steps added or removed"**: you added or removed a step. Put it back; to add a step, ask for a generator change instead.
- **`derive` says "NOT reproduced"**: an edit didn't come out the same when applied (two steps that look the same swapped places, say). Make the edit smaller and try again.
- **`add` lists problems and adds nothing**: the route files changed since your build. Build again and redo the edit there.
- **`tests/check.sh` says `OVERLAY: ... stale`**: a generator now writes something else where you made an edit (QuestieDB moved an NPC). Look at the step; build, edit and add again, or take the old edit out of the overlay.
- **`GUIDE FORMAT`**: a field the engine doesn't read (a typo: `zoneMapID`) or a value it can't use. Fix the module and add again. Data of your own goes in a field whose name starts with `x_`.
- **A merge-conflict marker**: the hooks and `tests/check.sh` refuse it. Resolve the conflict, then commit.
