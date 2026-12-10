"""Treasure and rare hunter pack (3.0): rares and treasures, a loop per zone.

From AllTheThings' Forever zone files (MIT): each zone's RARES (creature, its
spawn points, what it drops and any note on when it spawns) and TREASURES
(object, where it is, what's inside). Each zone becomes a loop: treasures at
their spot, rares at the spawn point nearest the loop with the others named.
Levels come from QuestieDB where it knows the creature. Zones are grouped by
continent and level, as in the Explorer pack.

Also (4.0):
- Drops.lua: which item each rare can drop (AllTheThings), for the engine's
  wanted-drop alerts (/ag want, RareWatch.lua).
- Vendor treasures: every vendor AllTheThings marks as selling something in
  limited stock (isLimited), a loop per continent. How many are in stock and
  how soon they come back is learned in game from your own visits
  (VendorStock.lua); no restock time is written here.

    python3 tools/packs/treasure.py --questiedb ../QuestieDB --att ../AllTheThings
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C  # noqa: E402
import packlib as pl  # noqa: E402
import explorer as X  # noqa: E402
import questdata as qd  # noqa: E402

PACK = {"id": "treasure", "title": "Treasure and rare hunter", "version": "1.3.0", "kind": "pack",
        "addon": "AetherGuide_Treasure", "routeSchema": 2, "author": "Fantasy Glass UI"}
FOLDER = "AetherGuide_Treasure"
CATEGORY = "Treasure and rare hunter"
OUT = pl.ROOT / "packs" / FOLDER
RARE_DROPS = {}  # npc -> [item IDs], filled by build()
RARE_SPAWNS = {}  # npc -> (name, uiMap, x, y, level), filled by build() (4.5, rare spawn alerts)


def section(text, name):
    m = re.search(r"\bn\(" + name + r",\s*\{", text)
    if not m:
        return ""
    i, depth = m.end(), 1
    while depth and i < len(text):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return text[m.end():i - 1]


def entries(body, kind):
    """[(id, name, body)] for each top-level n(...) or o(...) in a section."""
    out = []
    for m in re.finditer(r"(?m)^\t\t\t" + kind + r"\((\d+),\s*\{\s*--\s*([^\n]+)\n", body):
        i, depth = m.end(), 1
        while depth and i < len(body):
            depth += {"{": 1, "}": -1}.get(body[i], 0)
            i += 1
        out.append((int(m.group(1)), C.att_name(m.group(2).strip()), body[m.end():i - 1]))
    return out


def points(body, uimap):
    return [(uimap[mp], float(x), float(y)) for x, y, mp in
            re.findall(r"\{\s*([\d.]+),\s*([\d.]+),\s*MAP\.([A-Z_]+)\s*\}", body) if mp in uimap]


def drops(body, db, att):
    ids = [int(i) for i in re.findall(r"\bi\((\d+)\)", body)]
    return [pl.item_name(db, att, i) for i in ids]


def build(db, att, att_root):
    sys.path.insert(0, str(pl.ROOT / "tools"))
    import att_world
    uimap = att_world.UIMAP
    zones = []
    for f in sorted((pathlib.Path(att_root) / X.DB / "zones").rglob("*.lua")):
        text = f.read_text()
        m = re.search(r"maproot\((?:MAP\.(?:EASTERN_KINGDOMS|KALIMDOR),\s*)?MAP\.([A-Z_]+)", text)
        if not m or m.group(1) not in uimap:
            continue
        zm = uimap[m.group(1)]
        zname = re.sub(r"^\d+ - ", "", f.stem).title().replace("'S", "'s")
        stops = []
        for oid, name, body in entries(section(text, "TREASURES"), "o"):
            pts = [p for p in points(body, uimap) if p[0] == zm]
            if pts:
                inside = drops(body, db, att)
                stops.append(((pts[0][1], pts[0][2]), "treasure", name, inside, None, len(pts)))
        for nid, name, body in entries(section(text, "RARES"), "n"):
            pts = [p for p in points(body, uimap) if p[0] == zm]
            if not pts:
                continue
            n = db.npcs.get(nid) or {}
            lvl = n.get("minLevel")
            ids = sorted({int(i) for i in re.findall(r"\bi\((\d+)\)", body)})
            if ids:
                RARE_DROPS[nid] = sorted(set(RARE_DROPS.get(nid, [])) | set(ids))
            RARE_SPAWNS.setdefault(nid, (name, zm, pts[0][1], pts[0][2], lvl))
            desc = re.search(r'description\s*=\s*"((?:[^"\\]|\\.)*)"', body)
            stops.append(((pts[0][1], pts[0][2]), "rare", name, drops(body, db, att), lvl, len(pts),
                          desc.group(1) if desc else None, pts))
        if stops:
            zones.append((zm, zname, stops))
    report, files = [], []
    for faction in ("Alliance", "Horde"):
        enemy = X.CAPITALS["Horde" if faction == "Alliance" else "Alliance"]
        guides = []
        for cont, lo, hi, key in X.GROUPS + [("Forever's new zones", 0, 60, "new")]:
            members = [z for z in zones if (z[0] in X.NEW_ZONES if key == "new" else
                                             z[0] not in X.NEW_ZONES and X.continent(z[0]) == cont
                                             and lo <= X.LEVELS.get(z[0], 99) <= hi) and z[0] not in enemy]
            members.sort(key=lambda z: (X.LEVELS.get(z[0], 99), z[1]))
            steps, n_rare, n_chest = [], 0, 0
            for zm, zname, stops in members:
                order = C.tour([(s[0], [s]) for s in stops])
                for i, (pt, (s,)) in enumerate(order):
                    what = C.name_list(s[3][:3]) if s[3] else None
                    if s[1] == "treasure":
                        n_chest += 1
                        note = f"Treasure: {s[2]}" + (f" (inside: {what})" if what else "") + "."
                    else:
                        n_rare += 1
                        lvl = f", level {s[4]}" if s[4] else ""
                        more = f" It has {s[5]} spawn points around {zname}; this is one." if s[5] > 1 else ""
                        note = f"Rare: {s[2]}{lvl}" + (f", drops {what}" if what else "") + "." + more
                        if s[6] and not s[6].startswith("This item"):
                            note += " " + s[6].replace('\\"', '"')
                    if i == 0:
                        note = f"{zname}: {len(order)} stop{'s' if len(order) != 1 else ''}. " + note
                    steps.append({"action": "TRAVEL", "zoneMapId": zm, "x": round(pt[0], 1), "y": round(pt[1], 1),
                                  "radius": 40 if s[1] == "rare" else 15, "optional": True, "note": note})
            if key == "new":
                import treasure_more
                steps += treasure_more.forever_steps(att_root, faction)
            if not steps:
                continue
            title = f"Treasures and rares: {cont} ({lo}-{hi})" if key != "new" else "Treasures and rares: Forever's new zones"
            first = steps[0]
            steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                             "radius": 60, "optional": True,
                             "note": f"{title}: a loop per zone. Rares aren't always up: if one's not there, move on "
                                     f"and check again next time you pass."})
            guides.append(({"id": f"treasure_{faction.lower()}_{key}", "title": title, "category": CATEGORY,
                            "pack": PACK["id"], "faction": faction, "minLevel": max(1, lo), "maxLevel": 60,
                            "repeatable": True, "protected": True}, steps))
            report.append(f"{faction} {title}: {len(members)} zones, {n_rare} rares, {n_chest} treasures")
        files.append((f"Treasure_{faction}.lua", guides))
    return files, report


def vendor_guides(db, att, att_root, report):
    """Vendors with limited-stock items (AllTheThings' isLimited), a loop per
    continent and faction. Each step's item is the best of what that vendor
    sells in limited stock; the engine notes its stock on your visits."""
    sys.path.insert(0, str(pl.ROOT / "tools"))
    import att_world
    uimap = att_world.UIMAP
    vendors = []
    for f in sorted((pathlib.Path(att_root) / X.DB / "zones").rglob("*.lua")):
        text = f.read_text()
        m = re.search(r"maproot\((?:MAP\.(?:EASTERN_KINGDOMS|KALIMDOR),\s*)?MAP\.([A-Z_]+)", text)
        if not m or m.group(1) not in uimap:
            continue
        zm = uimap[m.group(1)]
        zname = re.sub(r"^\d+ - ", "", f.stem).title().replace("'S", "'s")
        for nid, name, body in entries(section(text, "VENDORS"), "n"):
            lim = []
            for i in re.findall(r"\bi\((\d+),\s*\{[^{}]*isLimited\s*=\s*true", body):
                if int(i) not in lim:
                    lim.append(int(i))
            pts = [p for p in points(body, uimap) if p[0] == zm]
            if not lim or not pts:
                continue
            side = "Alliance" if "ALLIANCE_ONLY" in body else "Horde" if "HORDE_ONLY" in body else None
            best = max(lim, key=lambda i: ((att.get(i) or {}).get("q", 0), -lim.index(i)))
            vendors.append((zm, zname, (pts[0][1], pts[0][2]), nid, name.split(" <")[0], side, lim, best))
    files = []
    for faction in ("Alliance", "Horde"):
        enemy = X.CAPITALS["Horde" if faction == "Alliance" else "Alliance"]
        guides = []
        for cont, key in (("Eastern Kingdoms", "ek"), ("Kalimdor", "k"), ("Forever's new zones", "new")):
            mine = [v for v in vendors if v[5] in (None, faction) and v[0] not in enemy and
                    ((v[0] in X.NEW_ZONES) if key == "new" else (v[0] not in X.NEW_ZONES and X.continent(v[0]) == cont))]
            if not mine:
                continue
            steps = []
            zones = sorted({v[0] for v in mine}, key=lambda z: (X.LEVELS.get(z, 99), z))
            for zm in zones:
                here = [v for v in mine if v[0] == zm]
                for i, (pt, (v,)) in enumerate(C.tour([(v[2], [v]) for v in here])):
                    what = C.name_list([pl.item_name(db, att, x) for x in v[6][:4]])
                    more = f" and {len(v[6]) - 4} more" if len(v[6]) > 4 else ""
                    note = (f"{v[4]} sells {what}{more} in limited stock. Talk to them: how many they have "
                            f"is noted, and when they restock is learned from your visits (/ag stock).")
                    if i == 0:
                        note = f"{v[1]}: {len(here)} vendor{'s' if len(here) != 1 else ''}. " + note
                    steps.append({"action": "TRAVEL", "zoneMapId": zm, "x": round(pt[0], 1), "y": round(pt[1], 1),
                                  "radius": 10, "optional": True, "item": v[7], "note": note})
            title = f"Vendor treasures: {cont}"
            guides.append(({"id": f"treasure_vendors_{faction.lower()}_{key}", "title": title, "category": CATEGORY,
                            "pack": PACK["id"], "faction": faction, "minLevel": 1, "maxLevel": 60,
                            "repeatable": True, "protected": True}, steps))
            report.append(f"{faction} {title}: {len(mine)} vendors, {len(steps)} steps")
        files.append((f"Vendors_{faction}.lua", guides))
    return files


def drops_lua():
    rows = [f"    [{nid}] = {{ {', '.join(str(i) for i in ids)} }}," for nid, ids in sorted(RARE_DROPS.items())]
    return ("-- AetherGuide_Treasure/Drops.lua\n"
            "-- Generated by tools/packs/treasure.py from AllTheThings' Forever data. Edit the generator, not this file.\n"
            "-- What each rare can drop, for wanted-drop alerts (/ag want).\n"
            "if not AetherGuide or not AetherGuide.RegisterPackData then return end\n\n"
            "AetherGuide:RegisterPackData(\"rareDrops\", {\n" + "\n".join(rows) + "\n})\n")


def write_pack(files):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/treasure.py"
    ids, names = [], []
    for fname, guides in files:
        body = "\n\n".join(pl.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        names.append(fname)
    (OUT / "Drops.lua").write_text(drops_lua())
    names.append("Drops.lua")
    import treasure_more
    (OUT / "Rares.lua").write_text(treasure_more.rares_lua(RARE_SPAWNS))
    names.append("Rares.lua")
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = ["## Interface: 16001", "## Title: AetherGuide - Treasure and rare hunter",
           "## Notes: Rare monsters and treasures in a loop for each zone, with what they drop; WANTED posters and elite quests by level; vendors with limited-stock treasures.",
           "## Author: Jon", f"## Version: {PACK['version']}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
           "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1",
           "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling", ""]
    (OUT / f"{FOLDER}.toc").write_text("\n".join(toc + names + ["Pack.lua"]) + "\n")
    (OUT / "THIRD_PARTY_NOTICES.txt").write_text(
        "AetherGuide Treasure and rare hunter pack: third-party data\n\n"
        "Rares, treasures, their positions and drops come from AllTheThings' Forever\n"
        "data (MIT licence, https://github.com/ATTWoWAddon/AllTheThings). Creature\n"
        "levels come from the QuestieDB database (https://github.com/Questie/Questie),\n"
        "used with the Questie team's permission.\n\n"
        "The bounty and elite quest guides are built from facts in the QuestieDB database\n"
        "(quest IDs, givers and positions, monster ranks and levels), used with the\n"
        "Questie team's permission. Questie's name and logo are theirs; this add-on isn't\n"
        "made or endorsed by the Questie team. Some quest giver positions come from\n"
        "AllTheThings' contributor database (MIT licence).\n\n"
        "The chest routes are built from the chest spawn points in the QuestieDB\n"
        "database, used with the Questie team's permission.\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att", required=True)
    ap.add_argument("--att-world", required=True, help="tools/data/att_world.json, for the bounty and elite guides")
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    att = pl.load_att_items(args.att)
    files, report = build(db, att, args.att)
    import bounties
    import corrections
    files += bounties.build_files(db, corrections.load_att_world(args.att_world)["quests"], report)
    files += vendor_guides(db, att, args.att, report)
    import treasure_more
    files += treasure_more.chest_files(db, report)
    write_pack(files)
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
