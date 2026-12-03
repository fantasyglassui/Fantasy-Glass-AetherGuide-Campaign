"""Import WoW: Forever's Waylaid Crates, Craftsman's Writs and library books
from AllTheThings' contributor database (MIT licence).

QuestieDB has none of these 1.60.1 systems, so the Forever extras pack reads
them from ATT. The files are Lua, read as text with att_import's parser;
nothing in them is executed. Writes tools/data/forever_extras.json, which
tools/packs/forever_extras.py turns into the pack's guides.

Usage:
    python3 -I tools/packs/forever_extras_import.py --att PATH/TO/AllTheThings \
        --out tools/data/forever_extras.json
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import att_import as ai  # noqa: E402

# ATT map constants -> WoW: Forever uiMapIDs.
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
# Places ATT records on a continent map because they're inside a dungeon.
DUNGEON_FILES = {"dungeons & raids/wailing caverns.lua": "Wailing Caverns"}


def point(c):
    if not isinstance(c, list) or len(c) < 3:
        return None
    m = UIMAP.get(str(c[2]).replace("MAP.", ""))
    return [m, c[0], c[1]] if m else None


def faction(races):
    return "Alliance" if races == "ALLIANCE_ONLY" else "Horde" if races == "HORDE_ONLY" else None


def blocks(text, call):
    """(start, comment, source) for every `call(id, {  -- comment` block in text."""
    for m in re.finditer(re.escape(call) + r"\((\d+),\s*\{[ \t]*(?:--[ \t]*([^\n]*))?", text):
        depth, i = 0, m.start()
        while i < len(text):
            ch = text[i]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    break
            elif ch == "-" and text.startswith("--", i):
                i = text.find("\n", i)
                if i < 0:
                    break
            i += 1
        j = text.find(")", i)
        yield m.start(), (m.group(2) or "").strip(), text[m.start():j + 1]


def comment_after(src, key):
    m = re.search(key + r"\s*=\s*[^\n]*?--\s*([^\n]+)", src)
    return m.group(1).strip() if m else None


def parse_one(src):
    out = ai.Parser(src).parse()
    return out[0] if out else {}


# --------------------------------------------------------------------------
def import_crates(text):
    quests = []
    for _, name, src in blocks(text, "q"):
        t = parse_one(src)
        favor = re.search(r"Merchant's Favor x(\d+)", src)
        crate = re.search(r'provider = \{ "i", (\d+) \},\s*--\s*([^(\n]+)', src)
        givers = {}
        for side, key in (("Alliance", "aqd"), ("Horde", "hqd")):
            d = t.get(key)
            if isinstance(d, dict):
                givers[side] = {"npc": d.get("qg"), "point": point(d.get("coord"))}
        if not givers and t.get("qg"):
            givers[faction(t.get("races")) or "Both"] = {"npc": t.get("qg"), "point": point(t.get("coord"))}
        names = re.findall(r"qg = (\d+),\s*--\s*([^\n]+)", src)
        quests.append({
            "id": t["_id"], "name": re.sub(r"\s*\([AH]\)$", "", name), "givers": givers,
            "giverNames": {int(a): b.strip() for a, b in names},
            "sealedCrate": int(crate.group(1)) if crate else None,
            "sealedCrateName": crate.group(2).strip() if crate else None,
            "favor": int(favor.group(1)) if favor else None,
            "repeatable": bool(t.get("repeatable")), "minLevel": t.get("lvl"),
            "startItem": t.get("qs"), "description": t.get("description"),
        })
    labels = []
    section = None
    for line in text.splitlines():
        if "-- Gathering" in line:
            section = "Gathering"
        elif "-- Crafted" in line:
            section = "Crafted"
        m = re.match(r"\s*i\((\d+), \{\s*--\s*(Waylaid Crate: .+)", line)
        if m and section:
            labels.append({"item": int(m.group(1)), "name": m.group(2).strip(), "kind": section})
            continue
        m = re.match(r"\s*i\((\d+)\),\s*--\s*(Sealed \w+ Crate)", line)
        if m and labels and "sealed" not in labels[-1]:
            labels[-1]["sealed"] = int(m.group(1))
            labels[-1]["sealedName"] = m.group(2)
    desc = re.search(r'description = \{\s*en = "([^"]+)"', text)
    return {"about": desc.group(1) if desc else None, "quests": quests, "labels": labels,
            "unknown": [l.strip(" -\t") for l in text.splitlines() if "TODO" in l]}


# --------------------------------------------------------------------------
def import_writs(text):
    profs = [(m.start(), m.group(1)) for m in re.finditer(r"prof\((\w+),", text)]
    end_quests = text.find("-- TODO: No Apprentice writs")
    writs = []
    for pos, name, src in blocks(text, "q"):
        if end_quests > 0 and pos > end_quests:
            break
        t = parse_one(src)
        prof = [p for s, p in profs if s < pos][-1]
        rank = re.search(r"\[(\w+)\]\s*$", name)
        cost = re.search(r'cost = \{ \{ "i", (\d+), (\d+) \} \},\s*--\s*([^\n]+)', src)
        obj = re.search(r"--\s*([^\n(]+?)\s*\(object (\d+)\)", src)
        writs.append({
            "id": t["_id"],
            "item": cost.group(3).strip() if cost else None,
            "itemId": int(cost.group(1)) if cost else None,
            "count": int(cost.group(2)) if cost else None,
            "name": re.sub(r"\s*\[\w+\]\s*$", "", name),
            "rank": rank.group(1) if rank else None,
            "profession": prof.title(),
            "writItem": t.get("qs"),
            "customer": t.get("cr"),
            "customerName": comment_after(src, "cr") or (obj.group(1) if obj else None),
            "customerObject": int(obj.group(2)) if obj and not t.get("cr") else None,
            "point": point(t.get("coord")),
            "faction": faction(t.get("races")),
            "coinPouch": "Coin Pouch" in src,
            "daily": bool(t.get("isDaily")),
        })
    sealed = {int(a): b.strip() for a, b in re.findall(r"i\((\d+)(?:\)|, \{)[^\n]*--\s*(Sealed [^\n(]+)", text)}
    desc = re.search(r'description = \{\s*en = "([^"]+)"', text)
    return {"about": desc.group(1) if desc else None, "writs": writs, "sealedWrits": sealed}


# --------------------------------------------------------------------------
def import_library(text, root):
    librarians = {}
    head = text[text.find("n(LIBRARY_BOOKS_HEADER"):]
    for side, key in (("Alliance", "aqd"), ("Horde", "hqd")):
        m = re.search(key + r" = \{\s*qg = (\d+),\s*--\s*([^\n]+)\n\s*coord = \{ ([\d.]+), ([\d.]+), (\w+) \}", head)
        librarians[side] = {"npc": int(m.group(1)), "name": m.group(2).strip(),
                            "point": point([float(m.group(3)), float(m.group(4)), m.group(5)])}
    milestones, books = [], []
    for _, name, src in blocks(text, "q"):
        t = parse_one(src)
        rewards = re.findall(r"i\((\d+)\),\s*--\s*([^\n]+)", src)
        if t.get("sourceQuestNumRequired"):
            milestones.append({"id": t["_id"], "name": name, "booksNeeded": t["sourceQuestNumRequired"],
                               "minLevel": t.get("lvl"),
                               "rewards": [r[1].strip() for r in rewards]})
            continue
        prov = t.get("provider") if isinstance(t.get("provider"), list) else None
        item = int(prov[1]) if prov else t.get("qs")
        if not item:
            continue  # Research Access (mage only, objectives unknown)
        turnin = {}
        for side, key in (("Alliance", "aqd"), ("Horde", "hqd")):
            d = t.get(key)
            if isinstance(d, dict):
                turnin[side] = {"npc": d.get("qg"), "name": None, "point": point([*d["coord"][:2], d["coord"][2]])}
        for (side, info), m in zip(turnin.items(), re.finditer(r"qg = (\d+),\s*--\s*([^\n]+)", src)):
            info["name"] = m.group(2).strip()
        books.append({"id": t["_id"], "name": name, "item": int(item),
                      "faction": faction(t.get("races")),
                      "zones": [UIMAP.get(z) for z in (t.get("maps") or []) if UIMAP.get(z)],
                      "turnin": turnin or None, "sources": []})
    wanted = {b["item"]: b for b in books}
    ilvl = {}
    itemdb = (root / ".config/exports/ItemDB.lua").read_text(errors="replace")
    for m in re.finditer(r"\[(\d+)\]=\{[^}]*?iLvl=(\d+),name=\"([^\"]*)\"", itemdb):
        if int(m.group(1)) in wanted:
            ilvl[int(m.group(1))] = (int(m.group(2)), m.group(3))
    for b in books:
        b["itemLevel"], b["itemName"] = ilvl.get(b["item"], (None, None))

    def walk(node, rel, names):
        if isinstance(node, dict):
            g = node.get("groups")
            kids = g.get("_array", []) if isinstance(g, dict) else (g if isinstance(g, list) else [])
            if node.get("_kind") in ("object", "npc"):
                for k in kids:
                    if isinstance(k, dict) and k.get("_kind") == "item" and k.get("_id") in wanted:
                        coords = ([node["coord"]] if node.get("coord") else []) + (node.get("coords") or [])
                        wanted[k["_id"]]["sources"].append({
                            "kind": node["_kind"], "id": node["_id"], "name": names.get(node["_id"]),
                            "file": rel, "dungeon": DUNGEON_FILES.get(rel),
                            "points": [p for p in (point(c) for c in coords) if p],
                            "raw": [c for c in coords if not point(c)]})
            for k, v in node.items():
                if k not in ("_kind", "_id"):
                    walk(v, rel, names)
        elif isinstance(node, list):
            for v in node:
                walk(v, rel, names)

    for path in sorted(root.rglob("*.lua")):
        rel = str(path.relative_to(root))
        if rel.startswith(".") or rel.startswith("expansion features"):
            continue
        src = path.read_text(errors="replace")
        names = {int(a): b.strip() for a, b in re.findall(r"[on]\((\d+), \{\s*--\s*([^\n]+)", src)}
        walk(ai.Parser(src).parse(), rel, names)
    return {"librarians": librarians, "milestones": milestones, "books": books}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--att", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = pathlib.Path(args.att) / ".contrib/.db/forever"
    feat = root / "expansion features"
    data = {
        "source": "AllTheThings contributor database (MIT licence), https://github.com/ATTWoWAddon/AllTheThings",
        "crates": import_crates((feat / "waylaid crates.lua").read_text()),
        "writs": import_writs((feat / "craftsman's writs.lua").read_text()),
        "library": import_library((feat / "library books.lua").read_text(), root),
    }
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    w = data["writs"]["writs"]
    print(f"crates: {len(data['crates']['quests'])} quests, {len(data['crates']['labels'])} labels; "
          f"writs: {len(w)} ({sum(1 for x in w if x['point'])} with a customer position); "
          f"library: {len(data['library']['books'])} books "
          f"({sum(1 for b in data['library']['books'] if b['sources'])} with a source)")


if __name__ == "__main__":
    main()
