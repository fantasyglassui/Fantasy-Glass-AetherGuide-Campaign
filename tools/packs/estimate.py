"""Rough time-to-60 model, shared by the route generators and for comparing routes.

The same simple model is used for every route, so the numbers are good for
comparing routes with each other, not as a promise of real play time:

- Moving inside a zone: map distance x seconds per map unit (walking below 40,
  mounted from 40), times 1.3 for paths that aren't straight lines.
- Changing zone on foot: a flat 6 minutes. Right after a "fly to" step or a
  hearthstone step: 0 (the flight or hearth covers it).
- Talking (accept, turn in, train, learn a flight path, bind): 0.3 minutes.
- Objectives: 4 minutes per kill or collect step, 1.5 for anything else,
  6 per dungeon objective (a share of a run).
- Flying: 3 minutes per flight. Hearthstone: 0.5 minutes.
- Level-up stops: the XP still needed divided by a grind rate (one same-level
  kill a minute, (5 x level + 45) XP each); a dungeon run levels 1.5 times as
  fast but costs 10 minutes to find a group and get there.
- Gathering loops (the gathering routes' GATHER_LOOP stops): walking the loop,
  0.1 minutes per node, and one node (one skill point) per stop each time round,
  round again until the loop's skill; skill gathered on the way isn't counted.
- XP: each turn-in gives the quest's XP (QuestieDB's table; Forever's new
  zones use the same estimate as build_new_zones.py) with the usual drop-off
  for low quests, doubled for the monsters killed on the way (KILL_XP_FACTOR).

Usage: python3 tools/packs/estimate.py --questiedb PATH  (compares every route file)
"""
import argparse
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_route as br  # noqa: E402
import corrections  # noqa: E402

TALK = 0.3
KILL_STEP = 4.0
OTHER_STEP = 1.5
DUNGEON_STEP = 6.0
ZONE_CHANGE = 6.0
FLIGHT = 3.0
HEARTH_USE = 0.5
DUNGEON_SPEEDUP = 1.5
DUNGEON_OVERHEAD = 10.0
PATH_FACTOR = 1.3
GATHER_NODE = 0.1

NEW_ZONE_QUESTS = {q["id"]: q for z in corrections.load_new_zones()["zones"].values()
                   for q in z["quests"]}


def sec_per_unit(level):
    return 3.2 if level >= 40 else 5.0


def move_minutes(a, b, level):
    """Minutes to go from point a to b, each (mapId, x, y)."""
    if a is None or b is None:
        return 0.0
    if a[0] != b[0]:
        return ZONE_CHANGE
    return math.hypot(a[1] - b[1], a[2] - b[2]) * sec_per_unit(level) * PATH_FACTOR / 60.0


def objective_minutes(note, dungeon=False):
    if dungeon:
        return DUNGEON_STEP
    n = (note or "").lower()
    return KILL_STEP if ("do the objectives" in n or ": kill" in n or ": collect" in n or "kill " in n or "collect " in n) else OTHER_STEP


def grind_rate(level):
    """XP a minute from killing same-level monsters alone."""
    return 5 * level + 45


def level_factor(level, qlevel):
    diff = level - qlevel
    return 1.0 if diff <= 5 else {6: 0.8, 7: 0.6, 8: 0.4, 9: 0.2}.get(diff, 0.1)


def quest_xp(db, qid, level):
    """XP (with kills on the way) for turning in qid at this level."""
    nz = NEW_ZONE_QUESTS.get(qid)
    if nz is not None:
        qlvl = (nz["minLevel"] or level) + 2
        full = 2100 + max(0, qlvl - 30) * 130 + max(0, qlvl - 40) * 70
        if not nz["objectives"]:
            full *= 0.15
        return full * level_factor(level, qlvl) * br.KILL_XP_FACTOR
    q = db.quest(qid)
    if not q:
        return 0
    base = db.xp.get(qid) or [0, 0]
    base = base[1] if isinstance(base, list) and len(base) > 1 else 0
    return base * level_factor(level, q["questLevel"] or level) * br.KILL_XP_FACTOR


class Clock:
    """Plays a list of steps with the model above, tracking minutes, level and XP."""

    def __init__(self, db, level=12):
        self.db, self.level, self.xp, self.minutes = db, level, 0.0, 0.0
        self.pos = None
        self.free_move = False       # the last step was a flight or hearthstone
        self.last_hearth = -1e9
        self.at_60 = None            # minutes when level 60 was reached
        self.skill = {}              # profession -> skill (gathering routes)
        self.loop = None             # the gathering loop being walked: (profession, target, [points])

    def add_xp(self, amount):
        self.xp += amount
        while self.level < 60 and self.xp >= br.XP_TO_NEXT[self.level]:
            self.xp -= br.XP_TO_NEXT[self.level]
            self.level += 1
        if self.level >= 60 and self.at_60 is None:
            self.at_60 = self.minutes

    def grind_to(self, target, dungeon=False):
        """Kill monsters (or run a dungeon) until `target`; returns the minutes it took."""
        if self.level >= min(target, 60):
            return 0.0
        start = self.minutes
        self.minutes += DUNGEON_OVERHEAD if dungeon else 0.0
        while self.level < min(target, 60):
            need = br.XP_TO_NEXT[self.level] - self.xp
            self.minutes += need / (grind_rate(self.level) * (DUNGEON_SPEEDUP if dungeon else 1.0))
            self.add_xp(need)
        return self.minutes - start

    def close_loop(self):
        """Go round the gathering loop just walked until its skill is reached."""
        prof, target, pts = self.loop
        self.loop = None
        n = len(pts)
        need = target - self.skill.get(prof, 0)
        if need <= 0 or not n:
            return
        lap = sum(move_minutes(pts[i], pts[(i + 1) % n], self.level) for i in range(n)) + n * GATHER_NODE
        self.minutes += math.ceil(need / n) * lap
        self.skill[prof] = target

    def step(self, s):
        a = s.get("action")
        point = (s.get("zoneMapId"), s.get("x"), s.get("y")) if s.get("x") is not None else None
        if self.loop and (a != "GATHER_LOOP" or (s.get("skillName"), s.get("skillTarget")) != self.loop[:2]):
            self.close_loop()
        if a == "HEARTH" and s.get("hearth") != "SET":
            self.minutes += HEARTH_USE
            self.last_hearth = self.minutes
            self.pos, self.free_move = point, True
            return
        if point:
            if not (self.free_move and self.pos and point[0] != self.pos[0]):
                self.minutes += move_minutes(self.pos, point, self.level)
            self.pos = point
        self.free_move = False
        if a in ("ACCEPT", "TURNIN", "TRAIN", "BUY", "HEARTH", "LEARN_PROFESSION", "TRAIN_RANK"):
            self.minutes += TALK
            if a == "LEARN_PROFESSION":
                self.skill[s.get("skillName")] = max(1, self.skill.get(s.get("skillName"), 0))
        elif a == "GATHER_LOOP":
            prof, target = s.get("skillName"), s.get("skillTarget") or 0
            if not self.loop:
                self.loop = (prof, target, [])
            self.loop[2].append(point)
            self.minutes += GATHER_NODE
            self.skill[prof] = min(target, self.skill.get(prof, 0) + 1)
        elif a == "FLY":
            if is_flight(s):
                self.minutes += TALK + FLIGHT
                self.free_move = True
            else:
                self.minutes += TALK
        elif a == "COMPLETE":
            self.minutes += objective_minutes(s.get("note"), bool(s.get("dungeon")) or "Dungeon (" in (s.get("note") or ""))
        elif a == "GRIND":
            self.grind_to(int(s.get("level") or self.level), dungeon=bool(s.get("dungeon")))
        if a == "TURNIN" and s.get("questId"):
            self.add_xp(quest_xp(self.db, s["questId"], self.level))


def is_flight(s):
    """A step that takes a flight (not just learns the flight path)."""
    return s.get("action") == "FLY" and (s.get("note") or "").startswith("Fly to ")


def applies(s, cls="WARRIOR", race=None):
    """Steps for the model character (a warrior of the faction's first race, like tests/simulate.lua)."""
    c = s.get("class")
    if c and (c != cls if isinstance(c, str) else cls not in c):
        return False
    r = s.get("race")
    if r and race and race not in r:
        return False
    return True


def time_route(db, guides, faction):
    """guides: list of {id, nextGuideId, steps} for one faction, any order. Follows the
    chain from the first guide nobody points to (skipping side branches). Returns
    (minutes until level 60, [(guide id, minutes, level at end)])."""
    race = "Human" if faction == "Alliance" else "Orc"
    by_id = {g["id"]: g for g in guides}
    pointed = {g.get("nextGuideId") for g in guides}
    start = next(g for g in guides if g["id"] not in pointed)
    clock = Clock(db, level=int(start.get("minLevel") or 12))
    out, g, seen = [], start, set()
    while g and g["id"] not in seen:
        seen.add(g["id"])
        before = clock.minutes
        # The default route: not the other route choices or the clan reputation sections.
        defaults = {c["options"][0]["id"] for c in g.get("choices") or [] if c["options"]}
        for s in g["steps"]:
            if s.get("rep") or s.get("choice") not in (None, *defaults):
                continue
            if applies(s, race=race):
                clock.step(s)
        out.append((g["id"], clock.minutes - before, clock.level))
        g = by_id.get(g.get("nextGuideId"))
    if clock.level < 60:
        t = clock.grind_to(60)
        out.append(("(grind to 60)", t, 60))
    return clock.at_60, out


def main():
    sys.path.insert(0, str(HERE))
    import questdata as qd
    import verify as vr
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--detail", action="store_true")
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    import att_dungeons
    att_dungeons.inject(db)                # Forever's new-dungeon quests, as the generators see them
    import forever_class_quests
    forever_class_quests.inject(db)        # and Forever's own class quests
    for path in vr.route_files():
        guides = vr.load_guides(path)
        if guides[0].get("category") not in vr.CATEGORIES:
            continue                       # not a 12-60 route (the dungeon quest guides)
        total, parts = time_route(db, guides, guides[0]["faction"])
        print(f"{path.name}: about {total / 60:.1f} hours to 60")
        if args.detail:
            for gid, m, lvl in parts:
                print(f"    {gid}: {m / 60:.1f} h, level {lvl}")


if __name__ == "__main__":
    main()
