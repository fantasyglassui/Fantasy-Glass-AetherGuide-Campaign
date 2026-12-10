"""Explorer and achievements pack (3.0): every area of every zone, in loops.

For Forever's "Explore Eastern Kingdoms", "Explore Kalimdor" and "Explore
Azeroth" achievements: each zone's exploration areas (AllTheThings' zone files,
explorationHeader) at their positions (AllTheThings' harvested exploration
positions, or its estimated ones from the map overlays where none was
harvested), ordered into a short loop per zone. Zones are grouped by continent
and level, one guide per group, per faction; the other faction's capitals are
optional stops with a warning.

    python3 tools/packs/explorer.py --att ../AllTheThings
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C  # noqa: E402
import packlib as pl  # noqa: E402

PACK = {"id": "explorer", "title": "Explorer and achievements", "version": "1.3.0", "kind": "pack",
        "addon": "AetherGuide_Explorer", "routeSchema": 2, "author": "Fantasy Glass UI"}
FOLDER = "AetherGuide_Explorer"
CATEGORY = "Explorer and achievements"
OUT = pl.ROOT / "packs" / FOLDER
DB = ".contrib/.db/forever"
HARVESTED = DB + "/.config/exploration/ExplorationAreaPositionDB.lua"
ESTIMATED = DB + "/.config/exploration/ExplorationPositions.lua"
CAPITALS = {"Alliance": {1453, 1455, 1457}, "Horde": {1454, 1456, 1458}}
# Zone level bands (classic zones; Forever's new zones by their quest levels).
LEVELS = {1429: 1, 1426: 1, 1438: 1, 1411: 1, 1412: 1, 1420: 1, 2521: 1, 1432: 10, 1436: 10, 1439: 10, 1413: 10,
          1421: 10, 1433: 15, 1442: 15, 1440: 18, 1437: 20, 1431: 18, 1424: 20, 1441: 25, 1443: 30, 1416: 30,
          1417: 30, 1434: 30, 1445: 35, 1418: 35, 1435: 35, 2548: 35, 1444: 40, 1425: 40, 1446: 40, 1427: 43,
          1447: 45, 1419: 45, 1449: 48, 1448: 48, 1428: 50, 1422: 51, 1423: 53, 1452: 53, 1451: 55, 1450: 55,
          2652: 50, 2482: 58, 1430: 50, 1453: 1, 1455: 1, 1457: 1, 1454: 1, 1456: 1, 1458: 1}
GROUPS = [("Eastern Kingdoms", 0, 29, "ek_low"), ("Eastern Kingdoms", 30, 60, "ek_high"),
          ("Kalimdor", 0, 29, "k_low"), ("Kalimdor", 30, 60, "k_high")]
NEW_ZONES = {2521, 2548, 2652, 2482}


def lua_positions(text):
    """{areaID: {uiMap: (x, y)}} from either positions file (first point of each)."""
    out = {}
    flat = re.sub(r"\s+", "", text)
    starts = [m for m in re.finditer(r"\[(\d+)\]=\{(?=\[\d+\]=\{\{)", flat)]
    for i, m in enumerate(starts):
        chunk = flat[m.end():starts[i + 1].start() if i + 1 < len(starts) else len(flat)]
        for mm in re.finditer(r"\[(\d+)\]=\{\{([\d.]+),([\d.]+)", chunk):
            out.setdefault(int(m.group(1)), {}).setdefault(int(mm.group(1)), (float(mm.group(2)), float(mm.group(3))))
    return out


def zone_areas(att_root, uimap):
    """[(uiMap, zone name, [(areaID, area name)])] from the zone files."""
    out = []
    for f in sorted((pathlib.Path(att_root) / DB / "zones").rglob("*.lua")):
        text = f.read_text()
        m = re.search(r"maproot\((?:MAP\.(?:EASTERN_KINGDOMS|KALIMDOR),\s*)?MAP\.([A-Z_]+)", text)
        if not m or m.group(1) not in uimap:
            continue
        head = re.search(r"explorationHeader\(\{(.*?)\n\t\t\}\)", text, re.S) or \
            re.search(r"explorationHeader\(\{(.*?)\}\)", text, re.S)
        if not head:
            continue
        areas = [(int(a), C.att_name(n.strip())) for a, n in re.findall(r"exploration\((\d+)\),?\s*--\s*([^\n]+)", head.group(1))]
        if areas:
            name = re.sub(r"^\d+ - ", "", f.stem).title().replace("'S", "'s")
            out.append((uimap[m.group(1)], name, areas))
    return out


def continent(m):
    sys.path.insert(0, str(pl.ROOT / "tools" / "packs"))
    import routes
    return routes.continent(m)


def build(att_root):
    sys.path.insert(0, str(pl.ROOT / "tools"))
    import att_world
    harvested = lua_positions((pathlib.Path(att_root) / HARVESTED).read_text())
    estimated = lua_positions((pathlib.Path(att_root) / ESTIMATED).read_text())
    zones = zone_areas(att_root, att_world.UIMAP)
    report, files = [], []
    places = {}
    for m, zname, areas in zones:
        for aid, aname in areas:
            pt = (harvested.get(aid) or {}).get(m) or (estimated.get(aid) or {}).get(m)
            if pt:
                places.setdefault(m, []).append((aid, round(pt[0], 1), round(pt[1], 1), aname))
    for faction in ("Alliance", "Horde"):
        enemy = CAPITALS["Horde" if faction == "Alliance" else "Alliance"]
        guides = []
        groups = GROUPS + [("Forever's new zones", 0, 60, "new")]
        for cont, lo, hi, key in groups:
            steps = []
            members = [z for z in zones if (z[0] in NEW_ZONES if key == "new" else
                                             z[0] not in NEW_ZONES and continent(z[0]) == cont
                                             and lo <= LEVELS.get(z[0], 99) <= hi)]
            members.sort(key=lambda z: (LEVELS.get(z[0], 99), z[1]))
            for m, zname, areas in members:
                pts = []
                for aid, aname in areas:
                    p = (harvested.get(aid) or {}).get(m) or (estimated.get(aid) or {}).get(m)
                    if p:
                        pts.append((p[0], p[1], aname))
                    else:
                        report.append(f"{zname}: no position for {aname}")
                if not pts:
                    continue
                stops = C.tour([(p, [p]) for p in pts])
                for i, (p, _) in enumerate(stops):
                    s = {"action": "TRAVEL", "zoneMapId": m, "x": round(p[0], 1), "y": round(p[1], 1), "radius": 30,
                         "note": f"Explore {p[2]} ({zname})." + (f" {len(stops)} areas to find in {zname}." if i == 0 else "")}
                    if m in enemy:
                        s["optional"] = True
                        s["warn"] = "Enemy city: guards will attack you."
                    steps.append(s)
            if not steps:
                continue
            ach = {"Eastern Kingdoms": "Explore Eastern Kingdoms", "Kalimdor": "Explore Kalimdor"}.get(cont)
            title = f"Explore {cont} ({lo}-{hi})" if key != "new" else "Explore Forever's new zones"
            intro = (f"{title}: every area of each zone, one loop per zone." +
                     (f" Together with the other {cont} guide this is the {ach} achievement, part of Explore Azeroth."
                      if ach else " Zephras Isle, the Riverglades, Shen'dralas and Mount Hyjal."))
            first = steps[0]
            steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                             "radius": 60, "optional": True, "note": intro})
            guides.append(({"id": f"explore_{faction.lower()}_{key}", "title": title, "category": CATEGORY,
                            "pack": PACK["id"], "faction": faction, "minLevel": max(1, lo), "maxLevel": 60,
                            "repeatable": False, "protected": True}, steps))
            report.append(f"{faction} {title}: {len(members)} zones, {len(steps) - 1} areas")
        files.append((f"Explorer_{faction}.lua", guides))
    return files, report, places


def places_lua(places, notes):
    """Places.lua: each zone's exploration areas (for the engine's unexplored
    areas on the world map, roadmap #189) and a short note per zone (#190).
    Older engines without these calls skip the file."""
    out = ["if not AetherGuide.RegisterExplorationAreas then return end", ""]
    for m in sorted(places):
        rows = ", ".join("{ area = %d, x = %s, y = %s, name = %s }" % (a, x, y, pl.val(n)) for a, x, y, n in places[m])
        out.append(f"AetherGuide:RegisterExplorationAreas({m}, {{ {rows} }})")
    out += ["", "AetherGuide:RegisterPlaceNotes({"]
    out += [f"    [{m}] = {pl.val(notes[m])}," for m in sorted(notes)]
    out.append("})")
    return "\n".join(out)


def load_notes():
    import json
    data = json.loads((pl.ROOT / "tools" / "data" / "explorer_lore.json").read_text())
    return {int(k): v for k, v in data["notes"].items()}


def write_pack(files, places=None, secrets=None):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/explorer.py"
    ids, names = [], []
    for fname, guides in files:
        body = "\n\n".join(pl.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        names.append(fname)
    if places is not None:
        (OUT / "Places.lua").write_text(pl.file_header(f"{FOLDER}/Places.lua", gen) + places_lua(places, load_notes()) + "\n")
        names.append("Places.lua")
    if secrets is not None:
        import explorer_more
        (OUT / "Secrets.lua").write_text(pl.file_header(f"{FOLDER}/Secrets.lua", gen) + explorer_more.secrets_lua(secrets) + "\n")
        names.append("Secrets.lua")
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = ["## Interface: 16001", "## Title: AetherGuide - Explorer and achievements",
           "## Notes: Every area of every zone in short loops, for the exploration achievements; every quest in each zone, Forever's new zones too.",
           "## Author: Jon", f"## Version: {PACK['version']}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
           "## X-AetherGuide-MinEngine: 30000", "## X-AetherGuide-Places: 1", "## LoadOnDemand: 1",
           "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling", ""]
    (OUT / f"{FOLDER}.toc").write_text("\n".join(toc + names + ["Pack.lua"]) + "\n")
    (OUT / "THIRD_PARTY_NOTICES.txt").write_text(
        "AetherGuide Explorer and achievements pack: third-party data\n\n"
        "The exploration areas of each zone and their positions come from\n"
        "AllTheThings' Forever data (MIT licence, https://github.com/ATTWoWAddon/AllTheThings).\n\n"
        "The zone history notes in Places.lua are AetherGuide's own writing.\n\n"
        "The zone completionist guides are built from facts in the QuestieDB database\n"
        "(https://github.com/Questie/Questie: quest IDs, givers and positions), used with\n"
        "the Questie team's permission. Questie's name and logo are theirs; this add-on\n"
        "isn't made or endorsed by the Questie team. Some quest giver positions come from\n"
        "AllTheThings' contributor database (MIT licence).\n\n"
        "The Forever completionist guides (Forever's new zones) are built from\n"
        "AllTheThings' contributor database (MIT licence): quest IDs, givers, their\n"
        "positions, levels and chains.\n\n"
        "The Skyborne guides (the Dawn Waker and the Skyborne quests after the journey)\n"
        "are built from AllTheThings' Forever data (MIT licence): positions, items and\n"
        "quest IDs. The notes are AetherGuide's own words.\n\n"
        "The lore chain guides follow quest chains from QuestieDB (used with the Questie\n"
        "team's permission); the story notes are AetherGuide's own writing.\n\n"
        "The world secrets (Secrets_*.lua, Secrets.lua) are spots from AllTheThings'\n"
        "Forever data (MIT licence); the notes are AetherGuide's own words.\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--att", required=True)
    ap.add_argument("--questiedb", required=True, help="for the zone completionist guides")
    ap.add_argument("--att-world", required=True, help="tools/data/att_world.json, for the zone completionist guides")
    args = ap.parse_args()
    files, report, places = build(args.att)
    import completionist
    import corrections
    import questdata as qd
    import forever_completionist
    db = qd.DB(args.questiedb)
    att_world = corrections.load_att_world(args.att_world)["quests"]
    files += completionist.build_files(db, att_world, report)
    files += forever_completionist.build_files(db, report, att_world)
    import secret_quests
    files += secret_quests.build_files(db, att_world, report)
    import explorer_more
    files += explorer_more.skyborne_files(args.att, db, report)
    files += explorer_more.lore_chain_files(db, att_world, report)
    sfiles, secrets = explorer_more.secret_guides(explorer_more.ATT(args.att), db, report)
    files += sfiles
    files += explorer_more.forever_files(args.att, report)
    write_pack(files, places, secrets)
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
