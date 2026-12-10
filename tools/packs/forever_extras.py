"""Generate the Forever extras pack: Waylaid Crates, Craftsman's Writs and
library books (packs/AetherGuide_ForeverExtras/).

Reads tools/data/forever_extras.json (imported from AllTheThings by
forever_extras_import.py) and QuestieDB (tools/questdata.py) for dungeon
entrances and to cross-check writ customers that QuestieDB also knows.

Usage:
    python3 tools/packs/forever_extras.py [--questiedb PATH/TO/QuestieDB]

Planner.lua (4.0) hands the engine the writ and crate tables for /ag writs and
/ag crates (ForeverPlanner.lua): customers, items, ranks and Merchant's Favor
from the data; prices and fill costs are learned in game.

1.2.0: crate farm loops, one per faction and level band (10-19 ... 50-60).
Waylaid Crates drop from any creature level 10 and up (AllTheThings), so there
are no crate spawn points; each loop goes through the busiest spots of plain
(non-elite) monsters at that level in the zone, safe for the faction, that has
the most of them (QuestieDB spawns, class_extras.hostile_spawns), up to eight
stops in a short loop from the flight master. Every stop carries luck for the
Waylaid Crate, so the engine counts kills until one drops; no drop rate is
given (the data has none).

Only facts that are in the data go into the guides. What's missing is printed
at the end (and listed in packs/README.md).
"""
import argparse
import json
from collections import Counter
import pathlib
import sys

TOOLS = pathlib.Path(__file__).resolve().parent.parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import build_route as br  # noqa: E402
import questdata as qd  # noqa: E402

PACK_ID = "forever_extras"
PACK_TITLE = "Forever extras"
VERSION = "1.2.0"
FOLDER = ROOT / "packs" / "AetherGuide_ForeverExtras"
CATEGORY = "Forever extras"

ZONE = {
    1429: "Elwynn Forest", 1436: "Westfall", 1433: "Redridge Mountains", 1431: "Duskwood", 1426: "Dun Morogh",
    1432: "Loch Modan", 1437: "Wetlands", 1417: "Arathi Highlands", 1424: "Hillsbrad Foothills",
    1416: "Alterac Mountains", 1421: "Silverpine Forest", 1420: "Tirisfal Glades", 1422: "Western Plaguelands",
    1423: "Eastern Plaguelands", 1425: "The Hinterlands", 1418: "Badlands", 1427: "Searing Gorge",
    1428: "Burning Steppes", 1435: "Swamp of Sorrows", 1419: "Blasted Lands", 1430: "Deadwind Pass",
    1434: "Stranglethorn Vale", 1453: "Stormwind", 1455: "Ironforge", 1458: "Undercity", 1411: "Durotar",
    1412: "Mulgore", 1413: "The Barrens", 1438: "Teldrassil", 1439: "Darkshore", 1440: "Ashenvale",
    1441: "Thousand Needles", 1442: "Stonetalon Mountains", 1443: "Desolace", 1444: "Feralas",
    1445: "Dustwallow Marsh", 1446: "Tanaris", 1447: "Azshara", 1448: "Felwood", 1449: "Un'Goro Crater",
    1450: "Moonglade", 1451: "Silithus", 1452: "Winterspring", 1454: "Orgrimmar", 1456: "Thunder Bluff",
    1457: "Darnassus", 2548: "the Riverglades", 2652: "Shen'dralas", 2482: "Mount Hyjal",
}
# The lowest level each zone is meant for (the classic zone ranges); the
# library route takes books in level bands so every stop is reachable.
ZONE_LEVEL = {
    1453: 1, 1455: 1, 1458: 1, 1454: 1, 1429: 1, 1420: 1, 1436: 10, 1432: 10, 1421: 10, 1413: 10,
    1439: 10, 1442: 15, 1431: 18, 1440: 18, 1437: 20, 1441: 25, 1416: 30, 1417: 30, 1443: 30,
    1434: 30, 1445: 35, 1418: 35, 1435: 35, 1425: 40, 1446: 40, 1427: 43, 1447: 45, 1419: 45,
    1448: 48, 1428: 50, 1422: 51, 1423: 53, 1452: 55,
}
# (zones whose lowest level is under this, the level you start the trip at, label)
BANDS = [(15, 10, "Levels 10-20"), (25, 20, "Levels 20-30"), (35, 30, "Levels 30-40"), (45, 40, "Levels 40-50"),
         (99, 50, "Levels 50-60")]
# Travel order through the world, from each faction's library. Books in a
# band are visited in this zone order.
ZONE_ORDER = {
    "Alliance": [1453, 1429, 1436, 1431, 1430, 1434, 2548, 1433, 1435, 1419, 1428, 1427, 1418, 1432, 1455, 1437,
                 1417, 1424, 1416, 1421, 1425, 1422, 1423, 1445, 1413, 1441, 1446, 1449, 1451, 1444, 1443, 1442,
                 1440, 1439, 1450, 1448, 1447, 1452],
    "Horde": [1458, 1420, 1421, 1424, 1416, 1417, 1425, 1422, 1423, 1437, 1432, 1418, 1427, 1428, 1433, 2548,
              1435, 1419, 1430, 1431, 1436, 1434, 1454, 1413, 1442, 1441, 1445, 1446, 1449, 1451, 1444, 1443,
              1440, 1439, 1450, 1448, 1447, 1452],
}
# Book spots in the other faction's lands wait for a later trip (zone level + 10).
FAR = {"Alliance": {1421, 1413}, "Horde": {1436, 1432, 1439}}
CITY_NOTE = {"Alliance": "in the Mage Quarter of Stormwind", "Horde": "in the Magic Quarter of Undercity"}


def lua_val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua_val(x) for x in v) + " }"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {lua_val(x)}" for k, x in v.items()) + " }"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


STEP_ORDER = ["action", "skillName", "count", "oneTime", "questId", "zoneMapId", "x", "y", "radius", "faction", "profession", "itemId", "item",
              "dungeon", "optional", "gameWaypoint", "minLevel", "pre", "preNeed", "luck", "note"]
GUIDE_ORDER = ["id", "title", "category", "faction", "minLevel", "maxLevel", "pack", "repeatable", "protected"]
# The engine needs 2.0 (engine 20006) for CRAFT and HANDIN steps (AdaptiveProgress.lua).
MIN_ENGINE = 20006


def guide_lua(guide, steps):
    lines = ["AetherGuide:RegisterGuide({"]
    for k in GUIDE_ORDER:
        if guide.get(k) is not None:
            lines.append(f"    {k} = {lua_val(guide[k])},")
    lines.append("    steps = {")
    for s in steps:
        extra = set(s) - set(STEP_ORDER)
        assert not extra, extra
        lines.append("        { " + ", ".join(f"{k} = {lua_val(s[k])}" for k in STEP_ORDER if s.get(k) is not None) + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)


def write_file(name, header, guides):
    body = [f"-- AetherGuide_ForeverExtras/{name}",
            "-- Generated by tools/packs/forever_extras.py from AllTheThings' Forever data. Edit the generator, not this file.",
            *[f"-- {h}" for h in header],
            "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end", ""]
    for g, steps in guides:
        body.append(guide_lua(g, steps))
        body.append("")
    (FOLDER / name).write_text("\n".join(body))


def at(point):
    return {"zoneMapId": point[0], "x": round(point[1], 1), "y": round(point[2], 1)}


def nn_order(points, start):
    """Nearest-first order of (key, point) pairs, beginning near start."""
    left, out, here = list(points), [], start
    while left:
        nxt = min(left, key=lambda kp: br.dist(here, kp[1]))
        left.remove(nxt)
        out.append(nxt)
        here = nxt[1]
    return out


# --------------------------------------------------------------------------
# Waylaid Crates
# --------------------------------------------------------------------------
def crate_guides(data):
    quests = data["crates"]["quests"]
    labels = data["crates"]["labels"]
    sealed = [q for q in quests if q["sealedCrate"] and q["givers"]]
    label_q = {q["givers"] and next(iter(q["givers"])): q for q in quests if q["name"] == "Shipping Label"}
    worth = {}
    for q in sealed:
        kind = next(l["kind"] for l in labels if l.get("sealed") == q["sealedCrate"])
        tier = q["sealedCrateName"].split()[1].lower()
        worth[(kind, tier)] = q["favor"]
    kinds = {k: sorted({l["name"].split(" ")[-1] for l in labels if l["kind"] == k}) for k in ("Gathering", "Crafted")}
    values = "; ".join(
        f"{kind.lower()} crates ({', '.join(kinds[kind]).lower()}) {'/'.join(str(worth[(kind, t)]) for t in ('apprentice', 'journeyman', 'expert'))}"
        for kind in ("Gathering", "Crafted"))
    out = []
    for faction in ("Alliance", "Horde"):
        q0 = sealed[0]
        g = q0["givers"][faction]
        npc = q0["giverNames"][str(g["npc"])].split(" <")[0]
        where = ZONE[g["point"][0]]
        lbl = label_q[faction]
        steps = [
            dict(action="TRAVEL", **at(g["point"]), radius=15,
                 note=f"Waylaid Crates drop from creatures level 10 and up anywhere in the world, so you'll pick them up "
                      f"as you level. Open one, read its label, and fill it with one of the bundles the label lists to "
                      f"seal it. Then bring sealed crates to {npc} here in {where}, who pays Merchant's Favor for each "
                      f"(apprentice/journeyman/expert): {values}. Crafted crates are worth twice as much."),
            dict(action="HANDIN", oneTime=True, questId=lbl["id"], **at(lbl["givers"][faction]["point"]), itemId=lbl["startItem"],
                 note=f"Your first sealed crate puts a Shipping Label in your bags: read it, then hand it to {npc} "
                      f"for {lbl['favor']} Merchant's Favor."),
        ]
        for q in sorted(sealed, key=lambda q: q["favor"]):
            kind = next(l["kind"] for l in labels if l.get("sealed") == q["sealedCrate"]).lower()
            steps.append(dict(action="HANDIN", questId=q["id"], **at(q["givers"][faction]["point"]),
                              itemId=q["sealedCrate"],
                              note=f"Hand {npc} your {q['sealedCrateName']} ({kind}) for {q['favor']} Merchant's Favor."))
        out.append((dict(id=f"fx_crates_{faction.lower()}", title="Waylaid Crates", category=CATEGORY,
                         faction=faction, minLevel=10, maxLevel=60, pack=PACK_ID, repeatable=True,
                         protected=True), steps))
    return out


# --------------------------------------------------------------------------
# Crate farm loops (1.2.0)
# --------------------------------------------------------------------------
WAYLAID_CRATE = 248549          # the unopened Waylaid Crate (AllTheThings)
CRATE_BANDS = [(10, 19), (20, 29), (30, 39), (40, 49), (50, 60)]
CRATE_STOPS = 8


def crate_loops(data, db, report):
    """A loop per faction and level band through the busiest spots of plain monsters at that level, in the
    zone (safe for the faction) with the most of them. Waylaid Crates drop from any creature level 10 and up,
    so there are no crate spawn points to route to: more kills, more chances."""
    sys.path.insert(0, str(TOOLS / "packs"))
    import common as C
    import class_extras as CE
    spawns = CE.hostile_spawns(db)
    q0 = next(q for q in data["crates"]["quests"] if q["sealedCrate"] and q["givers"])
    out = []
    for faction in ("Alliance", "Horde"):
        npc = q0["giverNames"][str(q0["givers"][faction]["npc"])].split(" <")[0]
        for lo, hi in CRATE_BANDS:
            best = None
            for area, pts in spawns.items():
                if area not in db.area_to_map or not C.safe_for(area, faction):
                    continue
                cand = [p for p in pts if lo <= p[3] <= hi]
                if best is None or len(cand) > len(best[1]):
                    best = (area, cand)
            if not best or len(best[1]) < 20:
                report.append(f"crate loop {faction} {lo}-{hi}: no zone with enough monsters")
                continue
            area, cand = best
            stops = C.clusters([(x, y, n) for x, y, n, _ in cand], 4.0, CRATE_STOPS, 4)
            fm = C.flight_master_spot(db, area, faction)
            stops = C.tour(stops, start_near=fm)
            zone = C.zone_name(area)
            steps = []
            for i, (rep, group) in enumerate(stops):
                mobs = [n for n, _ in Counter(g[2] for g in group).most_common(12)]
                names = sorted({db.name("npc", n) for n in mobs[:3]})
                note = (f"Stop {i + 1} of {len(stops)}: {len(group)} monster spawns here ({', '.join(names)}). "
                        f"Kill what's around, then move on.")
                if i == 0:
                    note = (f"Crate farm for levels {lo}-{hi} in {zone}: a loop through the busiest spots of monsters "
                            f"at your level. Waylaid Crates drop from any creature level 10 and up, so there are no "
                            f"crate spots: the more you kill, the more chances. The data has no drop rate; "
                            f"AetherGuide counts your kills until a crate drops (/ag luck). " + note)
                if i == len(stops) - 1:
                    note += (f" That's the loop: it starts over. Fill and seal the crates you find, then take them "
                             f"to {npc} (the Waylaid Crates guide).")
                steps.append({"action": "TRAVEL", "zoneMapId": db.area_to_map[area], "x": round(rep[0], 1),
                              "y": round(rep[1], 1), "radius": 25,
                              "luck": {"itemId": WAYLAID_CRATE, "name": "Waylaid Crate", "mobIds": mobs},
                              "note": note})
            report.append(f"crate loop {faction} {lo}-{hi}: {zone}, {len(steps)} stops, {len(cand)} spawns")
            out.append((dict(id=f"fx_crate_loop_{faction.lower()}_{lo}", title=f"Crate farm: levels {lo}-{hi}",
                             category=CATEGORY, faction=faction, minLevel=lo, maxLevel=hi, pack=PACK_ID,
                             repeatable=True, protected=True), steps))
    return out


# --------------------------------------------------------------------------
# Craftsman's Writs
# --------------------------------------------------------------------------
RANK_ORDER = {"Journeyman": 1, "Expert": 2, "Artisan": 3}


def writ_guides(data, db):
    writs = data["writs"]["writs"]
    known = [w for w in writs if w["point"]]
    unknown = [w for w in writs if not w["point"]]
    out = []
    for faction in ("Alliance", "Horde"):
        mine = [w for w in known if w["faction"] in (None, faction)]
        order = ZONE_ORDER[faction]
        # Zone by zone in travel order, nearest first inside a zone.
        steps = []
        start = (order[0], 50.0, 50.0)
        for zone in sorted({w["point"][0] for w in mine}, key=order.index):
            here = [(w["id"], tuple(w["point"])) for w in mine if w["point"][0] == zone]
            for qid, p in nn_order(here, start):
                w = next(x for x in mine if x["id"] == qid)
                steps += writ_steps(w)
                start = p
        for w in sorted((w for w in unknown if w["faction"] in (None, faction)),
                        key=lambda w: (w["profession"], RANK_ORDER[w["rank"]], w["item"])):
            steps += writ_steps(w)
        out.append((dict(id=f"fx_writs_{faction.lower()}", title="Craftsman's Writs", category=CATEGORY,
                         faction=faction, minLevel=10, maxLevel=60, pack=PACK_ID, repeatable=True,
                         protected=True), steps))
    return out


def writ_steps(w):
    prof = w["profession"]
    item = w["item"]
    if w["point"]:
        place = at(w["point"])
        who = f"{w['customerName'].split(' <')[0]} in {ZONE[w['point'][0]]}"
    else:
        place = {"gameWaypoint": True}
        who = "the customer marked on your world map"
    # CRAFT is done when the items are in your bags; HANDIN when you turn the writ in
    # with that step in focus (a repeatable writ's old completion doesn't count).
    craft = dict(action="CRAFT", skillName=prof, count=w["count"], questId=w["id"], **place, profession=prof,
                 itemId=w["itemId"],
                 note=f"{w['name']} ({w['rank'].lower()} {prof.lower()}): make {w['count']} {item}.")
    bring = f" (made by {prof.lower()}; you can also buy one)"
    turnin = dict(action="HANDIN", skillName=prof, count=w["count"], questId=w["id"], **place, itemId=w["itemId"],
                  note=f"{w['name']}: bring {w['count']} {item}{bring} to {who}.")
    if w["faction"]:
        craft["faction"] = turnin["faction"] = w["faction"]
    return [craft, turnin]


# --------------------------------------------------------------------------
# Library books
# --------------------------------------------------------------------------
def book_spot(book, db):
    """(point, extra note) for where the book is found."""
    src = book["sources"][0]
    if src["dungeon"]:
        for area, (name, _, _, locs) in db.dungeons.items():
            if name == src["dungeon"] and locs:
                z, x, y = locs[0]
                return (db.area_to_map[z], x, y), f" It's inside {name}: this points at the entrance."
        raise SystemExit(f"no entrance for {src['dungeon']}")
    return tuple(src["points"][0]), ""


def library_guides(data, db):
    lib = data["library"]
    out = []
    for faction in ("Alliance", "Horde"):
        books = [b for b in lib["books"] if b["faction"] in (None, faction)]
        librarian = lib["librarians"][faction]
        lname = librarian["name"].split(" <")[0]
        order = ZONE_ORDER[faction]
        spots = {b["id"]: book_spot(b, db) for b in books}

        def band_of(b):
            zone = spots[b["id"]][0][0]
            lvl = ZONE_LEVEL[zone] + (10 if zone in FAR[faction] else 0)
            if b["sources"][0]["dungeon"]:
                lvl = max(lvl, 20)  # a dungeon: go with a group around level 20
            return next(i for i, (limit, _, _) in enumerate(BANDS) if lvl < limit)

        steps, handed, all_ids = [], 0, [b["id"] for b in books]
        milestones = sorted(lib["milestones"], key=lambda m: m["booksNeeded"])
        for i, (_, start_level, label) in enumerate(BANDS):
            band = [b for b in books if band_of(b) == i]
            if not band:
                continue
            here = (order[0], 50.0, 50.0)
            visit = []
            for zone in sorted({spots[b["id"]][0][0] for b in band}, key=order.index):
                pts = [(b["id"], spots[b["id"]][0]) for b in band if spots[b["id"]][0][0] == zone]
                for bid, p in nn_order(pts, here):
                    visit.append(next(b for b in band if b["id"] == bid))
                    here = p
            for n, b in enumerate(visit):
                p, extra = spots[b["id"]]
                src = b["sources"][0]
                intro = (f"{label}: {len(visit)} books on this trip, then back to {lname}. " if n == 0 else "")
                steps.append(dict(action="TRAVEL", **at(p), radius=10, dungeon=src["dungeon"], item=b["item"],
                                  note=f"{intro}Pick up {b['itemName']} from the {src['name'].lower()} here in "
                                       f"{ZONE[p[0]]}.{extra}"))
            for b in visit:
                ti = (b["turnin"] or {}).get(faction) or librarian
                tname = ti["name"].split(" <")[0]
                steps.append(dict(action="ACCEPT", questId=b["id"], **at(ti["point"]), itemId=b["item"],
                                  note=f"Right-click {b['itemName']} in your bags to start its quest "
                                       f"(skip this if you didn't find it)."))
                steps.append(dict(action="TURNIN", questId=b["id"], **at(ti["point"]),
                                  note=f"Hand {b['itemName']} to {tname} {CITY_NOTE[faction]} for a Comprehension Charm."))
            handed += len(visit)
            while milestones and milestones[0]["booksNeeded"] <= handed and (milestones[0]["minLevel"] or 0) <= start_level:
                m = milestones.pop(0)
                if m["booksNeeded"] > len(all_ids):
                    break
                steps.append(dict(action="ACCEPT", questId=m["id"], **at(librarian["point"]),
                                  minLevel=m["minLevel"], pre=all_ids, preNeed=m["booksNeeded"],
                                  note=f"Accept {m['name']} from {lname}: it needs {m['booksNeeded']} books handed in."))
                steps.append(dict(action="TURNIN", questId=m["id"], **at(librarian["point"]),
                                  note=f"Turn in {m['name']} to {lname} and pick your reward "
                                       f"({', '.join(m['rewards'])})."))
        out.append((dict(id=f"fx_library_{faction.lower()}", title="Library books", category=CATEGORY,
                         faction=faction, minLevel=10, maxLevel=60, pack=PACK_ID, protected=True), steps))
    return out


# --------------------------------------------------------------------------
# Planner data (/ag writs, /ag crates)
# --------------------------------------------------------------------------
def planner_lua(data):
    out = ["-- AetherGuide_ForeverExtras/Planner.lua",
           "-- Generated by tools/packs/forever_extras.py from AllTheThings' Forever data. Edit the generator, not this file.",
           "-- Writs and crates for the engine's planners (/ag writs, /ag crates).",
           "if not AetherGuide or not AetherGuide.RegisterPackData then return end", "",
           'AetherGuide:RegisterPackData("writs", {']
    for w in sorted(data["writs"]["writs"], key=lambda w: w["id"]):
        row = {"name": w["name"], "item": w["itemId"], "itemName": w["item"], "count": w["count"], "rank": w["rank"],
               "writ": w["writItem"], "coin": bool(w["coinPouch"])}
        if w["point"]:
            row.update(map=w["point"][0], x=round(w["point"][1], 1), y=round(w["point"][2], 1),
                       who=f"{w['customerName'].split(' <')[0]} in {ZONE[w['point'][0]]}")
        out.append(f"    [{w['id']}] = {{ " + ", ".join(f"{k} = {lua_val(v)}" for k, v in row.items()) + " },")
    out += ["})", "", 'AetherGuide:RegisterPackData("crates", {']
    favor = {q["sealedCrate"]: q["favor"] for q in data["crates"]["quests"] if q["sealedCrate"] and q["favor"]}
    for l in data["crates"]["labels"]:
        if l["sealed"] in favor:
            out.append(f"    [{l['item']}] = {{ name = {lua_val(l['name'])}, kind = {lua_val(l['kind'])}, "
                       f"sealed = {l['sealed']}, favor = {favor[l['sealed']]} }},")
    out += ["})", ""]
    return "\n".join(out)


# --------------------------------------------------------------------------
def report_gaps(data, db):
    gaps = []
    for w in data["writs"]["writs"]:
        if not w["point"]:
            gaps.append(f"writ {w['id']} {w['name']} ({w['profession']} {w['rank']}): no customer or position")
        elif w["customer"] and db.spawns("npc", w["customer"]):
            pts = [(db.area_to_map.get(a), x, y) for a, ps in db.spawns("npc", w["customer"]).items() for x, y in ps]
            best = min(br.dist(tuple(w["point"]), p) for p in pts)
            if best > br.NEAR:
                gaps.append(f"writ {w['id']} {w['name']}: AllTheThings and QuestieDB disagree on where "
                            f"{w['customerName']} stands ({best:.1f} map units apart)")
        if w["faction"]:
            gaps.append(f"writ {w['id']} {w['name']}: only a {w['faction']} version is known")
    for line in data["crates"]["unknown"]:
        if "no known" in line:
            gaps.append("crates: " + line.replace("TODO: ", ""))
    have = {f: sum(1 for b in data["library"]["books"] if b["faction"] in (None, f)) for f in ("Alliance", "Horde")}
    top = max(m["booksNeeded"] for m in data["library"]["milestones"])
    for f, n in have.items():
        if n < top:
            gaps.append(f"library: {f} can reach only {n} books, the last reward needs {top}")
    return gaps


def apply_overrides(data, extra):
    """Facts recorded in game (see packs/README.md) fill gaps in AllTheThings' data.
    writCustomers: { "questId": { "point": [uiMapID, x, y], "name": "Customer name" } }"""
    writs = {str(w["id"]): w for w in data["writs"]["writs"]}
    for qid, c in extra.get("writCustomers", {}).items():
        w = writs[qid]
        w["point"], w["customerName"] = c["point"], c["name"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", default="../QuestieDB")
    args = ap.parse_args()
    data = json.loads((TOOLS / "data" / "forever_extras.json").read_text())
    apply_overrides(data, json.loads((TOOLS / "data" / "forever_extras_overrides.json").read_text()))
    # Level requirements where Forever differs (tools/data/corrections.json, min_levels).
    fixes = json.loads((TOOLS / "data" / "corrections.json").read_text()).get("min_levels", {}).get("quests", {})
    for m in data["library"]["milestones"]:
        if str(m["id"]) in fixes:
            m["minLevel"] = int(fixes[str(m["id"])])
    db = qd.load(args.questiedb)
    FOLDER.mkdir(parents=True, exist_ok=True)
    crate_report = []
    files = [
        ("WaylaidCrates.lua", ["Where Waylaid Crates go and what each sealed crate pays, and farm loops by level."],
         crate_guides(data) + crate_loops(data, db, crate_report)),
        ("CraftsmansWrits.lua", ["Delivers every Craftsman's Writ you're carrying, zone by zone."], writ_guides(data, db)),
        ("LibraryBooks.lua", ["Every library book in level order, with trips back to the librarian."],
         library_guides(data, db)),
    ]
    ids = []
    for name, header, guides in files:
        write_file(name, header, guides)
        for g, steps in guides:
            ids.append(g["id"])
            print(f"{g['id']:24} {len(steps):4} steps")
    pack = [
        "-- AetherGuide_ForeverExtras/Pack.lua",
        "-- Generated by tools/packs/forever_extras.py. Edit the generator, not this file.",
        "if not AetherGuide or AetherGuide.API_VERSION ~= 1 or not AetherGuide.RegisterPack then return end",
        "",
        "AetherGuide:RegisterPack({",
        f"    id = {lua_val(PACK_ID)},",
        f"    title = {lua_val(PACK_TITLE)},",
        f"    version = {lua_val(VERSION)},",
        '    kind = "pack",',
        '    addon = "AetherGuide_ForeverExtras",',
        "    routeSchema = 2,",
        "    guides = {",
        *[f"        {lua_val(i)}," for i in ids],
        "    },",
        "})",
        "",
    ]
    (FOLDER / "Pack.lua").write_text("\n".join(pack))
    (FOLDER / "Planner.lua").write_text(planner_lua(data))
    toc = [
        "## Interface: 16001",
        "## Title: AetherGuide - Forever extras",
        "## Notes: Waylaid Crates, Craftsman's Writs and library books for WoW: Forever, with writ and crate planners.",
        "## Author: Jon",
        f"## Version: {VERSION}",
        "## Dependencies: AetherGuide",
        "## X-Part-Of: AetherGuide",
        f"## X-AetherGuide-MinEngine: {MIN_ENGINE}",
        "## LoadOnDemand: 1",
        "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon",
        "",
        "## Category: Quests & Leveling",
        "",
        "WaylaidCrates.lua",
        "CraftsmansWrits.lua",
        "LibraryBooks.lua",
        "Planner.lua",
        "Pack.lua",
        "",
    ]
    (FOLDER / "AetherGuide_ForeverExtras.toc").write_text("\n".join(toc))
    for line in crate_report:
        print(line)
    gaps = report_gaps(data, db)
    print(f"\n{len(gaps)} gaps in the data:")
    for g in gaps:
        print("  " + g)


if __name__ == "__main__":
    main()
