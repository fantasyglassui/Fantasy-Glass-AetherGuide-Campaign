"""Add class quests (up to level 12) to the free starter routes.

Usage:
    python3 tools/add_class_quests.py --questiedb PATH --starter PATH/TO/AetherGuide_Starter

For each starter route it finds the class quests its races can take, from
its zone and the race's capital, including their chains, and inserts each
chain where the route reaches the chain's level, next to the route step
nearest the quest giver. Every inserted step carries a class filter (and a
race filter when the quest is race-only), so players only see their own.
Running it again replaces the steps it added before (marked "-- class").
"""
import argparse
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_route as br  # noqa: E402
import questdata as qd  # noqa: E402

ROUTES = {
    "Alliance_Elwynn.lua": dict(faction="Alliance", zone=12, city=1519, races=["Human"]),
    "Alliance_DunMorogh.lua": dict(faction="Alliance", zone=1, city=1537, races=["Dwarf", "Gnome"]),
    "Alliance_Teldrassil.lua": dict(faction="Alliance", zone=141, city=1657, races=["NightElf"]),
    "Horde_Durotar.lua": dict(faction="Horde", zone=14, city=1637, races=["Orc", "Troll"]),
    "Horde_Mulgore.lua": dict(faction="Horde", zone=215, city=1638, races=["Tauren"]),
    "Horde_Tirisfal.lua": dict(faction="Horde", zone=85, city=1497, races=["Scourge"]),
}
MAX_QUEST_LEVEL = 12
# Notes for quests finished by a scripted task, where the data has no objective text.
TASK_NOTES = {
    "Taming the Beast": "Taming the Beast: use the Taming Rod on the beast named in your quest log "
                        "(it lives nearby), then come back.",
}
# QuestSort IDs for holiday quests (Winter Veil gifts and the like).
HOLIDAY_SORTS = {-22, -284, -364, -366, -369, -370, -376, -1001, -1002, -1003, -1005}
STEP_RE = re.compile(r'\{ action = "(\w+)"(?:, questId = (\d+))?.*?zoneMapId = (\d+), x = ([\d.]+), y = ([\d.]+)')


def class_list(mask):
    return [n for b, n in qd.CLASS_BITS.items() if mask & b]


def race_bits(names):
    inv = {v: k for k, v in br.Planner.RACE_NAMES.items()}
    return sum(inv[n] for n in names)


def lua_step(s):
    return "        " + br.to_lua({}, [s]).splitlines()[2].strip() + " -- class"


def estimate_levels(db, steps):
    """Estimated character level at each route step, from its turn-ins."""
    level, xp, out = 1, 0.0, []
    for s in steps:
        out.append(level)
        if s["action"] == "TURNIN" and s.get("questId"):
            base = db.xp.get(s["questId"]) or [0, 0]
            xp += (base[1] if isinstance(base, list) and len(base) > 1 else 0) * br.KILL_XP_FACTOR
            while level < 60 and xp >= br.XP_TO_NEXT[level]:
                xp -= br.XP_TO_NEXT[level]
                level += 1
    return out


def process(db, path, cfg, report):
    text = path.read_text()
    lines = [l for l in text.splitlines() if not l.rstrip().endswith("-- class")]
    step_lines = [(i, STEP_RE.search(l)) for i, l in enumerate(lines)]
    step_lines = [(i, m) for i, m in step_lines if m]
    steps = [{"action": m.group(1), "questId": int(m.group(2)) if m.group(2) else None,
              "map": int(m.group(3)), "x": float(m.group(4)), "y": float(m.group(5))} for _, m in step_lines]
    levels = estimate_levels(db, steps)
    route_turnins = {s["questId"] for s in steps if s["action"] == "TURNIN"}
    my_races = race_bits(cfg["races"])

    p = br.Planner(db, cfg["faction"], areas=[cfg["zone"], cfg["city"]], level_range=(1, MAX_QUEST_LEVEL),
                   extra_areas=[])
    # Class quests this route's races can take, starting in the zone or the capital.
    chosen = {}
    for qid, q in db.quests.items():
        if not q["requiredClasses"] or (q["questLevel"] or 0) > MAX_QUEST_LEVEL:
            continue
        if not db.faction_ok(qid, cfg["faction"]):
            continue
        mask = q["requiredRaces"] or 0
        if mask and not (mask & my_races):
            continue
        if q["requiredSkill"] or ((q["specialFlags"] or 0) & 1):     # professions, repeatable
            continue
        if (q["zoneOrSort"] or 0) < 0 and q["zoneOrSort"] in HOLIDAY_SORTS:
            continue
        starts = [s for s in db.starters(qid) if s[0] != "item" and db.friendly(*s, cfg["faction"])]
        ends = [e for e in db.enders(qid) if db.friendly(*e, cfg["faction"])]
        sp = [p.npc_point(k, e) for k, e in starts]
        ep = [p.npc_point(k, e) for k, e in ends]
        sp, ep = [x for x in sp if x], [x for x in ep if x]
        if not sp or not ep:
            continue
        targets = p.objective_targets(qid)
        if targets is None:
            report.append(f"  skipped {qid} {q['name']} ({'/'.join(class_list(q['requiredClasses']))}): "
                          "objective outside the zone and capital")
            continue
        races = [n for n in cfg["races"] if not mask or mask & race_bits([n])]
        chosen[qid] = dict(start=sp[0], end=ep[0], starts=starts, ends=ends, targets=targets,
                           classes=class_list(q["requiredClasses"]),
                           races=None if len(races) == len(cfg["races"]) else races)

    # Keep only quests whose prerequisites are met by the route or by other chosen quests.
    changed = True
    while changed:
        changed = False
        for qid in list(chosen):
            q = db.quest(qid)
            single, group = q["preQuestSingle"] or [], q["preQuestGroup"] or []
            ok_single = not single or any(x in route_turnins or x in chosen for x in single)
            ok_group = all(x in route_turnins or x in chosen for x in group)
            if not (ok_single and ok_group):
                report.append(f"  skipped {qid} {q['name']}: needs a quest outside this route")
                del chosen[qid]
                changed = True

    # Order quests so prerequisites come first, then by level.
    def depth(qid, seen=()):
        q = db.quest(qid)
        pre = [x for x in (q["preQuestSingle"] or []) + (q["preQuestGroup"] or []) if x in chosen and x not in seen]
        return 1 + max((depth(x, seen + (qid,)) for x in pre), default=0)
    order = sorted(chosen, key=lambda qid: (depth(qid), db.quest(qid)["requiredLevel"] or 0, qid))

    inserts = {}            # route step index -> list of new step dicts (inserted after it)
    placed_at = {}          # qid -> route index its chain was attached after
    for qid in order:
        c, q = chosen[qid], db.quest(qid)
        need = q["requiredLevel"] or 1
        pre_route = [x for x in (q["preQuestSingle"] or []) + (q["preQuestGroup"] or []) if x in route_turnins]
        pre_class = [x for x in (q["preQuestSingle"] or []) + (q["preQuestGroup"] or []) if x in placed_at]
        earliest = 0
        for x in pre_route:
            idx = next((j for j, s in enumerate(steps) if s["action"] == "TURNIN" and s["questId"] == x), 0)
            earliest = max(earliest, idx)
        for x in pre_class:
            earliest = max(earliest, placed_at[x])
        eligible = [j for j in range(earliest, len(steps)) if levels[j] >= need] or [len(steps) - 1]
        window = eligible[:15]
        giver = c["start"]
        gmap = db.area_to_map.get(giver[0])

        def d(j):
            s = steps[j]
            if s["map"] != gmap:
                return 500 + j
            return math.hypot(s["x"] - giver[1], s["y"] - giver[2])
        at = min(window, key=d)
        placed_at[qid] = at
        k, e = c["starts"][0]
        common = {"questId": qid, "class": c["classes"] if len(c["classes"]) > 1 else c["classes"][0]}
        if c["races"]:
            common["race"] = c["races"]
        who = "/".join(qd.CLASS_NAMES[x] for x in c["classes"])
        new = [dict(action="ACCEPT", zoneMapId=gmap, x=round(giver[1], 1), y=round(giver[2], 1), **common,
                    note=f"{who}: accept {q['name']} from {db.name(k, e)}.")]
        for label, pt, _ in c["targets"]:
            note = TASK_NOTES.get(q["name"]) if label[0] == "task" else None
            new.append(dict(action="COMPLETE", zoneMapId=db.area_to_map.get(pt[0]), x=round(pt[1], 1),
                            y=round(pt[2], 1), **common,
                            note=f"{who}: " + (note or p.objective_note(qid, [(label, pt, False)]))))
        ek, ee = c["ends"][0]
        end = c["end"]
        new.append(dict(action="TURNIN", zoneMapId=db.area_to_map.get(end[0]), x=round(end[1], 1),
                        y=round(end[2], 1), **common, note=f"{who}: turn in {q['name']} to {db.name(ek, ee)}."))
        if len(c["targets"]) > 1:                       # name objectives so each step finishes on its own
            for s, (label, _, _) in zip(new[1:-1], c["targets"][:-1]):
                if label[0] in ("kill", "collect", "do"):
                    s["objective"] = label[1]
        inserts.setdefault(at, []).extend(new)

    out = list(lines)
    for at in sorted(inserts, reverse=True):
        line_idx = step_lines[at][0]
        out[line_idx + 1:line_idx + 1] = [lua_step(s) for s in inserts[at]]
    path.write_text("\n".join(out) + "\n")
    n = sum(len(v) for v in inserts.values())
    return len(chosen), n


def main():
    ap = argparse.ArgumentParser()
    import starter_dir
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--starter", type=starter_dir.resolve, required=True)
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    for name, cfg in ROUTES.items():
        report = []
        quests, steps = process(db, pathlib.Path(args.starter) / name, cfg, report)
        print(f"{name}: {quests} class quests, {steps} steps added")
        for r in report:
            print(r)


if __name__ == "__main__":
    main()
