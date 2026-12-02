"""Import quests for Forever's new zones from AllTheThings' contributor database.

QuestieDB has map IDs for Riverglades, Shen'dralas and Mount Hyjal but no
quests or NPCs in them yet. AllTheThings (MIT licence) records each quest's
ID, giver and the giver's coordinates, faction, minimum level, prerequisite
quests and objective text. It does not record turn-in NPCs or where
objectives are, so build_new_zones.py infers turn-ins from quest chains and
lets the game's quest waypoint guide objectives.

It also imports the quests of Forever's new dungeons (Hall of Thanes, Ruins
of Lordaeron, City of Dalaran, ...) into tools/data/new_dungeons.json, with
the zone quests that lead to them; see att_dungeons.py.

Usage:
    python3 tools/att_import.py --att PATH/TO/AllTheThings --out tools/data/new_zones.json \
        [--dungeons-out tools/data/new_dungeons.json]
"""
import argparse
import json
import pathlib
import re


ZONES = {
    # file under .contrib/.db/forever/zones, ATT map constant, uiMapID
    "Riverglades": ("eastern kingdoms/riverglades.lua", "RIVERGLADES", 2548),
    "Shen'dralas": ("kalimdor/shendralas.lua", "SHENDRALAS", 2652),
    "Mount Hyjal": ("kalimdor/mount hyjal.lua", "MOUNT_HYJAL", 2482),
}
# Neighbouring maps that ATT coordinates sometimes use (uiMapIDs).
OTHER_MAPS = {"DESOLACE": 1443, "FERALAS": 1444, "WINTERSPRING": 1452, "FELWOOD": 1448,
              "REDRIDGE_MOUNTAINS": 1433, "BURNING_STEPPES": 1428, "BADLANDS": 1418,
              "STORMWIND_CITY": 1453, "ORGRIMMAR": 1454, "IRONFORGE": 1455, "THUNDER_BLUFF": 1456,
              "DARNASSUS": 1457, "UNDERCITY": 1458, "TANARIS": 1446, "SEARING_GORGE": 1427,
              "THE_BARRENS": 1413, "MULGORE": 1412, "ARATHI_HIGHLANDS": 1417, "SWAMP_OF_SORROWS": 1435,
              "STRANGLETHORN_VALE": 1434, "ASHENVALE": 1440, "MOONGLADE": 1450}

class Parser:
    """Reads ATT's data files as text. They are Lua, but only a small subset:
    calls like q(123, { ... }), tables, numbers, strings and NAMES.WITH.DOTS.
    Nothing in the file is executed."""
    TOKEN = re.compile(r'''
        (?P<ws>\s+|--\[\[.*?\]\]|--[^\n]*)
      | (?P<num>-?\d+(?:\.\d+)?)
      | (?P<str>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')
      | (?P<name>[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)
      | (?P<op>[{}()=,;:\[\]]|\.\.|[-+*/#<>~])
    ''', re.S | re.X)

    def __init__(self, text):
        self.toks = []
        pos = 0
        while pos < len(text):
            m = self.TOKEN.match(text, pos)
            if not m:
                pos += 1                       # anything unexpected is skipped
                continue
            pos = m.end()
            kind = m.lastgroup
            if kind != "ws":
                self.toks.append((kind, m.group(kind)))
        self.i = 0

    def peek(self, k=0):
        return self.toks[self.i + k] if self.i + k < len(self.toks) else (None, None)

    def take(self):
        t = self.peek()
        self.i += 1
        return t

    def value(self):
        kind, v = self.take()
        if kind == "num":
            return float(v) if "." in v else int(v)
        if kind == "str":
            return v[1:-1]
        if v == "{":
            return self.table()
        if kind == "name":
            if v in ("true", "false", "nil"):
                return {"true": True, "false": False, "nil": None}[v]
            if v == "function":                # skip function bodies
                depth = 1
                while depth and self.peek()[0]:
                    _, w = self.take()
                    depth += w in ("function", "if", "do") and 1 or 0
                    depth -= w == "end" and 1 or 0
                return None
            if self.peek()[1] == "(":
                self.take()
                args = []
                while self.peek()[1] not in (")", None):
                    args.append(self.value())
                    if self.peek()[1] == ",":
                        self.take()
                self.take()
                return self.call(v, args)
            if self.peek()[1] == ":":            # method call like SymSelector:select(...)
                self.take(); self.take()
                return self.value() if self.peek()[1] == "(" else None
            return v.split(".")[-1] if v.startswith("MAP.") or v.startswith("TIMELINE.") else v
        return None

    def table(self):
        arr, rec = [], {}
        while self.peek()[1] not in ("}", None):
            if self.peek()[0] == "name" and self.peek(1)[1] == "=":
                key = self.take()[1]
                self.take()
                rec[key] = self.value()
            elif self.peek()[1] == "[":
                self.take()
                key = self.value()
                self.take(); self.take()       # ] =
                rec[key] = self.value()
            else:
                arr.append(self.value())
            while self.peek()[1] in (",", ";", "..", "+", "-", "*", "/"):
                self.take()
                if self.peek()[1] in ("}", None):
                    break
        self.take()
        if rec:
            if arr:
                rec["_array"] = arr
            return rec
        return arr

    @staticmethod
    def call(fn, args):
        tbl = next((a for a in args[1:] if isinstance(a, (dict, list))), None)
        if fn in ("q", "n", "i", "o", "objective", "header"):
            t = dict(tbl) if isinstance(tbl, dict) else {"groups": tbl or []}
            t["_kind"] = {"q": "quest", "n": "npc", "i": "item", "o": "object"}.get(fn, fn)
            t["_id"] = args[0] if args else None
            return t
        tbl = tbl if tbl is not None else next((a for a in args if isinstance(a, (dict, list))), None)
        if tbl is not None:
            return tbl
        lists = [a for a in args if isinstance(a, list)]
        return lists[0] if lists else None

    def parse(self):
        out = []
        while self.peek()[0]:
            v = self.value()
            if isinstance(v, (dict, list)):
                out.append(v)
        return out


def walk(node, out):
    if isinstance(node, dict):
        if node.get("_kind") == "quest":
            out.append(node)
        for k, v in node.items():
            if k not in ("_kind", "_id"):
                walk(v, out)
    elif isinstance(node, list):
        for v in node:
            walk(v, out)


def to_point(c, zone_const, zone_map):
    if not isinstance(c, list) or len(c) < 3:
        return None
    m = zone_map if c[2] == zone_const else OTHER_MAPS.get(c[2])
    return [m, c[0], c[1]] if m else None


def import_zone(att_root, name, rel, const, uimap):
    path = pathlib.Path(att_root) / ".contrib/.db/forever/zones" / rel
    text = path.read_text()
    # Names and objective text live in comments; keep them by line.
    names = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"q\((\d+),\s*\{\s*--\s*(.+)", text)}
    npc_names = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"(?:qg|cr) = (\d+),\s*--\s*(.+)", text)}
    obj_names = {int(m.group(1)): m.group(2).strip()
                 for m in re.finditer(r'provider = \{ "o", (\d+) \},\s*--\s*([^\n]+)', text)}
    raw = []
    walk(Parser(text).parse(), raw)
    quests = []
    for t in raw:
        qid = int(t["_id"])
        timeline = t.get("timeline") or []
        if any("REMOVED" in str(x) for x in timeline):
            continue
        objs = []
        groups = t.get("groups") or []
        for g in (groups.get("_array", []) if isinstance(groups, dict) else groups):
            if isinstance(g, dict) and g.get("_kind") == "objective":
                objs.append(g)
        src = t.get("sourceQuests") or ([t["sourceQuest"]] if t.get("sourceQuest") else [])
        points = []
        for c in ([t["coord"]] if t.get("coord") else []) + (t.get("coords") or []):
            p = to_point(c, const, uimap)
            if p:
                points.append(p)
        races = t.get("races")  # ALLIANCE_ONLY / HORDE_ONLY as names
        quests.append({
            "id": qid,
            "name": re.sub(r"\s*\[[AH]\]$", "", names.get(qid, f"Quest {qid}")),
            "zone": name,
            "giver": t.get("qg"),
            "giverName": npc_names.get(t.get("qg")),
            "giverIsItem": bool(t.get("provider")) and not t.get("qg"),
            "giverItem": start_item(t),
            "giverObject": start_object(t),
            "giverObjectName": obj_names.get(start_object(t)),
            "points": points,
            "faction": "Alliance" if races == "ALLIANCE_ONLY" else "Horde" if races == "HORDE_ONLY" else None,
            "minLevel": t.get("lvl"),
            "pre": [int(x) for x in src],
            "preNeeded": t.get("sourceQuestNumRequired"),
            "repeatable": bool(t.get("repeatable") or t.get("isDaily") or t.get("isWeekly")),
            "breadcrumb": bool(t.get("isBreadcrumb")),
            "altQuests": [int(x) for x in (t.get("altQuests") or [])],
            "minReputation": t.get("minReputation"),
            "objectives": len(objs),
            "classes": t.get("classes"),
        })
    return quests, flight_points(text, const, uimap)


def start_item(t):
    """The item that starts a quest (qs, or an item provider), or None."""
    if isinstance(t.get("qs"), int):
        return t["qs"]
    prov = t.get("provider")
    if isinstance(prov, list) and len(prov) >= 2 and str(prov[0]).strip("\"'") == "i" and isinstance(prov[1], int):
        return prov[1]
    return None


def start_object(t):
    """The object that starts a quest (an object provider, like a wanted poster), or None."""
    prov = t.get("provider")
    if isinstance(prov, list) and len(prov) >= 2 and str(prov[0]).strip("\"'") == "o" and isinstance(prov[1], int):
        return prov[1]
    return None


# Forever's new dungeons: ATT file under .contrib/.db/forever/"dungeons & raids",
# and the dungeon's area ID in QuestieDB's dungeon table (which has the entrance).
DUNGEONS = {
    "The Hall of Thanes": ("hall of thanes.lua", 16919),
    "Ruins of Lordaeron": ("ruins of lordaeron.lua", 16611),
    "City of Dalaran": ("city of dalaran.lua", 16544),
    "Excavation Site: Wetlands": ("excavation site - wetlands.lua", 16732),
    "The Drowned City": ("the drowned city.lua", 16550),
    "Krol'dok Stronghold": ("krol'dok stronghold.lua", 16842),
    "Alcaz Prison": ("alcaz prison.lua", 16620),
    "Blackmaw Hold": ("blackmaw hold.lua", 16554),
    "The Shaper's Terrace": ("the shaper's terrace.lua", 16667),
}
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
}


def clean_name(name):
    """ATT tells same-named quests apart with suffixes the game doesn't show:
    "(1/2)", "(A)", "[Horde]", "[Steamwheedle]"."""
    return re.sub(r"(\s*(\(\d+/\d+\)|\([AH]\)|\[[^\]]*\]))+$", "", name).strip()


def comment_names(text):
    """{("n"|"i"|"o", id): name} from the comments ATT writes after each ID."""
    out = {}
    for m in re.finditer(r'(?:qg|cr) = (\d+),\s*--\s*([^\n<]+)', text):
        out[("n", int(m.group(1)))] = m.group(2).strip()
    for m in re.finditer(r'\{ "([nio])", (\d+) \},\s*--\s*([^\n<]+)', text):
        out[(m.group(1), int(m.group(2)))] = m.group(3).strip()
    for m in re.finditer(r'qs = (\d+),\s*--\s*([^\n(]+)', text):
        out[("i", int(m.group(1)))] = m.group(2).strip()
    return out


def dungeon_quest(t, names, qnames):
    """One quest from ATT's tree, in the shape att_dungeons.py reads."""
    qid = int(t["_id"])
    groups = t.get("groups") or []
    arr = groups.get("_array", []) if isinstance(groups, dict) else groups
    objectives = []
    for o in arr:
        if not (isinstance(o, dict) and o.get("_kind") == "objective"):
            continue
        provs = []
        if isinstance(o.get("provider"), list):
            provs.append(o["provider"])
        provs += [p for p in (o.get("providers") or []) if isinstance(p, list)]
        entry = {"npcs": [], "items": [], "objects": [], "creatures": []}
        for p in provs:
            kind = {"n": "npcs", "i": "items", "o": "objects"}.get(str(p[0]).strip("\"'"))
            if kind and len(p) > 1 and isinstance(p[1], int):
                entry[kind].append(p[1])
        if isinstance(o.get("cr"), int):
            entry["creatures"].append(o["cr"])
        entry["creatures"] += [c for c in (o.get("crs") or []) if isinstance(c, int)]
        c = o.get("coord")
        if isinstance(c, list) and len(c) >= 3 and UIMAP.get(c[2]):
            entry["point"] = [UIMAP[c[2]], c[0], c[1]]
        objectives.append(entry)
    src = t.get("sourceQuests") or ([t["sourceQuest"]] if t.get("sourceQuest") else [])
    if not isinstance(src, list):
        src = [src]
    coords = ([t["coord"]] if t.get("coord") else []) + (t.get("coords") if isinstance(t.get("coords"), list) else [])
    points = [[UIMAP[c[2]], c[0], c[1]] for c in coords
              if isinstance(c, list) and len(c) >= 3 and UIMAP.get(c[2])]
    races = t.get("races")
    timeline = [str(x) for x in (t.get("timeline") or [])]
    qg = t.get("qg") if isinstance(t.get("qg"), int) else None
    item = start_item(t)
    ids = set()
    for o in objectives:
        ids |= {("n", n) for n in o["npcs"] + o["creatures"]} | {("i", i) for i in o["items"]}
        ids |= {("o", x) for x in o["objects"]}
    return {
        "id": qid,
        "name": clean_name(qnames.get(qid, f"Quest {qid}")),
        "giver": qg,
        "giverName": names.get(("n", qg)) if qg else None,
        "startItem": item,
        "startItemName": names.get(("i", item)) if item else None,
        "points": points,
        "faction": "Alliance" if races == "ALLIANCE_ONLY" else "Horde" if races == "HORDE_ONLY" else None,
        "races": races if isinstance(races, list) else None,
        "classes": t.get("classes"),
        "minLevel": t.get("lvl") if isinstance(t.get("lvl"), int) else None,
        "pre": [int(x) for x in src if isinstance(x, int)],
        "preNeeded": t.get("sourceQuestNumRequired"),
        "altQuests": [int(x) for x in (t.get("altQuests") if isinstance(t.get("altQuests"), list) else [])
                      if isinstance(x, int)],
        "repeatable": bool(t.get("repeatable") or t.get("isDaily") or t.get("isWeekly")),
        "minReputation": t.get("minReputation"),
        # In ATT's database but not in the game yet (CREATED without ADDED).
        "notInGame": any("REMOVED" in x for x in timeline) or
                     (any("CREATED" in x for x in timeline) and not any("ADDED" in x for x in timeline)),
        "objectives": objectives,
        "names": {f"{k}{i}": names[(k, i)] for k, i in sorted(ids) if (k, i) in names},
    }


def read_quests(path):
    text = path.read_text(errors="replace")
    qnames = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"q\((\d+),\s*\{\s*--\s*(.+)", text)}
    names = comment_names(text)
    raw = []
    walk(Parser(text).parse(), raw)
    return [dungeon_quest(t, names, qnames) for t in raw if isinstance(t.get("_id"), int)], text


def import_dungeons(att_root):
    """Quests of Forever's new dungeons, plus the zone quests that lead to them
    (followed back through their prerequisites in ATT's zone files)."""
    root = pathlib.Path(att_root) / ".contrib/.db/forever"
    out = {"source": "AllTheThings contributor database (MIT licence), https://github.com/ATTWoWAddon/AllTheThings",
           "dungeons": {}, "leadIns": []}
    in_dungeons = set()
    for name, (rel, area) in DUNGEONS.items():
        qs, text = read_quests(root / "dungeons & raids" / rel)
        tree = Parser(text).parse()
        top = tree[0] if tree and isinstance(tree[0], dict) else {}
        out["dungeons"][name] = {"areaId": area, "level": top.get("lvl"), "quests": qs}
        in_dungeons |= {q["id"] for q in qs}
    # Every other quest in ATT's Forever zone files, to follow prerequisites back.
    others = {}
    for path in sorted((root / "zones").rglob("*.lua")):
        for q in read_quests(path)[0]:
            if q["id"] not in in_dungeons and (q["id"] not in others or (q["points"] and not others[q["id"]]["points"])):
                q["file"] = str(path.relative_to(root))
                others[q["id"]] = q
    need = [p for d in out["dungeons"].values() for q in d["quests"] for p in q["pre"]]
    seen = set()
    while need:
        p = need.pop()
        if p in seen or p in in_dungeons or p not in others:
            continue
        seen.add(p)
        out["leadIns"].append(others[p])
        need += others[p]["pre"]
    out["leadIns"].sort(key=lambda q: q["id"])
    return out


def flight_points(text, const, uimap):
    """Flight masters: [{faction, npc, name, point}]."""
    out = []
    for m in re.finditer(r"fp\(\d+, \{\s*--[^\n]*\n\s*cr = (\d+),\s*--\s*([^<\n]+)[^\n]*\n"
                         r"\s*coord = \{ ([\d.]+), ([\d.]+), MAP\.(\w+) \},\s*(?:races = (\w+))?", text):
        if m.group(5) != const:
            continue
        races = m.group(6)
        out.append({"faction": "Alliance" if races == "ALLIANCE_ONLY" else "Horde" if races == "HORDE_ONLY" else None,
                    "npc": int(m.group(1)), "name": m.group(2).strip(),
                    "point": [uimap, float(m.group(3)), float(m.group(4))]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--att", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dungeons-out", help="also import Forever's new dungeons into this file")
    args = ap.parse_args()
    data = {"source": "AllTheThings contributor database (MIT licence), https://github.com/ATTWoWAddon/AllTheThings",
            "zones": {}}
    for name, (rel, const, uimap) in ZONES.items():
        qs, fps = import_zone(args.att, name, rel, const, uimap)
        data["zones"][name] = {"uiMapId": uimap, "quests": qs, "flightPoints": fps}
        print(f"{name}: {len(qs)} quests, {len(fps)} flight points")
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1))
    if args.dungeons_out:
        d = import_dungeons(args.att)
        pathlib.Path(args.dungeons_out).write_text(json.dumps(d, indent=1))
        for name, v in d["dungeons"].items():
            print(f"{name}: {len(v['quests'])} quests")
        print(f"{len(d['leadIns'])} zone quests leading to them")


if __name__ == "__main__":
    main()
