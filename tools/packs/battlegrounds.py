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
  in our own words; the engine shows it when you enter (/ag plan).

    python3 tools/packs/battlegrounds.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
import common  # noqa: E402
import corrections  # noqa: E402
import questdata as qd  # noqa: E402
from endgame import blocked_by_raid, plain_quest  # noqa: E402

PACK = {"id": "battlegrounds", "title": "Battlegrounds", "version": "1.1.0", "kind": "pack",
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


def bg_quest_guides(db, faction, att_world, report):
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
        if not targets:
            report.append(f"{faction} {lo}-{hi}: no battleground quests")
            continue
        order = r.closure(targets)
        steps = r.route(order)
        report.append(f"{faction} BG quests {lo}-{hi}: {len(order)} quests, {len(steps)} steps; "
                      f"left out {sorted(r.skipped) or 'none'}")
        if not steps:
            continue
        bgs = sorted({BG_AREAS[db.quest(q)["zoneOrSort"]] for q in order if (db.quest(q)["zoneOrSort"] or 0) in BG_AREAS})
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
        return f"{slot} {w}" if w else None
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


# Our own words: simple plans that hold whatever the realm.
PLANS = [
    ("Warsong Gulch", 489, [
        ("Everyone", "First to three flag captures wins. Take the enemy flag from their base and bring it to "
                     "yours while your own flag is at home."),
        ("Flag carrier", "Take the flag home by the quickest safe path and wait in your flag room if your own "
                         "flag is gone. Call out where you are."),
        ("Healer", "Stay near your flag carrier and keep them alive; that matters more than anything else."),
        ("Defender", "Two or three stay home. Stop the enemy carrier and say where they're heading."),
        ("Attacker", "Clear the way for your carrier and kill the enemy carrier so your flag comes home.")]),
    ("Arathi Basin", 529, [
        ("Everyone", "Hold more bases than the other side. Three bases held is enough to win; don't chase a "
                     "fifth and lose two."),
        ("Healer", "Stay with the group heading for a base and fight near your own banner."),
        ("Defender", "Stay at a base you hold, even when it's quiet, and call out attackers early."),
        ("Attacker", "Move together. Take a base, leave a defender, and go to the next one as a group.")]),
    ("Alterac Valley", 30, [
        ("Everyone", "Kill the enemy general to win, or bring their reinforcements to zero. Towers and captains "
                     "you take cost them reinforcements."),
        ("Healer", "Stay behind the main group and keep the front alive at towers and the general."),
        ("Defender", "Guard your own towers and graveyards; retaking one in time keeps it yours."),
        ("Attacker", "Push with the group, burn towers on the way and take graveyards so you come back closer."),
        ("Hand-ins", "Pick up armor scraps, supplies and medals as you go: they're the reputation hand-ins in "
                     "the Alterac Valley reputation guide.")]),
]


def plans_lua():
    lines = ["if not AetherGuide or not AetherGuide.RegisterBattlegroundPlan then return end", ""]
    for name, iid, roles in PLANS:
        lines.append("AetherGuide:RegisterBattlegroundPlan({")
        lines.append(f"    name = {pl.val(name)}, instanceId = {iid},")
        lines.append("    roles = {")
        for role, text in roles:
            lines.append(f"        {{ role = {pl.val(role)}, text = {pl.val(text)} }},")
        lines.append("    },")
        lines.append("})")
    return "\n".join(lines)


def write_pack(guides_by_file):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/battlegrounds.py"
    ids, files = [], []
    for fname, guides in guides_by_file:
        body = "\n\n".join(pl.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        files.append(fname)
    (OUT / "Plans.lua").write_text(f"-- {FOLDER}/Plans.lua\n-- Generated by {gen}. Edit the generator, not this file.\n"
                                   + plans_lua() + "\n")
    files.append("Plans.lua")
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = ["## Interface: 16001", "## Title: AetherGuide - Battlegrounds",
           "## Notes: Battleground quests for each bracket, the best quest rewards to wear at 19, 29 and 39, "
           "Alterac Valley reputation, world PvP and battleground plans.",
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
        "Item slots, armour types, quality and item levels, the world PvP quests\n"
        "and the Alterac Valley supply officers' wares come from AllTheThings'\n"
        "Forever data (MIT licence, https://github.com/ATTWoWAddon/AllTheThings).\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att", required=True)
    ap.add_argument("--att-world", required=True)
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    att = pl.load_att_items(args.att)
    att_world = corrections.load_att_world(args.att_world)["quests"]
    report, files = [], []
    for faction in ("Alliance", "Horde"):
        guides = bg_quest_guides(db, faction, att_world, report) + twink_guides(db, att, faction, att_world, report)
        guides += [g for g in (av_rep_guide(db, faction, att_world, args.att, report),
                               world_pvp_guide(db, faction, att_world, args.att, report)) if g]
        files.append((f"Battlegrounds_{faction}.lua", guides))
    write_pack(files)
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
