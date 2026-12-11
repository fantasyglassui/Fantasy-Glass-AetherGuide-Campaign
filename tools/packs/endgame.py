"""Generate the Endgame pack (packs/AetherGuide_Endgame/).

Usage:
    python3 tools/packs/endgame.py --questiedb ../QuestieDB --att ../AllTheThings \
        --att-world path/to/att_world.json

--att is an AllTheThings checkout with .contrib/.db/forever (see tools/README.md);
its files are read as text, never run. --att-world is tools/data/att_world.json
from the campaign's att/world-import branch (PR #8): where QuestieDB has no
position for a quest giver (Reginald Windsor, Lothos Riftwaker...), its
position is used instead.

Guides, one set per faction:
  - Onyxia, Molten Core and Blackwing Lair attunements (whole chains), and the
    Scholomance key (4.0)
  - Pre-raid gear: quests at 55+ that reward rare or epic gear, without raid kills
  - Reputations: Argent Dawn, Timbermaw Hold, Cenarion Circle, Thorium Brotherhood
  - Mount Hyjal at 60: every Hyjal quest (AllTheThings data), rewards and quartermasters
  - Raid prep: a checklist of consumables, resistance gear, enchant items and keys
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
import build_new_zones as bnz  # noqa: E402
import build_route as br  # noqa: E402
import corrections  # noqa: E402
import dungeons_classes as dc  # noqa: E402
import endgame_guides as eg  # noqa: E402
import endgame_preraid as epr  # noqa: E402
import endgame_consumables as ecs  # noqa: E402
import endgame_reps as er  # noqa: E402
import questdata as qd  # noqa: E402

PACK = {"id": "endgame", "title": "Endgame pack", "version": "1.3.0", "kind": "pack", "addon": "AetherGuide_Endgame",
        "routeSchema": 2, "author": "Fantasy Glass UI"}
FOLDER = "AetherGuide_Endgame"
CATEGORY = "Endgame pack"
OUT = pl.ROOT / "packs" / FOLDER

ATTUNEMENTS = [
    ("onyxia", "Onyxia's Lair attunement", {"Alliance": ["Drakefire Amulet"], "Horde": ["Blood of the Black Dragon Champion"]},
     "The whole chain to the Drakefire Amulet, the key to Onyxia's Lair. It runs through Blackrock Depths "
     "and Blackrock Spire, so bring a group for those steps."),
    ("molten_core", "Molten Core attunement", {"Both": ["Attunement to the Core", "A Hero's Reward"]},
     "Touch a Core Fragment in Blackrock Depths so you can enter Molten Core from Blackrock Mountain, "
     "then Duke Hydraxis' chain for the Hydraxian Waterlords."),
    ("blackwing_lair", "Blackwing Lair attunement", {"Both": ["Seal of Ascension", "Blackhand's Command"]},
     "The Seal of Ascension (key to Upper Blackrock Spire), then Blackhand's Command, which lets you "
     "into Blackwing Lair."),
    # 4.0: dungeon keys the campaign doesn't pick up.
    ("scholomance_key", "Scholomance key", {"Both": ["The Key to Scholomance"]},
     "The chain to the Skeleton Key that opens Scholomance in the Western Plaguelands. Part of it is done "
     "in the plaguelands and needs a group for the elite steps."),
    ("ubrs_key", "Upper Blackrock Spire key", {"Both": ["Seal of Ascension"]},
     "The Seal of Ascension, the key to Upper Blackrock Spire: three gems from Lower Blackrock Spire, then "
     "the seal is forged with Emberstrife's blood. Bring a group for Blackrock Spire."),
]
# Keys to dungeons, not raids: the raid readiness score and attunement tracker leave them out.
DUNGEON_KEYS = {"scholomance_key", "ubrs_key"}
REPS = [(529, "Argent Dawn"), (576, "Timbermaw Hold"), (609, "Cenarion Circle"), (59, "Thorium Brotherhood"),
        (749, "Hydraxian Waterlords")]
# 4.5: Duke Hydraxis' quests are the only Hydraxian Waterlords quests in the data, and only the
# last one has an amount; the rest of the reputation comes from Molten Core kills (no amounts in
# the data: the engine's reputation planner counts what you gain).
REP_CHAINS = {749: ["A Hero's Reward"]}
REP_INTROS = {749: "Hydraxian Waterlords: Duke Hydraxis' quests in Azshara, then Molten Core. Most of this "
                   "reputation comes from Molten Core kills; the reputation planner (/ag reps) counts what you "
                   "gain and how fast. Raid steps need your raid."}
RANKS = {"FRIENDLY": "Friendly", "HONORED": "Honored", "REVERED": "Revered", "EXALTED": "Exalted"}


def slug(faction):
    return faction.lower()


def quest_by_name(db, name, faction):
    ids = sorted(q for q, v in db.quests.items() if v["name"] == name and db.faction_ok(q, faction))
    if not ids:
        raise KeyError(f"quest not in the data: {name}")
    return ids[-1]                 # the last part of a chain with the same name (Seal of Ascension 2/2)


def blocked_by_raid(router, qid):
    """True if the quest or anything it needs has objectives inside a raid."""
    seen, stack = set(), [qid]
    while stack:
        q = stack.pop()
        if q in seen:
            continue
        seen.add(q)
        c = router.info(q)
        if c and c["dungeon"] in router.raid_names:
            return True
        v = router.db.quest(q)
        if v and (v["zoneOrSort"] or 0) in pl.RAID_AREAS | pl.PVP_AREAS:
            return True
        if v:
            stack += (v["preQuestSingle"] or []) + (v["preQuestGroup"] or [])
    return False


def plain_quest(db, qid):
    v = db.quest(qid)
    return not ((v["specialFlags"] or 0) & 1 or v["requiredSkill"] or v["requiredSpecialization"]
                or (v["zoneOrSort"] or 0) in br.HOLIDAY_SORTS | br.EVENT_SORTS
                or v["name"] in br.NOT_LEVELING or v["name"].startswith("DND ") or v["requiredMinRep"])


def finish(db, faction, gid, title, steps, intro_note, level=60):
    pl.add_requirements(db, faction, steps)
    pl.check_coords(steps)
    if steps:
        first = steps[0]
        steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                         "radius": 60, "optional": True, "note": intro_note})
    return {"id": gid, "title": title, "category": CATEGORY, "pack": PACK["id"], "faction": faction,
            "minLevel": level, "maxLevel": 60, "protected": True}, steps


# -- attunements and quest sets --------------------------------------------------------
def attunement_guides(db, faction, att_world, report, used):
    out = []
    for key, title, targets, intro in ATTUNEMENTS:
        names = targets.get(faction) or targets.get("Both")
        r = pl.Router(db, faction, dungeon_optional=False, att_world=att_world)
        order = r.closure([quest_by_name(db, n, faction) for n in names])
        steps = r.route(order)
        used |= set(order)
        report.append(f"{faction} {key}: {len(order)} quests, {len(steps)} steps; left out {r.skipped or 'none'}")
        g, steps = finish(db, faction, f"endgame_{slug(faction)}_{key}", title, steps,
                          f"{title}: {intro}", level=min(db.quest(q)["requiredLevel"] or 60 for q in order))
        if key in DUNGEON_KEYS:
            g["purpose"] = "dungeon_key"
        out.append((g, steps))
    return out


def gear_guide(db, att, faction, att_world, report, used):
    rewards = {}
    for iid, it in db.items.items():
        for q in it.get("questRewards") or []:
            rewards.setdefault(q, []).append(iid)
    r = pl.Router(db, faction, att_world=att_world)
    targets, picks = [], {}
    for qid, items in sorted(rewards.items()):
        v = db.quest(qid)
        if not v or (v["questLevel"] or 0) < 55 or not db.faction_ok(qid, faction) or not plain_quest(db, qid):
            continue
        good = [i for i in items if att.get(i, {}).get("q", 0) >= 3 and att.get(i, {}).get("iLvl", 0) >= 58
                and att[i].get("class") in (2, 4)]
        if not good or qid in used or blocked_by_raid(r, qid):
            continue
        targets.append(qid)
        picks[qid] = good
    order = r.closure(targets, done=used)
    steps = r.route(order, done=used, extra_notes={
        ("TURNIN", q): "Reward: " + ", ".join(pl.item_name(db, att, i) for i in picks[q][:4]) + "."
        for q in picks})
    report.append(f"{faction} gear: {len(targets)} gear quests, {len(order)} with lead-ins, {len(steps)} steps; "
                  f"{len([q for q in targets if q not in order])} left out")
    return finish(db, faction, f"endgame_{slug(faction)}_gear", "Pre-raid gear quests", steps,
                  "Pre-raid gear: quests that reward rare and epic gear, no raid needed. Dungeon steps "
                  "are optional; skip any reward you don't need.")


def preraid_quests(db, faction, att_world):
    """{questId: [reward items]} for the pre-raid planner: quests of level 55+ for the faction that need
    no raid kill (attunement quests included; endgame_preraid.py keeps only rare+ gear)."""
    r = pl.Router(db, faction, att_world=att_world)
    out = {}
    for iid, it in sorted(db.items.items()):
        for q in it.get("questRewards") or []:
            v = db.quest(q)
            if not v or (v["questLevel"] or 0) < 55 or not db.faction_ok(q, faction) or not plain_quest(db, q) \
                    or v["requiredClasses"]:
                continue
            if q not in out and blocked_by_raid(r, q):
                continue
            out.setdefault(q, []).append(iid)
    return out


def rep_guides(db, faction, att_world, report, facts=None):
    out = []
    facts = facts or {}
    for fac, name in REPS:
        r = pl.Router(db, faction, att_world=att_world)
        targets, repeat = [], []
        if fac in REP_CHAINS:
            targets = [quest_by_name(db, n, faction) for n in REP_CHAINS[fac]]
        for qid, v in sorted(db.quests.items()):
            if fac in REP_CHAINS:
                break
            gain = sum(x[1] for x in (v["reputationReward"] or []) if x[0] == fac)
            if gain <= 0 or (v["questLevel"] or 0) < 48 or not db.faction_ok(qid, faction):
                continue
            repeatable = (v["specialFlags"] or 0) & 1
            if v["requiredClasses"] or (not repeatable and (v["zoneOrSort"] or 0) in pl.RAID_AREAS | pl.PVP_AREAS
                                        | {3456}):
                continue
            # 4.5: hand-ins that need a standing first are kept: the planner says from when they count.
            if repeatable and not v["requiredSkill"] and not v["name"].startswith("Craftsman's Writ"):
                repeat.append(qid)
            elif plain_quest(db, qid) and not blocked_by_raid(r, qid):
                targets.append(qid)
        order = r.closure(targets)
        steps = r.route(order)
        # Repeatable hand-ins: one stop per NPC, after the quests.
        stops = {}
        for qid in repeat:
            c = r.info(qid)
            # The hand-in itself must be outside a raid (Lokhtos stands in Blackrock Depths, though
            # his quests are filed under Molten Core).
            if not c or not c["ends"] or c["ends"][0].get("inside") in r.raid_names:
                continue
            v = db.quest(qid)
            pre = (v["preQuestSingle"] or []) + (v["preQuestGroup"] or [])
            if pre and not any(p in order or p in repeat or rep_gain(db.quest(p), fac) > 0 for p in pre):
                continue
            e = c["ends"][0]
            key = (e["kind"], e["id"])
            objs = v["objectives"] or []
            objs = qd._seq(objs, 6) if objs else [None] * 6
            things = [pl.item_name(db, None, o[0] if isinstance(o, list) else o) for o in (objs[2] or [])]
            row = er.turnin(db, facts, qid, fac)
            if row.get("items"):
                things = [f"{n} {pl.item_name(db, ATT_ITEMS, i)}" for i, n in row["items"]]
            things = things or [v["name"]]
            stop = stops.setdefault(key, {"point": e["point"], "items": [], "turnins": [],
                                          "who": db.name(e["kind"], e["id"])})
            stop["turnins"].append(row)
            stop["items"].append(rep_text(things, row, name))
        # 4.5: Forever's own hand-ins, only in AllTheThings (no reputation amounts there).
        for qid, (umap, x, y), qname, cost in er.forever_turnins(att_world, facts, fac, faction, set(db.quests)):
            row = {"questId": qid, "factionId": fac}
            if cost:
                row["items"] = [[i, n] for i, n in cost]
            hi = (facts.get(qid) or {}).get("max")
            if hi and hi[0] == fac:
                row["upTo"] = hi[1]
            things = [f"{n} {pl.item_name(db, ATT_ITEMS, i)}" for i, n in cost] or [qname]
            key = ("map", umap, x, y)
            giver = ((att_world.get(str(qid)) or {}).get("giverName")
                     or next(((att_world.get(str(p)) or {}).get("giverName") for p in
                              (att_world.get(str(qid)) or {}).get("pre") or []), None))
            stop = stops.setdefault(key, {"map": (umap, x, y), "items": [], "turnins": [], "who": giver})
            stop["turnins"].append(row)
            stop["items"].append(rep_text(things, row, name))
        for key, s in stops.items():
            if "map" in s:
                where = {"zoneMapId": s["map"][0], "x": round(s["map"][1], 1), "y": round(s["map"][2], 1)}
            else:
                where = {"zoneMapId": db.area_to_map.get(s["point"][0]), "x": round(s["point"][1], 1),
                         "y": round(s["point"][2], 1)}
            steps.append({"action": "TRAVEL", **where, "optional": True, "repTurnins": s["turnins"],
                          "note": f"Optional, repeatable: {s['who'] or 'here'} takes " + "; ".join(s["items"][:5])
                                  + f", as often as you like."})
        gains = {q: sum(x[1] for x in (db.quest(q)["reputationReward"] or []) if x[0] == fac) for q in order}
        report.append(f"{faction} {name}: {len(order)} quests, {len(stops)} repeatable hand-in stops, "
                      f"{len(steps)} steps; {len(targets) - len([t for t in targets if t in order])} left out")
        g, steps = finish(db, faction, f"endgame_{slug(faction)}_rep_{name.lower().replace(' ', '_')}",
                          f"{name} reputation", steps,
                          REP_INTROS.get(fac) or
                          f"{name}: every one-time quest that raises {name} reputation, then the repeatable "
                          f"hand-ins. Dungeon and group steps are optional.", level=55)
        g["repQuests"] = [[q, n] for q, n in gains.items() if n > 0] or None
        out.append((g, steps))
    return out


def rep_gain(v, fac):
    return sum(x[1] for x in ((v or {}).get("reputationReward") or []) if x[0] == fac)


STANDING_NAMES = {4: "Neutral", 5: "Friendly", 6: "Honored", 7: "Revered", 8: "Exalted"}
ATT_ITEMS = {}     # AllTheThings' item names, filled in main() (Forever's own items)


def rep_text(things, row, faction_name):
    """ "20 Minion's Scourgestone (+25 Argent Dawn each, until Honored)". """
    bits = []
    if row.get("rep"):
        bits.append(f"+{row['rep']} {faction_name} each")
    else:
        bits.append(f"{faction_name} reputation; the amount isn't in the data, it's learned when you hand one in")
    if row.get("from") and row["from"] > 4:
        bits.append(f"from {STANDING_NAMES[row['from']]}")
    if row.get("upTo") and row["upTo"] < 8:
        bits.append(f"until {STANDING_NAMES[row['upTo']]}")
    return ", ".join(things) + " (" + ", ".join(bits) + ")"


# -- Mount Hyjal ------------------------------------------------------------------------
def parse_hyjal(att_root):
    """Quest rewards and quartermaster stock from AllTheThings' Mount Hyjal file (read as text)."""
    path = pathlib.Path(att_root) / ".contrib/.db/forever/zones/kalimdor/mount hyjal.lua"
    rewards, vendors = {}, []
    section, quest, vendor, item = None, None, None, None
    for line in path.read_text().splitlines():
        m = re.match(r"^\t\tn\((\w+), \{", line)
        if m:
            section = m.group(1)
            continue
        if section == "QUESTS":
            m = re.match(r"^\t\t\tq\((\d+), \{", line)
            if m:
                quest = int(m.group(1))
                continue
            m = re.match(r"^\t\t\t\t\ti\((\d+)\)", line)
            if m and quest:
                rewards.setdefault(quest, []).append(int(m.group(1)))
        elif section == "VENDORS":
            m = re.match(r"^\t\t\tn\((\d+), \{\t-- (.*)$", line)
            if m:
                vendor = {"npc": int(m.group(1)), "name": re.sub(r"\s*<.*", "", m.group(2)).strip(),
                          "title": (re.search(r"<(.*)>", m.group(2)) or [None, None])[1], "items": []}
                vendors.append(vendor)
                continue
            m = re.match(r"^\t\t\t\tcoord = \{ ([\d.]+), ([\d.]+), MAP\.MOUNT_HYJAL \}", line)
            if m and vendor:
                vendor["point"] = (float(m.group(1)), float(m.group(2)))
            m = re.match(r"^\t\t\t\t\ti\((\d+)", line)
            if m and vendor:
                item = {"id": int(m.group(1)), "rep": None, "cost": None}
                vendor["items"].append(item)
            m = re.search(r"minReputation = \{ \w+, (\w+) \},\s*-- (.*?), \w+\.", line)
            if m and item:
                item["rep"] = (m.group(2), RANKS.get(m.group(1), m.group(1).title()))
            m = re.search(r'cost = \{ \{ "i", (\d+), (\d+) \} \}', line)
            if m and item:
                item["cost"] = (int(m.group(1)), int(m.group(2)))
    return rewards, vendors


def hyjal_guide(db, att, att_root, faction, report):
    data = corrections.load_new_zones()["zones"]["Mount Hyjal"]
    rewards, vendors = parse_hyjal(att_root)
    z = bnz.ZoneRoute("Mount Hyjal", data, faction, 60, set(), include_rep=True)
    steps = z.plan("Mount Hyjal at 60: from Winterspring, go through Darkwhisper Gorge up to Mount Hyjal. "
                   "Quests you already did in the campaign tick themselves off.")
    for s in steps:
        if s["action"] == "TURNIN":
            good = [i for i in rewards.get(s["questId"], []) if att.get(i, {}).get("q", 0) >= 3]
            if good:
                s["note"] += " Reward: " + ", ".join(pl.item_name(db, att, i) for i in good[:4]) + "."
    # Quartermasters: rewards that need reputation, as optional BUY steps.
    nvend = 0
    for v in vendors:
        stock = [i for i in v["items"] if i["rep"]]
        if not stock or "point" not in v:
            continue
        nvend += 1
        faction_name = stock[0]["rep"][0]
        steps.append({"action": "TRAVEL", "zoneMapId": data["uiMapId"], "x": v["point"][0], "y": v["point"][1],
                      "optional": True, "note": f"{v['name']} sells {faction_name} rewards. Come back as your "
                                                f"standing goes up."})
        for i in stock:
            cost = (f" Costs {i['cost'][1]} {pl.item_name(db, att, i['cost'][0])}." if i["cost"] else "")
            # 7.0: the standing it needs, by the faction's name (the data has no faction id
            # for these Forever factions), for the engine's reward explorer.
            rank = {n: k for k, n in STANDING_NAMES.items()}.get(i["rep"][1])
            steps.append({"action": "BUY", "itemId": i["id"], "count": 1, "zoneMapId": data["uiMapId"],
                          "x": v["point"][0], "y": v["point"][1], "optional": True,
                          "repReward": {"name": i["rep"][0], "standing": rank} if rank else None,
                          "note": f"Optional: {pl.item_name(db, att, i['id'])} from {v['name']} "
                                  f"(needs {i['rep'][1]} with {i['rep'][0]}).{cost}"})
    pl.check_coords(steps)
    report.append(f"{faction} Mount Hyjal: {len(z.done)} quests, {nvend} quartermasters, {len(steps)} steps")
    return {"id": f"endgame_{slug(faction)}_hyjal_60", "title": "Mount Hyjal at 60", "category": CATEGORY,
            "pack": PACK["id"], "faction": faction, "minLevel": 58, "maxLevel": 60, "protected": True}, steps


# -- raid prep -----------------------------------------------------------------------------
CASTERS = ["PALADIN", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID", "HUNTER"]
HEALERS = ["PALADIN", "PRIEST", "SHAMAN", "DRUID"]
PHYSICAL = ["WARRIOR", "ROGUE", "HUNTER", "PALADIN", "SHAMAN", "DRUID"]
MELEE_EDGE = ["WARRIOR", "ROGUE", "PALADIN", "SHAMAN"]
# (section, item name, count, classes or None, why)
RAID_PREP = [
    ("Consumables", "Flask of the Titans", 1, None, "for progression nights"),
    ("Consumables", "Major Healing Potion", 5, None, "for emergencies"),
    ("Consumables", "Major Mana Potion", 5, CASTERS, "for long fights"),
    ("Consumables", "Greater Fire Protection Potion", 5, None, "Molten Core, Ragnaros and Blackwing Lair"),
    ("Consumables", "Elixir of the Mongoose", 5, PHYSICAL, "agility and critical strike"),
    ("Consumables", "Elixir of Giants", 5, ["WARRIOR", "PALADIN", "SHAMAN", "DRUID"], "strength"),
    ("Consumables", "Greater Arcane Elixir", 5, CASTERS, "spell damage"),
    ("Consumables", "Elixir of Fortitude", 5, None, "more health"),
    ("Consumables", "Free Action Potion", 2, None, "for stuns and roots"),
    ("Consumables", "Dense Sharpening Stone", 10, MELEE_EDGE, "for bladed weapons"),
    ("Consumables", "Elemental Sharpening Stone", 5, MELEE_EDGE, "critical strike for melee weapons"),
    ("Consumables", "Brilliant Wizard Oil", 2, CASTERS, "spell damage on your weapon"),
    ("Consumables", "Brilliant Mana Oil", 2, HEALERS, "mana and healing on your weapon"),
    ("Enchants", "Arcanum of Focus", 1, CASTERS, "head or legs: spell damage (from a Dire Maul libram)"),
    ("Enchants", "Arcanum of Rapidity", 1, PHYSICAL, "head or legs: attack speed (from a Dire Maul libram)"),
    ("Enchants", "Arcanum of Protection", 1, ["WARRIOR", "PALADIN", "DRUID"], "head or legs: for tanks (from a Dire Maul libram)"),
    ("Enchants", "Rugged Armor Kit", 1, None, "an easy armor boost for chest, legs, hands or feet"),
    ("Resistance", "Onyxia Scale Cloak", 1, None, "needed against Nefarian in Blackwing Lair"),
    ("Resistance", "Greater Shadow Protection Potion", 2, None, "for shadow fights later on"),
    ("Resistance", "Greater Nature Protection Potion", 2, None, "for nature fights later on (Ahn'Qiraj)"),
    ("Resistance", "Greater Frost Protection Potion", 2, None, "for frost fights later on"),
    ("Resistance", "Greater Arcane Protection Potion", 2, None, "for arcane fights later on"),
    ("Keys", "Drakefire Amulet", 1, None, "the key to Onyxia's Lair"),
    ("Keys", "Aqual Quintessence", 1, None, "douses the runes in Molten Core to call Majordomo Executus",
     {"npc": "Duke Hydraxis", "how": "Duke Hydraxis, once you're Honored with the Hydraxian Waterlords"}),
    ("Keys", "Eternal Quintessence", 1, None, "the lasting version of Aqual Quintessence",
     {"npc": "Duke Hydraxis", "how": "Duke Hydraxis, once you're Revered with the Hydraxian Waterlords"}),
    ("Keys", "Seal of Ascension", 1, None, "opens Upper Blackrock Spire, on the way to Blackwing Lair"),
    ("Keys", "Shadowforge Key", 1, None, "for Blackrock Depths"),
    ("Keys", "Key to the City", 1, None, "for Stratholme's back door"),
    ("Keys", "Skeleton Key", 1, None, "for Scholomance"),
    ("Keys", "Crescent Key", 1, None, "for Dire Maul"),
]


def raid_prep_guide(db, att, faction, att_world, report):
    r = pl.Router(db, faction, att_world=att_world)
    capital = pl.CAPITALS[faction][0]

    def banker():
        # QuestieDB has no auctioneers; the city bank is a landmark everyone knows.
        for nid, n in sorted(db.npcs.items()):
            if (n.get("subName") or "") == "Banker" and db.friendly("npc", nid, faction):
                pts = qd.area_dict(n.get("spawns")).get(capital)
                if pts:
                    return (capital, pts[0][0], pts[0][1])
        raise KeyError("no banker in the data")

    city = {1537: "Ironforge", 1519: "Stormwind", 1637: "Orgrimmar", 1497: "the Undercity"}[capital]
    ah, ah_name = banker(), None
    steps, missing = [], []
    for section, name, count, classes, why, *extra in RAID_PREP:
        try:
            iid = pl.find_item(db, att, name)
        except KeyError:
            missing.append(name)
            continue
        it = db.items.get(iid) or {}
        where, how = ah, f"the auction house or a crafter in {city} (the arrow shows the bank)"
        vend = [v for v in (it.get("vendors") or []) if db.friendly("npc", v, faction) and r.p.npc_point("npc", v)]
        quests = [q for q in (it.get("questRewards") or []) if db.faction_ok(q, faction) and r.info(q)]
        drop = r.item_source(iid) if it.get("npcDrops") or it.get("objectDrops") else (None, None, None)
        if extra:
            npc = next(n for n, v in sorted(db.npcs.items()) if v["name"] == extra[0]["npc"])
            where, how = r.p.npc_point("npc", npc), extra[0]["how"]
        elif vend:
            pts = [(r.p.npc_point("npc", v, near=ah), v) for v in vend]
            pt, v = min(pts, key=lambda p: (p[0][0] != capital, pl.dist(p[0], ah) if p[0][0] == capital else 0))
            where, how = pt, db.name("npc", v)
        elif section != "Consumables" and quests:
            where, how = r.info(quests[0])["ends"][0]["point"], f"the quest {db.quest(quests[0])['name']}"
        elif section == "Keys" and drop[0]:
            where, how = drop[0], f"{drop[2]}" + (f" in {drop[1]}" if drop[1] else "") + " (it drops)"
        s = {"action": "BUY", "itemId": iid, "count": count, "zoneMapId": db.area_to_map.get(where[0]),
             "x": round(where[1], 1), "y": round(where[2], 1), "optional": True,
             "note": f"{section}: {name} x{count}, {why}. Get it from {how}."}
        if classes:
            s["class"] = classes
        steps.append(s)
    order = {"Keys": 0, "Resistance": 1, "Enchants": 2, "Consumables": 3}
    steps.sort(key=lambda s: order[s["note"].split(":")[0]])
    steps.append({"action": "TRAVEL", "zoneMapId": db.area_to_map.get(capital), "x": round(ah[1], 1),
                  "y": round(ah[2], 1), "radius": 30, "optional": True,
                  "note": "Enchants: have an enchanter put the best enchants you can afford on your weapon, "
                          "chest, cloak, bracers, gloves and boots. Ask in the trade channel."})
    pl.check_coords(steps)
    report.append(f"{faction} raid prep: {len(steps)} steps; not in the data: {missing or 'none'}")
    return {"id": f"endgame_{slug(faction)}_raid_prep", "title": "Raid prep checklist", "category": CATEGORY,
            "pack": PACK["id"], "faction": faction, "minLevel": 58, "maxLevel": 60, "protected": True}, steps


# -- endgame progression (DEV6) ------------------------------------------------------------
# The 2.0 engine's endgame dashboard (EndgameProgress.lua) reads what each guide is for and
# has its own step types: CHECKLIST (an overview or repeatable hand-in you confirm with Next),
# ACQUIRE (raid supplies to have in your bags), ENCHANT (confirm by hand) and REPUTATION (a
# final step that's done when you reach the standing you set with /ag endgame).
PURPOSES = [("_rep_", "reputation"), ("_hyjal_60", "zone_progression"), ("_raid_prep", "raid_preparation"),
            ("_gear", "gearing"), ("", "attunement")]
REP_FACTIONS = {"argent_dawn": 529, "timbermaw_hold": 576, "cenarion_circle": 609, "thorium_brotherhood": 59,
                "zandalar_tribe": 270, "hydraxian_waterlords": 749}
REP_TARGET_NOTE = ("Reach your selected reputation standing. Use /ag endgame to set a target; "
                   "repeat the listed hand-ins as needed.")


def progression(guide, steps):
    gid = guide["id"]
    guide["kind"] = "endgame"
    guide["purpose"] = guide.get("purpose") or next(p for key, p in PURPOSES if key in gid)
    guide["autoSelect"] = False
    raid_prep = guide["purpose"] == "raid_preparation"
    for s in steps:
        if s.get("action") == "TRAVEL":
            s["action"] = "ENCHANT" if (s.get("note") or "").startswith("Enchants:") else "CHECKLIST"
        elif s.get("action") == "BUY" and raid_prep:
            s["action"] = "ACQUIRE"
    if guide["purpose"] == "reputation":
        fid = REP_FACTIONS[gid.split("_rep_", 1)[1]]
        guide["reputationFactionId"] = fid
        last = steps[-1]
        steps.append({"action": "REPUTATION", "factionId": fid, "zoneMapId": last["zoneMapId"],
                      "x": last["x"], "y": last["y"], "note": REP_TARGET_NOTE})
    return guide, steps


# -- output ------------------------------------------------------------------------------
def write_pack(guides_by_file, extra=()):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/endgame.py"
    ids = []
    files = []
    for fname, guides in guides_by_file:
        body = "\n\n".join(eg.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        files.append(fname)
    for fname, text in extra:
        (OUT / fname).write_text(text)
        files.append(fname)
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = [
        "## Interface: 16001",
        "## Title: AetherGuide - Endgame pack",
        "## Notes: Level 60 guides for AetherGuide: raid attunements, pre-raid gear, reputations, Mount Hyjal and raid prep.",
        "## Author: Jon",
        f"## Version: {PACK['version']}",
        "## Dependencies: AetherGuide",
        "## X-Part-Of: AetherGuide",
        "## LoadOnDemand: 1",
        "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon",
        "",
        "## Category: Quests & Leveling",
        "",
    ] + files + ["Pack.lua"]
    (OUT / f"{FOLDER}.toc").write_text("\n".join(toc) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att", required=True, help="AllTheThings checkout (with .contrib/.db/forever)")
    ap.add_argument("--att-world", required=True, help="att_world.json from the att/world-import branch")
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    att = pl.load_att_items(args.att)
    att_world = corrections.load_att_world(args.att_world)["quests"]
    report = []
    files = []
    facts = er.att_quest_facts(args.att)
    quest_picks = {}
    ATT_ITEMS.update(att)
    for faction in ("Alliance", "Horde"):
        used = set()
        guides = attunement_guides(db, faction, att_world, report, used)
        guides.append(gear_guide(db, att, faction, att_world, report, used))
        quest_picks[faction] = preraid_quests(db, faction, att_world)
        guides += rep_guides(db, faction, att_world, report, facts)
        guides.append(hyjal_guide(db, att, args.att, faction, report))
        guides.append(raid_prep_guide(db, att, faction, att_world, report))
        # 4.0
        guides.append(eg.heads_guide(db, faction, att_world, report))
        guides.append(eg.zandalar_guide(db, faction, report))
        guides.append(eg.war_effort_guide(db, faction, report))
        guides = [progression(g, s) for g, s in guides]
        guides.append(eg.plan_guide(faction, guides, report))
        files.append((f"{faction}_Endgame.lua", guides))
    # 4.0: guides for both factions.
    raids, loot = eg.raid_guides(db, att, args.att, dc.instance_ids(db, args.questiedb), report)
    both = [progression(*eg.world_boss_guide(db, att, args.att, report))]
    both += [progression(g, s) for g, s in eg.key_guides(db, report)]
    both.append(progression(*eg.tier_guide(db, att, args.att, loot, report)))
    files.append(("Raids.lua", raids))
    files.append(("Both_Endgame.lua", both))
    # 4.5: pre-raid gear candidates for the engine's planner (/ag preraid).
    pre = epr.candidates(db, att, args.att, quest_picks, report)
    # 4.5: what to bring to each raid and where it comes from (/ag consumables).
    cons = ecs.plan(db, att, raids, report)
    write_pack(files, [("PreRaid.lua", epr.lua(pre, pl.file_header(f"{FOLDER}/PreRaid.lua", "tools/packs/endgame.py"))),
                       ("Consumables.lua", ecs.lua(cons, pl.file_header(f"{FOLDER}/Consumables.lua",
                                                                        "tools/packs/endgame.py")))])
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
