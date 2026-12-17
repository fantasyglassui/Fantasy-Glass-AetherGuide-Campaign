"""Mounts and pets pack (3.0).

Guides, one set per faction:
- Your first mount (40): Forever's "Your First ..." mount quests for each race
  of the faction (AllTheThings' character/mounts.lua): the breeder who gives it
  and where the mounts to choose from stand. Steps carry the race filter. It
  costs 100 gold in all (riding and the mount; owner confirmed in game on Forever), 90 with the 10% discount at Honored.
- Your epic mount (60): Forever's "An Epic Ride" quests, the same way. Its
  first step gives the cost Forever guide sites report (1,000 gold riding,
  200 gold mount; 1.3.0), saying it isn't confirmed in game yet.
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
- Other races' mounts (4.0): exalted with another home city of your faction.
  For each city: its cloth donations (QuestieDB's quests and reputation), the
  repeatable runecloth hand-in where the data has one, and the mount vendor.
  Every step has repGoal, so the engine shows the reputation bar; your own
  race's city is left out (race filter).
  7.0: the vendor stop carries sells = { mount item ids } and repReward =
  { factionId, standing = 8 } for the engine's reward explorer and mount
  planner; a quest pet's turn-in carries rewardItems = { pet item ids }.
- Drop luck (4.0): pet drop stops carry luck = { itemId, mobIds } so the
  engine counts your attempts (/ag luck). No drop chances: the data has none.
- Matching looks while leveling (1.2.0): rare armor families (pieces that
  share a name stem, such as "...of the Fang" or "Blackened Defias", and an
  armor type, in three or more slots, worn from 10 to 59), every piece with its
  source: a boss or monster (ACQUIRE at the dungeon entrance or a spawn, with
  luck) or a vendor of your faction (BUY). Found by name in AllTheThings' item
  export; the item set table isn't in the data, so set bonuses aren't claimed.
  The dungeon sets are left out (Dungeons and classes pack).
  1.3.0: four named item sets (ITEM_SETS: Defias Leather, Embrace of the
  Viper, Chain of the Scarlet Crusade, The Gladiator) from Wowhead's WoW:
  Forever database, every piece with the monster its page names; Belt of the
  Fang now has its source (Lady Anacondra, whom QuestieDB has with no zone).
  8.2: every piece's step also carries look = { set, slot, armor, level,
  itemSet } (the same facts as its note) for the engine's wardrobe planner.
- Rare mount farm routes (1.2.0): one guide per rare mount drop (or group of
  mounts with the same droppers): the nearest friendly flight master, the
  entrance with the bosses on the way (our own words from the dungeon and raid
  notes), and an ACQUIRE step per mount with its luck counter, which stays
  until the mount is in your bags. No drop chances: neither QuestieDB nor
  AllTheThings has them, so the notes say "rare drop" and the engine counts
  attempts. Drops from raids whose AllTheThings Forever file is commented out
  aren't confirmed on WoW: Forever, so they get no guide (this pack is for
  WoW: Forever only).

    python3 tools/packs/mounts_pets.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json
"""
import argparse
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C  # noqa: E402
import packlib as pl  # noqa: E402
import corrections  # noqa: E402
import questdata as qd  # noqa: E402

PACK = {"id": "mounts_pets", "title": "Mounts and pets", "version": "1.2.0", "kind": "pack",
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
    steps, quest_pets, quest_pet_ids = [], {}, {}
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
                quest_pet_ids.setdefault(q, set()).add(iid)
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
                mobs = dropper_words({db.name("npc", n) for n in droppers})
                steps.append({"action": "TRAVEL", "zoneMapId": db.area_to_map[area], "x": rep[0], "y": rep[1],
                              "radius": 40, "optional": True,
                              "luck": {"itemId": iid, "name": name, "mobIds": sorted(droppers)[:12],
                                       "rare": len(droppers) == 1 or any((db.npcs.get(n) or {}).get("rank") in (2, 4) for n in droppers)},
                              "note": f"{name} is a rare drop from {mobs} here in {C.zone_name(area)}. "
                                      f"Farm them if you want it; it can take a while."})
    r = pl.Router(db, faction, att_world=att_world)
    targets = [q for q in quest_pets if r.info(q) is not None]
    if targets:
        order = r.closure(targets)
        steps += r.route(order, extra_notes={("TURNIN", q): "Reward: " + ", ".join(n) + "." for q, n in quest_pets.items()})
        # 7.0: the pet items a quest gives, on its turn-in, for the engine's pet planner.
        for st in steps:
            if st.get("action") == "TURNIN" and st.get("questId") in quest_pet_ids:
                st["rewardItems"] = sorted(quest_pet_ids[st["questId"]])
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


# The home city of each race's mounts, by the vendor who sells them (vendor NPC,
# city reputation id, the race whose home it is). Game rule, not in the data.
CITY_MOUNTS = {"Alliance": [(384, 72, "Stormwind", "Human"), (1261, 47, "Ironforge", "Dwarf"),
                            (4730, 69, "Darnassus", "NightElf"), (7955, 54, "Gnomeregan Exiles", "Gnome")],
               "Horde": [(3362, 76, "Orgrimmar", "Orc"), (7952, 530, "Darkspear Trolls", "Troll"),
                         (4731, 68, "Undercity", "Scourge"), (3685, 81, "Thunder Bluff", "Tauren")]}
FACTION_RACES = {"Alliance": ["Human", "Dwarf", "NightElf", "Gnome", "Skyborne"],
                 "Horde": ["Orc", "Troll", "Scourge", "Tauren", "Skyborne"]}


def other_mounts_guide(db, att, faction, att_world, report):
    steps = []
    for vendor, fid, city, race in CITY_MOUNTS[faction]:
        races = [r for r in FACTION_RACES[faction] if r != race]
        goal = {"factionId": fid, "standing": 8}
        r = pl.Router(db, faction, att_world=att_world)
        once, repeat = [], []
        for q, v in sorted(db.quests.items()):
            if not (v["name"] or "").startswith(("A Donation of ", "Additional Runecloth")):
                continue
            if not any(f == fid for f, _ in v["reputationReward"] or []) or r.info(q) is None:
                continue
            (repeat if (v["specialFlags"] or 0) & 1 else once).append(q)
        amount = {q: next(a for f, a in db.quest(q)["reputationReward"] if f == fid) for q in once + repeat}
        order = r.closure(once)
        part = r.route(order, extra_notes={("TURNIN", q): f"{amount[q]} {city} reputation." for q in order})
        pl.add_requirements(db, faction, part)
        for q in repeat:
            info = r.info(q)
            z, x, y = info["ends"][0]["point"]
            part.append({"action": "TRAVEL", "zoneMapId": db.area_to_map.get(z, z), "x": x, "y": y, "radius": 20,
                         "optional": True,
                         "note": f"{db.quest(q)['name']}: a hand-in you can repeat for {amount[q]} {city} reputation "
                                 f"each, the way to exalted once the donations are done."})
        pts = [(db.area_to_map[a], x, y) for a, x, y in C.spawn_list(db, "npc", vendor) if a in db.area_to_map]
        mount_ids = [i for i, a in sorted(att.items())
                     if a.get("class") == 15 and a.get("subclass") == 5 and vendor in ((db.items.get(i) or {}).get("vendors") or [])]
        mounts = [pl.item_name(db, att, i) for i in mount_ids]
        if pts and mounts:
            z, x, y = pts[0]
            # 7.0: what the vendor sells and the standing it needs, for the engine's
            # reward explorer and mount planner (the same items the note names).
            part.append({"action": "TRAVEL", "zoneMapId": z, "x": x, "y": y, "radius": 20, "optional": True,
                         "sells": mount_ids[:6], "repReward": {"factionId": fid, "standing": 8},
                         "note": f"At exalted with {city}: {db.name('npc', vendor)} sells {C.name_list(mounts[:6])}. "
                                 f"You need riding skill too."})
        if not part:
            report.append(f"{faction} {city} mounts: nothing we can place")
            continue
        part.insert(0, {"action": "TRAVEL", "zoneMapId": part[0]["zoneMapId"], "x": part[0]["x"], "y": part[0]["y"],
                        "radius": 60, "optional": True,
                        "note": f"{city} to exalted for its mounts. Cloth donations are the cheapest way: one of "
                                f"each cloth, then the repeatable hand-in."})
        for st in part:
            st["repGoal"] = goal
            st["race"] = races
        report.append(f"{faction} {city} mounts: {len(order)} donations, {len(repeat)} repeatable, {len(part)} steps")
        steps += part
    if not steps:
        return None
    pl.check_coords(steps)
    return ({"id": f"mounts_{slug(faction)}_other_races", "title": "Other races' mounts", "category": CATEGORY,
             "pack": PACK["id"], "faction": faction, "minLevel": 12, "maxLevel": 60, "protected": True}, steps)


def dropper_words(names, shown=3):
    """The monsters a drop comes from, in words: the first `shown` by name, then how
    many more (9.0, 9024: the Temple of Ahn'Qiraj crystals named 3 of their 10
    droppers, as if those were all)."""
    names = sorted(set(names))
    if len(names) <= shown:
        return C.name_list(names)
    rest = len(names) - shown
    return ", ".join(names[:shown]) + f" and {rest} other{'s' if rest > 1 else ''}"


def rare_mounts_guide(db, att, faction, report, att_root=None):
    """Mounts that drop from dungeon and raid bosses: a stop at the entrance, with the luck counter."""
    steps = []
    for iid, a in sorted(att.items()):
        if a.get("class") != 15 or a.get("subclass") != 5:
            continue
        it = db.items.get(iid) or {}
        droppers = [n for n in it.get("npcDrops") or [] if n in db.npcs and n not in (it.get("vendors") or [])
                    and not (db.npcs[n].get("npcFlags") or 0) & 128 and n not in (13218, 13216)]
        areas = {(db.npcs[n].get("zoneID") or 0) for n in droppers}
        dungeons = {db.dungeon_area[a] for a in areas if a in db.dungeon_area}
        if not droppers or len(dungeons) != 1:
            continue
        d = dungeons.pop()
        name_d, _, _, locs = db.dungeons[d][:4]
        locs = [(db.area_to_map[z], x, y) for z, x, y in locs if z in db.area_to_map]
        if not locs:
            continue
        if att_root and att_confirmed(att_root, name_d) is False:
            continue  # WoW: Forever only: not confirmed on this game
        z, x, y = locs[0]
        name = pl.item_name(db, att, iid)
        mobs = C.name_list(sorted({db.name("npc", n) for n in droppers})[:3])
        steps.append({"action": "TRAVEL", "zoneMapId": z, "x": x, "y": y, "radius": 40, "optional": True,
                      "dungeon": name_d,
                      "luck": {"itemId": iid, "name": name, "mobIds": sorted(droppers)[:12]},
                      "note": f"{name}: a rare drop from {mobs} in {name_d}. Your attempts are counted (/ag luck)."})
    report.append(f"{faction} rare mounts: {len(steps)} steps")
    if not steps:
        return None
    pl.check_coords(steps)
    first = steps[0]
    steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                     "radius": 60, "optional": True,
                     "note": "Rare mount drops: where each one drops. AetherGuide counts your attempts on each "
                             "(/ag luck); the data has no drop chances, so none are given."})
    return ({"id": f"mounts_{slug(faction)}_rare_drops", "title": "Rare mount drops", "category": CATEGORY,
             "pack": PACK["id"], "faction": faction, "minLevel": 58, "maxLevel": 60, "protected": True}, steps)


# --------------------------------------------------------------------------- looks collector (1.2.0)
LOOK_SLOTS = {1: "head", 3: "shoulders", 5: "chest", 20: "chest", 6: "waist", 7: "legs", 8: "feet", 9: "wrists",
              10: "hands"}
ARMOR_NAMES = {1: "cloth", 2: "leather", 3: "mail", 4: "plate"}


# Item sets worn while leveling, from Wowhead's WoW: Forever database (set pages and each piece's item page,
# checked December 2026; see agents/source-research/SOURCES.md). Facts only: set ID, piece item IDs, slot,
# armor type, required level and the monster each piece page names as its source. The NPC IDs are QuestieDB's
# for those names. Where QuestieDB has no zone for a boss (zoneID 0), the dungeon here comes from the same page.
#   Defias Leather       https://www.wowhead.com/forever/item-set=161/defias-leather
#   Embrace of the Viper https://www.wowhead.com/forever/item=10412/belt-of-the-fang (set 162; Belt of the Fang
#                        is looted from Lady Anacondra, whom QuestieDB has with no zone)
#   Chain of the Scarlet Crusade https://www.wowhead.com/forever/item-set=163/chain-of-the-scarlet-crusade and
#                        item=10328..10333 (one named source each; the item XML gives Scarlet Monastery, zone 796,
#                        as the drop zone)
#   The Gladiator        https://www.wowhead.com/forever/item-set=1/the-gladiator and item=11726..11731, 277117
#                        (Savage Gladiator Shoulders, "New in Forever", from Grizzle; the others from the Ring of
#                        Law bosses, matching AllTheThings' Blackrock Depths file)
# Forever's set bonuses differ from Classic's (Wowhead Forever shows new ones), so the guide points to the
# tooltip instead of listing them. No piece is marked "Unconfirmed" on Wowhead.
# (set name, armor, dungeon area, [(item ID, name, slot, required level, [NPC IDs], note)])
ITEM_SETS = [
    ("Defias Leather", 2, 1581, [
        (10400, "Blackened Defias Leggings", "legs", 14, [634, 4417], None),
        (10401, "Blackened Defias Gloves", "hands", 14, [634, 4417], None),
        (10402, "Blackened Defias Boots", "feet", 15, [4416], None),
        (10399, "Blackened Defias Armor", "chest", 17, [639], None),
        (10403, "Blackened Defias Belt", "waist", 17, [647], None)]),
    ("Embrace of the Viper", 2, 718, [
        (10413, "Gloves of the Fang", "hands", 14, [3840], None),
        (10412, "Belt of the Fang", "waist", 16, [3671], None),
        (10410, "Leggings of the Fang", "legs", 17, [3669], None),
        (10411, "Footpads of the Fang", "feet", 17, [3673], None),
        (6473, "Armor of the Fang", "chest", 18, [3670], None)]),
    ("Chain of the Scarlet Crusade", 3, 796, [
        (10332, "Scarlet Boots", "feet", 30, [3974], "a rare drop; other monsters there can drop it too"),
        (10333, "Scarlet Wristguards", "wrists", 31, [4290], "a rare drop; other monsters there can drop it too"),
        (10329, "Scarlet Belt", "waist", 32, [4295], "a rare drop; other monsters there can drop it too"),
        (10331, "Scarlet Gauntlets", "hands", 33, [4301], "a rare drop; other monsters there can drop it too"),
        (10328, "Scarlet Chestpiece", "chest", 34, [4302], "a rare drop; other monsters there can drop it too"),
        (10330, "Scarlet Leggings", "legs", 39, [3975], None)]),
    ("The Gladiator", 3, 1584, [
        (11729, "Savage Gladiator Helm", "head", 52, [9032], "a Ring of Law fight, which the arena picks at random"),
        (11726, "Savage Gladiator Chain", "chest", 52, [9027], "a Ring of Law fight, which the arena picks at random"),
        (11728, "Savage Gladiator Leggings", "legs", 52, [9030], "a Ring of Law fight, which the arena picks at random"),
        (11731, "Savage Gladiator Greaves", "feet", 52, [9031], "a Ring of Law fight, which the arena picks at random"),
        (11730, "Savage Gladiator Grips", "hands", 52, [9029], "a Ring of Law fight, which the arena picks at random"),
        (277117, "Savage Gladiator Shoulders", "shoulders", 52, [9028],
         "a Ring of Law fight, which the arena picks at random; this piece is new in Forever")]),
]


def look_stem(name):
    """The shared part of a matching piece's name: "of the Fang", "Blackened Defias"."""
    if " of " in name:
        return name[name.index(" of "):].strip()
    words = name.split()
    return " ".join(words[:-1]) if len(words) > 1 else name


def look_sets(db, att, att_root, faction, report):
    """Rare-quality armor families (same name stem and armor type, three or more slots) worn while leveling,
    whose pieces all come from a known boss or monster, or a vendor of this faction. The dungeon sets
    (Dungeons and classes pack) are left out."""
    import dungeons_classes_dungeon_extras as DX
    tier0 = {i for ids in DX.set_pieces(att_root).values() for i in ids}
    tier0 |= {p[0] for _, _, _, pieces in ITEM_SETS for p in pieces}      # named sets: item_set_looks
    fams = {}
    for iid, a in sorted(att.items()):
        if a.get("class") != 4 or a.get("subclass") not in ARMOR_NAMES or a.get("q", 0) < 2 or iid in tier0:
            continue
        if not 10 <= (a.get("lvl") or 0) < 60 or a.get("inventoryType") not in LOOK_SLOTS:
            continue
        fams.setdefault((look_stem(a["name"]), a["subclass"]), []).append(iid)
    out = []
    for (stem, armor), ids in sorted(fams.items()):
        pieces, missing = {}, []
        for iid in ids:
            it, a = db.items.get(iid) or {}, att[iid]
            vend = [v for v in it.get("vendors") or [] if v in db.npcs and C.friendly(db, v, faction)
                    and C.spawn_list(db, "npc", v)]
            drop = [n for n in it.get("npcDrops") or [] if n in db.npcs]
            src = None
            if vend:
                src = ("vendor", vend[0])
            elif 0 < len(drop) <= 6:
                areas = {(db.npcs[n].get("zoneID") or 0) for n in drop}
                dung = {db.dungeon_area[z] for z in areas if z in db.dungeon_area}
                if len(dung) == 1 and areas <= set(db.dungeon_area):
                    src = ("dungeon", dung.pop(), drop)
                elif not dung and a.get("q", 0) >= 3:      # outdoor greens are random world drops
                    pts = [(z, x, y) for n in drop for z, x, y in C.spawn_list(db, "npc", n)
                           if z in C.ZONES and C.safe_for(z, faction)]
                    if pts:
                        src = ("world", pts[0], drop)
            if it.get("vendors") and not vend:
                continue                               # the other faction's vendor
            if src is None:
                missing.append(a["name"])
                continue
            pieces.setdefault(a["name"], []).append((a.get("lvl"), iid, src))
        slots = {LOOK_SLOTS[att[v[0][1]]["inventoryType"]] for v in pieces.values()}
        if len(slots) < 3:
            if len(ids) >= 3 and pieces:
                report.append(f"{faction} looks: {stem} ({ARMOR_NAMES[armor]}) left out: {len(slots)} pieces we can place"
                              + (f" (no source for {', '.join(missing[:4])})" if missing else ""))
            continue
        out.append((stem, armor, pieces))
    return out


def item_set_looks(db, report):
    """The named item sets (ITEM_SETS), as look_sets' families: every piece from its dungeon's monster."""
    out = []
    for set_name, armor, area, pieces in ITEM_SETS:
        key = db.dungeon_area.get(area)
        if key is None or any(n not in db.npcs for p in pieces for n in p[4]):
            report.append(f"looks: item set {set_name} left out (dungeon or monster not in QuestieDB)")
            continue
        got = {}
        for iid, name, slot, lvl, npcs, note in pieces:
            drops = [n for n in (db.items.get(iid) or {}).get("npcDrops") or [] if n in db.npcs]
            got[name] = [(lvl, iid, ("dungeon", key, npcs + [n for n in drops if n not in npcs], note, slot))]
        out.append((f"set:{set_name}", armor, got))
    return out


def looks_guide(db, att, att_root, faction, report):
    sets = item_set_looks(db, report) + look_sets(db, att, att_root, faction, report)
    steps = []
    for stem, armor, pieces in sorted(sets, key=lambda s: min(min(v[0] for v in vs) for vs in s[2].values())):
        if stem.startswith("set:"):
            look = f"{'' if stem[4:].startswith('The ') else 'the '}{stem[4:]} set ({ARMOR_NAMES[armor]}; its set bonuses are on the item tooltip)"
        else:
            look = (f"the \"...{stem}\" {ARMOR_NAMES[armor]} look" if stem.startswith("of ")
                    else f"the {stem} {ARMOR_NAMES[armor]} look")
        for name, versions in sorted(pieces.items(), key=lambda kv: min(v[0] for v in kv[1])):
            versions.sort()
            lvl, iid, src = versions[0]
            more = (f" Also sold for levels {C.name_list([str(v[0]) for v in versions[1:]])}." if len(versions) > 1 else "")
            slot = src[4] if len(src) > 4 else LOOK_SLOTS[att[iid]['inventoryType']]
            head = f"{name} ({slot}, level {lvl}), part of {look}"
            # 1.4.0: the same facts as a table, for the engine's wardrobe planner.
            tag = {"set": stem[4:] if stem.startswith("set:") else ("..." + stem if stem.startswith("of ") else stem),
                   "slot": slot, "armor": ARMOR_NAMES[armor], "level": lvl}
            if stem.startswith("set:"):
                tag["itemSet"] = True
            if src[0] == "vendor":
                z, x, y = C.spawn_list(db, "npc", src[1])[0]
                steps.append({"action": "BUY", "itemId": iid, "count": 1, "zoneMapId": db.area_to_map[z], "x": x, "y": y,
                              "optional": True, "look": tag, "note": f"{head}: {db.name('npc', src[1])} sells it. The item tooltip "
                                                        f"says any reputation it needs.{more}"})
                continue
            named = len(src) > 3 and src[3]
            mobs = C.name_list(sorted({db.name("npc", n) for n in src[2][:1 if named else 3]}))
            luck = {"itemId": iid, "name": name, "mobIds": (list(src[2]) if len(src) > 3 else sorted(src[2]))[:12]}
            if src[0] == "dungeon":
                name_d, _, _, locs = db.dungeons[src[1]][:4]
                locs = [(z, x, y) for z, x, y in locs if z in db.area_to_map]
                if not locs:
                    continue
                z, x, y = locs[0]
                steps.append({"action": "ACQUIRE", "itemId": iid, "count": 1, "zoneMapId": db.area_to_map[z], "x": x,
                              "y": y, "dungeon": name_d, "optional": True, "luck": luck, "look": tag,
                              "note": (f"{head}: drops from {mobs} in {name_d}, {named}." if named else
                                       f"{head}: drops from {mobs} in {name_d}.") + " Your attempts are counted (/ag luck)."})
            else:
                z, x, y = src[1]
                steps.append({"action": "ACQUIRE", "itemId": iid, "count": 1, "zoneMapId": db.area_to_map[z], "x": x,
                              "y": y, "optional": True, "luck": luck, "look": tag,
                              "note": f"{head}: drops from {mobs} here in {C.zone_name(z)}. Your attempts are counted "
                                      f"(/ag luck)."})
        report.append(f"{faction} looks: {stem} ({ARMOR_NAMES[armor]}), {len(pieces)} pieces")
    if not steps:
        return None
    pl.check_coords(steps)
    first = steps[0]
    steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                     "radius": 60, "optional": True,
                     "note": "Matching looks while leveling: rare armor that shares a name and an armor type, piece by "
                             "piece in level order, with where each one comes from. Every stop is optional and ticks "
                             "off when the piece is in your bags. Four of them are real item sets (Defias Leather, Embrace of "
                             "the Viper, Chain of the Scarlet Crusade and The Gladiator), with bonuses on the tooltip; "
                             "the dungeon sets are in the Dungeons and classes pack."})
    return ({"id": f"looks_{slug(faction)}", "title": "Matching looks while leveling", "category": CATEGORY,
             "pack": PACK["id"], "faction": faction, "minLevel": 10, "maxLevel": 60, "protected": True}, steps)


# --------------------------------------------------------------------------- rare mount farm routes (1.2.0)
ATT_RAIDS_DIR = ".contrib/.db/forever/dungeons & raids/"


def att_confirmed(att_root, dungeon):
    """False when AllTheThings' Forever file for the dungeon is commented out (not confirmed in game)."""
    f = pathlib.Path(att_root) / ATT_RAIDS_DIR / (dungeon.lower() + ".lua")
    if not f.exists():
        return None
    return "--[=[" not in f.read_text()[:400]


def flight_master(db, area, faction, near):
    """(map, x, y, name) of the friendly flight master in the zone nearest `near` (x, y), or None."""
    best = None
    for nid, n in sorted(db.npcs.items()):
        if not (n.get("npcFlags") or 0) & qd.NPC_FLIGHTMASTER or not C.friendly(db, nid, faction):
            continue
        for x, y in db.spawns("npc", nid).get(area, []):
            d = math.hypot(x - near[0], y - near[1])
            if best is None or d < best[0]:
                best = (d, (db.area_to_map[area], x, y, n["name"]))
    return best and best[1]


def boss_path(area, boss_names):
    """Our own words from the dungeon and raid notes: the bosses on the way to these bosses, and where they are."""
    import dungeons_classes_dungeons as DD
    import endgame_raids as ER
    if area in DD.DUNGEONS:
        rows = DD.DUNGEONS[area]["bosses"]
        tips = DD.DUNGEONS[area].get("tips") or []
    elif area in ER.RAIDS:
        rows = [(b["name"], b["where"]) for b in ER.RAIDS[area]["bosses"]]
        tips = []
    else:
        return None, None, []
    where = {n: w for n, w in rows}
    hit = [n for n, _ in rows if n in boss_names]
    if not hit:
        return None, None, tips
    last = hit[-1]
    side = where[last].split(":")[0] if ":" in where[last] else None
    before = [n for n, w in rows[:[n for n, _ in rows].index(last)] if side is None or w.startswith(side + ":")]
    return where[last], before, [t for t in tips if side and side.lower() in t.lower()]


def rare_mount_routes(db, att, att_root, faction, report):
    """A farm route per rare mount drop: fly in, the way to the boss, and the drop with its attempt counter."""
    groups = {}
    for iid, a in sorted(att.items()):
        if a.get("class") != 15 or a.get("subclass") != 5:
            continue
        it = db.items.get(iid) or {}
        droppers = [n for n in it.get("npcDrops") or [] if n in db.npcs and n not in (it.get("vendors") or [])
                    and not (db.npcs[n].get("npcFlags") or 0) & 128 and n not in (13218, 13216)]
        areas = {(db.npcs[n].get("zoneID") or 0) for n in droppers}
        dungeons = {db.dungeon_area[a] for a in areas if a in db.dungeon_area}
        if not droppers or len(dungeons) != 1:
            continue
        groups.setdefault((dungeons.pop(), tuple(sorted(droppers))), []).append(iid)
    out = []
    for (d, droppers), items in sorted(groups.items(), key=lambda kv: kv[1][0]):
        name_d, _, area, locs = db.dungeons[d][:4]
        locs = [(z, x, y) for z, x, y in locs if z in db.area_to_map]
        if not locs:
            continue
        z, x, y = locs[0]
        entrance = {"zoneMapId": db.area_to_map[z], "x": x, "y": y}
        names = [pl.item_name(db, att, i) for i in items]
        bosses = sorted({db.name("npc", n) for n in droppers})
        mobs = dropper_words(bosses)
        raid = d in __import__("endgame_raids").RAIDS
        where, before, tips = boss_path(d, set(bosses))
        steps = []
        fm = flight_master(db, z, faction, (x, y))
        if fm:
            steps.append({"action": "TRAVEL", "zoneMapId": fm[0], "x": fm[1], "y": fm[2], "radius": 20, "optional": True,
                          "note": f"Fly to {C.zone_name(z)} ({fm[3]}), the nearest flight point to {name_d}, or "
                                  f"hearth there if you set your home nearby for the farm."})
        path = ""
        if before:
            path = f" On the way: {' > '.join(before)}, then {bosses[0]} ({where})."
        elif where:
            path = f" {bosses[0]} is {where}."
        else:
            path = " They aren't bosses: you meet them on the way through."
        steps.append(dict(action="TRAVEL", radius=40, dungeon=name_d, **entrance,
                          note=f"The {name_d} entrance." + path + (" " + " ".join(tips) if tips else "")))
        # WoW: Forever only: a drop whose raid isn't in AllTheThings' Forever
        # files isn't confirmed on this game, so it gets no guide.
        if att_confirmed(att_root, name_d) is False:
            report.append(f"{faction} skipped {name_d}: not confirmed on WoW: Forever")
            continue
        unconfirmed = False
        again = ("A raid: one try per raid lockout, so come back each reset." if raid else
                 "After the kill, leave, reset the instance (right-click your portrait: Reset all instances) "
                 "and run it again.")
        for iid, nm in zip(items, names):
            steps.append(dict(action="ACQUIRE", itemId=iid, count=1, radius=40, dungeon=name_d, **entrance,
                              luck={"itemId": iid, "name": nm, "mobIds": list(droppers)[:12]},
                              note=f"{nm}: a rare drop from {mobs}. The data has no drop chance, so none is given: "
                                   f"AetherGuide counts your attempts (/ag luck). {again}"
                                   + (" This drop is from the classic loot list; it isn't confirmed on WoW: Forever "
                                      "yet." if unconfirmed else "")))
        pl.check_coords(steps)
        key = re.sub(r"[^a-z0-9]+", "_", (names[0] if len(names) == 1 else bosses[0]).lower()).strip("_")
        title = f"Farm: {names[0]}" if len(names) == 1 else f"Farm: {C.name_list(names)}"
        if len(names) > 2:
            title = f"Farm: {len(names)} mounts in {name_d}"
        report.append(f"{faction} {title}: {len(steps)} steps")
        out.append(({"id": f"mounts_{slug(faction)}_farm_{key}", "title": title, "category": CATEGORY,
                     "pack": PACK["id"], "faction": faction, "minLevel": 60 if raid else 58, "maxLevel": 60,
                     "protected": True}, steps))
    return out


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
           "## Notes: Your first and epic mount quests, class mounts, other races' mounts, and companion pets.",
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
                                             "gets you riding and lets you pick a mount. It costs 100 gold in all "
                                             "(90 with the 10% discount at Honored): save up before you go."),
                # Epic riding 1,000 gold and a swift mount 200 gold on Forever: from Forever guide sites
                # (conquestcapped.com/guides/wow-forever/wow-forever-mount-cost/ says live servers, Nov 9 hotfixes;
                # method.gg and guided.news give the same from the beta). Not yet seen in game by us; the
                # discounts the sites name differ (Honored, or Skyborne), so none is promised. SOURCES.md, item 6.
                (60, "Your epic mount (60)", "Your epic mount: at 60 your race's breeder offers the swift mounts. "
                                             "Guides for Forever give epic riding as 1,000 gold and a swift mount "
                                             "as 200 gold, so about 1,200 gold in all before any discount "
                                             "(not yet confirmed in game here).")):
            g = mount_guide(args.att, db, faction, level, title, intro, report)
            if g:
                guides.append(g)
        guides += class_mount_guides(db, faction, aw, report)
        g = rare_mounts_guide(db, att, faction, report, args.att)
        if g:
            guides.append(g)
        guides += rare_mount_routes(db, att, args.att, faction, report)
        g = looks_guide(db, att, args.att, faction, report)
        if g:
            guides.append(g)
        g = other_mounts_guide(db, att, faction, aw, report)
        if g:
            guides.append(g)
        g = pet_guide(db, att, faction, aw, report)
        if g:
            guides.append(g)
        files.append((f"MountsPets_{faction}.lua", guides))
    write_pack(files)
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
