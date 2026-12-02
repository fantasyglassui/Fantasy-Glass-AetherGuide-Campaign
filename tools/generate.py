"""Generate the 12-60 campaign route files.

Usage:
    python3 tools/generate.py --questiedb PATH/TO/QuestieDB --starter PATH/TO/AetherGuide_Starter

Writes Alliance_Campaign_12_60.lua and Horde_Campaign_12_60.lua at the repo
root, and prints a summary of each guide. Each guide continues from the
previous one: quests already turned in are skipped and the simulated level
carries over.
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import att_dungeons  # noqa: E402
import build_new_zones as bnz  # noqa: E402
import build_route as br  # noqa: E402
import questdata as qd  # noqa: E402

CITIES = {"Alliance": [1519, 1537, 1657], "Horde": [1637, 1638, 1497]}

# Zones are area IDs from QuestieDB (uiMapIdToAreaId). `visits` is an itinerary:
# (zone, highest quest level to start there on this visit), in play order.
# Guides with `new_zone` route one of Forever's new zones from AllTheThings'
# data (tools/data/new_zones.json); see build_new_zones.py.
#
# Level placement follows the Forever dungeon and zone ranges published by
# Mobalytics, Icy Veins and Warcraft Tavern: Gnomeregan 29-38, Scarlet
# Monastery 30-46, Uldaman 41-51, Maraudon 46-55, Sunken Temple 50-60, Dire
# Maul 54+; Riverglades about 35-45; Mount Hyjal from 54 (AllTheThings).
ENDGAME_PART1 = [(357, 50), (405, 51), (440, 51), (47, 53), (490, 54), (361, 55), (8, 55), (618, 56)]
FINISH = [(28, 60), (139, 60), (361, 60), (618, 60), (440, 60), (357, 60)]
FINISH_EXTRA = [51, 46, 16, 4, 1377, 493, 8]
# Forever's new dungeons (AllTheThings' data, see att_dungeons.py) go in the part
# of the route at their level, listed per guide as `dungeons`; `include` forces
# QuestieDB quests in (the Shadowforge Key chain, whose giver has no position).
SHADOWFORGE_KEY = [3801, 3802]
GUIDES = {
    "Alliance": [
        dict(id="campaign_alliance_westfall_12_20", title="Westfall & Redridge (12-20)",
             areas=[40, 44], levels=(12, 20), extra=[12], carry_in=[109], dungeons=["The Hall of Thanes"]),
        dict(id="campaign_alliance_duskwood_20_30", title="Duskwood, Wetlands & Ashenvale (20-30)",
             areas=[10, 11, 331], levels=(20, 30), extra=[44, 40, 12, 38, 148],
             dungeons=["Excavation Site: Wetlands"]),
        dict(id="campaign_alliance_stv_30_37", title="Gnomeregan, Desolace, Stranglethorn & Arathi (30-37)",
             visits=[(1, 34), (405, 36), (33, 38), (45, 39)],
             levels=(30, 37), extra=[400, 267, 36, 11, 38], dungeon_only=[130],
             dungeons=["City of Dalaran", "The Drowned City"]),
        dict(id="campaign_alliance_riverglades_37_42", title="The Riverglades (37-42)",
             new_zone="Riverglades", levels=(37, 42), dungeons=["Krol'dok Stronghold"],
             entry="Ride north through Redridge and take the new fork east before the Burning Steppes "
                   "into the Riverglades."),
        dict(id="campaign_alliance_scarlet_42_48", title="Scarlet Monastery, Badlands, Stranglethorn & Dustwallow (42-48)",
             visits=[(85, 45), (3, 47), (8, 47), (33, 47), (15, 48)],
             levels=(42, 48), class_levels=(37, 48), extra=[267, 130, 36, 45, 38, 400]),
        dict(id="campaign_alliance_shendralas_48", title="Shen'dralas (48)",
             new_zone="Shen'dralas", levels=(48, 49),
             entry="Ride to southern Desolace and take the Valley of Bones south into Shen'dralas."),
        dict(id="campaign_alliance_endgame_48_55", title="Feralas, Maraudon, Tanaris, Sunken Temple & Winterspring (48-55)",
             visits=ENDGAME_PART1, levels=(48, 55), extra=[51, 46, 16, 4], dungeon_only=[15, 36],
             dungeons=["Alcaz Prison", "Blackmaw Hold"], include=SHADOWFORGE_KEY),
        dict(id="campaign_alliance_hyjal_55_60", title="Mount Hyjal (55-60)",
             new_zone="Mount Hyjal", levels=(55, 60),
             entry="From Winterspring, go through Darkwhisper Gorge up to Mount Hyjal."),
        dict(id="campaign_alliance_finish_60", title="Plaguelands, Dire Maul & Silithus (60)",
             visits=FINISH, levels=(55, 60), extra=FINISH_EXTRA, dungeon_only=[490],
             dungeons=["The Shaper's Terrace", "Blackmaw Hold"]),
    ],
    "Horde": [
        dict(id="campaign_horde_barrens_12_20", title="The Barrens (12-20)",
             areas=[17], levels=(12, 20), extra=[14, 215]),
        dict(id="campaign_horde_silverpine_12_20", title="Silverpine Forest (12-20)",
             areas=[130], levels=(12, 20), extra=[85], branch=True, dungeons=["Ruins of Lordaeron"]),
        dict(id="campaign_horde_stonetalon_20_30", title="Barrens, Stonetalon, Hillsbrad & Ashenvale (20-30)",
             areas=[17, 406, 267, 331, 400], levels=(20, 30), extra=[130, 85], dungeon_only=[36]),
        dict(id="campaign_horde_stv_30_37", title="Needles, Stonetalon, Desolace, Stranglethorn, Arathi & Gnomeregan (30-37)",
             visits=[(400, 34), (406, 35), (405, 36), (33, 38), (45, 39), (1, 37)],
             levels=(30, 37), extra=[17, 267, 36, 11, 331], dungeon_only=[130],
             dungeons=["City of Dalaran", "The Drowned City", "Excavation Site: Wetlands"]),
        dict(id="campaign_horde_riverglades_37_42", title="The Riverglades (37-42)",
             new_zone="Riverglades", levels=(37, 42), dungeons=["Krol'dok Stronghold"],
             entry="Take the new road east off northern Redridge, or the ship from Tanaris to Powderfuse "
                   "Port, into the Riverglades."),
        dict(id="campaign_horde_scarlet_42_48", title="Scarlet Monastery, Badlands, Swamp, Stranglethorn & Dustwallow (42-48)",
             visits=[(85, 45), (3, 47), (8, 47), (33, 47), (15, 48)],
             levels=(42, 48), class_levels=(37, 48), extra=[267, 130, 36, 45, 17, 400]),
        dict(id="campaign_horde_shendralas_48", title="Shen'dralas (48)",
             new_zone="Shen'dralas", levels=(48, 49),
             entry="Ride to southern Desolace and take the Valley of Bones south into Shen'dralas."),
        dict(id="campaign_horde_endgame_48_55", title="Feralas, Maraudon, Tanaris, Sunken Temple & Winterspring (48-55)",
             visits=ENDGAME_PART1, levels=(48, 55), extra=[51, 46, 16, 4], dungeon_only=[15, 215],
             dungeons=["Alcaz Prison", "Blackmaw Hold"], include=SHADOWFORGE_KEY),
        dict(id="campaign_horde_hyjal_55_60", title="Mount Hyjal (55-60)",
             new_zone="Mount Hyjal", levels=(55, 60),
             entry="From Winterspring, go through Darkwhisper Gorge up to Mount Hyjal."),
        dict(id="campaign_horde_finish_60", title="Plaguelands, Dire Maul & Silithus (60)",
             visits=FINISH, levels=(55, 60), extra=FINISH_EXTRA, dungeon_only=[490, 215],
             dungeons=["The Shaper's Terrace", "Blackmaw Hold"]),
    ],
}

AREA_NAMES = {1: "Dun Morogh, for Gnomeregan", 85: "Tirisfal Glades, for the Scarlet Monastery", 3: "the Badlands", 8: "the Swamp of Sorrows", 40: "Westfall", 44: "Redridge Mountains", 10: "Duskwood", 11: "the Wetlands", 331: "Ashenvale",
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


def add_requirements(db, faction, steps, new_zone_quests):
    """Write each pickup's requirements on its ACCEPT step, so the add-on can tell
    a quest you can still get from one you can't: pre (prerequisites) with preNeed
    (how many; 1 = any one), excl (quests that close it off) and minLevel."""
    for s in steps:
        if s.get("action") != "ACCEPT" or not s.get("questId"):
            continue
        qid = s["questId"]
        nz = new_zone_quests.get(qid)
        if nz is not None:
            pre = [p for p in (nz.get("pre") or []) if isinstance(p, int)]
            if pre:
                s["pre"] = pre
                s["preNeed"] = nz.get("preNeeded") or len(pre)
            if (nz.get("minLevel") or 0) > 1:
                s["minLevel"] = nz["minLevel"]
            continue
        q = db.quest(qid)
        if not q:
            continue
        group = [p for p in (q["preQuestGroup"] or []) if db.quest(p) and db.faction_ok(p, faction)]
        single = [p for p in (q["preQuestSingle"] or []) if db.quest(p) and db.faction_ok(p, faction)]
        if group:
            s["pre"], s["preNeed"] = group, len(group)
        elif single:
            s["pre"], s["preNeed"] = single, 1
        excl = [e for e in (q["exclusiveTo"] or []) if db.quest(e) and db.faction_ok(e, faction)]
        if excl:
            s["excl"] = excl
        if (q["requiredLevel"] or 0) > 1:
            s["minLevel"] = q["requiredLevel"]


def db_zone_name(db, map_id):
    area = db.map_to_area.get(map_id)
    return AREA_NAMES.get(area)


NEW_ZONE_QUESTS = {q["id"]: q for z in json.loads((pathlib.Path(__file__).parent / "data/new_zones.json").read_text())["zones"].values()
                   for q in z["quests"]}


def build_faction(db, faction, starter_dir, new_zones):
    guides = GUIDES[faction]
    base_done = starter_turnins(starter_dir, faction)
    out, summary = [], []
    done, level = set(base_done), None
    last_zone = None
    class_done = set()
    new_done = set()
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
        if g.get("new_zone"):
            extra_q = []
            for dname in g.get("dungeons", []):
                area = att_dungeons.load()["dungeons"][dname]["areaId"]
                z_, x_, y_ = db.dungeons[area][3][0]
                extra_q += bnz.dungeon_quests(db.att_data, dname, (db.area_to_map[z_], x_, y_),
                                              new_zones["zones"][g["new_zone"]]["uiMapId"])
            z = bnz.ZoneRoute(g["new_zone"], new_zones["zones"][g["new_zone"]], faction,
                              max(start_level or g["levels"][0], g["levels"][0]), new_done,
                              dungeon_quests=extra_q)
            new_done_before = set(new_done)
            steps = z.plan(g["entry"])
            new_done |= z.done
            guide = {"id": g["id"], "title": g["title"], "category": "Complete Campaign (12-60)",
                     "faction": faction, "minLevel": g["levels"][0], "maxLevel": g["levels"][1],
                     "nextGuideId": nxt, "protected": True}
            add_requirements(db, faction, steps, NEW_ZONE_QUESTS)
            out.append(br.to_lua(guide, steps))
            nd = {s_["questId"] for s_ in steps if s_.get("dungeon") and s_.get("questId")}
            summary.append(f"{g['id']}: {len(steps)} steps, {len(z.done) - len(new_done_before)} quests (new zone), "
                           f"ends at level {z.level}" + (f", {len(nd)} new-dungeon quests" if nd else ""))
            level = z.level
            last_zone = steps[-1]["zoneMapId"] if steps else last_zone
            continue
        notes = {("TRAVEL", a): f"Head to {AREA_NAMES.get(a, 'the next zone')}."
                 for a in (g.get("areas") or [v[0] for v in g["visits"]])}
        areas = g.get("areas") or list(dict.fromkeys(a for a, _ in g["visits"]))
        p = br.Planner(db, faction, areas=areas, visits=g.get("visits"), level_range=g["levels"], done=start_done,
                       start_level=max(start_level or g["levels"][0], g["levels"][0]),
                       extra_areas=g.get("extra", []) + CITIES[faction],
                       carry_in=g.get("carry_in", []), include=g.get("carry_in", []) + g.get("include", []),
                       dungeon_only=g.get("dungeon_only", []),
                       exclude=db.att_quests - att_dungeons.quests_of(db.att_data, g.get("dungeons", [])),
                       notes=notes)
        steps = p.plan()
        keyed = br.add_key_steps(steps)
        # Each part starts where the last one ended; if its first step is in another
        # zone, open with a travel step so the guide says where to go.
        if steps and last_zone and not g.get("branch") and steps[0]["zoneMapId"] != last_zone:
            first = steps[0]
            area = db.map_to_area.get(first["zoneMapId"])
            name = AREA_NAMES.get(area) or db_zone_name(db, first["zoneMapId"])
            steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                             "radius": 60, "optional": True,
                             "note": f"Head to {name} for this part of the route." if name else
                                     "Head to the first stop of this part of the route."})
        top = g["levels"][1]
        if p.level < top and steps:
            last = steps[-1]
            steps.append({"action": "GRIND", "zoneMapId": last["zoneMapId"], "x": last["x"], "y": last["y"],
                          "level": top, "note": f"Reach level {top} before the next part: kill monsters "
                                                f"near here, or run a dungeon at your level."})
            p.level = top
        # A branch (Silverpine) runs alongside its sibling, so it gets its own class quests.
        steps, added, class_skipped = br.insert_class_quests(
            db, faction, steps, g.get("class_levels", g["levels"]), start_done, set() if g.get("branch") else class_done)
        if not g.get("branch"):
            class_done |= added
        guide = {"id": g["id"], "title": g["title"], "category": "Complete Campaign (12-60)",
                 "faction": faction, "minLevel": g["levels"][0], "maxLevel": g["levels"][1],
                 "nextGuideId": nxt, "protected": True}
        add_requirements(db, faction, steps, NEW_ZONE_QUESTS)
        out.append(br.to_lua(guide, steps))
        quests = {s["questId"] for s in steps if s.get("questId")}
        summary.append(f"{g['id']}: {len(steps)} steps, {len(quests)} quests ({len(added)} class), "
                       f"{sum(1 for s in steps if s['action'] == 'GRIND')} level-up stops, "
                       f"ends at level {p.level}"
                       + (f", {len(quests & db.att_quests)} new-dungeon quests" if quests & db.att_quests else "")
                       + (f", keys: {', '.join(keyed)}" if keyed else ""))
        if not g.get("branch"):
            done, level = p.done_after, p.level
            last_zone = steps[-1]["zoneMapId"] if steps else last_zone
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
    db.att_data = att_dungeons.load()
    att_dungeons.inject(db, db.att_data)
    new_zones = json.loads((pathlib.Path(__file__).parent / "data/new_zones.json").read_text())
    for faction in ("Alliance", "Horde"):
        text, summary = build_faction(db, faction, args.starter, new_zones)
        path = pathlib.Path(args.out) / f"{faction}_Campaign_12_60.lua"
        path.write_text(text)
        print(f"{faction}: wrote {path.name}")
        for line in summary:
            print("  " + line)


if __name__ == "__main__":
    main()
