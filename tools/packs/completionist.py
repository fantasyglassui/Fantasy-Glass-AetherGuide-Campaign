"""Zone completionist (4.0), part of the Explorer and achievements pack.

For each faction and each zone (QuestieDB's quests filed under that zone),
one guide that does every quest this faction can do there, with the quests
that lead up to them, planned nearest first. Class quests, repeatable hand-ins
and quests needing a profession are left out (the class guides and the
Professions pack have them). Zones are grouped by continent in the guide menu
and named from the campaign's zone list.

Built by tools/packs/explorer.py (pass --questiedb and --att-world), which
writes them into AetherGuide_Explorer as Completionist_Alliance.lua and
Completionist_Horde.lua.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
import corrections  # noqa: E402
import questdata as qd  # noqa: E402
from routes import ZONE_NAMES, continent  # noqa: E402

PACK = {"id": "explorer"}  # guides belong to the Explorer and achievements pack
MIN_QUESTS = 8          # zones with fewer quests for a faction get no guide
CITY_MAPS = {1453, 1455, 1457, 1454, 1456, 1458}


def slug(faction):
    return faction.lower()


def title_name(name):
    return name[4:].capitalize() if name.startswith("the ") else name


def zone_guides(db, faction, att_world, report):
    out = []
    by_zone = {}
    for qid, v in db.quests.items():
        area = v["zoneOrSort"] or 0
        m = db.area_to_map.get(area)
        if not m or m not in ZONE_NAMES or m in CITY_MAPS or area in db.dungeon_area:
            continue
        if not db.faction_ok(qid, faction) or v["requiredClasses"] or (v["specialFlags"] or 0) & 1 or v["requiredSkill"]:
            continue
        by_zone.setdefault(m, []).append(qid)
    for m in sorted(by_zone, key=lambda z: (continent(z) or "", ZONE_NAMES[z])):
        r = pl.Router(db, faction, att_world=att_world)
        targets = sorted(q for q in by_zone[m] if r.info(q) is not None)
        if len(targets) < MIN_QUESTS:
            report.append(f"{faction} {ZONE_NAMES[m]}: {len(targets)} quests, no guide")
            continue
        order = r.closure(targets)
        steps = r.route(order)
        if not steps:
            continue
        levels = [db.quest(q)["requiredLevel"] or db.quest(q)["questLevel"] or 0 for q in targets]
        lo, hi = max(1, min(levels)), min(60, max(levels))
        name = ZONE_NAMES[m]
        pl.add_requirements(db, faction, steps)
        pl.check_coords(steps)
        first = steps[0]
        steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                         "radius": 60, "optional": True,
                         "note": f"Every quest in {name} you can do: {len(targets)} quests from level {lo} to {hi}. "
                                 f"Pickups wait until you're the level for them."})
        guide = {"id": f"complete_{slug(faction)}_{m}", "title": f"{title_name(name)}: every quest",
                 "category": f"Zone completionist: {continent(m) or 'Azeroth'}", "pack": PACK["id"],
                 "faction": faction, "minLevel": lo, "maxLevel": hi, "protected": True}
        out.append((guide, steps))
        report.append(f"{faction} {name}: {len(targets)} quests, {len(order)} with lead-ins, {len(steps)} steps; "
                      f"left out {len(r.skipped)}")
    return out


def build_files(db, att_world, report):
    """[(file name, [(guide, steps)])] for Explorer's write_pack."""
    return [(f"Completionist_{faction}.lua", zone_guides(db, faction, att_world, report))
            for faction in ("Alliance", "Horde")]


if __name__ == "__main__":
    sys.exit("Zone completionist is part of the Explorer pack now: run tools/packs/explorer.py "
             "with --questiedb and --att-world.")
