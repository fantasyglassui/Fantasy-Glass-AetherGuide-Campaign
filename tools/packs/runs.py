"""Dungeon leveling route (12-60): level mostly by running dungeons, with the
quests to grab before each run. Rules are in tools/README.md ("Dungeon leveling
route rules").

It finishes the campaign's dungeon family: the dungeon quest guides
(tools/dungeon_quests.py) pick up every quest for one dungeon before you go in;
this chains them into one route from 12 to 60, in level order, with how long to
keep running each one.

1. From 12, the campaign's first part until the first dungeon opens (Ragefire
   Chasm at 13 for Horde, the Deadmines at 17 for Alliance), cut at the turn-in
   that reaches that level; quests not handed in by then are left out.
2. Then each dungeon of routes.DUNGEONS the faction can reach easily, in level
   order, skipping one whose range you're already past: a guide per dungeon with
   the quests for it you can take at that level (dungeon_quests.py's selection,
   with no quest whose earlier steps aren't on the route), the way in, a
   "run it until level N" stop (N chosen by the time model so the turn-ins after
   it take you to the next dungeon's level), the objectives inside and the
   turn-ins after. The last one runs until 60.
3. Quest givers are QuestieDB's only (no AllTheThings stand-ins), and quests that
   start from a dropped item, or from someone only met by the way in, are left to the dungeon quest guides, so every pickup and turn-in is
   checked against the database (tools/verify.py).

    python3 tools/packs/runs.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes Runs_Alliance.lua and Runs_Horde.lua in AetherGuide_Campaign_Runs/ (tools/layout.py).
"""
import argparse
import copy
import sys

import routes as rt
from routes import br, estimate, gen, layout, qd
import packlib as pl
import dungeon_quests as dq

CATEGORY = "Dungeon leveling route (12-60)"
PREFIX = "Dungeons: "
GRAY_UNDER = 6          # quests this many levels under you are left for someone else


def dungeon_area(db, name):
    for area in dq.DUNGEONS:
        if db.dungeons.get(area, ("",))[0] == name:
            return area
    return None


def lead_in(db, faction, target):
    """Steps of the campaign's first part (default path) until the model character
    reaches `target`, cut at that turn-in; quests not handed in by then go."""
    import verify
    guides = verify.load_guides(layout.route_path(f"{faction}_Campaign_12_60.lua"))
    pointed = {g.get("nextGuideId") for g in guides}
    g = next(g for g in guides if g["id"] not in pointed)
    defaults = {c["options"][0]["id"] for c in g["choices"] if c["options"]}
    race = "Human" if faction == "Alliance" else "Orc"
    clock = estimate.Clock(db, level=12)
    kept = []
    for s in g["steps"]:
        if s.get("rep") or s.get("choice") not in (None, *defaults):
            continue
        s = {k: v for k, v in s.items() if k != "choice" and v is not None}
        kept.append(s)
        if estimate.applies(s, race=race):
            clock.step(s)
        if s["action"] == "TURNIN" and clock.level >= target:
            break
    turned = {s["questId"] for s in kept if s["action"] == "TURNIN"}
    kept = [s for s in kept if not s.get("questId") or s["questId"] in turned]
    # A level-up stop or hearth inside the cut is fine; one at the very end isn't needed.
    while kept and kept[-1]["action"] in ("GRIND", "HEARTH", "TRAVEL"):
        kept.pop()
    return kept, turned, g


class Runs:
    def __init__(self, db):
        self.db = db
        self.report = {}

    def dungeon_steps(self, faction, r, area, name, level, done):
        """(steps, quests) for one dungeon at this level: its quests you can take now,
        with their quick lead-ins, the way in, the objectives and the turn-ins."""
        db = self.db
        _, alts, _, locs = db.dungeons[area]
        areas = {area, *alts}
        quests = []
        for qid, v in sorted(db.quests.items()):
            if qid in done or not db.faction_ok(qid, faction) or not dq.plain(db, qid):
                continue
            if (v["zoneOrSort"] or 0) not in areas and (v["zoneOrSort"] or 0) <= 0:
                continue
            if (v["requiredLevel"] or 0) > level or (v["questLevel"] or 0) < level - GRAY_UNDER:
                continue
            c = r.info(qid)
            if c and ((v["zoneOrSort"] or 0) in areas or r.p.dungeon_of.get(qid) == name):
                quests.append(qid)
        qset = set(quests)

        def ok(q, seen=()):
            """Every quest it needs is done, or a quick one of this dungeon's that comes along."""
            group, single = r.prereqs(q)
            for p in group + single[:1]:
                if p in done or p in seen:
                    continue
                c = r.info(p)
                if c is None or (p not in qset and c["targets"]):
                    return False
                if (db.quest(p)["requiredLevel"] or 0) > level or not ok(p, seen + (q,)):
                    return False
            return True
        def checkable(q):
            """Not started from a dropped item, and nobody only found by the entrance
            (Franclorn, Celebras): tools/verify.py can check every step of it."""
            people = list(db.starters(q)) + list(db.enders(q))
            c = r.info(q)
            near_door = any(x.get("source") == "entrance" for x in (c or {}).get("starts", []) + (c or {}).get("ends", []))
            return (bool(db.enders(q)) and not near_door
                    and all(k != "item" and (k, e) not in br.NEAR_ENTRANCE for k, e in people))
        quests = [q for q in quests if ok(q)]
        while True:
            order = r.closure(quests, done=done)
            bad = {q for q in order if not checkable(q)}
            if not bad:
                break
            quests = [q for q in quests if q not in bad and not bad & set(r.closure([q], done=done))]
        steps = r.route(order, done=done)
        spots = {(db.area_to_map.get(z), round(x, 1), round(y, 1)) for z, x, y in locs}
        entrance = None
        for i, s in enumerate(steps):
            if (s["zoneMapId"], s["x"], s["y"]) in spots:
                entrance = i
                break
        if entrance is None:
            z, x, y = locs[0]
            entrance = next((i for i, s in enumerate(steps) if s["action"] != "ACCEPT"), len(steps))
            steps.insert(entrance, {"action": "TRAVEL", "zoneMapId": db.area_to_map.get(z), "x": round(x, 1),
                                    "y": round(y, 1), "radius": 40, "dungeon": name, "note": f"Head to {name}."})
        else:
            s = steps[entrance]
            steps.insert(entrance, {"action": "TRAVEL", "zoneMapId": s["zoneMapId"], "x": s["x"], "y": s["y"],
                                    "radius": 40, "dungeon": name,
                                    "note": f"That's every quest for {name} you can take now. Head in."})
        for s in steps:
            s.pop("optional", None)          # the dungeon is the route here, not a side trip
        pl.add_requirements(db, faction, steps)
        # Every pickup you can take before going in comes before the way in: all but
        # follow-ups of this run's quests and quests given inside.
        early = [s for s in steps[entrance + 1:] if s["action"] == "ACCEPT"
                 and all(q in done for q in s.get("pre") or []) and " inside " not in s.get("note", "")]
        if early:
            ids = set(map(id, early))
            rest = [s for s in steps if id(s) not in ids]
            way_in = next(i for i, s in enumerate(rest) if s is steps[entrance])
            steps = rest[:way_in] + early + rest[way_in:]
            entrance = way_in + len(early)
        pl.check_coords(steps)
        return steps, entrance, [s["questId"] for s in steps if s["action"] == "TURNIN"]

    def run_level(self, clock, steps, target, top):
        """The level to run the dungeon to, so that its turn-ins then reach `target`."""
        race = "Human" if self.faction == "Alliance" else "Orc"
        for t in range(clock.level, min(top, 60) + 1):
            c = copy.copy(clock)
            if t > c.level:
                # The run stop, as build() writes it: at the way in, so the objectives
                # after it are done on those runs.
                c.step({"action": "GRIND", "zoneMapId": self.way_in["zoneMapId"], "x": self.way_in["x"],
                        "y": self.way_in["y"], "level": t, "dungeon": self.dungeon})
            for s in steps:
                if estimate.applies(s, race=race):
                    c.step(s)
            if c.level >= min(target, 60):
                return t
        return min(top, 60)

    def build(self, faction, starter_dir):
        self.faction = faction
        db = self.db
        done = gen.starter_turnins(starter_dir, faction)
        r = pl.Router(db, faction)
        r.hold_dungeon = True
        seq = [d for d in rt.DUNGEONS if d[3] in (None, faction) and dungeon_area(db, d[0])]
        race = "Human" if faction == "Alliance" else "Orc"
        parts = []
        steps, turned, first = lead_in(db, faction, seq[0][1])
        done |= turned
        clock = estimate.Clock(db, level=12)
        for s in steps:
            if estimate.applies(s, race=race):
                clock.step(s)
        parts.append(({"id": f"runs_{faction.lower()}_start", "title": f"{PREFIX}Questing to {seq[0][1]}",
                       "category": CATEGORY, "faction": faction, "minLevel": 12, "maxLevel": clock.level,
                       "protected": True}, steps))
        lines = [f"start: {len(steps)} steps from {first['id']}, level {clock.level}"]
        for k, (name, lo, hi, _) in enumerate(seq):
            if clock.level >= hi - 1 and k < len(seq) - 1:
                continue
            nxt = next((d for d in seq[k + 1:] if d[2] - 1 > clock.level), None)
            target = 60 if nxt is None else max(nxt[1], clock.level)
            area = dungeon_area(db, name)
            start = clock.level
            steps, entrance, quests = self.dungeon_steps(faction, r, area, name, clock.level, done)
            after = steps[entrance + 1:]
            self.dungeon, self.way_in = name, steps[entrance]
            t = self.run_level(clock, after, target, hi if nxt else 60)
            if t > clock.level:
                way_in = steps[entrance]
                run = {"action": "GRIND", "zoneMapId": way_in["zoneMapId"], "x": way_in["x"], "y": way_in["y"],
                       "level": t, "dungeon": name,
                       "note": (f"Run {name} with a group until you reach level {t}"
                                + (", doing the quests below on the way." if quests else ".")
                                + " Solo? Kill monsters at your level near here instead.")}
                steps.insert(entrance + 1, run)
            elif not quests:
                continue                    # nothing to do there at this level
            for s in steps:
                if estimate.applies(s, race=race):
                    clock.step(s)
            done |= set(quests)
            gid = f"runs_{faction.lower()}_{dq.slug(name)}"
            parts.append(({"id": gid, "title": f"{PREFIX}{name} ({start}-{max(clock.level, start)})",
                           "category": CATEGORY, "faction": faction, "minLevel": start,
                           "maxLevel": max(clock.level, start), "protected": True}, steps))
            lines.append(f"{name}: {len(set(quests))} quests, level {start} -> {clock.level}")
            if clock.level >= 60:
                break
        for (m, _), (n, _) in zip(parts, parts[1:]):
            m["nextGuideId"] = n["id"]
        self.report[faction] = lines
        return parts


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--starter", required=True)
    ap.add_argument("--out", default=str(rt.ROOT))
    args = ap.parse_args(argv)
    db = qd.DB(args.questiedb)
    v = Runs(db)
    for faction in ("Alliance", "Horde"):
        parts = v.build(faction, args.starter)
        name = f"Runs_{faction}.lua"
        text = layout.header(name, "tools/packs/runs.py") + "\n\n".join(br.to_lua(m, s) for m, s in parts) + "\n"
        layout.write_route(name, text, args.out)
        minutes, _ = estimate.time_route(db, [dict(m, steps=s) for m, s in parts], faction)
        print(f"{faction}: wrote {name} ({sum(len(s) for _, s in parts)} steps, about {minutes / 60:.1f} hours "
              f"to 60 by tools/packs/estimate.py)")
        for line in v.report[faction]:
            print("  " + line)
    layout.write_catalog(args.out)


if __name__ == "__main__":
    main(sys.argv[1:])
