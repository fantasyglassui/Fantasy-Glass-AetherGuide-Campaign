"""Which class quests the free starter routes and the campaign route.

Usage (from the campaign checkout):
    python3 tools/class_coverage.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

For each faction and class: how many class quests up to level 12 (the starter
routes' share) and from 13 to 60 (the campaign's) are routed, how many only the
Dungeons and classes pack has, and the ones nobody routes. A quest offered by
several trainers (Hex of Weakness, The Hunter's Path) counts as routed when any
of its variants is.
"""
import argparse
import collections
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import questdata as qd  # noqa: E402

HOLIDAY = {-22, -284, -364, -366, -369, -370, -376, -1001, -1002, -1003, -1005}
ROOT = pathlib.Path(__file__).resolve().parent.parent


def quest_ids(paths):
    out = set()
    for p in paths:
        out |= {int(q) for q in re.findall(r'questId = (\d+)', p.read_text())}
    return out


def main():
    ap = argparse.ArgumentParser()
    import starter_dir
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--starter", type=starter_dir.resolve, required=True)
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    camp = ROOT / "AetherGuide_Campaign_Campaign"
    routes = {f: quest_ids([camp / f"{f}_Campaign_12_60.lua"]) for f in ("Alliance", "Horde")}
    starter = quest_ids(pathlib.Path(args.starter).glob("*.lua"))
    dc = quest_ids((ROOT / "packs/AetherGuide_DungeonsAndClasses").rglob("*.lua"))
    missing_total = 0
    for faction in ("Alliance", "Horde"):
        print("==", faction)
        have_ids = routes[faction] | starter
        tot, have, inpack = collections.Counter(), collections.Counter(), collections.Counter()
        missing = collections.defaultdict(list)
        for qid, q in db.quests.items():
            mask = q["requiredClasses"] or 0
            lvl = q["questLevel"] or 0
            if not mask or lvl < 1 or lvl > 60:
                continue
            if not db.faction_ok(qid, faction):
                continue
            if q["requiredSkill"] or ((q["specialFlags"] or 0) & 1):
                continue
            if (q["zoneOrSort"] or 0) in HOLIDAY:
                continue
            if not db.starters(qid):
                continue
            group = {qid} | set(q.get("exclusiveTo") or [])
            for b, name in qd.CLASS_BITS.items():
                if not mask & b:
                    continue
                band = "1-12" if lvl <= 12 else "13-60"
                tot[(name, band)] += 1
                if group & have_ids:
                    have[(name, band)] += 1
                else:
                    if qid in dc:
                        inpack[(name, band)] += 1
                    if lvl < 60 and (band == "1-12" or qid not in dc):
                        missing[name].append((lvl, qid, q["name"] + (" (in the pack)" if qid in dc else "")))
        for name in sorted({k[0] for k in tot}):
            print(f"  {name:8} 1-12: {have[(name, '1-12')]}/{tot[(name, '1-12')]}   "
                  f"13-60: {have[(name, '13-60')]}/{tot[(name, '13-60')]} in free+campaign, "
                  f"{inpack[(name, '13-60')]} only in Dungeons and classes pack")
            for lvl, qid, n in sorted(missing[name]):
                print(f"      missing L{lvl} {qid} {n}")
                missing_total += 1
    print(f"missing in all: {missing_total}")


if __name__ == "__main__":
    main()
