"""Generate the campaign's dungeon quest guides (Alliance_Dungeon_Quests.lua, Horde_Dungeon_Quests.lua,
in AetherGuide_Campaign_Dungeon/; tools/layout.py).

Usage:
    python3 tools/dungeon_quests.py --questiedb ../QuestieDB [--att-world path/to/att_world.json]

For each classic dungeon, a short guide per faction that picks up every quest
for it before you zone in, then the objectives inside (pointing at the
entrance) and the turn-ins after. Quick lead-ins (talk-to quests, and quests
from the same dungeon) come along; a quest that needs a longer outdoor chain
first keeps its pickup with `pre`, so the add-on passes it by if you haven't
done that chain. --att-world (from the att/world-import branch) fills in
quest givers QuestieDB has no position for.
"""
import argparse
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "packs"))
import packlib as pl  # noqa: E402
import build_route as br  # noqa: E402
import questdata as qd  # noqa: E402
import layout  # noqa: E402
import corrections  # noqa: E402

# QuestieDB area IDs of the classic dungeons, in level order.
DUNGEONS = [2437, 718, 1581, 209, 719, 717, 721, 491, 796, 722, 1337, 1176, 2100, 1477, 1584, 1583,
            2557, 2017, 2057]
CATEGORY = "Dungeon quests"


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def plain(db, qid):
    v = db.quest(qid)
    return not ((v["specialFlags"] or 0) & 1 or v["requiredSkill"] or v["requiredSpecialization"]
                or (v["zoneOrSort"] or 0) in br.HOLIDAY_SORTS | br.EVENT_SORTS
                or v["name"] in br.NOT_LEVELING or v["name"].startswith("DND "))


def dungeon_guide(db, faction, area, r):
    name, alts, _, locs = db.dungeons[area]
    areas = {area, *alts}
    quests = []
    for qid, v in sorted(db.quests.items()):
        if not db.faction_ok(qid, faction) or not plain(db, qid):
            continue
        # Filed under this dungeon, or filed under a zone with objectives inside it.
        if (v["zoneOrSort"] or 0) not in areas and (v["zoneOrSort"] or 0) <= 0:
            continue
        c = r.info(qid)
        if c and ((v["zoneOrSort"] or 0) in areas or r.p.dungeon_of.get(qid) == name):
            quests.append(qid)
    qset = set(quests)

    # Lead-ins: talk-to quests and quests of this dungeon come along; anything longer
    # is assumed done (the pickup keeps `pre`, so the add-on skips it if it isn't).
    assumed = set()

    def cheap(p):
        c = r.info(p)
        return c is not None and (p in qset or not c["targets"])

    def walk(q, seen=()):
        group, single = r.prereqs(q)
        for p in group + single[:1]:
            if p in seen:
                continue
            if cheap(p):
                walk(p, seen + (q,))
            else:
                assumed.add(p)
    for q in quests:
        walk(q)
    order = r.closure(quests, done=assumed)
    steps = r.route(order, done=assumed)
    if not steps:
        return None, r
    spots = {(db.area_to_map.get(z), round(x, 1), round(y, 1)) for z, x, y in locs}
    for i, s in enumerate(steps):
        if (s["zoneMapId"], s["x"], s["y"]) in spots:
            steps.insert(i, {"action": "TRAVEL", "zoneMapId": s["zoneMapId"], "x": s["x"], "y": s["y"],
                             "radius": 40, "dungeon": name,
                             "note": f"That's every quest for {name} you can take right now. Head in."})
            break
    pl.add_requirements(db, faction, steps)
    pl.check_coords(steps)
    levels = [db.quest(q)["requiredLevel"] or 1 for q in order]
    top = [db.quest(q)["questLevel"] or 60 for q in order]
    guide = {"id": f"campaign_{faction.lower()}_dungeon_{slug(name)}", "title": f"{name} quests",
             "category": CATEGORY, "faction": faction, "minLevel": max(1, min(levels)),
             "maxLevel": min(60, max(top)), "protected": True}
    return (guide, steps), r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att-world")
    ap.add_argument("--out", default=str(HERE.parent))  # the repo root; files go in their family folder
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    att_world = corrections.load_att_world(args.att_world)["quests"] if args.att_world else {}
    for faction in ("Alliance", "Horde"):
        guides = []
        r = pl.Router(db, faction, att_world=att_world)
        r.hold_dungeon = True
        for area in DUNGEONS:
            g, r = dungeon_guide(db, faction, area, r)
            name = db.dungeons[area][0]
            if not g:
                print(f"  {faction} {name}: no quests")
                continue
            guides.append(g)
            n = len({s['questId'] for s in g[1] if s.get('questId')})
            print(f"  {faction} {name}: {n} quests, {len(g[1])} steps; left out "
                  f"{sorted(q for q in r.skipped if (db.quest(q) or {}).get('zoneOrSort') in {area, *db.dungeons[area][1]})}")
        fname = f"{faction}_Dungeon_Quests.lua"
        text = (layout.header(fname, "tools/dungeon_quests.py")
                + "\n\n".join(pl.guide_lua(g, s) for g, s in guides) + "\n")
        path = layout.write_route(fname, text, args.out)
        print(f"{faction}: wrote {path.parent.name}/{fname} ({len(guides)} dungeons)")
    layout.write_catalog(args.out)


if __name__ == "__main__":
    main()
