"""Generate the 12-60 campaign route files.

Usage:
    python3 tools/generate.py --questiedb PATH/TO/QuestieDB --starter PATH/TO/AetherGuide_Starter

Writes Alliance_Campaign_12_60.lua and Horde_Campaign_12_60.lua at the repo
root, and prints a summary of each guide. Each guide continues from the
previous one: quests already turned in are skipped and the simulated level
carries over.
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_route as br  # noqa: E402
import questdata as qd  # noqa: E402

CITIES = {"Alliance": [1519, 1537, 1657], "Horde": [1637, 1638, 1497]}

# Zones are area IDs from QuestieDB (uiMapIdToAreaId). `visits` is an itinerary:
# (zone, highest quest level to start there on this visit), in play order.
ENDGAME = [(357, 48), (440, 49), (47, 50), (490, 53), (361, 54), (618, 56), (28, 57), (139, 58),
           (440, 60), (361, 60), (618, 60), (28, 60), (139, 60)]
GUIDES = {
    "Alliance": [
        dict(id="campaign_alliance_westfall_12_20", title="Westfall & Redridge (12-20)",
             areas=[40, 44], levels=(12, 20), extra=[12], carry_in=[109]),
        dict(id="campaign_alliance_duskwood_20_30", title="Duskwood, Wetlands & Ashenvale (20-30)",
             areas=[10, 11, 331], levels=(20, 30), extra=[44, 40, 12, 38, 148]),
        dict(id="campaign_alliance_stv_30_45", title="Desolace, Stranglethorn, Arathi & Dustwallow (30-45)",
             visits=[(405, 36), (33, 38), (45, 39), (15, 41), (33, 43), (3, 44), (8, 45), (33, 46)],
             levels=(30, 45), extra=[400, 267, 36, 11]),
        dict(id="campaign_alliance_endgame_45_60", title="Feralas to the Plaguelands (45-60)",
             visits=ENDGAME, levels=(45, 60), extra=[51, 46, 16, 4, 1377, 493]),
    ],
    "Horde": [
        dict(id="campaign_horde_barrens_12_20", title="The Barrens (12-20)",
             areas=[17], levels=(12, 20), extra=[14, 215]),
        dict(id="campaign_horde_silverpine_12_20", title="Silverpine Forest (12-20)",
             areas=[130], levels=(12, 20), extra=[85], branch=True),
        dict(id="campaign_horde_stonetalon_20_30", title="Barrens, Stonetalon, Hillsbrad & Ashenvale (20-30)",
             areas=[17, 406, 267, 331, 400], levels=(20, 30), extra=[130, 85]),
        dict(id="campaign_horde_stv_30_45", title="Needles, Desolace, Stranglethorn & Arathi (30-45)",
             visits=[(400, 34), (405, 36), (33, 38), (45, 39), (15, 41), (33, 43), (3, 44), (8, 45), (33, 46)],
             levels=(30, 45), extra=[17, 267, 36]),
        dict(id="campaign_horde_endgame_45_60", title="Feralas to the Plaguelands (45-60)",
             visits=ENDGAME, levels=(45, 60), extra=[51, 46, 16, 4, 1377, 493]),
    ],
}

AREA_NAMES = {3: "the Badlands", 8: "the Swamp of Sorrows", 40: "Westfall", 44: "Redridge Mountains", 10: "Duskwood", 11: "the Wetlands", 331: "Ashenvale",
              405: "Desolace", 33: "Stranglethorn Vale", 45: "the Arathi Highlands", 15: "Dustwallow Marsh",
              357: "Feralas", 440: "Tanaris", 47: "the Hinterlands", 490: "Un'Goro Crater", 361: "Felwood",
              618: "Winterspring", 28: "the Western Plaguelands", 139: "the Eastern Plaguelands",
              17: "The Barrens", 130: "Silverpine Forest", 406: "the Stonetalon Mountains",
              267: "Hillsbrad Foothills", 400: "Thousand Needles"}


def starter_turnins(starter_dir, faction):
    pattern = "Alliance_*.lua" if faction == "Alliance" else "Horde_*.lua"
    done = set()
    for f in pathlib.Path(starter_dir).glob(pattern):
        done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', f.read_text())}
    # Skyborne routes are shared by both factions' files.
    for f in pathlib.Path(starter_dir).glob("Skyborne_*.lua"):
        done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', f.read_text())}
    return done


def build_faction(db, faction, starter_dir):
    guides = GUIDES[faction]
    base_done = starter_turnins(starter_dir, faction)
    out, summary = [], []
    done, level = set(base_done), None
    class_done = set()
    branch_from = None
    for i, g in enumerate(guides):
        nxt = None
        for later in guides[i + 1:]:
            if not later.get("branch"):
                nxt = later["id"]
                break
        if g.get("branch"):
            start_done, start_level = set(base_done), g["levels"][0]
        else:
            start_done, start_level = done, level
        notes = {("TRAVEL", a): f"Head to {AREA_NAMES.get(a, 'the next zone')}."
                 for a in (g.get("areas") or [v[0] for v in g["visits"]])}
        areas = g.get("areas") or list(dict.fromkeys(a for a, _ in g["visits"]))
        p = br.Planner(db, faction, areas=areas, visits=g.get("visits"), level_range=g["levels"], done=start_done,
                       start_level=max(start_level or g["levels"][0], g["levels"][0]),
                       extra_areas=g.get("extra", []) + CITIES[faction],
                       carry_in=g.get("carry_in", []), include=g.get("carry_in", []), notes=notes)
        steps = p.plan()
        top = g["levels"][1]
        if p.level < top and steps:
            last = steps[-1]
            steps.append({"action": "GRIND", "zoneMapId": last["zoneMapId"], "x": last["x"], "y": last["y"],
                          "level": top, "note": f"Reach level {top} before the next part: kill monsters "
                                                f"near here, or run a dungeon at your level."})
            p.level = top
        # A branch (Silverpine) runs alongside its sibling, so it gets its own class quests.
        steps, added, class_skipped = br.insert_class_quests(
            db, faction, steps, g["levels"], start_done, set() if g.get("branch") else class_done)
        if not g.get("branch"):
            class_done |= added
        guide = {"id": g["id"], "title": g["title"], "category": "Complete Campaign (12-60)",
                 "faction": faction, "minLevel": g["levels"][0], "maxLevel": g["levels"][1],
                 "nextGuideId": nxt, "protected": True}
        out.append(br.to_lua(guide, steps))
        quests = {s["questId"] for s in steps if s.get("questId")}
        summary.append(f"{g['id']}: {len(steps)} steps, {len(quests)} quests ({len(added)} class), "
                       f"{sum(1 for s in steps if s['action'] == 'GRIND')} level-up stops, "
                       f"ends at level {p.level}")
        if not g.get("branch"):
            done, level = p.done_after, p.level
    header = (f"-- AetherGuide_Campaign/{faction}_Campaign_12_60.lua\n"
              "-- Generated by tools/generate.py from QuestieDB's Forever data. Edit the generator, not this file.\n"
              "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n")
    return header + "\n\n".join(out) + "\n", summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--starter", required=True)
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    for faction in ("Alliance", "Horde"):
        text, summary = build_faction(db, faction, args.starter)
        path = pathlib.Path(args.out) / f"{faction}_Campaign_12_60.lua"
        path.write_text(text)
        print(f"{faction}: wrote {path.name}")
        for line in summary:
            print("  " + line)


if __name__ == "__main__":
    main()
