"""The free 1-12 starter routes (engine repo, AetherGuide_Starter/), planned like the campaign.

Each starting zone is planned with generate.plan_classic (the campaign's own
planner, on QuestieDB's Forever data): every quest of the zone and its city that
fits 1-12, hub by hub, the class trainers and class quests for each level, and a
level-up stop if the zone runs out before 12. Pickups carry their requirements
(pre, minLevel). Zephras Isle (Skyborne) comes from AllTheThings' data instead:
tools/starter_zephras.py.

The campaign counts every quest the starter routes hand in as done, so after
changing these, regenerate the campaign and its route variants:

    python3 tools/starter_routes.py --questiedb ../QuestieDB --out ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
    python3 tools/generate.py ...   (and tools/packs/speed.py, alt.py, hardcore.py, group_duo.py)
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import att_dungeons  # noqa: E402
import build_route as br  # noqa: E402
import generate as gen  # noqa: E402
import questdata as qd  # noqa: E402

# (file, guide id, title, faction, starting zone area, next guide)
STARTERS = [
    ("Alliance_Elwynn.lua", "starter_alliance_elwynn_1_12", "Elwynn Forest (1-12)", "Alliance", 12,
     "campaign_alliance_westfall_12_20"),
    ("Alliance_DunMorogh.lua", "starter_alliance_dunmorogh_1_12", "Dun Morogh (1-12)", "Alliance", 1,
     "campaign_alliance_westfall_12_20"),
    ("Alliance_Teldrassil.lua", "starter_alliance_teldrassil_1_12", "Teldrassil (1-12)", "Alliance", 141,
     "campaign_alliance_westfall_12_20"),
    ("Horde_Durotar.lua", "starter_horde_durotar_1_12", "Durotar (1-12)", "Horde", 14, "campaign_horde_barrens_12_20"),
    ("Horde_Mulgore.lua", "starter_horde_mulgore_1_12", "Mulgore (1-12)", "Horde", 215, "campaign_horde_barrens_12_20"),
    ("Horde_Tirisfal.lua", "starter_horde_tirisfal_1_12", "Tirisfal Glades (1-12)", "Horde", 85,
     "campaign_horde_silverpine_12_20"),
]
LEVELS = (1, 12)
# Who starts in each zone, and the maps their class quests may send them to
# (the zone and its capital). Class quests elsewhere belong to other starters.
HOME = {12: (["Human"], {1429, 1453}), 1: (["Dwarf", "Gnome"], {1426, 1455}), 141: (["NightElf"], {1438, 1457}),
        14: (["Orc", "Troll"], {1411, 1454}), 215: (["Tauren"], {1412, 1456}), 85: (["Scourge"], {1420, 1458})}


def own_class_quests(steps, area, before):
    """Keep only the class quests for the zone's own races, close to home."""
    races, maps = HOME[area]
    by_quest = {}
    for s in steps:
        if s.get("class") and s.get("questId") and s["questId"] not in before:
            by_quest.setdefault(s["questId"], []).append(s)
    drop = set()
    for q, ss in by_quest.items():
        r = next((x.get("race") for x in ss if x.get("race")), None)
        if r:
            if not set(r) & set(races):
                drop.add(q)
        elif any(x["zoneMapId"] not in maps for x in ss):
            drop.add(q)
    # Keep chains whole: a quest whose prerequisite was dropped goes too.
    return [s for s in steps if not (s.get("class") and s.get("questId") in drop)], drop


def plan(db, faction, area):
    g = {"id": "starter", "title": "", "levels": LEVELS, "areas": [area]}
    steps, p, _ = gen.plan_classic(db, faction, g, set(), 1, None, set())
    # The campaign leaves class quests up to 12 to the starter routes: add them here.
    before = {s.get("questId") for s in steps if s.get("questId")}
    # Up to 13: class quests that need level 12 (Tome of Divinity) are left out by
    # the campaign too, so the starter takes them.
    steps, added, _ = br.insert_class_quests(db, faction, steps, (1, 13), set(), set(), min_quest_level=0)
    steps, dropped = own_class_quests(steps, area, before)
    # Follow-ups of dropped quests can't be done either.
    while True:
        orphans = {s["questId"] for s in steps if s.get("class") and s.get("questId") and s["action"] == "ACCEPT"
                   and any(p in dropped for p in ((db.quest(s["questId"]) or {}).get("preQuestSingle") or [])
                           + ((db.quest(s["questId"]) or {}).get("preQuestGroup") or []))}
        if not orphans:
            break
        dropped |= orphans
        steps = [s for s in steps if s.get("questId") not in orphans]
    gen.add_requirements(db, faction, steps, gen.NEW_ZONE_QUESTS)
    for s in steps:
        s.pop("_level", None)
    return steps, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--out", required=True, help="the engine repo's AetherGuide_Starter folder")
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    db.att_data = att_dungeons.load()
    att_dungeons.inject(db, db.att_data)
    out = pathlib.Path(args.out)
    for fname, gid, title, faction, area, nxt in STARTERS:
        steps, p = plan(db, faction, area)
        guide = {"id": gid, "title": title, "category": "Starter Zones (Free)", "faction": faction,
                 "minLevel": LEVELS[0], "maxLevel": LEVELS[1], "nextGuideId": nxt}
        text = (f"-- AetherGuide_Starter/{fname}\n"
                "-- Generated by the campaign repo's tools/starter_routes.py from QuestieDB's Forever data.\n"
                "-- Edit the generator, not this file.\n"
                "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n"
                + br.to_lua(guide, steps) + "\n")
        (out / fname).write_text(text)
        turnins = sum(1 for s in steps if s["action"] == "TURNIN")
        print(f"{fname}: {len(steps)} steps, {turnins} quests, reaches level {p.level}")


if __name__ == "__main__":
    main()
