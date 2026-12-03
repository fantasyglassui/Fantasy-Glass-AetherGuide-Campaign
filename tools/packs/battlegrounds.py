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

    python3 tools/packs/battlegrounds.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
import corrections  # noqa: E402
import questdata as qd  # noqa: E402
from endgame import blocked_by_raid, plain_quest  # noqa: E402

PACK = {"id": "battlegrounds", "title": "Battlegrounds", "version": "1.0.0", "kind": "pack",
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


def write_pack(guides_by_file):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/battlegrounds.py"
    ids, files = [], []
    for fname, guides in guides_by_file:
        body = "\n\n".join(pl.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        files.append(fname)
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = ["## Interface: 16001", "## Title: AetherGuide - Battlegrounds",
           "## Notes: Battleground quests for each bracket, and the best quest rewards to wear at 19, 29 and 39.",
           "## Author: Jon", f"## Version: {PACK['version']}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
           "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1",
           "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling", ""]
    (OUT / f"{FOLDER}.toc").write_text("\n".join(toc + files + ["Pack.lua"]) + "\n")
    (OUT / "THIRD_PARTY_NOTICES.txt").write_text(
        "AetherGuide Battlegrounds pack: third-party data\n\n"
        "Thanks to the Questie team (https://github.com/Questie/Questie). The guides are\n"
        "built from facts in the QuestieDB database (quest IDs, givers and positions,\n"
        "quest rewards), used with the Questie team's permission. Questie's name and\n"
        "logo are theirs; this add-on isn't made or endorsed by the Questie team.\n\n"
        "Item slots, armour types, quality and item levels come from AllTheThings'\n"
        "item export (MIT licence, https://github.com/ATTWoWAddon/AllTheThings).\n")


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
        files.append((f"Battlegrounds_{faction}.lua", guides))
    write_pack(files)
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
