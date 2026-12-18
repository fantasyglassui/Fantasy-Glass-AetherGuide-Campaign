"""The free 1-12 starter routes (engine repo, AetherGuide_Starter/), planned like the campaign.

Each starting zone is planned with generate.plan_classic (the campaign's own
planner, on QuestieDB's Forever data): every quest of the zone and its city that
fits 1-12, hub by hub, the class trainers and class quests for each level, and a
level-up stop if the zone runs out before 12. Pickups carry their requirements
(pre, minLevel). Zephras Isle (Skyborne) comes from AllTheThings' data instead:
tools/starter_zephras.py.

10.0 (10-804): the engine's files are the one copy of the starter routes. This
plans the steps and their order, and keeps every step line the engine's file
already has exactly as it's written there (notes, section names, spots: see
tools/starter_keep.py); only steps the plan adds are written from the plan.
--check writes nothing and fails when planning again would change a file
(tests/check.sh runs it when ENGINE and QUESTIEDB are set).

The campaign counts every quest the starter routes hand in as done, so after
changing these, regenerate the campaign and its route variants:

    python3 tools/starter_routes.py --questiedb ../QuestieDB --out ../Fantasy-Glass-AetherGuide
    python3 tools/starter_routes.py --questiedb ../QuestieDB --out ../Fantasy-Glass-AetherGuide --check
    python3 tools/generate.py ...   (and tools/packs/speed.py, alt.py, hardcore.py, group.py)
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import att_dungeons  # noqa: E402
import forever_class_quests  # noqa: E402
import build_route as br  # noqa: E402
import generate as gen  # noqa: E402
import questdata as qd  # noqa: E402
import starter_dir  # noqa: E402
import starter_keep  # noqa: E402

# The engine's file is the one copy: its step lines and these comments are kept
# (tools/starter_keep.py). Only a file that doesn't exist yet gets this header.
HEADER = ("-- Planned by the campaign repo's tools/starter_routes.py from QuestieDB's Forever data.\n"
          "-- The steps' text here is the one copy: edit it here; the generator keeps it\n"
          "-- (tools/starter_keep.py in the campaign repo).\n")

# (file, guide id, title, faction, starting zone area, next guide)
STARTERS = [
    ("Alliance_Elwynn.lua", "starter_alliance_elwynn_1_12", "Elwynn Forest (1-12)", "Alliance", 12,
     "campaign_alliance_westfall_12_20"),
    ("Alliance_DunMorogh.lua", "starter_alliance_dunmorogh_1_12", "Dun Morogh (1-12)", "Alliance", 1,
     "campaign_alliance_westfall_12_20"),
    ("Alliance_Teldrassil.lua", "starter_alliance_teldrassil_1_12", "Teldrassil (1-12)", "Alliance", 141,
     "campaign_alliance_westfall_12_20"),
    ("Horde_Durotar.lua", "starter_horde_durotar_1_12", "Durotar (1-12)", "Horde", 14, "campaign_horde_barrens_12_20"),
    ("Horde_Mulgore.lua", "starter_horde_mulgore_1_12", "Mulgore (1-12)", "Horde", 215, "campaign_horde_barrens_12_20"),
    ("Horde_Tirisfal.lua", "starter_horde_tirisfal_1_12", "Tirisfal Glades (1-12)", "Horde", 85,
     "campaign_horde_silverpine_12_20"),
]
LEVELS = (1, 12)
# Who starts in each zone, and the maps their class quests may send them to
# (the zone and its capital). Class quests elsewhere belong to other starters.
HOME = {12: (["Human"], {1429, 1453}), 1: (["Dwarf", "Gnome"], {1426, 1455}), 141: (["NightElf"], {1438, 1457}),
        14: (["Orc", "Troll"], {1411, 1454}), 215: (["Tauren"], {1412, 1456}), 85: (["Scourge"], {1420, 1458})}


def home_spots(db, steps, maps):
    """A quest NPC can stand in two starting zones (Minor Manifestation of Earth is in
    Durotar and Mulgore): move a class quest's step to the spawn in this zone."""
    area_of = {m: a for m, a in db.map_to_area.items()}
    home_areas = {area_of[m]: m for m in maps if m in area_of}
    for s in steps:
        if not (s.get("class") and s.get("questId")) or s["zoneMapId"] in maps:
            continue
        if s["action"] == "ACCEPT":
            who = db.starters(s["questId"])
        elif s["action"] == "TURNIN":
            who = db.enders(s["questId"])
        else:
            continue
        for kind, eid in who:
            if kind == "item":
                continue
            spots = [(a, pt) for a, pts in db.spawns(kind, eid).items() if a in home_areas for pt in pts]
            if spots:
                a, (x, y) = spots[0]
                s.update(zoneMapId=home_areas[a], x=round(x, 1), y=round(y, 1))
                # Another giver of the same quest stands here (Veteran Uzzek: Tarshaw
                # in Durotar, not Krang in Mulgore): the note names this one.
                here = db.name(kind, eid)
                for k2, e2 in who:
                    other = db.name(k2, e2) if k2 != "item" else None
                    if other and other != here and s.get("note"):
                        s["note"] = s["note"].replace(f" {other}.", f" {here}.").replace(f" {other} ", f" {here} ")
                break


def inherit_races(db, steps):
    """A follow-up open to everyone whose only way in is a race's quest (The Mindless
    Ones after the Undead-only Rude Awakening) is for that race too."""
    races = {}
    for s in steps:
        if s.get("questId") and s.get("race"):
            races.setdefault(s["questId"], set()).update(s["race"] if isinstance(s["race"], list) else [s["race"]])
    changed = True
    while changed:
        changed = False
        for s in steps:
            q = s.get("questId")
            if not q or s.get("race") or q in races:
                continue
            info = db.quest(q) or {}
            pre = (info.get("preQuestSingle") or []) + (info.get("preQuestGroup") or [])
            if pre and all(p in races for p in pre):
                races[q] = set().union(*(races[p] for p in pre))
                changed = True
    for s in steps:
        q = s.get("questId")
        if q in races and not s.get("race"):
            s["race"] = sorted(races[q])
    return steps


def after_class_gates(db, steps):
    """A quest unlocked by a class quest (Burning Blade Medallion after either Vile
    Familiars) is planned as if that were done already: its pickup moves to just
    after the last hand-in of those class quests."""
    turnin_at = {}
    for i, s in enumerate(steps):
        if s["action"] == "TURNIN" and s.get("class") and s.get("questId"):
            turnin_at[s["questId"]] = i
    moved = True
    while moved:
        moved = False
        for i, s in enumerate(steps):
            if s["action"] != "ACCEPT" or s.get("class") or not s.get("questId"):
                continue
            q = db.quest(s["questId"]) or {}
            pre = [p for p in (q.get("preQuestSingle") or []) + (q.get("preQuestGroup") or []) if p in turnin_at]
            if not pre:
                continue
            last = max(turnin_at[p] for p in pre)
            if i < last:
                steps.insert(last, steps.pop(i))
                turnin_at = {s2["questId"]: j for j, s2 in enumerate(steps)
                             if s2["action"] == "TURNIN" and s2.get("class") and s2.get("questId")}
                moved = True
                break
    return steps


def one_variant_per_group(db, steps, maps):
    """Class quests that come in variants, one per city (Hex of Weakness from any
    priest trainer): keep the variant that starts close to home and drop the rest,
    with whatever follows only from them."""
    in_steps = {s["questId"] for s in steps if s.get("class") and s.get("questId")}
    starts_home = {s["questId"] for s in steps if s.get("class") and s["action"] == "ACCEPT"
                   and s["zoneMapId"] in maps}
    drop = set()
    for q in in_steps:
        group = {q} | set((db.quest(q) or {}).get("exclusiveTo") or [])
        home = (group & starts_home) & in_steps
        if home and q not in home:
            drop.add(q)
    # Follow-ups whose only way in was a dropped variant go too.
    while True:
        more = {q for q in in_steps - drop
                if (pre := ((db.quest(q) or {}).get("preQuestSingle") or []) + ((db.quest(q) or {}).get("preQuestGroup") or []))
                and all(p in drop for p in pre)}
        if not more:
            break
        drop |= more
    return [s for s in steps if not (s.get("class") and s.get("questId") in drop)]


def prerequisites(db, q):
    info = (db.quest(q) or {}) if db is not None else {}
    return info.get("preQuestSingle") or [], info.get("preQuestGroup") or []


def own_class_quests(steps, area, before, db=None):
    """Keep only the class quests for the zone's own races, close to home. A chain
    that starts at home is followed to its end, wherever it leads (Call of Fire,
    The Shade of Elura, Veteran Uzzek)."""
    races, maps = HOME[area]
    if db is not None:
        home_spots(db, steps, maps)
        steps = one_variant_per_group(db, steps, maps)
    by_quest = {}
    for s in steps:
        if s.get("class") and s.get("questId") and s["questId"] not in before:
            by_quest.setdefault(s["questId"], []).append(s)
    from_home = {q for q, ss in by_quest.items() if any(x["action"] == "ACCEPT" and x["zoneMapId"] in maps for x in ss)}
    grown = True
    while grown:
        grown = False
        for q in by_quest:
            if q in from_home:
                continue
            single, group = prerequisites(db, q)
            pre = [x for x in single + group if x in by_quest]
            if pre and all(x in from_home for x in group if x in by_quest) and \
                    any(x in from_home for x in pre):
                from_home.add(q)
                grown = True
    drop = set()
    for q, ss in by_quest.items():
        r = next((x.get("race") for x in ss if x.get("race")), None)
        if r:
            if not set(r) & set(races):
                drop.add(q)
            elif q in (getattr(db, "fcq_quests", None) or ()) and q not in from_home:
                drop.add(q)                # Forever's own, for this race but started elsewhere
        elif q not in from_home and any(x["zoneMapId"] not in maps for x in ss):
            drop.add(q)
    # Keep chains whole: a quest whose prerequisite was dropped goes too.
    return [s for s in steps if not (s.get("class") and s.get("questId") in drop)], drop


def plan(db, faction, area):
    g = {"id": "starter", "title": "", "levels": LEVELS, "areas": [area]}
    # Class quests are added after planning, so treat them as done while planning:
    # otherwise quests they unlock (Burning Blade Medallion) never come up.
    class_done = {q for q, v in db.quests.items() if v["requiredClasses"] and (v["questLevel"] or 0) <= LEVELS[1] + 1}
    steps, p, _ = gen.plan_classic(db, faction, g, class_done, 1, None, set())
    # The campaign leaves class quests up to 12 to the starter routes: add them here.
    before = {s.get("questId") for s in steps if s.get("questId")}
    # Up to 13: class quests that need level 12 (Tome of Divinity) are left out by
    # the campaign too, so the starter takes them.
    home = [area] + [db.map_to_area[m] for m in sorted(HOME[area][1]) if db.map_to_area.get(m) not in (None, area)]
    steps, added, _ = br.insert_class_quests(db, faction, steps, (1, 13), set(), set(), min_quest_level=0,
                                             prefer_areas=home)
    steps, dropped = own_class_quests(steps, area, before, db)
    steps = after_class_gates(db, steps)
    steps = inherit_races(db, steps)
    # Follow-ups of dropped quests can't be done either (a quest that any one of
    # several variants opens stays while one of them is left).
    in_route = {s["questId"] for s in steps if s.get("questId")}

    def orphaned(q):
        single, group = prerequisites(db, q)
        if any(p in dropped for p in group):
            return True
        return bool(single) and any(p in dropped for p in single) and \
            not any(p in in_route and p not in dropped for p in single)
    while True:
        orphans = {s["questId"] for s in steps if s.get("class") and s.get("questId") and s["action"] == "ACCEPT"
                   and orphaned(s["questId"])}
        if not orphans:
            break
        dropped |= orphans
        steps = [s for s in steps if s.get("questId") not in orphans]
    gen.add_requirements(db, faction, steps, gen.NEW_ZONE_QUESTS)
    for s in steps:
        s.pop("_level", None)
    return steps, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--out", required=True, type=starter_dir.resolve,
                    help="the engine repo (or its AetherGuide_Starter folder): the one copy of the starter routes")
    ap.add_argument("--check", action="store_true",
                    help="write nothing; fail when planning again would change the engine's files")
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    db.att_data = att_dungeons.load()
    att_dungeons.inject(db, db.att_data)
    forever_class_quests.inject(db)
    out = pathlib.Path(args.out)
    stale = []
    for fname, gid, title, faction, area, nxt in STARTERS:
        steps, p = plan(db, faction, area)
        guide = {"id": gid, "title": title, "category": "Starter Zones (Free)", "faction": faction,
                 "minLevel": LEVELS[0], "maxLevel": LEVELS[1], "nextGuideId": nxt}
        planned = (f"-- AetherGuide_Starter/{fname}\n" + HEADER
                   + "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n"
                   + br.to_lua(guide, steps) + "\n")
        target = out / fname
        existing = target.read_text() if target.exists() else ""
        text, report = starter_keep.keep(planned, existing)
        turnins = sum(1 for s in steps if s["action"] == "TURNIN")
        print(starter_keep.describe(fname, report) + f"; {len(steps)} planned steps, {turnins} quests, reaches level {p.level}")
        if text != existing:
            stale.append(fname)
            if not args.check:
                target.write_text(text)
    if args.check and stale:
        print("STARTER: planning again would change " + ", ".join(stale) + " in " + str(out)
              + " (run python3 tools/starter_routes.py --questiedb ... --out ... and commit there)")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
