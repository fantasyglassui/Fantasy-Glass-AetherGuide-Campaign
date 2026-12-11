"""Fixes to the AllTheThings imports, from tools/data/corrections.json.

AllTheThings records where a quest starts; now and then that spot isn't where
the quest giver stands. When QuestieDB (our licensed source) has the giver NPC
on the same map, corrections.json moves the quest's point there. Every tool
that reads tools/data/new_zones.json or tools/data/att_world.json loads them
through this module, so the campaign, its speed, alt and hardcore-safe
variants, the dungeon quest guides and the packs all get the same fix.
`tools/verify.py --questiedb` checks each correction against QuestieDB.

Only add a correction that QuestieDB confirms: the NPC id must be the quest's
giver in the import, and the position must be within 1% of the map of a
QuestieDB spawn of that NPC on that map.
"""
import json
import math
import pathlib

DATA = pathlib.Path(__file__).resolve().parent / "data"


def giver_positions():
    path = DATA / "corrections.json"
    if not path.exists():
        return []
    return json.loads(path.read_text())["giver_positions"]


def fix_quest(q, fixes=None):
    """Move a quest's start point (in place) when a correction covers it. Returns
    True if it changed."""
    changed = False
    for c in fixes if fixes is not None else giver_positions():
        if q.get("id") != c["quest"] or q.get("giver") != c["npc"]:
            continue
        pts = q.get("points") or []
        new = [[c["map"], c["x"], c["y"]] if p[0] == c["map"] else p for p in pts]
        if not any(p[0] == c["map"] for p in pts):
            new.append([c["map"], c["x"], c["y"]])
        if new != pts:
            q["points"] = new
            changed = True
    return changed


def overrides():
    """tools/data/reference_overrides.json (tools/refdb.py): field fixes with their sources."""
    import refdb
    return refdb.load_overrides()


def load_new_zones(path=None):
    """tools/data/new_zones.json with the corrections and the reference overrides applied."""
    import refdb
    data = json.loads(pathlib.Path(path or DATA / "new_zones.json").read_text())
    fixes, ov = giver_positions(), overrides()
    for z in data["zones"].values():
        for q in z["quests"]:
            fix_quest(q, fixes)
            refdb.apply(q, ov)
    return data


def load_att_world(path=None):
    """tools/data/att_world.json (or the given import) with the corrections and the reference overrides applied."""
    import refdb
    data = json.loads(pathlib.Path(path or DATA / "att_world.json").read_text())
    fixes, ov = giver_positions(), overrides()
    for q in data["quests"].values():
        fix_quest(q, fixes)
        refdb.apply(q, ov)
    return data


def check(db):
    """Problems: corrections QuestieDB no longer confirms (the NPC isn't within 1%
    of the map of the position), or that no longer match the imports."""
    problems = []
    nz = json.loads((DATA / "new_zones.json").read_text())
    raw = {q["id"]: q for z in nz["zones"].values() for q in z["quests"]}
    aw = DATA / "att_world.json"
    if aw.exists():
        for q in json.loads(aw.read_text())["quests"].values():
            raw.setdefault(q["id"], q)
    for c in giver_positions():
        where = f"correction for quest {c['quest']} ({c['npcName']})"
        area = db.map_to_area.get(c["map"])
        spawns = db.spawns("npc", c["npc"]).get(area) or []
        near = min((math.hypot(p[0] - c["x"], p[1] - c["y"]) for p in spawns), default=None)
        if near is None or near > 1.0:
            problems.append(f"{where}: QuestieDB has NPC {c['npc']} nowhere near {c['x']}, {c['y']} "
                            f"on map {c['map']} (nearest {near})")
        q = raw.get(c["quest"])
        if not q or q.get("giver") != c["npc"]:
            problems.append(f"{where}: the AllTheThings import no longer has NPC {c['npc']} as this quest's giver")
    return problems
