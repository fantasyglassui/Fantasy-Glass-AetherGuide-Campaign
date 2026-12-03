"""Mounts and pets pack (3.0).

Guides, one set per faction:
- Your first mount (40): Forever's "Your First ..." mount quests for each race
  of the faction (AllTheThings' character/mounts.lua): the breeder who gives it
  and where the mounts to choose from stand. Steps carry the race filter.
- Your epic mount (60): Forever's "An Epic Ride" quests, the same way.
- Class mounts: the Warlock's Felsteed (40), whole chain, planned with
  packlib.Router from QuestieDB (class filters from the quests). The
  Dreadsteed and Charger chains are tried too, but both end inside a dungeon
  (Dire Maul, Scholomance) where QuestieDB has no turn-in position, so they're
  left out until the data has one.
- Pets: every companion pet a vendor sells (BUY steps at the vendor), the pets
  quests give (those quests, with lead-ins), and the pets that drop from
  monsters (a farm spot where the droppers are thickest). Pets come from
  AllTheThings' item export (companion pets); vendors, quests and drops from
  QuestieDB.

    python3 tools/packs/mounts_pets.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C  # noqa: E402
import packlib as pl  # noqa: E402
import corrections  # noqa: E402
import questdata as qd  # noqa: E402

PACK = {"id": "mounts_pets", "title": "Mounts and pets", "version": "1.0.0", "kind": "pack",
        "addon": "AetherGuide_MountsPets", "routeSchema": 2, "author": "Fantasy Glass UI"}
FOLDER = "AetherGuide_MountsPets"
CATEGORY = "Mounts and pets"
OUT = pl.ROOT / "packs" / FOLDER
MOUNTS_FILE = ".contrib/.db/forever/character/mounts.lua"
RACE = {"HUMAN": "Human", "DWARF": "Dwarf", "NIGHTELF": "NightElf", "GNOME": "Gnome", "ORC": "Orc",
        "UNDEAD": "Scourge", "TAUREN": "Tauren", "TROLL": "Troll",
        # The Skyborne race's token as the game gives it (UnitRace); not confirmed in game yet.
        "SKYBORNE_ALLIANCE": "Skyborne", "SKYBORNE_HORDE": "Skyborne"}
SIDE = {"HUMAN": "Alliance", "DWARF": "Alliance", "NIGHTELF": "Alliance", "GNOME": "Alliance",
        "SKYBORNE_ALLIANCE": "Alliance", "ORC": "Horde", "UNDEAD": "Horde", "TAUREN": "Horde", "TROLL": "Horde",
        "SKYBORNE_HORDE": "Horde"}
UIMAP = None   # filled from att_world.UIMAP
CLASS_MOUNTS = [("WARLOCK", "warlock_felsteed", "Felsteed (Warlock, 40)", ["Summon Felsteed"]),
                ("WARLOCK", "warlock_dreadsteed", "Dreadsteed (Warlock, 60)", ["Dreadsteed of Xoroth"]),
                ("PALADIN", "paladin_charger", "Charger (Paladin, 60)", ["Judgment and Redemption"])]


def slug(f):
    return f.lower()


def att_quest_blocks(text):
    out = {}
    for m in re.finditer(r"\bq\((\d+),\s*\{\s*--\s*([^\n]*)\n", text):
        i, depth = m.end(), 1
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        out[int(m.group(1))] = (m.group(2).strip(), text[m.end():i - 1])
    return out


def coord(body):
    c = re.search(r"coord\s*=\s*\{\s*([\d.]+),\s*([\d.]+),\s*MAP\.([A-Z_]+)", body)
    if not c:
        return None
    m = UIMAP.get(c.group(3))
    return (m, float(c.group(1)), float(c.group(2))) if m else None


def mount_quests(att_root, faction, level):
    """[(quest id, name, giver name, giver point, choices, choice point, races)] for one faction and level."""
    text = (pathlib.Path(att_root) / MOUNTS_FILE).read_text()
    out = []
    for qid, (name, body) in att_quest_blocks(text).items():
        lvl = re.search(r"\blvl\s*=\s*(\d+)", body)
        races = re.search(r"races\s*=\s*\{([^}]*)\}", body)
        if not lvl or int(lvl.group(1)) != level or not races:
            continue
        rs = [r.strip() for r in races.group(1).split(",") if r.strip()]
        if not rs or any(SIDE.get(r) != faction for r in rs):
            continue
        giver = re.search(r"qg\s*=\s*\d+,\s*--\s*([^\n<]+)", body)
        head = body.split("groups", 1)[0]
        gpoint = coord(head)
        choices = re.findall(r"objective\(\d+,\s*\{\s*--\s*0/1\s+([^\n]+)", body)
        cpoint = None
        for ob in re.finditer(r"objective\(\d+,\s*\{(.*?)\}\),", body, re.S):
            cpoint = cpoint or coord(ob.group(1))
        out.append((qid, name, giver.group(1).strip() if giver else None, gpoint, [re.sub(r"^Inspect the ", "", c.strip()) for c in choices],
                    cpoint, sorted({RACE[r] for r in rs})))
    return sorted(out)


def mount_guide(att_root, db, faction, level, title, intro, report):
    steps, seen = [], set()
    for qid, name, giver, gpoint, choices, cpoint, races in mount_quests(att_root, faction, level):
        start = gpoint or cpoint
        if not start:
            report.append(f"{faction} {name}: no position for the giver or the mounts yet, left out")
            continue
        who = f" from {giver}" if giver else ""
        # A race with more than one breeder (Humans: Elwynn and the Wetlands): the
        # first is the route, the others are optional, in case one is closer.
        alt = tuple(races) in seen
        seen.add(tuple(races))
        mark = len(steps)
        steps.append({"action": "ACCEPT", "questId": qid, "zoneMapId": start[0], "x": start[1], "y": start[2],
                      "race": races, "note": f"Accept {name}{who}."})
        if choices:
            pick = choices[0] if len(choices) == 1 else ", ".join(choices[:-1]) + " or " + choices[-1]
            spot = cpoint or start
            steps.append({"action": "COMPLETE", "questId": qid, "zoneMapId": spot[0], "x": spot[1], "y": spot[2],
                          "race": races, "note": f"{name}: pick your mount from {pick}. Talk to the one you want."})
        steps.append({"action": "TURNIN", "questId": qid, "zoneMapId": start[0], "x": start[1], "y": start[2],
                      "race": races, "gameWaypoint": True, "note": f"Turn in {name}{' to ' + giver if giver else ''}."})
        if alt:
            for st in steps[mark:]:
                st["optional"] = True
                st["note"] = "Another breeder, if closer: " + st["note"][0].lower() + st["note"][1:]
    if not steps:
        return None
    first = steps[0]
    steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                     "radius": 60, "optional": True, "note": intro})
    return ({"id": f"mounts_{slug(faction)}_{level}", "title": title, "category": CATEGORY, "pack": PACK["id"],
             "faction": faction, "minLevel": level, "maxLevel": 60, "protected": True}, steps)


def quest_ids_named(db, names, faction):
    return [q for q, v in sorted(db.quests.items()) if v["name"] in names and db.faction_ok(q, faction)]


def class_mount_guides(db, faction, att_world, report):
    out = []
    for cls, key, title, names in CLASS_MOUNTS:
        r = pl.Router(db, faction, dungeon_optional=False, att_world=att_world)
        targets = [q for q in quest_ids_named(db, names, faction) if r.info(q) is not None]
        if not targets:
            report.append(f"{faction} {title}: nothing placeable")
            continue
        order = r.closure(targets)
        steps = r.route(order)
        report.append(f"{faction} {title}: {len(order)} quests, {len(steps)} steps; left out {sorted(r.skipped) or 'none'}")
        if not steps:
            continue
        pl.add_requirements(db, faction, steps)
        first = steps[0]
        lvl = min((db.quest(q)["requiredLevel"] or 1) for q in order)
        steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                         "radius": 60, "optional": True, "class": cls,
                         "note": f"{title}: the whole chain. Dungeon steps need a group."})
        out.append(({"id": f"mounts_{slug(faction)}_{key}", "title": title, "category": CATEGORY, "pack": PACK["id"],
                     "faction": faction, "minLevel": lvl, "maxLevel": 60, "protected": True}, steps))
    return out


def pet_guide(db, att, faction, att_world, report):
    pets = sorted(i for i, a in att.items() if a.get("class") == 15 and a.get("subclass") == 2)
    steps, quest_pets = [], {}
    for iid in pets:
        it = db.items.get(iid) or {}
        name = pl.item_name(db, att, iid)
        for vid in it.get("vendors") or []:
            if not C.friendly(db, vid, faction):
                continue
            pts = C.spawn_list(db, "npc", vid)
            pts = [p for p in pts if p[0] in db.area_to_map]
            if not pts:
                continue
            a, x, y = pts[0]
            steps.append({"action": "BUY", "itemId": iid, "count": 1, "zoneMapId": db.area_to_map[a], "x": x, "y": y,
                          "optional": True, "note": f"Buy {name} from {db.name('npc', vid)}."})
            break
        for q in it.get("questRewards") or []:
            if db.quest(q) and db.faction_ok(q, faction):
                quest_pets.setdefault(q, []).append(name)
        droppers = [n for n in (it.get("npcDrops") or []) if n in db.npcs]
        if droppers and not it.get("vendors"):
            pts = [(x, y, area) for n in droppers for area, x, y in C.spawn_list(db, "npc", n)
                   if area in C.ZONES and C.safe_for(area, faction)]
            if pts:
                by_area = {}
                for x, y, area in pts:
                    by_area.setdefault(area, []).append((x, y, area))
                area = max(by_area, key=lambda a: len(by_area[a]))
                (rep, group), = C.clusters(by_area[area], 8.0, 1, 1) or [((by_area[area][0]), [])]
                mobs = C.name_list(sorted({db.name("npc", n) for n in droppers})[:3])
                steps.append({"action": "TRAVEL", "zoneMapId": db.area_to_map[area], "x": rep[0], "y": rep[1],
                              "radius": 40, "optional": True,
                              "note": f"{name} is a rare drop from {mobs} here in {C.zone_name(area)}. "
                                      f"Farm them if you want it; it can take a while."})
    r = pl.Router(db, faction, att_world=att_world)
    targets = [q for q in quest_pets if r.info(q) is not None]
    if targets:
        order = r.closure(targets)
        steps += r.route(order, extra_notes={("TURNIN", q): "Reward: " + ", ".join(n) + "." for q, n in quest_pets.items()})
    report.append(f"{faction} pets: {len(steps)} steps ({len(targets)} quest pets)")
    if not steps:
        return None
    pl.add_requirements(db, faction, steps)
    first = steps[0]
    steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                     "radius": 60, "optional": True,
                     "note": "Companion pets: the ones vendors sell, the ones quests give and the ones that drop. "
                             "Every stop is optional: skip the ones you have."})
    return ({"id": f"pets_{slug(faction)}", "title": "Companion pets", "category": CATEGORY, "pack": PACK["id"],
             "faction": faction, "minLevel": 1, "maxLevel": 60, "protected": True}, steps)


def write_pack(files):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/mounts_pets.py"
    ids, names = [], []
    for fname, guides in files:
        body = "\n\n".join(pl.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        names.append(fname)
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = ["## Interface: 16001", "## Title: AetherGuide - Mounts and pets",
           "## Notes: Your first and epic mount quests, class mounts, and companion pets.",
           "## Author: Jon", f"## Version: {PACK['version']}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
           "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1",
           "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling", ""]
    (OUT / f"{FOLDER}.toc").write_text("\n".join(toc + names + ["Pack.lua"]) + "\n")
    (OUT / "THIRD_PARTY_NOTICES.txt").write_text(
        "AetherGuide Mounts and pets pack: third-party data\n\n"
        "Thanks to the Questie team (https://github.com/Questie/Questie). Quest, vendor,\n"
        "drop and NPC facts come from the QuestieDB database, used with the Questie\n"
        "team's permission. Questie's name and logo are theirs; this add-on isn't made\n"
        "or endorsed by the Questie team.\n\n"
        "Forever's mount quests and the list of companion pets come from AllTheThings'\n"
        "Forever data (MIT licence, https://github.com/ATTWoWAddon/AllTheThings).\n")


def main():
    global UIMAP
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att", required=True)
    ap.add_argument("--att-world", required=True)
    args = ap.parse_args()
    sys.path.insert(0, str(pl.ROOT / "tools"))
    import att_world
    UIMAP = att_world.UIMAP
    db = qd.DB(args.questiedb)
    att = pl.load_att_items(args.att)
    aw = corrections.load_att_world(args.att_world)["quests"]
    report, files = [], []
    for faction in ("Alliance", "Horde"):
        guides = []
        for level, title, intro in (
                (40, "Your first mount (40)", "Your first mount: at 40 your race's mount breeder has a quest that "
                                             "gets you riding and lets you pick a mount."),
                (60, "Your epic mount (60)", "Your epic mount: at 60 your race's breeder offers the swift mounts.")):
            g = mount_guide(args.att, db, faction, level, title, intro, report)
            if g:
                guides.append(g)
        guides += class_mount_guides(db, faction, aw, report)
        g = pet_guide(db, att, faction, aw, report)
        if g:
            guides.append(g)
        files.append((f"MountsPets_{faction}.lua", guides))
    write_pack(files)
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
