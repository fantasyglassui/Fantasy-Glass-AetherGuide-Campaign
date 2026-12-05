"""Bounties and elite quests pack (4.0): WANTED posters and elite quests, by level.

For each faction and level band (10-19 up to 50-60), two guides:
- Bounties: every quest started from a WANTED poster (an object whose name
  starts with "Wanted" or "WANTED") or titled "Wanted: ...", that this faction
  can do in that band, with the quests that lead up to it.
- Elite quests: quests outside dungeons and raids whose objectives are elite
  monsters (QuestieDB's rank 1 or 2). Each step says the target, its level and
  how many players it's meant for (3, or 5 for a monster 5+ levels over the
  quest), so the engine can offer a group message (/ag lfg).

    python3 tools/packs/bounties.py --questiedb ../QuestieDB --att-world tools/data/att_world.json
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
import corrections  # noqa: E402
import questdata as qd  # noqa: E402

PACK = {"id": "bounties", "title": "Bounties and elite quests", "version": "1.0.0", "kind": "pack",
        "addon": "AetherGuide_Bounties", "routeSchema": 2, "author": "Fantasy Glass UI"}
FOLDER = "AetherGuide_Bounties"
CATEGORY = "Bounties and elite quests"
OUT = pl.ROOT / "packs" / FOLDER
BANDS = [(10, 19), (20, 29), (30, 39), (40, 49), (50, 60)]
ELITE_RANKS = (1, 2)


def slug(faction):
    return faction.lower()


def quest_level(v):
    return v["requiredLevel"] or v["questLevel"] or 0


def wanted_quests(db):
    """Quest IDs started from a WANTED poster or titled "Wanted ..."."""
    out = set()
    for oid, o in db.objects.items():
        if (o.get("name") or "").lower().startswith("wanted"):
            out.update(o.get("questStarts") or [])
    for qid, v in db.quests.items():
        if (v.get("name") or "").strip().lower().startswith("wanted"):
            out.add(qid)
    return out


def objective_npcs(db, qid):
    """NPC IDs the quest's objectives name directly, or drop its objective items."""
    q = db.quest(qid) or {}
    objs = qd._seq(q["objectives"], 6) if q.get("objectives") else []
    npcs = []
    for entry in (objs[0] if objs else None) or []:
        npcs.append(entry[0] if isinstance(entry, list) else entry)
    for entry in (objs[2] if len(objs) > 2 else None) or []:
        iid = entry[0] if isinstance(entry, list) else entry
        npcs += (db.items.get(iid) or {}).get("npcDrops") or []
    return npcs


def elite_target(db, qid):
    """(name, level) of the toughest elite objective monster, or None."""
    best = None
    for nid in objective_npcs(db, qid):
        n = db.npcs.get(nid) or {}
        if (n.get("rank") or 0) in ELITE_RANKS:
            lvl = n.get("maxLevel") or n.get("minLevel") or 0
            if not best or lvl > best[1]:
                best = (n.get("name") or "elite", lvl)
    return best


def in_instance(db, qid):
    z = (db.quest(qid) or {}).get("zoneOrSort") or 0
    return z in db.dungeon_area or z in pl.RAID_AREAS or z in pl.PVP_AREAS


def finish(db, faction, gid, title, steps, intro, lo, hi):
    pl.add_requirements(db, faction, steps)
    pl.check_coords(steps)
    if steps:
        first = steps[0]
        steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                         "radius": 60, "optional": True, "note": intro})
    return {"id": gid, "title": title, "category": CATEGORY, "pack": PACK["id"], "faction": faction,
            "minLevel": lo, "maxLevel": hi, "protected": True}, steps


def band_targets(db, r, faction, lo, hi, pick):
    out = []
    for qid, v in sorted(db.quests.items()):
        if not db.faction_ok(qid, faction) or v["requiredClasses"] or (v["specialFlags"] or 0) & 1:
            continue
        if not lo <= quest_level(v) <= hi or in_instance(db, qid) or not pick(qid):
            continue
        if r.info(qid) is None:
            continue
        out.append(qid)
    return out


def bounty_guides(db, faction, att_world, report):
    wanted = wanted_quests(db)
    out = []
    for lo, hi in BANDS:
        r = pl.Router(db, faction, att_world=att_world)
        targets = band_targets(db, r, faction, lo, hi, lambda q: q in wanted)
        if not targets:
            report.append(f"{faction} bounties {lo}-{hi}: none")
            continue
        order = r.closure(targets)
        notes = {}
        for q in targets:
            e = elite_target(db, q)
            if e:
                notes[("ACCEPT", q)] = f"Bounty on {e[0]} (elite, level {e[1]}): bring friends."
        steps = r.route(order, extra_notes=notes)
        mark_groups(db, steps, targets)
        report.append(f"{faction} bounties {lo}-{hi}: {len(targets)} bounties, {len(order)} quests, {len(steps)} steps; "
                      f"left out {sorted(r.skipped) or 'none'}")
        if steps:
            out.append(finish(db, faction, f"bounties_{slug(faction)}_{lo}_{hi}", f"Bounties ({lo}-{hi})", steps,
                              f"WANTED posters for levels {lo}-{hi}: town bounties on bandits, beasts and "
                              f"captains, with the quests that lead up to them. Bounties marked elite need a group.",
                              lo, hi))
    return out


def mark_groups(db, steps, targets):
    """groupSize and a warning on the steps of elite quests."""
    tset = set(targets)
    for s in steps:
        q = s.get("questId")
        if q not in tset or s["action"] not in ("ACCEPT", "COMPLETE"):
            continue
        e = elite_target(db, q)
        if not e:
            continue
        lvl = quest_level(db.quest(q))
        s["groupSize"] = 5 if e[1] - lvl >= 5 else 3
        if s["action"] == "COMPLETE" and not s.get("warn"):
            s["warn"] = f"{e[0]} is elite (level {e[1]})."


def elite_guides(db, faction, att_world, report):
    out = []
    for lo, hi in BANDS:
        r = pl.Router(db, faction, att_world=att_world)
        targets = band_targets(db, r, faction, lo, hi, lambda q: elite_target(db, q) is not None)
        if not targets:
            report.append(f"{faction} elites {lo}-{hi}: none")
            continue
        order = r.closure(targets)
        steps = r.route(order)
        mark_groups(db, steps, targets)
        report.append(f"{faction} elites {lo}-{hi}: {len(targets)} elite quests, {len(order)} quests, {len(steps)} steps")
        if steps:
            out.append(finish(db, faction, f"elites_{slug(faction)}_{lo}_{hi}", f"Elite quests ({lo}-{hi})", steps,
                              f"Elite quests for levels {lo}-{hi}, outside dungeons. Each says how many players "
                              f"it's meant for; /ag lfg writes a message for the group channel.", lo, hi))
    return out


def write_pack(guides_by_file):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/bounties.py"
    ids, files = [], []
    for fname, guides in guides_by_file:
        body = "\n\n".join(pl.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        files.append(fname)
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = ["## Interface: 16001", "## Title: AetherGuide - Bounties and elite quests",
           "## Notes: WANTED posters and elite quests by level, with group sizes.",
           "## Author: Jon", f"## Version: {PACK['version']}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
           "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1",
           "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling", ""]
    (OUT / f"{FOLDER}.toc").write_text("\n".join(toc + files + ["Pack.lua"]) + "\n")
    (OUT / "THIRD_PARTY_NOTICES.txt").write_text(
        "AetherGuide Bounties and elite quests pack: third-party data\n\n"
        "Thanks to the Questie team (https://github.com/Questie/Questie). The guides are\n"
        "built from facts in the QuestieDB database (quest IDs, givers and positions,\n"
        "monster ranks and levels), used with the Questie team's permission. Questie's\n"
        "name and logo are theirs; this add-on isn't made or endorsed by the Questie team.\n\n"
        "Some quest giver positions come from AllTheThings' contributor database\n"
        "(MIT licence, https://github.com/ATTWoWAddon/AllTheThings).\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att-world", required=True)
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    att_world = corrections.load_att_world(args.att_world)["quests"]
    report, files = [], []
    for faction in ("Alliance", "Horde"):
        guides = bounty_guides(db, faction, att_world, report) + elite_guides(db, faction, att_world, report)
        files.append((f"Bounties_{faction}.lua", guides))
    write_pack(files)
    print("\n".join(report))


if __name__ == "__main__":
    main()
