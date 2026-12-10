"""The Endgame pack's 4.0 guides, built for endgame.py (which writes them).

  - Raid walkthroughs (guide.kind = "walkthrough"): boss order, where each boss is,
    tactics by role and the listed loot, from endgame_raids.py and AllTheThings
  - World bosses: where Azuregos, Lord Kazzak and the Emerald Dragons appear,
    group size, tactics and loot
  - Onyxia and Nefarian heads: the hand-in routes and when to turn them in
  - Dungeon keys: Dire Maul's keys and the Mallet of Zul'Farrak (the Scholomance
    and Upper Blackrock Spire keys are quest chains, in endgame.py's ATTUNEMENTS)
  - Zandalar Tribe: Yojamba Isle, coins and bijous, and the rewards they unlock
  - Tier sets: where each tier 1 and tier 2 piece drops, per class
  - Ahn'Qiraj war effort: every collector and what they take
  - Fresh 60 plan: the first two weeks at 60, day by day, pointing at the other guides

AllTheThings' files are read as text, never run. Where its Forever file is commented
out (every classic raid but Onyxia's Lair, and the world bosses), the data is its
classic data and the guides say it isn't confirmed for WoW: Forever.
"""
import pathlib
import re

import endgame_checklists as ecl
import packlib as pl
import questdata as qd
from endgame_raids import DRAGON_PORTALS, RAIDS, UNCONFIRMED_NOTE, WORLD_BOSSES

ATT_RAIDS = ".contrib/.db/forever/dungeons & raids"
CATEGORY = "Endgame pack"
STEP_ORDER = pl.STEP_ORDER[:-2] + ["bossIndex", "stepId", "npcId", "repTurnins"] + pl.STEP_ORDER[-2:]
EXTRA_GUIDE_KEYS = ["dungeon", "instanceId", "mapIds", "entrance", "bosses", "tips", "worldBosses", "raidSize",
                    "repQuests"]
STANDING = {3000: "Friendly", 9000: "Honored", 21000: "Revered", 42000: "Exalted"}   # requiredMinRep values
STANDING_NUM = {"Friendly": 5, "Honored": 6, "Revered": 7, "Exalted": 8}             # the engine's 1-8
ZANDALAR = 270


def guide_lua(guide, steps):
    """pl.guide_lua with the walkthrough and world boss fields this pack adds."""
    lines = ["AetherGuide:RegisterGuide({"]
    for k in pl.GUIDE_ORDER + EXTRA_GUIDE_KEYS:
        if guide.get(k) is not None:
            lines.append(f"    {k} = {pl.val(guide[k])},")
    lines.append("    steps = {")
    for s in steps:
        unknown = set(s) - set(STEP_ORDER) - {"_level"}
        assert not unknown, f"unknown step fields {unknown}"
        lines.append("        { " + ", ".join(f"{k} = {pl.val(s[k])}" for k in STEP_ORDER if s.get(k) is not None)
                     + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)


def meta(gid, title, faction, purpose, level=60, kind="endgame", **kw):
    g = {"id": gid, "title": title, "category": CATEGORY, "pack": "endgame", "kind": kind, "purpose": purpose,
         "autoSelect": False, "faction": faction, "minLevel": level, "maxLevel": 60, "protected": True}
    g.update(kw)
    return g


def point(db, kind, eid):
    """(area, x, y) of an outdoor spawn, or None (dungeon spawns are -1, -1)."""
    for area, pts in sorted((db.spawns(kind, eid) or {}).items()):
        for p in pts or []:
            if p and p[0] is not None and p[0] >= 0 and db.area_to_map.get(area):
                return area, p[0], p[1]
    return None


def at(db, pt):
    return {"zoneMapId": db.area_to_map[pt[0]], "x": round(pt[1], 1), "y": round(pt[2], 1)}


def entrance(db, area):
    name, _, _, locs = db.dungeons[area]
    for z, x, y in locs:
        if db.area_to_map.get(z):
            return (z, x, y)
    raise KeyError(f"no entrance for {name}")


# -- AllTheThings: boss loot by header --------------------------------------------------------------
HEAD = re.compile(r"^(\s*)(?:e|n)\((\w+), \{(?:\s*--\s*(.*))?$")
ITEM = re.compile(r"^\s*i\((\d+)[^-]*(?:--\s*(.*))?")
NAMES = {}   # item ID: name, from the comments in AllTheThings' raid files


def att_blocks(path):
    """[(token, comment, items)] for every e(...) and n(...) block in an AllTheThings file."""
    lines = pathlib.Path(path).read_text(errors="replace").splitlines()
    out = []
    for i, line in enumerate(lines):
        m = HEAD.match(line)
        if not m:
            continue
        ind, items = m.group(1), []
        for nxt in lines[i + 1:]:
            if nxt.startswith(ind + "}"):
                break
            mm = ITEM.match(nxt)
            if mm:
                items.append(int(mm.group(1)))
                if mm.group(2):
                    NAMES.setdefault(int(mm.group(1)), re.sub(r"\s*[\[(].*", "", mm.group(2)).strip())
        out.append((m.group(2), re.sub(r"\s*<.*", "", (m.group(3) or "")).strip(), items))
    return out


def commented_out(path):
    head = pathlib.Path(path).read_text(errors="replace").splitlines()[:8]
    return any(re.match(r"^--\[=*\[", h) for h in head)


def boss_loot(blocks, headers, att):
    found = []
    for h in headers:
        for token, comment, items in blocks:
            if items and (token == h or comment.lower() == h.lower()):
                found += items
                break
    keep = []
    for i in found:
        a = att.get(i)
        # AllTheThings' item export leaves out many raid items: those are kept as listed.
        if (a is None or a.get("q", 0) >= 3 or a.get("class") == 12) and i not in keep:
            keep.append(i)
    return keep


def item_name(db, att, iid):
    if (db.items.get(iid) or {}).get("name") or (att.get(iid) or {}).get("name"):
        return pl.item_name(db, att, iid)
    return NAMES.get(iid, f"item {iid}")


# -- raid walkthroughs ---------------------------------------------------------------------------
def checklist(npc, report, raid, boss_name):
    """4.5: the role checklist for a boss (endgame_checklists.py): { all, tank, healer, damage }."""
    roles = ecl.CHECKLISTS.get(npc)
    if not roles:
        report.append(f"  {raid}: no role checklist for {boss_name}")
        return None
    out = {"all": ecl.EVERYONE.get(npc)} if ecl.EVERYONE.get(npc) else {}
    out.update({k: v for k, v in zip(("tank", "healer", "damage"), roles) if v})
    return out
def raid_guides(db, att, att_root, iids, report):
    out, loot_by_raid = [], {}
    world_maps = {m for a, m in db.area_to_map.items() if a not in db.dungeon_area}
    for area, r in RAIDS.items():
        name = db.dungeons[area][0]
        path = pathlib.Path(att_root) / ATT_RAIDS / r["att"]
        blocks = att_blocks(path)
        unconfirmed = commented_out(path)
        areas = {a for a, d in db.dungeon_area.items() if d == area}
        maps = sorted({db.area_to_map[a] for a in areas if db.area_to_map.get(a)} - world_maps)
        ent = entrance(db, area)
        bosses, steps = [], []
        for i, b in enumerate(r["bosses"], 1):
            npc = db.npcs.get(b["npcId"])
            if not npc:
                report.append(f"  {name}: {b['name']} has no NPC {b['npcId']} in QuestieDB (kept, from AllTheThings)")
            elif npc["name"] != b["name"] and len(b["headers"]) == 1:
                report.append(f"  {name}: NPC {b['npcId']} is {npc['name']} in QuestieDB, not {b['name']}")
            loot = boss_loot(blocks, b["headers"], att)
            if not loot:
                report.append(f"  {name}: no loot for {b['name']} in AllTheThings")
            loot_by_raid.setdefault(area, []).append((b["name"], loot))
            bosses.append({"name": b["name"], "npcId": b["npcId"], "where": b["where"], "tactics": b["tactics"],
                           "loot": loot or None, "checklist": checklist(b["npcId"], report, name, b["name"])})
            steps.append({"action": "BOSS", "bossIndex": i, "stepId": f"{area}:{i}",
                          "note": f"{b['name']}: {b['where']}. {b['tactics']['all']}"})
        tips = [{"text": t, "role": role} if role != "all" else {"text": t} for role, t in r["tips"]]
        if unconfirmed:
            tips.append({"text": UNCONFIRMED_NOTE})
        head = {"action": "TRAVEL", **at(db, ent), "radius": 40, "optional": True, "dungeon": name,
                "note": f"{name}: the entrance is here. A {r['size']}-player raid. Bosses in the usual order: "
                        + " > ".join(b["name"] for b in r["bosses"]) + "."}
        gid = "endgame_raid_" + re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        g = meta(gid, f"{name} raid walkthrough", "Both", "raid_walkthrough", kind="walkthrough",
                 dungeon=name, instanceId=iids.get(area), mapIds=maps or None,
                 entrance={"zoneMapId": head["zoneMapId"], "x": head["x"], "y": head["y"]},
                 bosses=bosses, tips=tips, raidSize=r["size"])
        out.append((g, [head] + steps))
        report.append(f"Raid {name}: {len(bosses)} bosses, {sum(len(b['loot'] or []) for b in bosses)} loot items, "
                      f"instance {iids.get(area)}, maps {maps}" + (" (AllTheThings: not confirmed for Forever)"
                                                                    if unconfirmed else ""))
    return out, loot_by_raid


# -- world bosses ----------------------------------------------------------------------------------
def world_boss_guide(db, att, att_root, report):
    blocks = att_blocks(pathlib.Path(att_root) / ATT_RAIDS / "0.6 - world bosses.lua")
    steps, listed = [], []
    for wb in WORLD_BOSSES:
        loot = []
        for token, comment, items in blocks:
            if (token.isdigit() and int(token) in wb["npcs"]) or (wb.get("dragons") and token == "COMMON_BOSS_DROPS"):
                loot += [i for i in items if (att.get(i) or {"q": 4}).get("q", 0) >= 4 and i not in loot]
        names = ", ".join(item_name(db, att, i) for i in loot[:6])
        drop = f" Epic drops include {names}." if names else ""
        for n in wb["npcs"]:
            listed.append({"npcId": n, "name": db.name("npc", n)})
        if wb.get("dragons"):
            for place, area, x, y in DRAGON_PORTALS:
                steps.append({"action": "TRAVEL", "zoneMapId": db.area_to_map[area], "x": x, "y": y, "radius": 60,
                              "optional": True, "groupSize": 40,
                              "note": f"Emerald Dragon portal in {place} (AllTheThings' classic spot, not confirmed "
                                      f"for WoW: Forever). One of the four dragons can appear at each portal. "
                                      f"{wb['tactics']}{drop}"})
            report.append(f"World bosses: Emerald Dragons at {len(DRAGON_PORTALS)} portals, {len(loot)} epic drops")
            continue
        pt = next((p for p in (point(db, "npc", n) for n in wb["npcs"]) if p), None)
        if not pt:
            report.append(f"World bosses: no position for {wb['name']}, left out")
            continue
        steps.append({"action": "TRAVEL", **at(db, pt), "radius": 60, "optional": True, "groupSize": 40,
                      "npcId": wb["npcs"][0],
                      "note": f"{wb['name']} in {wb['zone']} (spawn point from QuestieDB). {wb['tactics']}{drop}"})
        report.append(f"World bosses: {wb['name']} at {pt}, {len(loot)} epic drops")
    g = meta("endgame_world_bosses", "World bosses", "Both", "world_bosses",
             worldBosses=listed,
             tips=[{"text": "World bosses aren't on a timer you can see. AetherGuide notes when you see one alive or "
                            "killed (/ag worldbosses)."},
                   {"text": "AllTheThings' world boss data for WoW: Forever is commented out: whether they're in the "
                            "game yet isn't confirmed. Loot is the classic list."}])
    return g, steps


# -- Onyxia and Nefarian heads --------------------------------------------------------------------
HEADS = {"Alliance": [("Onyxia", 7496), ("Nefarian", 7782)], "Horde": [("Onyxia", 7491), ("Nefarian", 7784)]}
HEAD_RAID = {"Onyxia": 2159, "Nefarian": 2677}


class HeadRouter(pl.Router):
    """Nefarian has no spawn in QuestieDB: his head drops in Blackwing Lair (AllTheThings'
    Blackwing Lair file lists it under Nefarian), so the quest starts at its entrance."""

    def item_source(self, iid):
        pt, dn, who = super().item_source(iid)
        if pt:
            return pt, dn, who
        for n in (self.db.items.get(iid) or {}).get("npcDrops") or []:
            for boss, area in HEAD_RAID.items():
                if self.db.name("npc", n) == boss:
                    return entrance(self.db, area), self.db.dungeons[area][0], boss
        return None, None, None


def heads_guide(db, faction, att_world, report):
    steps = []
    for boss, last in HEADS[faction]:
        r = HeadRouter(db, faction, dungeon_optional=False, att_world=att_world)
        order = r.closure([last])
        part = r.route(order)
        if not part:
            report.append(f"{faction} heads: {boss} couldn't be routed: {r.skipped}")
            continue
        for s in part:
            if s["action"] == "TURNIN" and s["questId"] == last - 1:
                s["note"] += (" Everyone in the city around you gets Rallying Cry of the Dragonslayer when the head "
                              "goes up. Tell your guild and the city before you hand it in, and do it shortly "
                              "before a raid or a run so the buff isn't wasted.")
                s.pop("dungeon", None)
                s["note"] = re.sub(r"^Raid \([^)]*\): ", "", s["note"])
            if s["action"] == "ACCEPT" and s.get("item"):
                s["note"] += f" Only one {boss} head drops per kill: agree in the raid who takes it."
        steps += part
        report.append(f"{faction} heads: {boss}: {len(part)} steps")
    pl.add_requirements(db, faction, steps)
    pl.check_coords(steps)
    return meta(f"endgame_{faction.lower()}_heads", "Onyxia and Nefarian heads", faction, "world_buffs"), steps


# -- dungeon keys that drop ---------------------------------------------------------------------
def item_id(db, name):
    ids = [i for i, it in db.items.items() if it.get("name") == name]
    if len(ids) != 1:
        raise KeyError(f"item {name}: {ids}")
    return ids[0]


def key_guides(db, report):
    out = []
    # Dire Maul: the Crescent Key (Pusillin, who runs through Dire Maul East) and the Gordok Inner Door Key.
    dm = next(a for a, d in db.dungeons.items() if d[0] == "Dire Maul")
    ent = entrance(db, dm)
    steps = []
    for name, extra in (("Crescent Key", "Talk to Pusillin in Dire Maul East and chase him through the wing; "
                                          "he drops the Crescent Key when he's killed at the end of the chase. "
                                          "It opens the doors of Dire Maul West and North for good."),
                        ("Gordok Inner Door Key", "It opens the inner doors of Dire Maul North.")):
        iid = item_id(db, name)
        who = [db.name("npc", n) for n in db.items[iid].get("npcDrops") or []]
        steps.append({"action": "ACQUIRE", "itemId": iid, "count": 1, **at(db, ent), "dungeon": "Dire Maul",
                      "note": f"{name}: {extra}" + (f" (Dropped by {', '.join(who)}.)" if who else "")})
    g = meta("endgame_both_dire_maul_keys", "Dire Maul keys", "Both", "dungeon_key", level=55)
    out.append((g, steps))
    report.append(f"Keys: Dire Maul, {len(steps)} steps")
    # The Mallet of Zul'Farrak: the Sacred Mallet from Qiaga the Keeper, used at the Altar of Zul.
    sacred, mallet = item_id(db, "Sacred Mallet"), item_id(db, "Mallet of Zul'Farrak")
    keeper = db.items[sacred]["npcDrops"][0]
    pt = point(db, "npc", keeper)
    keeper_name = db.name("npc", keeper)
    steps = [{"action": "ACQUIRE", "itemId": sacred, "count": 1, **at(db, pt), "groupSize": 3,
              "note": f"Sacred Mallet: drops from {keeper_name} at the top of Jintha'Alor in the Hinterlands. "
                      f"The trolls there are elite: bring friends."},
             {"action": "ACQUIRE", "itemId": mallet, "count": 1, **at(db, pt),
              "note": f"Use the Sacred Mallet at the Altar of Zul, where {keeper_name} stands, to turn it into "
                      f"the Mallet of Zul'Farrak. In Zul'Farrak, use it at the gong by the pool to call Gahz'rilla."}]
    out.append((meta("endgame_both_mallet_of_zul_farrak", "Mallet of Zul'Farrak", "Both", "dungeon_key",
                     level=45), steps))
    report.append(f"Keys: Mallet of Zul'Farrak, {keeper_name} at {pt}")
    for g, s in out:
        pl.check_coords(s)
    return out


# -- Zandalar Tribe ----------------------------------------------------------------------------------
def zandalar_guide(db, faction, report):
    yoj = point(db, "npc", 15070)            # Vinchaxa, Servitor of Zanza, on Yojamba Isle
    steps = [{"action": "TRAVEL", **at(db, yoj), "radius": 40, "optional": True,
              "note": "Zandalar Tribe: their camp is on Yojamba Isle, off the west coast of Stranglethorn Vale, near "
                      "Zul'Gurub. Reputation comes from Zul'Gurub: kills inside, coins and bijous."}]
    hand, gated = {}, {}
    for qid, v in sorted(db.quests.items()):
        if not any(x[0] == ZANDALAR for x in v["reputationReward"] or []) or not db.faction_ok(qid, faction):
            continue
        starts = [s for s in db.starters(qid) if s[0] == "npc"]
        if not starts:
            continue                          # the Heart of Hakkar: from Hakkar's drop, in the raid guide
        npc = starts[0][1]
        need = v["requiredMinRep"]
        if need and need[0] == ZANDALAR and need[1] in STANDING:
            gated.setdefault((STANDING[need[1]], npc), []).append(qid)
        else:
            hand.setdefault(npc, []).append(qid)
    where = {}

    def npc_at(npc):
        pt = point(db, "npc", npc)
        if not pt:
            report.append(f"{faction} Zandalar: no position for {db.name('npc', npc)}; using Yojamba Isle")
            pt = yoj
        return pt

    for npc, qs in hand.items():
        names = ", ".join(db.quest(q)["name"] for q in qs)
        rep = any((db.quest(q)["specialFlags"] or 0) & 1 for q in qs)
        steps.append({"action": "TRAVEL", **at(db, npc_at(npc)), "optional": True,
                      "note": f"{'Optional, repeatable' if rep else 'Hand-in'}: {db.name('npc', npc)} takes "
                              f"{names} for Zandalar Tribe reputation."})
    order = {"Friendly": 0, "Honored": 1, "Revered": 2, "Exalted": 3}
    for (standing, npc), qs in sorted(gated.items(), key=lambda k: (order[k[0][0]], k[0][1])):
        cls = sorted({c for q in qs for b, c in qd.CLASS_BITS.items() if (db.quest(q)["requiredClasses"] or 0) & b})
        names = ", ".join(db.quest(q)["name"] for q in qs)
        s = {"action": "TRAVEL", **at(db, npc_at(npc)), "optional": True,
             "rep": {"factionId": ZANDALAR, "standing": STANDING_NUM[standing]},
             "note": f"At {standing}: {db.name('npc', npc)} offers {names}."}
        if npc == 15042:
            s["note"] += (" These are enchants for your head and legs; each needs Zul'Gurub drops (the quest lists "
                          "them). QuestieDB has no spot for Zanza: the arrow shows Yojamba Isle, look for him there.")
        if cls and len(cls) < 9:
            s["class"] = cls if len(cls) > 1 else cls[0]
        steps.append(s)
        where[npc] = True
    # Rin'wosho's patterns and recipes (QuestieDB lists the stock, not the standing each needs).
    trader = 14921
    stock = sorted((i, it["name"]) for i, it in db.items.items() if trader in (it.get("vendors") or []))
    if stock:
        pt = npc_at(trader)
        steps.append({"action": "TRAVEL", **at(db, pt), "optional": True,
                      "note": f"{db.name('npc', trader)} sells profession patterns for Zandalar Tribe standing; "
                              f"the vendor window shows the standing each needs."})
        for iid, name in stock:
            steps.append({"action": "BUY", "itemId": iid, "count": 1, **at(db, pt), "optional": True,
                          "note": f"Optional: {name} from {db.name('npc', trader)} (needs Zandalar Tribe standing)."})
    pl.check_coords(steps)
    report.append(f"{faction} Zandalar: {len(hand)} hand-in NPCs, {len(gated)} reward stops, {len(stock)} patterns")
    return meta(f"endgame_{faction.lower()}_rep_zandalar_tribe", "Zandalar Tribe and Zul'Gurub", faction,
                "reputation", reputationFactionId=ZANDALAR), steps


# -- tier sets -------------------------------------------------------------------------------------
TIERS = {
    1: {"WARRIOR": "Might", "PALADIN": "Lawbringer", "HUNTER": "Giantstalker", "ROGUE": "Nightslayer",
        "PRIEST": "Prophecy", "SHAMAN": "Earthfury", "MAGE": "Arcanist", "WARLOCK": "Felheart", "DRUID": "Cenarion"},
    2: {"WARRIOR": "Wrath", "PALADIN": "Judgement", "HUNTER": "Dragonstalker", "ROGUE": "Bloodfang",
        "PRIEST": "Transcendence", "SHAMAN": "Ten Storms", "MAGE": "Netherwind", "WARLOCK": "Nemesis",
        "DRUID": "Stormrage"},
}
TIER_RAIDS = {1: [2717], 2: [2159, 2717, 2677]}


ARMOR_SLOTS = {1, 3, 5, 6, 7, 8, 9, 10, 20}    # head, shoulder, chest, waist, legs, feet, wrist, hands, robe


def armor_items(att_root):
    """Item IDs that are armor worn in a tier slot, from the client item table in AllTheThings' export."""
    import csv
    path = next((pathlib.Path(att_root) / ".contrib/.db/forever/.config/.wago").glob("Item.*.csv"))
    with open(path, newline="") as f:
        return {int(r["ID"]) for r in csv.DictReader(f) if r["ClassID"] == "4" and int(r["InventoryType"]) in ARMOR_SLOTS}


def tier_guide(db, att, att_root, loot_by_raid, report):
    armor = armor_items(att_root)
    steps = []
    for tier, sets in TIERS.items():
        for cls, word in sets.items():
            pat = re.compile(r"\b" + re.escape(word) + r"(?:'s)?\b")
            found = []
            for area in TIER_RAIDS[tier]:
                for boss, loot in loot_by_raid.get(area, []):
                    for i in loot:
                        name = item_name(db, att, i)
                        if i in armor and pat.search(name) and i not in [f[0] for f in found]:
                            found.append((i, name, boss, area))
            for i, name, boss, area in found:
                rname = db.dungeons[area][0]
                steps.append({"action": "EQUIP", "itemId": i, **at(db, entrance(db, area)), "class": cls,
                              "note": f"Tier {tier}: {name}, from {boss} in {rname}."})
            report.append(f"Tier {tier} {cls}: {len(found)} pieces")
    pl.check_coords(steps)
    return meta("endgame_both_tier_sets", "Tier set collector", "Both", "tier_sets",
                tips=[{"text": "Tier 1 drops in Molten Core; tier 2 in Blackwing Lair, with the helm from Onyxia "
                               "and the legs from Ragnaros. Tier 1 belts and bracers drop from any Molten Core boss and aren't "
                               "listed. The drop lists are AllTheThings' classic lists, not confirmed for WoW: Forever."}]), steps


# -- Ahn'Qiraj war effort --------------------------------------------------------------------------
def war_effort_guide(db, faction, report):
    stops = {}
    for qid, v in sorted(db.quests.items()):
        if v["zoneOrSort"] != -365 or not db.faction_ok(qid, faction) or not v["name"].startswith(("The Alliance Needs", "The Horde Needs")):
            continue
        for k, e in db.starters(qid):
            if k != "npc":
                continue
            objs = qd._seq(v["objectives"] or [], 6) if v["objectives"] else [None] * 6
            things = [o[0] if isinstance(o, list) else o for o in (objs[2] or [])]
            s = stops.setdefault(e, {"items": [], "quests": []})
            s["quests"].append(qid)
            for iid in things:
                if iid not in s["items"]:
                    s["items"].append(iid)
    steps = []
    capital = pl.CAPITALS[faction][0]
    for npc, s in sorted(stops.items(), key=lambda kv: db.name("npc", kv[0])):
        pt = point(db, "npc", npc)
        if not pt:
            report.append(f"{faction} war effort: no position for {db.name('npc', npc)}")
            continue
        what = " and ".join(pl.item_name(db, None, i) for i in s["items"][:2])
        steps.append({"action": "TRAVEL", **at(db, pt), "optional": True,
                      "note": f"Only while the Ahn'Qiraj war effort runs: {db.name('npc', npc)} collects "
                              f"{what or 'supplies'}; the quest says how many each hand-in takes."})
    pl.check_coords(steps)
    report.append(f"{faction} war effort: {len(steps)} collectors (capital {capital})")
    return meta(f"endgame_{faction.lower()}_war_effort", "Ahn'Qiraj war effort", faction, "war_effort", level=1,
                tips=[{"text": "Server events only run when the server starts them. If the collectors aren't "
                               "there, the war effort isn't running."}]), steps


# -- the first two weeks at 60 ----------------------------------------------------------------------
PLAN = [
    (1, "gear", "Day 1: start the pre-raid gear quests. They're the quickest upgrades at 60."),
    (1, "molten_core", "Day 1: attune to Molten Core while you're in Blackrock Mountain."),
    (2, "ubrs_key", "Day 2: get the Upper Blackrock Spire key; Blackrock Spire runs give good pre-raid gear."),
    (3, "rep_argent_dawn", "Day 3: Argent Dawn reputation: turn in Scourgestones as you go through the plaguelands."),
    (4, "scholomance_key", "Day 4: the Scholomance key, for Scholomance's pre-raid gear."),
    (5, "onyxia", "Day 5-6: start the Onyxia attunement chain. It's long; do a part each day."),
    (7, "raid_prep", "Day 7: raid prep: consumables, fire resistance and keys before your first raid."),
    (8, "blackwing_lair", "Day 8-9: the Blackwing Lair attunement (needs Upper Blackrock Spire runs)."),
    (10, "rep_timbermaw_hold", "Day 10: Timbermaw Hold and Cenarion Circle reputation between dungeon runs."),
    (11, "hyjal_60", "Day 11-12: Mount Hyjal at 60: the zone's quests and its quartermasters."),
    (13, "rep_thorium_brotherhood", "Day 13: Thorium Brotherhood, for fire resistance gear and recipes."),
    (14, "rep_zandalar_tribe", "Day 14: Zul'Gurub with a 20-player group: Zandalar Tribe reputation and its rewards."),
]


def plan_guide(faction, guides, report):
    by_key = {}
    for g, steps in guides:
        for _, key, _ in PLAN:
            if g["id"] == f"endgame_{faction.lower()}_{key}":
                by_key[key] = (g, steps)
    steps = []
    for day, key, text in PLAN:
        if key not in by_key:
            report.append(f"{faction} plan: no {key} guide, day {day} left out")
            continue
        g, gs = by_key[key]
        first = next(s for s in gs if s.get("zoneMapId") and s.get("x") is not None)
        steps.append({"action": "CHECKLIST", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                      "note": f"{text} Open the \"{g['title']}\" guide for the steps."})
    report.append(f"{faction} fresh 60 plan: {len(steps)} days")
    return meta(f"endgame_{faction.lower()}_fresh_60", "Fresh 60: your first two weeks", faction, "plan"), steps
