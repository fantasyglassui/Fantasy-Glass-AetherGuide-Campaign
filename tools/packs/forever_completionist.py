"""Forever completionist (4.0), part of the Explorer and achievements pack.

Every quest in Forever's new zones (the Riverglades, Shen'dralas and Mount
Hyjal), one guide per zone and faction, chained in level order so the three
make one route. These zones aren't in QuestieDB, so the quests come from the
AllTheThings import (tools/data/new_zones.json, with corrections applied) and
are planned hub by hub by build_new_zones.ZoneRoute, as the campaign does.

Compared with the campaign's parts for these zones, a completionist guide also
has:
- the quests of Krol'dok Stronghold that start in the Riverglades (optional
  dungeon steps, as in the campaign);
- the centaur clan quests of Shen'dralas, in a section per clan after the main
  route, every step marked `rep` so the add-on only offers them with the
  standing they need (generate.rep_sections).

Left out, as the zone completionist does for classic zones: class quests and
repeatable hand-ins. Zephras Isle isn't here: its quests are for Skyborne
only, and the free starter guide already does all of them.

Built by tools/packs/explorer.py, into AetherGuide_Explorer/Completionist_Forever_<faction>.lua.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import packlib as pl  # noqa: E402

PACK = {"id": "explorer"}
CATEGORY = "Zone completionist: Forever's new zones"
# (zone in new_zones.json, dungeons whose quests start in it, clan reputation sections?)
ZONES = [("Riverglades", ["Krol'dok Stronghold"], False),
         ("Shen'dralas", [], True),
         ("Mount Hyjal", [], False)]
TITLES = {"Riverglades": "The Riverglades: every quest", "Shen'dralas": "Shen'dralas: every quest",
          "Mount Hyjal": "Mount Hyjal: every quest"}
MIN_QUESTS = 8


def faction_view(new_zones, faction):
    """A copy of the zone data for one faction. A prerequisite of the other
    faction is dropped when the quest has others (Smuggler's Paradise follows
    the Horde or the Alliance trader quest, by faction)."""
    import copy
    nz = copy.deepcopy(new_zones)
    allq = {q["id"]: q for z in nz["zones"].values() for q in z["quests"]}
    for z in nz["zones"].values():
        for q in z["quests"]:
            mine = [p for p in q["pre"] if p not in allq or allq[p]["faction"] in (None, faction)]
            if mine and len(mine) < len(q["pre"]):
                q["pre"] = mine
                if q["preNeeded"]:
                    q["preNeeded"] = min(q["preNeeded"], len(mine))
    return nz, allq


def zone_quests(data, faction):
    """The quests a completionist guide aims at: this faction's (or neutral),
    not repeatable, not for one class, with a giver position, and not behind
    prerequisites only the other faction can do (down the chain)."""
    allq = {q["id"]: q for q in data["quests"]}
    blocked = {qid for qid, q in allq.items() if q["faction"] not in (None, faction)}
    changed = True
    while changed:
        changed = False
        for qid, q in allq.items():
            if qid in blocked or not q["pre"]:
                continue
            ok = sum(1 for p in q["pre"] if p not in blocked)
            if ok < min(q["preNeeded"] or len(q["pre"]), len(q["pre"])):
                blocked.add(qid)
                changed = True
    return [q for q in data["quests"]
            if q["id"] not in blocked and not q["repeatable"] and not q["classes"] and q["points"]]


def off_route(data, allq, faction, outside):
    """{quest id: name} of prerequisites the route can't send you to: quests in
    other zones (from the ATT world import) and quests with no giver position
    (they start from something you find). Their follow-ups are planned as if
    they were done, and only offered in game to players who did them."""
    zone = {q["id"] for q in data["quests"]}
    out = {}
    for q in zone_quests(data, faction):
        for p in q["pre"]:
            if p in zone and allq[p]["points"]:
                continue
            name = (allq.get(p) or outside.get(p) or outside.get(str(p)) or {}).get("name")
            if name:
                out[p] = name
    return out


def guide_id(faction, zone):
    return "complete_forever_%s_%s" % (faction.lower(), zone.lower().replace("'", "").replace(" ", "_"))


def build_guides(db, faction, report, new_zones=None, outside=None):
    import att_dungeons
    import build_new_zones as bnz
    import corrections
    import generate
    new_zones, _ = faction_view(new_zones or corrections.load_new_zones(), faction)
    outside = outside or {}
    if not getattr(db, "att_data", None):
        db.att_data = att_dungeons.load()
        att_dungeons.inject(db, db.att_data)
    nz_quests = {q["id"]: q for z in new_zones["zones"].values() for q in z["quests"]}
    allq = nz_quests
    planned = []
    for zone, dungeons, rep in ZONES:
        data = new_zones["zones"][zone]
        targets = zone_quests(data, faction)
        if len(targets) < MIN_QUESTS:
            report.append(f"{faction} {zone}: {len(targets)} quests, no guide")
            continue
        extra = []
        for dname in dungeons:
            area = db.att_data["dungeons"][dname]["areaId"]
            z_, x_, y_ = db.dungeons[area][3][0]
            extra += bnz.dungeon_quests(db.att_data, dname, (db.area_to_map[z_], x_, y_), data["uiMapId"])
        levels = [q["minLevel"] for q in targets if q["minLevel"]]
        lo, hi = max(1, min(levels)), min(60, max(levels) + 2)
        rep_count = sum(1 for q in targets if q["minReputation"])
        entry = (f"Every quest in {zone} you can do: {len(targets)} quests from level {lo}. "
                 f"Pickups wait until you're the level for them."
                 + (f" The {rep_count} quests that need a centaur clan's favour come last, "
                    f"one section per clan." if rep and rep_count else ""))
        assumed = off_route(data, allq, faction, outside)
        z = bnz.ZoneRoute(zone, data, faction, lo, set(assumed), dungeon_quests=extra)
        steps = z.plan(entry)
        if rep:
            for clan, rsteps, _ in generate.rep_sections(zone, data, faction, z.level, z.done, set(assumed)):
                steps += rsteps
        mark_conditional(steps, allq, assumed)
        generate.add_requirements(db, faction, steps, nz_quests)
        pl.check_coords(steps)
        got = {s["questId"] for s in steps if s.get("questId")}
        missed = sorted(q["name"] for q in targets if q["id"] not in got)
        guide = {"id": guide_id(faction, zone), "title": TITLES[zone], "category": CATEGORY, "pack": PACK["id"],
                 "faction": faction, "minLevel": lo, "maxLevel": hi, "protected": True}
        planned.append((guide, steps))
        report.append(f"{faction} {zone} (completionist): {len(targets)} quests, {len(got & {q['id'] for q in targets})} "
                      f"routed, {len(got) - len(got & {q['id'] for q in targets})} dungeon or lead-in, "
                      f"{len(steps)} steps" + (f"; not routed: {', '.join(missed)}" if missed else ""))
    for (g, _), (nxt, _) in zip(planned, planned[1:]):
        g["nextGuideId"] = nxt["id"]
    return planned


def mark_conditional(steps, allq, assumed):
    """Steps of quests that need an off-route prerequisite (directly or down the
    chain, and not met by the quests the route does) are optional, and the
    pickup says what has to be done first."""
    cond = {}
    changed = True
    while changed:
        changed = False
        for qid, q in allq.items():
            if qid in cond or not q["pre"]:
                continue
            routed = [p for p in q["pre"] if p not in assumed and p not in cond]
            if len(routed) >= min(q["preNeeded"] or len(q["pre"]), len(q["pre"])):
                continue
            first = [assumed[p] for p in q["pre"] if p in assumed]
            cond[qid] = first or next(cond[p] for p in q["pre"] if p in cond)
            changed = True
    for s in steps:
        qid = s.get("questId")
        if qid not in cond:
            continue
        s["optional"] = True
        if s["action"] == "ACCEPT" and any(p in assumed for p in allq[qid]["pre"]):
            names = " or ".join(dict.fromkeys(cond[qid]))
            s["note"] = f"Only if you've done {names} (it starts somewhere this route doesn't go). " + s["note"]


def build_files(db, report, att_world=None):
    """[(file name, [(guide, steps)])] for Explorer's write_pack. att_world is
    the ATT world import's quests (names of prerequisites in other zones)."""
    import corrections
    new_zones = corrections.load_new_zones()
    return [(f"Completionist_Forever_{faction}.lua", build_guides(db, faction, report, new_zones, att_world))
            for faction in ("Alliance", "Horde")]


if __name__ == "__main__":
    sys.exit("Forever completionist is part of the Explorer pack: run tools/packs/explorer.py "
             "with --questiedb and --att-world.")
