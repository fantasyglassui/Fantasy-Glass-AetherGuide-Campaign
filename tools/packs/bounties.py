"""Bounties and elite quests (4.0), part of the Treasure and rare hunter pack.

For each faction and level band (10-19 up to 50-60), two guides:
- Bounties: every quest started from a WANTED poster (an object whose name
  starts with "Wanted" or "WANTED") or titled "Wanted: ...", that this faction
  can do in that band, with the quests that lead up to it.
- Elite quests: quests outside dungeons and raids with an objective only elite
  monsters give (QuestieDB's rank 1 or 2). Class and profession quests are left
  out (the class guides and the Professions pack have them). Each step says the target, its level and
  how many players it's meant for (3, or 5 for a monster 5+ levels over the
  quest), so the engine can offer a group message (/ag lfg).

Built by tools/packs/treasure.py (pass --att-world), which writes them into
AetherGuide_Treasure as Bounties_Alliance.lua and Bounties_Horde.lua.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
import corrections  # noqa: E402
import questdata as qd  # noqa: E402

PACK = {"id": "treasure"}  # guides belong to the Treasure and rare hunter pack
CATEGORY = "Bounties and elite quests"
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
    """For each objective, the NPC IDs it names directly or that drop its item."""
    q = db.quest(qid) or {}
    objs = qd._seq(q["objectives"], 6) if q.get("objectives") else []
    out = []
    for entry in (objs[0] if objs else None) or []:
        out.append([entry[0] if isinstance(entry, list) else entry])
    for entry in (objs[2] if len(objs) > 2 else None) or []:
        iid = entry[0] if isinstance(entry, list) else entry
        out.append(list((db.items.get(iid) or {}).get("npcDrops") or []))
    return out


def elite_target(db, qid):
    """(name, level) of the toughest elite objective monster, or None. An
    objective counts only when every monster for it is elite: Sharp Claws drop
    from wolves and raptors all over the world, one of them Chieftain Nek'rosh,
    so Barbaric Battlements isn't an elite quest."""
    best = None
    for npcs in objective_npcs(db, qid):
        ranks = [((db.npcs.get(n) or {}).get("rank") or 0) for n in npcs]
        if not npcs or not all(r in ELITE_RANKS for r in ranks):
            continue
        for nid in npcs:
            n = db.npcs.get(nid) or {}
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
        # Class and profession quests are in the class guides and the Professions pack
        # (the zone completionist leaves them out the same way).
        if not db.faction_ok(qid, faction) or v["requiredClasses"] or (v["specialFlags"] or 0) & 1 \
                or v["requiredSkill"]:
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
        steps = r.route(order)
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
        if s["action"] == "ACCEPT" and "bring friends" not in s.get("note", ""):
            # Keep the pickup's own note (which quest, from whom) and add the warning.
            s["note"] = s.get("note", "").rstrip() + f" {e[0]} is elite (level {e[1]}): bring friends."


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


def build_files(db, att_world, report):
    """[(file name, [(guide, steps)])] for Treasure's write_pack."""
    files = []
    for faction in ("Alliance", "Horde"):
        guides = bounty_guides(db, faction, att_world, report) + elite_guides(db, faction, att_world, report)
        files.append((f"Bounties_{faction}.lua", guides))
    return files


if __name__ == "__main__":
    sys.exit("Bounties are part of the Treasure pack now: run tools/packs/treasure.py with --att-world.")
