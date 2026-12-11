"""Battlegrounds pack (3.0): battleground quests and twink gear for the brackets.

Guides, one set per faction:
- Battleground quests, one guide per bracket (10-19, 20-29, ... 60): the
  Warsong Gulch, Arathi Basin and Alterac Valley quests QuestieDB files under
  each battleground, that this faction can do at that bracket, planned with
  packlib.Router (givers at the battlemasters and outposts).
- Bracket gear for players who stay at 19, 29 or 39: for each equipment slot
  and armour type, the best quest reward (item level, then quality) a character
  can get and wear at that level, from AllTheThings' item export (slot, armour
  type, quality, item level) and QuestieDB's quest rewards. Lead-in quests come
  along (Router.closure). The turn-ins name the reward.
- Alterac Valley reputation (4.0): Stormpike Guard or Frostwolf Clan to
  exalted. Every one-time Alterac Valley quest (planned with Router), then a
  stop for each repeatable hand-in with the reputation QuestieDB gives for it,
  the insignia quests at each standing (QuestieDB's minimum reputation), and
  the supply officer with what AllTheThings lists for sale. Every step has
  repGoal, so the engine shows the reputation bar.
- World PvP objectives (4.0): the Eastern Plaguelands towers and the Silithyst
  in Silithus, from AllTheThings' quests (giver and tower positions).
- Battleground plans (4.0, Plans.lua): a simple plan per battleground by role,
  in our own words; the engine shows it when you enter (/ag plan). 1.3.0 adds
  premade plans for a group of ten (roles "Premade setup" and "Premade
  call-outs", /ag plan premade): who does what and the short calls to agree on.
- Darkspear Islands (1.2.0), WoW: Forever's own battleground from level 30:
  its quests in the bracket guides (The Battle for Darkspear Islands! in the
  Barrens and the Marks of Honor hand-in at each level band), a reputation
  guide per faction (Darkspear Raiders or Theramore Expeditionary Force: the
  quartermaster's wares, Friendly wares behind a rep filter, the exalted
  achievement) and a plan. All from AllTheThings' Forever file and DB2 tables,
  and QuestieDB's zone tables (instance id, place names); QuestieDB has none of
  its quests. Not in the data: reputation amounts, quest rewards, the care
  package quests' givers and which copy of each hand-in repeats.
- Objective drills (1.3.0): practice routes inside a battle, per faction,
  repeatable: Warsong Gulch flag runs (the two graveyards: the data has no
  flag room spots), an Arathi Basin loop through the five banners from your
  side's own graveyard, and the Alterac Valley push (your graveyard, your
  captain, Snowfall, their captain, their general). Spots are QuestieDB's
  spirit guide, banner and NPC spawns; the level is the lowest any of the
  battleground's quests asks for. Darkspear Islands has no spots in the data,
  so its drill is a "Defense drill" line in its plan instead.

    python3 tools/packs/battlegrounds.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json
"""
import argparse
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
import common  # noqa: E402
import common as C  # noqa: E402
import corrections  # noqa: E402
import questdata as qd  # noqa: E402
from endgame import blocked_by_raid, plain_quest  # noqa: E402

PACK = {"id": "battlegrounds", "title": "Battlegrounds", "version": "1.3.0", "kind": "pack",
        "addon": "AetherGuide_Battlegrounds", "routeSchema": 2, "author": "Fantasy Glass UI"}
FOLDER = "AetherGuide_Battlegrounds"
CATEGORY = "Battlegrounds"
OUT = pl.ROOT / "packs" / FOLDER
BG_AREAS = {3277: "Warsong Gulch", 3358: "Arathi Basin", 2597: "Alterac Valley"}
BRACKETS = [(10, 19), (20, 29), (30, 39), (40, 49), (50, 59), (60, 60)]
TWINK = [19, 29, 39]
SLOTS = {1: "head", 2: "neck", 3: "shoulders", 5: "chest", 20: "chest", 6: "waist", 7: "legs", 8: "feet",
         9: "wrists", 10: "hands", 11: "finger", 12: "trinket", 16: "back", 13: "one-hand", 21: "main hand",
         22: "off hand", 14: "shield", 23: "held in off hand", 17: "two-hand", 15: "ranged", 25: "thrown",
         26: "ranged"}
ARMOR = {1: "cloth", 2: "leather", 3: "mail", 4: "plate"}
WEAPON = {0: "axe", 1: "two-handed axe", 2: "bow", 3: "gun", 4: "mace", 5: "two-handed mace", 6: "polearm",
          7: "sword", 8: "two-handed sword", 10: "staff", 13: "fist weapon", 15: "dagger", 16: "thrown",
          18: "crossbow", 19: "wand"}


def slug(faction):
    return faction.lower()


def finish(db, faction, gid, title, steps, intro, lo, hi):
    pl.add_requirements(db, faction, steps)
    pl.check_coords(steps)
    if steps:
        first = steps[0]
        steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                         "radius": 60, "optional": True, "note": intro})
    return {"id": gid, "title": title, "category": CATEGORY, "pack": PACK["id"], "faction": faction,
            "minLevel": lo, "maxLevel": hi, "protected": True}, steps


def bg_quest_guides(db, faction, att_world, report, di=None):
    out = []
    for lo, hi in BRACKETS:
        r = pl.Router(db, faction, att_world=att_world)
        targets = []
        for qid, v in sorted(db.quests.items()):
            if (v["zoneOrSort"] or 0) not in BG_AREAS or not db.faction_ok(qid, faction):
                continue
            need = v["requiredLevel"] or v["questLevel"] or 0
            if not lo <= need <= hi or v["requiredClasses"]:
                continue
            if (v["specialFlags"] or 0) & 1:
                continue                                  # repeatable mark and supply hand-ins
            if r.info(qid) is None:
                continue                                  # no giver or objective we can place
            targets.append(qid)
        extra = darkspear_steps(db, di, faction, lo, hi) if di else []
        if not targets and not extra:
            report.append(f"{faction} {lo}-{hi}: no battleground quests")
            continue
        order = r.closure(targets) if targets else []
        steps = r.route(order) if order else []
        report.append(f"{faction} BG quests {lo}-{hi}: {len(order)} quests, {len(steps)} steps; "
                      f"left out {sorted(r.skipped) or 'none'}"
                      + (f"; {DI}: {len([s for s in extra if s['action'] == 'ACCEPT'])} quests" if extra else ""))
        if extra:
            steps += [darkspear_queue_step(di, faction, extra)] + extra
        if not steps:
            continue
        bgs = sorted({BG_AREAS[db.quest(q)["zoneOrSort"]] for q in order if (db.quest(q)["zoneOrSort"] or 0) in BG_AREAS}
                     | ({DI} if extra else set()))
        out.append(finish(db, faction, f"bg_{slug(faction)}_quests_{lo}_{hi}", f"Battleground quests ({lo}-{hi})",
                          steps, f"Battleground quests for {lo}-{hi} ({pl_names(bgs)}). Join a battleground "
                                 f"from the battlemasters in your capital; these quests give experience and "
                                 f"honor for what you'd do there anyway.", lo, hi))
    return out


def pl_names(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def gear_kind(it):
    """'chest (leather)', 'one-hand (sword)', or None for things we don't list."""
    slot = SLOTS.get(it.get("inventoryType"))
    if not slot:
        return None
    if it.get("class") == 4 and slot not in ("neck", "finger", "trinket", "back", "shield", "held in off hand"):
        armor = ARMOR.get(it.get("subclass"))
        return f"{armor} {slot}" if armor else None
    if it.get("class") == 2:
        w = WEAPON.get(it.get("subclass"))
        return (slot if w == slot else f"{slot} {w}") if w else None
    return slot


def twink_guides(db, att, faction, att_world, report):
    rewards = {}
    for iid, it in db.items.items():
        for q in it.get("questRewards") or []:
            rewards.setdefault(q, []).append(iid)
    out = []
    for cap in TWINK:
        r = pl.Router(db, faction, att_world=att_world)
        cands = {}                                        # kind -> [(iLvl, quality, item, quest)]
        for qid, items in sorted(rewards.items()):
            v = db.quest(qid)
            if not v or not db.faction_ok(qid, faction) or not plain_quest(db, qid) or v["requiredClasses"]:
                continue
            if (v["requiredLevel"] or v["questLevel"] or 99) > cap or (v["zoneOrSort"] or 0) in pl.PVP_AREAS:
                continue
            for iid in items:
                a = att.get(iid) or {}
                lvl = (db.items.get(iid) or {}).get("requiredLevel") or 0
                kind = gear_kind(a)
                if not kind or lvl > cap or a.get("q", 0) < 2:
                    continue
                cands.setdefault(kind, []).append((a.get("iLvl", 0), a.get("q", 0), iid, qid))
        # Per slot: among rewards within 2 item levels of the best, the one with the
        # shortest chain to it (a long story chain for a small upgrade isn't worth it).
        best = {}
        for kind, cs in cands.items():
            cs = [c for c in cs if not blocked_by_raid(r, c[3]) and r.info(c[3]) is not None]
            if not cs:
                continue
            top = max(c[0] for c in cs)
            near = [c for c in cs if c[0] >= top - 2]
            best[kind] = min(near, key=lambda c: (len(r.closure([c[3]])), -c[0], -c[1], c[3]))
        targets, notes = [], {}
        for kind, (_, _, iid, qid) in sorted(best.items()):
            if qid not in targets:
                targets.append(qid)
            notes.setdefault(qid, []).append(f"{pl.item_name(db, att, iid)} ({kind})")
        order = r.closure(targets)
        steps = r.route(order, extra_notes={("TURNIN", q): "Bracket reward: " + "; ".join(n) + "." for q, n in notes.items()})
        report.append(f"{faction} gear {cap}: {len(best)} slots, {len(targets)} quests, {len(order)} with lead-ins, "
                      f"{len(steps)} steps")
        out.append(finish(db, faction, f"bg_{slug(faction)}_gear_{cap}", f"Bracket gear for {cap}", steps,
                          f"Staying at {cap} for battlegrounds? These quests give the best reward you can wear at "
                          f"{cap} for each slot and armour type. Take the one for your class at each turn-in; skip "
                          f"quests whose reward you don't need. Stop questing for "
                          f"experience once you reach {cap}.",
                          max(1, cap - 9), cap))
    return out


AV_FACTION = {"Alliance": (730, "Stormpike Guard"), "Horde": (729, "Frostwolf Clan")}
AV_VENDOR = {"Alliance": 13216, "Horde": 13218}
STANDING = {0: "Neutral", 3000: "Friendly", 9000: "Honored", 21000: "Revered", 42000: "Exalted"}
AV_FILE = ".contrib/.db/forever/pvp/battlegrounds/alterac valley.lua"


def standing_of(value):
    """Standing index (4 Neutral .. 8 Exalted) and name for a reputation value."""
    best = max(t for t in STANDING if t <= value)
    return 4 + sorted(STANDING).index(best), STANDING[best]


def rep_amount(v, fid):
    for f, amount in v["reputationReward"] or []:
        if f == fid:
            return amount
    return None


def av_vendor_items(att_root, npc):
    text = (pathlib.Path(att_root) / AV_FILE).read_text()
    m = re.search(r"n\(%d,\s*\{[^\n]*\n(.*?)\n\t\t\t\}\)," % npc, text, re.S)
    return re.findall(r"i\(\d+\),\s*--\s*([^\n]+)", m.group(1)) if m else []


def av_vendor_ids(att_root, npc):
    """Item ids the supply officer sells (7.0: for the engine's reward explorer)."""
    text = (pathlib.Path(att_root) / AV_FILE).read_text()
    m = re.search(r"n\(%d,\s*\{[^\n]*\n(.*?)\n\t\t\t\}\)," % npc, text, re.S)
    return [int(i) for i in re.findall(r"i\((\d+)\),", m.group(1))] if m else []


def av_rep_guide(db, faction, att_world, att_root, report):
    fid, fname = AV_FACTION[faction]
    goal = {"factionId": fid, "standing": 8}
    r = pl.Router(db, faction, att_world=att_world)
    once, repeat = [], []
    for qid, v in sorted(db.quests.items()):
        if v["zoneOrSort"] != 2597 or not db.faction_ok(qid, faction) or r.info(qid) is None:
            continue
        if rep_amount(v, fid) is None and not (v["requiredMinRep"] and v["requiredMinRep"][0] == fid):
            continue
        (repeat if (v["specialFlags"] or 0) & 1 else once).append(qid)
    order = r.closure(once)
    notes = {}
    for q in order:
        v = db.quest(q)
        bits = []
        if v["requiredMinRep"] and v["requiredMinRep"][0] == fid:
            bits.append(f"needs {standing_of(v['requiredMinRep'][1])[1]} with the {fname}")
        if rep_amount(v, fid):
            bits.append(f"{rep_amount(v, fid)} reputation")
        if bits:
            notes[("TURNIN", q)] = q and (db.quest(q)["name"] + ": " + ", ".join(bits) + ".")
    steps = r.route(order, extra_notes=notes)
    pl.add_requirements(db, faction, steps)
    for st in steps:
        v = db.quest(st.get("questId") or 0) or {}
        mr = v.get("requiredMinRep")
        if mr and mr[0] == fid and st.get("questId"):
            st["rep"] = {"factionId": fid, "standing": standing_of(mr[1])[0]}
    for q in repeat:
        info = r.info(q)
        z, x, y = info["ends"][0]["point"]
        z = db.area_to_map.get(z, z)
        v = db.quest(q)
        amount = rep_amount(v, fid)
        steps.append({"action": "TRAVEL", "zoneMapId": z, "x": x, "y": y, "radius": 30, "optional": True,
                      "note": f"Hand-in you can repeat: {v['name']} ({db.name('npc', info['ends'][0]['id'])}). "
                              + (f"{amount} {fname} reputation each time." if amount else "")})
    vendor = AV_VENDOR[faction]
    pts = [p for p in C_spawns(db, vendor)]
    items = av_vendor_items(att_root, vendor)
    if pts and items:
        z, x, y = pts[0]
        steps.append({"action": "TRAVEL", "zoneMapId": z, "x": x, "y": y, "radius": 30, "optional": True,
                      "sells": av_vendor_ids(att_root, vendor)[:12] or None,
                      "note": f"{db.name('npc', vendor)}, the supply officer, sells the {fname} rewards: "
                              + ", ".join(i.replace("(MOUNT!)", "(mount)").strip() for i in items[:12]) + ". The item tooltip says the standing "
                              "each one needs."})
    for st in steps:
        st["repGoal"] = goal
    report.append(f"{faction} AV reputation: {len(order)} one-time quests, {len(repeat)} repeatable hand-ins, "
                  f"{len(steps)} steps")
    if not steps:
        return None
    pl.check_coords(steps)
    return finish(db, faction, f"bg_{slug(faction)}_av_reputation", f"Alterac Valley reputation ({fname})", steps,
                  f"{fname} to exalted: the one-time Alterac Valley quests first, then the hand-ins you can repeat "
                  f"(armor scraps, supplies, medals and the like you collect in the battleground). The bar under "
                  f"each step shows how far you are.", 51, 60)


def C_spawns(db, npc):
    out = []
    for area, x, y in common.spawn_list(db, "npc", npc):
        if area in db.area_to_map:
            out.append((db.area_to_map[area], x, y))
    return out


WORLD_PVP_ATT = {"Alliance": [(9664, "zones/eastern kingdoms/eastern plaguelands.lua"),
                              (9419, "zones/kalimdor/silithus.lua")],
                 "Horde": [(9665, "zones/eastern kingdoms/eastern plaguelands.lua"),
                           (9422, "zones/kalimdor/silithus.lua")]}


def att_quest_body(att_root, path, qid):
    text = (pathlib.Path(att_root) / ".contrib/.db/forever" / path).read_text()
    m = re.search(r"\bq\(%d,\s*\{" % qid, text)
    if not m:
        return None
    i, depth = m.end(), 1
    while depth and i < len(text):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return text[m.end():i - 1]


def world_pvp_guide(db, faction, att_world, att_root, report):
    sys.path.insert(0, str(pl.ROOT / "tools"))
    import att_world as AW
    steps = []
    for qid, path in WORLD_PVP_ATT[faction]:
        q = att_world.get(str(qid))
        body = att_quest_body(att_root, path, qid)
        if not q or not body or not q["points"]:
            report.append(f"{faction} world PvP: quest {qid} not in the data, left out")
            continue
        for pre in q["pre"]:
            p = att_world.get(str(pre))
            if p and p["points"]:
                z, x, y = p["points"][0]
                steps.append({"action": "ACCEPT", "questId": pre, "zoneMapId": z, "x": x, "y": y,
                              "note": f"Accept {p['name']} from {p['giverName']}."})
                steps.append({"action": "TURNIN", "questId": pre, "zoneMapId": q["points"][0][0], "x": q["points"][0][1],
                              "y": q["points"][0][2], "gameWaypoint": True,
                              "note": f"Turn in {p['name']} to {q['giverName']}."})
        name = re.sub(r"\s*\[(ALLIANCE|HORDE)\]", "", q["name"])
        z, x, y = q["points"][0]
        steps.append({"action": "ACCEPT", "questId": qid, "zoneMapId": z, "x": x, "y": y,
                      "note": f"Accept {name} from {q['giverName']}."})
        objs = re.findall(r"objective\(\d+,\s*\{\s*--\s*([^\n]+)\n\s*coord\s*=\s*\{\s*([\d.]+),\s*([\d.]+),\s*MAP\.([A-Z_]+)", body)
        for text, ox, oy, mp in objs:
            m = AW.UIMAP.get(mp)
            if m:
                steps.append({"action": "COMPLETE", "questId": qid, "zoneMapId": m, "x": float(ox), "y": float(oy),
                              "note": f"{text.strip()}: stand in the tower's area until the bar fills for your side. "
                                      f"Players from the other side can take it back."})
        if not objs:
            steps.append({"action": "COMPLETE", "questId": qid, "zoneMapId": z, "x": x, "y": y,
                          "note": f"{name}: pick up Silithyst from the geysers and mounds around Silithus and "
                                  f"carry it back to your side's camp. Players from the other side can take it "
                                  f"from you if you die."})
        steps.append({"action": "TURNIN", "questId": qid, "zoneMapId": z, "x": x, "y": y, "gameWaypoint": True,
                      "note": f"Turn in {name} to {q['giverName']}."})
    report.append(f"{faction} world PvP: {len(steps)} steps")
    if not steps:
        return None
    pl.check_coords(steps)
    return finish(db, faction, f"bg_{slug(faction)}_world_pvp", "World PvP objectives", steps,
                  "World PvP: the Eastern Plaguelands towers and the Silithyst in Silithus. Expect players from "
                  "the other side; go with a group. When it's busiest depends on your realm, so it isn't given "
                  "here.", 53, 60)


# -- Darkspear Islands (1.2.0) -------------------------------------------------
# WoW: Forever's own battleground, from level 30. QuestieDB has none of it, so
# everything comes from AllTheThings' Forever file for it (quests, givers and
# positions, factions, quartermasters and their wares, the achievement) and the
# DB2 tables ATT ships (achievement text, statistics, quest objective trees),
# plus QuestieDB's zone tables for its instance id and place names. Read as
# text; nothing is executed.
DI = "Darkspear Islands"
DI_FILE = ".contrib/.db/forever/pvp/battlegrounds/darkspear islands.lua"
DI_WAGO = ".contrib/.db/forever/.config/.wago/"
DI_MARK = 274895
# Where the hand-in givers (Horde Warbringer, Alliance Brigadier General) are
# met in these guides: the spot nearest the Barrens givers. The others are named.
DI_MARK_MAP = {"Alliance": 1440, "Horde": 1413}
MAP_NAMES = {1413: "the Barrens", 1416: "Alterac Mountains", 1417: "Arathi Highlands", 1440: "Ashenvale",
             1453: "Stormwind", 1454: "Orgrimmar", 1455: "Ironforge", 1456: "Thunder Bluff", 1457: "Darnassus",
             1458: "the Undercity"}


def lua_block(text, start):
    """Text inside the { } that opens at or after `start`."""
    i = text.index("{", start) + 1
    depth, j = 1, i
    while depth and j < len(text):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        j += 1
    return text[i:j - 1]


def plural(name):
    return re.sub(r"\bMark of\b", "Marks of", name)


def di_name(name):
    name = re.sub(r"\s*\[Level \d+\]", "", name)
    return re.sub(r"\s*\((Alliance|Horde)\)", "", name).strip()


def di_side(body):
    m = re.search(r"races\s*=\s*(HORDE|ALLIANCE)_ONLY", body)
    return m and m.group(1).title()


def di_point(text):
    import att_world as AW
    m = re.search(r"coord\s*=\s*\{\s*([\d.]+),\s*([\d.]+),\s*MAP\.([A-Z_]+)", text)
    return m and AW.UIMAP.get(m.group(3)) and (AW.UIMAP[m.group(3)], float(m.group(1)), float(m.group(2)))


def load_darkspear(att_root, qdb_root):
    """Everything the guides say about Darkspear Islands, from the data."""
    sys.path.insert(0, str(pl.ROOT / "tools"))
    import csv
    root = pathlib.Path(att_root)
    text = (root / DI_FILE).read_text()
    di = {"quests": [], "vendors": {}, "factions": {}, "achievements": {}, "places": [], "bases": None,
          "stats": [], "objectives": set(), "mark": None, "instanceId": None, "premier": 0}
    for m in re.finditer(r"\bq\((\d+),\s*\{\s*--\s*([^\n]+)", text):
        body = lua_block(text, m.start())
        lvl = re.search(r"lvl\s*=\s*(?:\{\s*(\d+),\s*(\d+)\s*\}|(\d+))", body)
        lo, hi = (int(lvl.group(1)), int(lvl.group(2))) if lvl and lvl.group(1) else ((int(lvl.group(3)),) * 2 if lvl else (None, None))
        qg = re.search(r"qg\s*=\s*(\d+),\s*--\s*([^\n]+)", body)
        cost = re.search(r'cost\s*=\s*\{\s*\{\s*"i",\s*(\d+),\s*(\d+)', body)
        obj = re.findall(r"objective\(\d+\),\s*--\s*(?:0/1\s*)?([^\n]+)", body)
        turnin = re.search(r"Turned in to ([^.\n]+?) at ([^.\n]+)\.", body)
        di["quests"].append({"id": int(m.group(1)), "name": di_name(m.group(2)), "lo": lo, "hi": hi,
                             "side": di_side(body), "giver": qg and int(qg.group(1)),
                             "giverName": qg and qg.group(2).strip(), "point": di_point(body),
                             "cost": cost and (int(cost.group(1)), int(cost.group(2))),
                             "repeatable": "repeatable = true" in body, "objectives": [o.strip() for o in obj],
                             "turnin": turnin and (turnin.group(1).strip(), turnin.group(2).strip())})
    for m in re.finditer(r"\bn\((\d+),\s*\{\s*--\s*([^<\n]+)<([^>\n]+)>", text):
        body = lua_block(text, m.start())
        items, seen = [], set()
        for im in re.finditer(r"\bi\((\d+)(?:,\s*\{\s*--\s*([^\n]+)\n\s*minReputation\s*=\s*\{\s*\d+,\s*([A-Z]+)"
                              r"|\),\s*--\s*([^\n]+))", body):
            name = (im.group(2) or im.group(4)).strip()
            if name not in seen:
                seen.add(name)
                items.append((name, im.group(3) and im.group(3).title()))
        di["vendors"][di_side(body)] = {"id": int(m.group(1)), "name": m.group(2).strip(),
                                        "title": m.group(3).strip(), "point": di_point(body), "items": items}
    for m in re.finditer(r"\bfaction\((\d+),\s*\{\s*--\s*([^\n]+)", text):
        di["factions"][di_side(lua_block(text, m.start()))] = (int(m.group(1)), m.group(2).strip())
    mark = re.search(r"\bi\(%d\),\s*--\s*([^\n]+)" % DI_MARK, text)
    di["mark"] = mark and mark.group(1).strip()
    achs = {int(m.group(1)): di_side(lua_block(text, m.start()))
            for m in re.finditer(r"\bach\((\d+),\s*\{", text)}
    with open(next(root.glob(DI_WAGO + "Achievement.*.csv")), newline="") as f:
        for row in csv.DictReader(f):
            aid = int(row["ID"])
            if aid in achs:
                di["achievements"][achs[aid]] = (row["Title_lang"], row["Description_lang"], row["Reward_lang"])
            elif row["Title_lang"].startswith(DI + " ") and row["Category"] == "153":
                di["stats"].append(row["Title_lang"][len(DI) + 1:])     # battleground statistics
    with open(next(root.glob(DI_WAGO + "CriteriaTree.*.csv")), newline="") as f:
        for row in csv.DictReader(f):
            d = row["Description_lang"]
            b = re.search(r"Win %s while controlling all (\w+) bases" % DI, d)
            if b:
                di["bases"] = b.group(1)
            if d.startswith("Win in " + DI):
                di["objectives"].add("win")
    zones = pathlib.Path(qdb_root) / "support/Forever/Zones"
    inst = re.search(r"\[(\d+)\]\s*=\s*\d+,\s*--\s*%s\s*$" % DI, (zones / "instanceIdToAreaId.lua").read_text(), re.M)
    di["instanceId"] = inst and int(inst.group(1))
    di["places"] = re.findall(r"--\s*([^\n]+?)\s*->\s*%s\s*$" % DI, (zones / "areaIdToUiMapId.lua").read_text(), re.M)
    premier = (root / ".contrib/.db/forever/pvp/premier gear.lua").read_text()
    di["premier"] = sorted({int(n) for n in re.findall(r'\{\s*"i",\s*%d,\s*(\d+)\s*\}' % DI_MARK, premier)})
    return di


def di_mark_giver(db, faction, giver):
    pts = C_spawns(db, giver)
    pick = next((p for p in pts if p[0] == DI_MARK_MAP[faction]), pts[0] if pts else None)
    others = sorted({MAP_NAMES.get(p[0]) for p in pts if p[0] != pick[0] and MAP_NAMES.get(p[0])}) if pick else []
    return pick, others


def darkspear_steps(db, di, faction, lo, hi):
    """The Darkspear Islands quests a faction can do in a bracket."""
    qs = [q for q in di["quests"] if q["side"] == faction and q["lo"] and q["giver"] and q["lo"] <= hi and q["hi"] >= lo]
    battle = [q for q in qs if q["point"] and not q["cost"]]
    marks = {}
    for q in qs:
        if q["cost"]:
            marks.setdefault((q["name"], q["lo"]), q)        # the first of each same-named pair
    steps = []
    for q in battle:
        x = {"zoneMapId": q["point"][0], "x": q["point"][1], "y": q["point"][2]}
        win = "win a battle in Darkspear Islands" if "win" in di["objectives"] else "do what the quest log asks in Darkspear Islands"
        steps.append(dict(action="ACCEPT", questId=q["id"], minLevel=q["lo"], **x,
                          note=f"Accept {q['name']} from {q['giverName']} in the Barrens (levels {q['lo']}-{q['hi']})."))
        steps.append(dict(action="COMPLETE", questId=q["id"], gameWaypoint=True, **x,
                          note=f"{q['name']}: {win}. Your quest log has the details."))
        steps.append(dict(action="TURNIN", questId=q["id"], gameWaypoint=True, **x,
                          note=f"Turn in {q['name']} to {q['giverName']}."))
    for q in marks.values():
        pick, others = di_mark_giver(db, faction, q["giver"])
        if not pick:
            continue
        x = {"zoneMapId": pick[0], "x": pick[1], "y": pick[2]}
        where = f" There's one in {pl_names(others)} too." if others else ""
        n = q["cost"][1]
        spare = (f" Spare marks: premier PvP gear costs {pl_names([str(c) for c in di['premier']])} "
                 f"{plural(di['mark'])} with honor points.") if di["premier"] else ""
        steps.append(dict(action="ACCEPT", questId=q["id"], minLevel=q["lo"], **x,
                          note=f"Accept {q['name']} from the {q['giverName']} in {MAP_NAMES[pick[0]]}.{where}"))
        steps.append(dict(action="COMPLETE", questId=q["id"], gameWaypoint=True, **x,
                          note=f"{q['name']}: bring {n} {plural(di['mark'])}. You get them from Darkspear Islands battles."
                               + spare))
        steps.append(dict(action="TURNIN", questId=q["id"], **x, note=f"Turn in {q['name']} to the {q['giverName']}."))
    return steps


def darkspear_queue_step(di, faction, steps):
    first = steps[0]
    return {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"], "radius": 60,
            "optional": True,
            "note": f"{DI} is WoW: Forever's own battleground, open from level 30. Queue for it the way you join the "
                    f"other battlegrounds. Each level band (30, 40, 50 and 60) has its own copy of these quests."}


def darkspear_rep_guide(db, di, faction, report):
    if faction not in di["factions"] or faction not in di["vendors"]:
        report.append(f"{faction} {DI} reputation: no faction or quartermaster in the data, left out")
        return None
    fid, fname = di["factions"][faction]
    v = di["vendors"][faction]
    z, x, y = v["point"]
    goal = {"factionId": fid, "standing": 8}
    role = v["title"]                                 # "Darkspear Raiders Quartermaster" -> "... quartermaster"
    if role.startswith(fname):
        role = fname + role[len(fname):].lower()
    friendly = [n for n, need in v["items"] if need == "Friendly"]
    rest = [n for n, need in v["items"] if not need]
    steps = [{"action": "TRAVEL", "zoneMapId": z, "x": x, "y": y, "radius": 30, "optional": True,
              "note": f"{v['name']}, the {role}, sells the {fname} rewards: {pl_names(rest)}. "
                      f"The item tooltip says the standing each one needs."}]
    if friendly:
        steps.append({"action": "TRAVEL", "zoneMapId": z, "x": x, "y": y, "radius": 30, "optional": True,
                      "rep": {"factionId": fid, "standing": 5},
                      "note": f"You're Friendly with the {fname}: {v['name']} now sells you {pl_names(friendly)}."})
    givers = {q["giverName"]: q["point"] for q in di["quests"]
              if q["side"] == faction and q["point"] and not q["cost"] and q["giverName"]}
    for name, (gz, gx, gy) in givers.items():
        steps.append({"action": "TRAVEL", "zoneMapId": gz, "x": gx, "y": gy, "radius": 30, "optional": True,
                      "note": f"{name} gives The Battle for {DI}! at levels "
                              f"{pl_names(sorted({str(q['lo']) for q in di['quests'] if q['giverName'] == name}))}. Each one is in the "
                              f"Battleground quests guide for your bracket."})
    for q in di["quests"]:
        if q["turnin"] and q["objectives"] and not q["giver"]:
            npc, place = q["turnin"]
            gp = next((p for n, p in givers.items() if n == npc), None)
            if gp:                                     # only where the turn-in NPC is this faction's
                steps.append({"action": "TRAVEL", "zoneMapId": gp[0], "x": gp[1], "y": gp[2], "radius": 30,
                              "optional": True,
                              "note": f"{q['name']} (level {q['lo']}): {q['objectives'][0][0].lower() + q['objectives'][0][1:]}. "
                                      f"It's turned in to {npc} at {place}; the data doesn't say yet who gives it."})
    ach = di["achievements"].get(faction)
    if ach:
        title, desc, reward = ach
        steps.append({"action": "TRAVEL", "zoneMapId": z, "x": x, "y": y, "radius": 30, "optional": True,
                      "rep": {"factionId": fid, "standing": 8},
                      "note": f"Exalted with the {fname}: that's the achievement {title} (reward: {reward[:1].lower() + reward[1:].rstrip('.')})."})
    for st in steps:
        st["repGoal"] = goal
    report.append(f"{faction} {DI} reputation: {len(steps)} steps, {len(v['items'])} wares")
    return finish(db, faction, f"bg_{slug(faction)}_darkspear_reputation", f"{DI} reputation ({fname})", steps,
                  f"The {fname} are the {faction} side of {DI}: what their quartermaster sells, where their quests are and what "
                  f"exalted gives. The data doesn't say how much reputation a battle or quest gives; the bar under "
                  f"each step shows how far you are.", 30, 60)


# --------------------------------------------------------------------------- objective drills (1.3.0)
SPIRIT = {"Alliance": 13116, "Horde": 13117}
CAPTAINS = {"Alliance": 11949, "Horde": 11947}       # Captain Balinda Stonehearth, Captain Galvangar
GENERALS = {"Alliance": 11948, "Horde": 11946}       # Vanndar Stormpike, Drek'Thar
MIDDLE_BANNER = 180418                               # Snowfall Banner (Alterac Valley)
WSG, AB, AV = 3277, 3358, 2597


def other(faction):
    return "Horde" if faction == "Alliance" else "Alliance"


def bg_min_level(db, area):
    """The lowest level a battleground's quests ask for (1 = no level): when you can queue."""
    lv = [v["requiredLevel"] for v in db.quests.values() if v["zoneOrSort"] == area and (v["requiredLevel"] or 0) > 1]
    return min(lv) if lv else 10


def own_graveyard(db, area, faction):
    """The spirit guide spot only this faction has in a battleground: its own graveyard."""
    mine = [tuple(p) for p in db.spawns("npc", SPIRIT[faction]).get(area, [])]
    theirs = {tuple(p) for p in db.spawns("npc", SPIRIT[other(faction)]).get(area, [])}
    only = [p for p in mine if p not in theirs]
    return only[0] if len(only) == 1 else None


def drill_guide(db, faction, gid, title, area, steps, intro, report):
    m = db.area_to_map[area]
    for st in steps:
        st.setdefault("action", "TRAVEL")
        st["zoneMapId"] = m
        st.setdefault("radius", 12)
    pl.check_coords(steps)
    steps[0]["note"] = intro + " " + steps[0]["note"]
    report.append(f"{faction} {title}: {len(steps)} steps")
    return ({"id": gid, "title": title, "category": CATEGORY, "pack": PACK["id"], "faction": faction,
             "minLevel": bg_min_level(db, area), "maxLevel": 60, "repeatable": True, "protected": True}, steps)


def drill_guides(db, faction, report):
    """Practice routes inside Warsong Gulch, Arathi Basin and Alterac Valley, on spots from the data."""
    out = []
    # Warsong Gulch: the two graveyards are the only spots in the data; the flag rooms aren't.
    home, away = own_graveyard(db, WSG, faction), own_graveyard(db, WSG, other(faction))
    if home and away:
        out.append(drill_guide(db, faction, f"bg_{slug(faction)}_drill_wsg", "Drill: Warsong Gulch flag runs", WSG, [
            {"x": home[0], "y": home[1], "note": "Start at your side's own graveyard, which the enemy can't take; "
                                                 "your flag room is in the base behind it. Walk to the enemy end now "
                                                 "and learn the ways through: the middle, and each side."},
            {"x": away[0], "y": away[1], "note": "The enemy's graveyard, by their base. Carrier drill: from their "
                                                 "flag room, choose your way home before you take the flag, and tell "
                                                 "your team which way you'll come. The quickest way isn't always "
                                                 "the safest."},
            {"x": home[0], "y": home[1], "note": "Home again. Defense drill: when your flag goes, two players chase "
                                                 "the enemy carrier and say where they're heading; the rest keep "
                                                 "your own carrier alive."}],
            "Warsong Gulch drill, for the quiet moments of a battle. The battleground map shows where the flags "
            "are; the data has no spot for the flag rooms, so the steps use the two graveyards.", report))
    # Arathi Basin: the five banners, a loop from your side's graveyard.
    start = own_graveyard(db, AB, faction)
    banners = [(db.name("object", o)[:-len(" Banner")], p) for o in sorted(db.objects)
               if (db.name("object", o) or "").endswith(" Banner") for p in db.spawns("object", o).get(AB, [])[:1]]
    if start and len(banners) >= 3:
        mid = min(banners, key=lambda b: math.hypot(b[1][0] - 50, b[1][1] - 50))[0]
        order = C.tour([((p[0], p[1]), n) for n, p in banners], start_near=start)
        if C.d2(order[-1][0], start) < C.d2(order[1][0], start):
            order = order[:1] + order[1:][::-1]          # go round the shorter way first
        steps = [{"x": start[0], "y": start[1], "note": "Start at your side's own graveyard, which the enemy can't take."}]
        for i, ((x, y), name) in enumerate(order):
            where = (", the base nearest your start: take it first every battle." if i == 0 else
                     ", the base in the middle: every road passes near it, so it's the hardest to hold." if name == mid else ".")
            steps.append({"x": x, "y": y, "note": f"The {name} banner{where} Defense drill: stand on the flag, not "
                                                  f"beside it, so you see anyone who comes to click it, and hit them to stop "
                                                  f"the click. Say \"inc\" before you fight. Then look along the road to the "
                                                  f"next base: that's where attackers come from."})
        out.append(drill_guide(db, faction, f"bg_{slug(faction)}_drill_ab", "Drill: Arathi Basin bases", AB, steps,
                               "Arathi Basin drill: a loop through every base, to learn the roads between them and "
                               "practice defending. It starts over after the last base.", report))
    # Alterac Valley: the push from your graveyard to the enemy general.
    start = own_graveyard(db, AV, faction)
    pts = {}
    for key, kind, eid in (("mine", "npc", CAPTAINS[faction]), ("middle", "object", MIDDLE_BANNER),
                           ("theirs", "npc", CAPTAINS[other(faction)]), ("general", "npc", GENERALS[other(faction)])):
        sp = db.spawns(kind, eid).get(AV)
        if sp:
            pts[key] = (sp[0], db.name(kind, eid))
    if start and len(pts) == 4:
        (p1, n1), (p2, n2), (p3, n3), (p4, n4) = pts["mine"], pts["middle"], pts["theirs"], pts["general"]
        out.append(drill_guide(db, faction, f"bg_{slug(faction)}_drill_av", "Drill: Alterac Valley push", AV, [
            {"x": start[0], "y": start[1], "note": "Start at your side's own graveyard, which the enemy can't take."},
            {"x": p1[0], "y": p1[1], "note": f"{n1}, your captain. Defense drill: when the enemy comes here, hold "
                                             f"them off together; losing your captain costs your side reinforcements."},
            {"x": p2[0], "y": p2[1], "note": f"The {n2[:-len(' Banner')]} graveyard in the middle of the valley. "
                                             f"Whoever holds it comes back closer to the fight: take it early "
                                             f"and keep someone on it."},
            {"x": p3[0], "y": p3[1], "note": f"{n3}, the enemy captain. Push with the raid; killing the captain "
                                             f"costs them reinforcements."},
            {"x": p4[0], "y": p4[1], "note": f"{n4}, the enemy general. Kill the general to win. Wait until the "
                                             f"raid is here: a few players alone won't do it."}],
            "Alterac Valley drill: the push from your end of the valley to the enemy general, with the places to "
            "defend on the way.", report))
    return out


# Our own words: simple plans that hold whatever the realm.
PLANS = [
    ("Warsong Gulch", 489, [
        ("Everyone", "First to three flag captures wins. Take the enemy flag from their base and bring it to "
                     "yours while your own flag is at home."),
        ("Flag carrier", "Take the flag home by the quickest safe path and wait in your flag room if your own "
                         "flag is gone. Call out where you are."),
        ("Healer", "Stay near your flag carrier and keep them alive; that matters more than anything else."),
        ("Defender", "Two or three stay home. Stop the enemy carrier and say where they're heading."),
        ("Attacker", "Clear the way for your carrier and kill the enemy carrier so your flag comes home."),
        ("Premade setup", "Ten players: one flag carrier who is hard to kill and quick to move, two healers who "
                          "follow the carrier, two or three defenders who stay home, and the rest as attackers. "
                          "Pick a back-up carrier too."),
        ("Premade call-outs", "Before the gates open, agree on the carrier's way home. In the fight: \"EFC\" "
                              "(enemy flag carrier) and where they are, \"inc\" and how many are heading for "
                              "your base, your carrier's health when it drops, and \"cap\" just before a "
                              "capture.")]),
    ("Arathi Basin", 529, [
        ("Everyone", "Hold more bases than the other side. Three bases held is enough to win; don't chase a "
                     "fifth and lose two."),
        ("Healer", "Stay with the group heading for a base and fight near your own banner."),
        ("Defender", "Stay at a base you hold, even when it's quiet, and call out attackers early."),
        ("Attacker", "Move together. Take a base, leave a defender, and go to the next one as a group."),
        ("Premade setup", "A group of ten: most of you take the base nearest your start and the Blacksmith in "
                          "the middle together, then one more. Leave one or two at each base you hold and keep "
                          "a healer with the main group."),
        ("Premade call-outs", "Name the base and the count: \"Blacksmith 3\" means three enemies there. Say "
                              "\"inc\" as soon as you see anyone coming, even one; a late call loses the base. "
                              "Say when a base is clear so defenders can move.")]),
    ("Alterac Valley", 30, [
        ("Everyone", "Kill the enemy general to win, or bring their reinforcements to zero. Towers and captains "
                     "you take cost them reinforcements."),
        ("Healer", "Stay behind the main group and keep the front alive at towers and the general."),
        ("Defender", "Guard your own towers and graveyards; retaking one in time keeps it yours."),
        ("Attacker", "Push with the group, burn towers on the way and take graveyards so you come back closer."),
        ("Hand-ins", "Pick up armor scraps, supplies and medals as you go: they're the reputation hand-ins in "
                     "the Alterac Valley reputation guide."),
        ("Premade setup", "A group of ten inside the raid: stay together as one strike team with two healers. "
                          "Take one job and keep it: push with the raid, hold a graveyard near the front, or "
                          "defend your towers when the enemy runs past."),
        ("Premade call-outs", "Name the place and what's happening there: a tower or graveyard and \"inc\", "
                              "\"taken\" or \"lost\". Say when your captain or the enemy's is pulled, and when "
                              "your strike team moves.")]),
]


def darkspear_plan(di):
    """Darkspear Islands' plan: what the data shows, plus the general base tips."""
    if not di or not di["instanceId"]:
        return None
    bases = f"{di['bases']} bases" if di["bases"] else "bases"
    counts = [s for s in di["stats"] if s in ("bases assaulted", "bases defended", "flags captured")]
    everyone = (f"Darkspear Islands is fought over {bases}. Holding three is a strong position; don't chase "
                f"the last one and lose two.")
    if counts:
        everyone += f" The game keeps count of {pl_names(counts)}."
    roles = [("Everyone", everyone),
             ("Healer", "Stay with the group heading for a base and fight near your own banner."),
             ("Defender", "Stay at a base you hold, even when it's quiet, and call out attackers early."),
             ("Attacker", "Move together. Take a base, leave a defender, and go to the next one as a group.")]
    roles += [("Premade setup", "A group of ten: split between the two bases nearest your start and keep a "
                                "healer with each half. Move as one group to a third base only when the first "
                                "two are safe."),
              ("Premade call-outs", "Name the base and the count, and call \"inc\" early, even for one enemy. "
                                    "Say when a base is clear so defenders can move."),
              ("Defense drill", "There's no drill guide here (the data has no spots on the island). Practice in a "
                                "battle instead: pick one base, stay on its flag the whole battle and call every "
                                "attacker early." + (" Afterwards, compare your bases defended in the game's "
                                "statistics with your last battle." if "bases defended" in counts else ""))]
    if di["places"]:
        roles.append(("Map", f"The island's places: {pl_names(di['places'])}."))
    if di["mark"]:
        roles.append(("Hand-ins", f"Keep your {plural(di['mark'])}: the Horde Warbringer and the Alliance Brigadier "
                                  f"General take them for a quest at each bracket, and premier PvP gear costs "
                                  f"them too."))
    return (DI, di["instanceId"], roles)


def plans_lua(di=None):
    lines = ["if not AetherGuide or not AetherGuide.RegisterBattlegroundPlan then return end", ""]
    extra = darkspear_plan(di)
    for name, iid, roles in PLANS + ([extra] if extra else []):
        lines.append("AetherGuide:RegisterBattlegroundPlan({")
        lines.append(f"    name = {pl.val(name)}, instanceId = {iid},")
        lines.append("    roles = {")
        for role, text in roles:
            lines.append(f"        {{ role = {pl.val(role)}, text = {pl.val(text)} }},")
        lines.append("    },")
        lines.append("})")
    return "\n".join(lines)


def write_pack(guides_by_file, di=None):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/battlegrounds.py"
    ids, files = [], []
    for fname, guides in guides_by_file:
        body = "\n\n".join(pl.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        files.append(fname)
    (OUT / "Plans.lua").write_text(f"-- {FOLDER}/Plans.lua\n-- Generated by {gen}. Edit the generator, not this file.\n"
                                   + plans_lua(di) + "\n")
    files.append("Plans.lua")
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = ["## Interface: 16001", "## Title: AetherGuide - Battlegrounds",
           "## Notes: Battleground quests for each bracket, the best quest rewards to wear at 19, 29 and 39, "
           "Alterac Valley and Darkspear Islands reputation, world PvP and battleground plans.",
           "## Author: Jon", f"## Version: {PACK['version']}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
           "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1", "## X-AetherGuide-BattlegroundPlans: 1",
           "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling", ""]
    (OUT / f"{FOLDER}.toc").write_text("\n".join(toc + files + ["Pack.lua"]) + "\n")
    (OUT / "THIRD_PARTY_NOTICES.txt").write_text(
        "AetherGuide Battlegrounds pack: third-party data\n\n"
        "Thanks to the Questie team (https://github.com/Questie/Questie). The guides are\n"
        "built from facts in the QuestieDB database (quest IDs, givers and positions,\n"
        "quest rewards), used with the Questie team's permission. Questie's name and\n"
        "logo are theirs; this add-on isn't made or endorsed by the Questie team.\n\n"
        "Item slots, armour types, quality and item levels, the world PvP quests,\n"
        "the Alterac Valley supply officers' wares and everything about Darkspear\n"
        "Islands (quests, quartermasters, reputation, achievement) come from\n"
        "AllTheThings' Forever data (MIT licence,\n"
        "https://github.com/ATTWoWAddon/AllTheThings).\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att", required=True)
    ap.add_argument("--att-world", required=True)
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    att = pl.load_att_items(args.att)
    att_world = corrections.load_att_world(args.att_world)["quests"]
    di = load_darkspear(args.att, args.questiedb)
    report, files = [], []
    for faction in ("Alliance", "Horde"):
        guides = bg_quest_guides(db, faction, att_world, report, di) + twink_guides(db, att, faction, att_world, report)
        guides += [g for g in (av_rep_guide(db, faction, att_world, args.att, report),
                               world_pvp_guide(db, faction, att_world, args.att, report),
                               darkspear_rep_guide(db, di, faction, report)) if g]
        guides += drill_guides(db, faction, report)
        files.append((f"Battlegrounds_{faction}.lua", guides))
    write_pack(files, di)
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
