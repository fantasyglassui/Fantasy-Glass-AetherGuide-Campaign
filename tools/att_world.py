"""Import every Forever quest from AllTheThings' contributor database (MIT).

Reads all of .contrib/.db/forever (zones, dungeons, class and profession
files) as text with att_import's parser; nothing is executed. Writes one JSON
file with each quest's giver and its position, faction, races, classes,
minimum level, prerequisites, objective providers (creatures and items) and
where AllTheThings places each objective, and the flight masters.

Usage:
    python3 tools/att_world.py --att PATH/TO/AllTheThings --out tools/data/att_world.json
"""
import argparse
import json
import pathlib
import re

import att_import as ai

# ATT map constants -> uiMapIDs used by WoW: Forever.
UIMAP = {
    "ELWYNN_FOREST": 1429, "WESTFALL": 1436, "REDRIDGE_MOUNTAINS": 1433, "DUSKWOOD": 1431, "DUN_MOROGH": 1426,
    "LOCH_MODAN": 1432, "WETLANDS": 1437, "ARATHI_HIGHLANDS": 1417, "HILLSBRAD_FOOTHILLS": 1424,
    "ALTERAC_MOUNTAINS": 1416, "SILVERPINE_FOREST": 1421, "TIRISFAL_GLADES": 1420, "WESTERN_PLAGUELANDS": 1422,
    "EASTERN_PLAGUELANDS": 1423, "THE_HINTERLANDS": 1425, "BADLANDS": 1418, "SEARING_GORGE": 1427,
    "BURNING_STEPPES": 1428, "SWAMP_OF_SORROWS": 1435, "BLASTED_LANDS": 1419, "DEADWIND_PASS": 1430,
    "STRANGLETHORN_VALE": 1434, "STORMWIND_CITY": 1453, "IRONFORGE": 1455, "UNDERCITY": 1458,
    "DUROTAR": 1411, "MULGORE": 1412, "THE_BARRENS": 1413, "TELDRASSIL": 1438, "DARKSHORE": 1439,
    "ASHENVALE": 1440, "THOUSAND_NEEDLES": 1441, "STONETALON_MOUNTAINS": 1442, "DESOLACE": 1443,
    "FERALAS": 1444, "DUSTWALLOW_MARSH": 1445, "TANARIS": 1446, "AZSHARA": 1447, "FELWOOD": 1448,
    "UNGORO_CRATER": 1449, "MOONGLADE": 1450, "SILITHUS": 1451, "WINTERSPRING": 1452, "ORGRIMMAR": 1454,
    "THUNDER_BLUFF": 1456, "DARNASSUS": 1457, "RIVERGLADES": 2548, "SHENDRALAS": 2652, "MOUNT_HYJAL": 2482,
    "ZEPHRAS_ISLE": 2521,
}


def point(c):
    if not isinstance(c, list) or len(c) < 3:
        return None
    m = UIMAP.get(str(c[2]).replace("MAP.", ""))
    return [m, c[0], c[1]] if m else None


def providers(obj):
    """Creature and item IDs an objective names (provider, cr, crs)."""
    out = {"npcs": [], "items": [], "objects": []}
    prov = obj.get("provider")
    if isinstance(prov, list) and len(prov) >= 2:
        kind = {"n": "npcs", "i": "items", "o": "objects"}.get(str(prov[0]).strip("\"'"))
        if kind and isinstance(prov[1], (int, float)):
            out[kind].append(int(prov[1]))
    for key in ("cr",):
        if isinstance(obj.get(key), (int, float)):
            out["npcs"].append(int(obj[key]))
    for x in obj.get("crs") or []:
        if isinstance(x, (int, float)):
            out["npcs"].append(int(x))
    # Where AllTheThings says the objective is done (only where it gives one):
    # the routers use it when QuestieDB has no spawn for the objective (Dagun the
    # Ravenous, summoned in Dustwallow Marsh for The Star, the Hand and the Heart).
    pts = [p for p in (point(c) for c in ([obj["coord"]] if obj.get("coord") else []) +
                       (obj.get("coords") if isinstance(obj.get("coords"), list) else [])) if p]
    if pts:
        out["points"] = pts
    return out


def import_file(path, rel):
    text = path.read_text(errors="replace")
    names = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"q\((\d+),\s*\{\s*--\s*(.+)", text)}
    npc_names = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"(?:qg|cr) = (\d+),\s*--\s*(.+)", text)}
    raw = []
    ai.walk(ai.Parser(text).parse(), raw)
    quests = []
    for t in raw:
        try:
            qid = int(t["_id"])
        except (KeyError, TypeError, ValueError):
            continue
        if any("REMOVED" in str(x) for x in (t.get("timeline") or [])):
            continue
        groups = t.get("groups") or []
        if not isinstance(groups, (list, dict)):
            groups = []
        objs = [g for g in (groups.get("_array", []) if isinstance(groups, dict) else groups)
                if isinstance(g, dict) and g.get("_kind") == "objective"]
        src = t.get("sourceQuests") or ([t["sourceQuest"]] if t.get("sourceQuest") else [])
        if not isinstance(src, list):
            src = [src]
        pts = [p for p in (point(c) for c in ([t["coord"]] if t.get("coord") else []) + (t.get("coords") if isinstance(t.get("coords"), list) else [])) if p]
        races = t.get("races")
        qg = t.get("qg")
        quests.append({
            "id": qid,
            "name": re.sub(r"\s*\[[AH]\]$", "", names.get(qid, f"Quest {qid}")),
            "file": rel,
            "giver": int(qg) if isinstance(qg, (int, float)) else None,
            "givers": [int(x) for x in (t.get("qgs") if isinstance(t.get("qgs"), list) else []) if isinstance(x, (int, float))],
            "giverName": npc_names.get(qg),
            "giverItem": t.get("qi") if isinstance(t.get("qi"), (int, float)) else None,
            "points": pts,
            "faction": "Alliance" if races == "ALLIANCE_ONLY" else "Horde" if races == "HORDE_ONLY" else None,
            "races": races if isinstance(races, list) else None,
            "classes": t.get("classes"),
            "minLevel": t.get("lvl") if isinstance(t.get("lvl"), (int, float)) else None,
            "pre": [int(x) for x in src if isinstance(x, (int, float))],
            "preNeeded": t.get("sourceQuestNumRequired"),
            "altQuests": [int(x) for x in (t.get("altQuests") if isinstance(t.get("altQuests"), list) else []) if isinstance(x, (int, float))],
            "breadcrumb": bool(t.get("isBreadcrumb")),
            "repeatable": bool(t.get("repeatable") or t.get("isDaily") or t.get("isWeekly")),
            "minReputation": t.get("minReputation"),
            "objectives": [providers(o) for o in objs],
        })
    return quests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--att", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = pathlib.Path(args.att) / ".contrib/.db/forever"
    data = {"source": "AllTheThings contributor database (MIT licence), https://github.com/ATTWoWAddon/AllTheThings",
            "quests": {}, "files": {}}
    for path in sorted(root.rglob("*.lua")):
        rel = str(path.relative_to(root))
        qs = import_file(path, rel)
        data["files"][rel] = len(qs)
        for q in qs:
            prev = data["quests"].get(str(q["id"]))
            # The same quest can appear in several files; keep the entry with a giver position.
            if prev is None or (not prev["points"] and q["points"]):
                data["quests"][str(q["id"])] = q
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=0))
    print(f"{len(data['quests'])} quests from {len(data['files'])} files")


if __name__ == "__main__":
    main()
