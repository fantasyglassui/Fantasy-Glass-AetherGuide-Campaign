"""How well each part of a 12-60 route fits the character's level: the numbers
used to choose the campaign's zone order (tools/generate.py GUIDES).

For each guide, along the default path through the route choices (the model
character of tools/packs/estimate.py: a warrior of the faction's first race),
it reports:

- quests: the quests picked up (class quests not counted);
- red / orange: pickups 5 or more / 3 to 4 levels above the character when the
  route gets there;
- grey: pickups at or under the grey level, where a quest gives little XP
  (the game's grey-level rule: level - 5 - level/10 up to 39, level - 1 - level/5
  from 40);
- hours (time model), of which travel (zone changes and flights) and grind
  (level-up stops);
- left out: quests the planner could take in the part's zones at its levels
  (questLevel within the part's range) that are nowhere on the faction's route.

    python3 tools/packs/zone_order.py --questiedb ../QuestieDB [--family campaign]
"""
import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import estimate  # noqa: E402


def grey_level(level):
    if level <= 5:
        return 0
    if level <= 39:
        return level - 5 - level // 10
    return level - 1 - level // 5


def default_path(guides):
    """The guides along the default route (nextGuideId from the first), each with
    its default-path steps."""
    by_id = {g["id"]: g for g in guides}
    pointed = {g.get("nextGuideId") for g in guides}
    g = next(g for g in guides if g["id"] not in pointed)
    seen = set()
    while g and g["id"] not in seen:
        seen.add(g["id"])
        defaults = {c["options"][0]["id"] for c in g.get("choices") or [] if c["options"]}
        yield g, [s for s in g["steps"] if not s.get("rep") and s.get("choice") in (None, *defaults)]
        g = by_id.get(g.get("nextGuideId"))


def left_out(db, faction, cfg, on_route):
    """Quests in the part's zones at its levels that the route never takes."""
    import build_route as br
    import generate as gen
    areas = cfg.get("areas") or list(dict.fromkeys(a for a, _ in cfg["visits"]))
    p = br.Planner(db, faction, areas=areas, visits=cfg.get("visits"), level_range=cfg["levels"],
                   extra_areas=cfg.get("extra", []) + gen.CITIES[faction])
    lo, hi = cfg["levels"]
    out = set()
    for qid in p.candidates():
        q = db.quest(qid)
        if qid in on_route or not q or not lo <= (q["questLevel"] or 0) <= hi:
            continue
        if any(p.npc_point(k, e) and p.npc_point(k, e)[0] in p.areas for k, e in p.start_entities(qid)):
            out.add(qid)
    return out


def measure(db, faction, guides, configs=None):
    """guides: [{id, nextGuideId, minLevel, choices, steps}, ...] for one faction.
    configs: {guide id: GUIDES entry} for the left-out count (skipped without it).
    Returns one dict per guide along the default path, and the minutes to 60."""
    race = "Human" if faction == "Alliance" else "Orc"
    path = list(default_path(guides))
    clock = estimate.Clock(db, level=int(path[0][0].get("minLevel") or 12))
    on_route = {s["questId"] for g in guides for s in g["steps"] if s.get("questId")}
    rows = []
    for g, steps in path:
        row = dict(id=g["id"], title=g.get("title"), quests=0, red=0, orange=0, grey=0,
                   minutes=0.0, travel=0.0, grind=0.0, left_out=None, level_in=clock.level)
        start = clock.minutes
        seen = set()
        for s in steps:
            if not estimate.applies(s, race=race):
                continue
            a = s.get("action")
            if a == "ACCEPT" and s.get("questId") and not s.get("class") and s["questId"] not in seen:
                seen.add(s["questId"])
                q = db.quest(s["questId"])
                ql = (q or {}).get("questLevel") or (estimate.NEW_ZONE_QUESTS.get(s["questId"]) or {}).get("minLevel")
                if ql:
                    if q is None:
                        ql += 2                      # new-zone quests: the time model's estimate
                    gap = ql - clock.level
                    row["quests"] += 1
                    row["red"] += gap >= 5
                    row["orange"] += 3 <= gap < 5
                    row["grey"] += ql <= grey_level(clock.level)
            before, zone = clock.minutes, clock.pos[0] if clock.pos else None
            clock.step(s)
            spent = clock.minutes - before
            if a == "GRIND":
                row["grind"] += spent
            elif a in ("TRAVEL", "HEARTH") or estimate.is_flight(s) or \
                    (zone is not None and s.get("zoneMapId") not in (None, zone)):
                row["travel"] += spent
        row["minutes"] = clock.minutes - start
        row["level_out"] = clock.level
        cfg = (configs or {}).get(g["id"])
        if cfg and not cfg.get("new_zone"):
            row["left_out"] = len(left_out(db, faction, cfg, on_route))
        rows.append(row)
    if clock.level < 60:
        clock.grind_to(60)
    return rows, clock.at_60


def table(rows, total):
    out = [f"{'guide':44} {'lvl':>7} {'hours':>6} {'trav':>5} {'grind':>5} {'qsts':>4} "
           f"{'red':>3} {'orng':>4} {'grey':>4} {'left':>4}"]
    for r in rows:
        out.append(f"{r['id'][:44]:44} {r['level_in']:>3}-{r['level_out']:<3} {r['minutes'] / 60:6.1f} "
                   f"{r['travel'] / 60:5.1f} {r['grind'] / 60:5.1f} {r['quests']:4} {r['red']:3} {r['orange']:4} "
                   f"{r['grey']:4} {'' if r['left_out'] is None else r['left_out']:>4}")
    out.append(f"time to 60: {total / 60:.1f} h; red {sum(r['red'] for r in rows)}, orange "
               f"{sum(r['orange'] for r in rows)}, grey {sum(r['grey'] for r in rows)}")
    return "\n".join(out)


def main():
    import questdata as qd
    import att_dungeons
    import generate as gen
    import verify as vr
    import layout
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--family", default="campaign", help="campaign, speed, alt, hardcore or group")
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    db.att_data = att_dungeons.load()
    att_dungeons.inject(db, db.att_data)
    for path in layout.files([args.family]):
        guides = vr.load_guides(path)
        faction = guides[0]["faction"]
        configs = {g["id"]: g for g in gen.GUIDES[faction]} if args.family == "campaign" else None
        rows, total = measure(db, faction, guides, configs)
        print(path.name)
        print(table(rows, total))
        print()


if __name__ == "__main__":
    main()
