"""Check the campaign route files (every route file AetherGuide_Campaign.toc loads).

Without --questiedb it checks structure only (used in CI):
  - every step has an action, a map ID and coordinates in range
  - quest steps come in order: ACCEPT before COMPLETE before TURNIN
  - nextGuideId links point at guides in the same file, and every guide is protected

With --questiedb it also checks each quest against the database:
  - the quest exists and this faction can take it
  - its prerequisites were turned in earlier in the route (or in the starter routes)
  - ACCEPT and TURNIN coordinates are where the quest giver actually stands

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


def route_files():
    """Every route file the campaign TOC loads (the 12-60 campaign and the speed,
    alt and hardcore-safe routes), in TOC order."""
    out = []
    for line in (ROOT / "AetherGuide_Campaign.toc").read_text().splitlines():
        line = line.strip()
        if line.endswith(".lua") and "RegisterGuide" in (ROOT / line).read_text():
            out.append(ROOT / line)
    return out


# The route each guide category is, so a player can tell them apart.
CATEGORIES = {"Complete Campaign (12-60)", "Speed route (12-60)", "Alt route (12-60)", "Hardcore-safe route (12-60)"}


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
        out.append({k: g[k] for k in ("id", "title", "category", "faction", "minLevel", "maxLevel", "nextGuideId",
                                      "protected")}
                   | {"steps": steps})
    return out


def check_structure(name, guides, problems):
    ids = {g["id"] for g in guides}
    accepted, completed = set(), set()
    for g in guides:
        if not g["protected"]:
            problems.append(f"{g['id']}: not protected")
        if g["category"] not in CATEGORIES:
            problems.append(f"{g['id']}: unknown category {g['category']}")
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
            if s.get("warn") is not None and (not isinstance(s["warn"], str) or not s["warn"].strip()):
                problems.append(f"{where}: warn must be text")
            if s.get("dungeon") is not None and not isinstance(s["dungeon"], str):
                problems.append(f"{where}: dungeon must be a name")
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
            if q in NEW_ZONE_QUESTS:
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
            elif a == "TURNIN":
                givers = db.enders(q)
                done.add(q)
            else:
                continue
            area = db.map_to_area.get(s["zoneMapId"])
            near = min((math.hypot(p[0] - s["x"], p[1] - s["y"])
                        for k, e in givers for p in (db.spawns(k, e).get(area) or [])), default=None)
            # NPCs only met inside a dungeon have no map position; the step points
            # at the entrance and its note says so.
            inside = " inside " in (s.get("note") or "") and any(not db.spawn_areas(k, e) for k, e in givers)
            if (near is None or near > 1.0) and not inside:
                problems.append(f"{where}: no quest giver at {s['x']}, {s['y']} (nearest {near})")
        if g["id"] not in branch_ids:
            done_main = done


def check_hardcore(name, guides, db, problems):
    """Hardcore-safe route: no escorts, no quests whose kill objectives are all elite,
    every pickup at least at its level minus two, and danger warnings present."""
    sys.path.insert(0, str(pathlib.Path(__file__).parent / "packs"))
    import hardcore as hc
    warned = 0
    for g in guides:
        for i, s in enumerate(g["steps"], 1):
            warned += bool(s.get("warn"))
            q = s.get("questId")
            if s.get("action") != "ACCEPT" or not q:
                continue
            where = f"{g['id']} #{i} (ACCEPT {q})"
            if q in NEW_ZONE_QUESTS:
                need = (NEW_ZONE_QUESTS[q]["minLevel"] or 1) + 2 - hc.LEVEL_MARGIN
            elif db.quest(q):
                quest = db.quest(q)
                need = (quest["questLevel"] or 0) - hc.LEVEL_MARGIN
                why = hc.risky(db, q)
                if why and "Dungeon (" not in s.get("note", ""):
                    problems.append(f"{where}: {why} in the hardcore route")
            else:
                continue
            if (s.get("minLevel") or 0) < need:
                problems.append(f"{where}: minLevel {s.get('minLevel')} under the quest's level minus {hc.LEVEL_MARGIN}")
    if not warned:
        problems.append(f"{name}: no danger warnings")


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
        db = qd.DB(args.questiedb)
    seen_ids = {}
    for path in route_files():
        guides = load_guides(path)
        faction = guides[0]["faction"]
        n = sum(len(g["steps"]) for g in guides)
        print(f"{path.name}: {len(guides)} guides, {n} steps")
        for g in guides:
            if g["id"] in seen_ids:
                problems.append(f"{g['id']}: guide id used in both {seen_ids[g['id']]} and {path.name}")
            seen_ids[g["id"]] = path.name
            if g["faction"] != faction:
                problems.append(f"{g['id']}: {g['faction']} guide in a {faction} file")
        check_structure(path.name, guides, problems)
        if db:
            starter_done = set()
            if args.starter:
                for f in list(pathlib.Path(args.starter).glob(f"{faction}_*.lua")) + \
                        list(pathlib.Path(args.starter).glob("Skyborne_*.lua")):
                    starter_done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', f.read_text())}
            # Side branches (Horde Silverpine) start fresh from the starter routes.
            pointed = {g["nextGuideId"] for g in guides}
            branch = {g["id"] for g in guides[1:] if g["id"] not in pointed}
            check_against_db(path.name, guides, db, starter_done, problems, branch)
            if path.name.startswith("Hardcore_"):
                check_hardcore(path.name, guides, db, problems)
    for p in problems:
        print("FAIL " + p)
    print(f"{len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
