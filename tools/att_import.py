"""Import quests for Forever's new zones from AllTheThings' contributor database.

QuestieDB has map IDs for Riverglades, Shen'dralas and Mount Hyjal but no
quests or NPCs in them yet. AllTheThings (MIT licence) records each quest's
ID, giver and the giver's coordinates, faction, minimum level, prerequisite
quests and objective text. It does not record turn-in NPCs or where
objectives are, so build_new_zones.py infers turn-ins from quest chains and
lets the game's quest waypoint guide objectives.

Usage:
    python3 tools/att_import.py --att PATH/TO/AllTheThings --out tools/data/new_zones.json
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


if __name__ == "__main__":
    main()
