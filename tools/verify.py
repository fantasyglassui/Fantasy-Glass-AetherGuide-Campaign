"""Check the campaign route files.

Without --questiedb it checks structure only (used in CI):
  - every step has an action, a map ID and coordinates in range
  - quest steps come in order: ACCEPT before COMPLETE before TURNIN
  - nextGuideId links point at guides in the same file, and every guide is protected

With --questiedb it also checks each quest against the database:
  - the quest exists and this faction can take it
  - its prerequisites were turned in earlier in the route (or in the starter routes)
  - ACCEPT and TURNIN coordinates are where the quest giver actually stands
  - quests of Forever's new dungeons (tools/data/new_dungeons.json, from
    AllTheThings) are checked the same way once att_dungeons.py adds them;
    their guessed turn-ins must carry gameWaypoint, and a pickup from an item
    (item = <id>) must be at the entrance of the dungeon the item drops in

Usage: python3 tools/verify.py [--questiedb PATH] [--starter PATH]
Exits non-zero if anything fails.
"""
import argparse
import json
import math
import pathlib
import re
import sys

from lupa import LuaRuntime

ROOT = pathlib.Path(__file__).resolve().parent.parent
VALID = {"ACCEPT", "COMPLETE", "TURNIN", "TRAVEL", "FLY", "HEARTH", "TRAIN", "GRIND", "BUY"}


def load_guides(path):
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        guides = {}
        AetherGuide = { API_VERSION = 1 }
        function AetherGuide:RegisterGuide(g) table.insert(guides, g) end
    """)
    lua.execute(path.read_text())
    out = []
    for g in lua.globals().guides.values():
        steps = [dict(s.items()) for s in g.steps.values()]
        for s in steps:
            for k in ("race", "class"):
                if s.get(k) is not None and not isinstance(s[k], str):
                    s[k] = list(s[k].values())
        out.append({k: g[k] for k in ("id", "title", "faction", "minLevel", "maxLevel", "nextGuideId", "protected")}
                   | {"steps": steps})
    return out


def check_structure(name, guides, problems):
    ids = {g["id"] for g in guides}
    accepted, completed = set(), set()
    for g in guides:
        if not g["protected"]:
            problems.append(f"{g['id']}: not protected")
        if g["nextGuideId"] and g["nextGuideId"] not in ids:
            problems.append(f"{g['id']}: nextGuideId {g['nextGuideId']} isn't in {name}")
        for i, s in enumerate(g["steps"], 1):
            where = f"{g['id']} #{i}"
            if s.get("action") not in VALID:
                problems.append(f"{where}: bad action {s.get('action')}")
            if not isinstance(s.get("zoneMapId"), int) or s["zoneMapId"] <= 0:
                problems.append(f"{where}: missing map ID")
            for c in ("x", "y"):
                if s.get("gameWaypoint") and s.get("action") == "COMPLETE" and s.get(c) is None:
                    continue                    # the game's quest waypoint guides this one
                if not isinstance(s.get(c), (int, float)) or not 0 <= s[c] <= 100:
                    problems.append(f"{where}: {c} out of range: {s.get(c)}")
            if s.get("action") == "GRIND" and not s.get("level"):
                problems.append(f"{where}: GRIND without level")
            q = s.get("questId")
            if s.get("action") == "ACCEPT":
                accepted.add(q)
            elif s.get("action") == "COMPLETE" and q not in accepted:
                problems.append(f"{where}: COMPLETE {q} before it was accepted")
            elif s.get("action") == "TURNIN":
                if q not in accepted and q not in CARRY_IN:
                    problems.append(f"{where}: TURNIN {q} never accepted")
                completed.add(q)


CARRY_IN = {109}   # Report to Gryan Stoutmantle: accepted at the end of the Elwynn starter route


def load_new_zone_quests():
    path = pathlib.Path(__file__).parent / "data/new_zones.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    return {q["id"]: q for z in data["zones"].values() for q in z["quests"]}


NEW_ZONE_QUESTS = load_new_zone_quests()


def check_new_zone(where, s, q, faction, done, problems):
    """Quests from AllTheThings' data: faction, prerequisites and the giver's spot."""
    a = s["action"]
    if q["faction"] not in (None, faction):
        problems.append(f"{where}: not available to {faction}")
    if a == "ACCEPT":
        need = q["preNeeded"] or len(q["pre"])
        if q["pre"] and sum(1 for p in q["pre"] if p in done) < need:
            problems.append(f"{where}: needs {q['pre']} turned in first")
        near = min((math.hypot(p[1] - s["x"], p[2] - s["y"]) for p in q["points"] if p[0] == s["zoneMapId"]),
                   default=None)
        if near is None or near > 1.0:
            problems.append(f"{where}: no quest giver at {s['x']}, {s['y']} (nearest {near})")
    elif a == "TURNIN":
        if not s.get("gameWaypoint"):
            problems.append(f"{where}: inferred turn-in without gameWaypoint")
        done.add(s["questId"])


def check_item_start(where, s, q, db, problems):
    """A pickup from a quest-start item: the item starts the quest, and the step is at
    the entrance of the dungeon the item drops in."""
    if ("item", s["item"]) not in db.starters(q):
        problems.append(f"{where}: item {s['item']} doesn't start this quest")
        return
    area = getattr(db, "item_dungeon", {}).get(s["item"])
    d = db.dungeons.get(area)
    ok = d and any(db.area_to_map.get(z) == s["zoneMapId"] and math.hypot(x - s["x"], y - s["y"]) <= 1.0
                   for z, x, y in d[3])
    if not ok:
        problems.append(f"{where}: item {s['item']} pickup isn't at its dungeon's entrance")


def check_against_db(name, guides, db, starter_done, problems, branch_ids):
    import questdata as qd  # noqa: F401
    faction = guides[0]["faction"]
    done_main = set(starter_done)
    for g in guides:
        done = set(starter_done) if g["id"] in branch_ids else done_main
        for i, s in enumerate(g["steps"], 1):
            q, a = s.get("questId"), s.get("action")
            if a not in ("ACCEPT", "COMPLETE", "TURNIN"):
                continue
            where = f"{g['id']} #{i} ({a} {q})"
            if q in NEW_ZONE_QUESTS and q not in getattr(db, "att_quests", ()):
                check_new_zone(where, s, NEW_ZONE_QUESTS[q], faction, done, problems)
                continue
            quest = db.quest(q)
            if not quest:
                problems.append(f"{where}: quest not in the database")
                continue
            if not db.faction_ok(q, faction):
                problems.append(f"{where}: not available to {faction}")
            if a == "ACCEPT":
                single = quest["preQuestSingle"] or []
                group = quest["preQuestGroup"] or []
                if single and not any(p in done for p in single):
                    problems.append(f"{where}: needs one of {single} turned in first")
                if group and not all(p in done for p in group):
                    problems.append(f"{where}: needs all of {group} turned in first")
                givers = [x for x in db.starters(q) if x[0] != "item"]
                if s.get("item"):
                    check_item_start(where, s, q, db, problems)
                    continue
            elif a == "TURNIN":
                givers = db.enders(q)
                done.add(q)
                if q in getattr(db, "att_inferred_end", ()) and not s.get("gameWaypoint"):
                    problems.append(f"{where}: guessed turn-in without gameWaypoint")
            else:
                continue
            area = db.map_to_area.get(s["zoneMapId"])
            near = min((math.hypot(p[0] - s["x"], p[1] - s["y"])
                        for k, e in givers for p in (db.spawns(k, e).get(area) or [])), default=None)
            # NPCs only met inside a dungeon have no map position; the step points
            # at the entrance and its note says so.
            inside = " inside " in (s.get("note") or "") and any(not db.spawns(k, e) for k, e in givers)
            if (near is None or near > 1.0) and not inside:
                problems.append(f"{where}: no quest giver at {s['x']}, {s['y']} (nearest {near})")
        if g["id"] not in branch_ids:
            done_main = done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb")
    ap.add_argument("--starter")
    args = ap.parse_args()
    problems = []
    db = None
    if args.questiedb:
        sys.path.insert(0, str(pathlib.Path(__file__).parent))
        import questdata as qd
        import att_dungeons
        db = qd.DB(args.questiedb)
        att_dungeons.inject(db)
    for faction in ("Alliance", "Horde"):
        path = ROOT / f"{faction}_Campaign_12_60.lua"
        guides = load_guides(path)
        n = sum(len(g["steps"]) for g in guides)
        print(f"{path.name}: {len(guides)} guides, {n} steps")
        check_structure(path.name, guides, problems)
        if db:
            starter_done = set()
            if args.starter:
                for f in list(pathlib.Path(args.starter).glob(f"{faction}_*.lua")) + \
                        list(pathlib.Path(args.starter).glob("Skyborne_*.lua")):
                    starter_done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', f.read_text())}
            branch = {"campaign_horde_silverpine_12_20"}
            check_against_db(path.name, guides, db, starter_done, problems, branch)
    for p in problems:
        print("FAIL " + p)
    print(f"{len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
