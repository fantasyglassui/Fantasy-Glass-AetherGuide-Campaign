"""Rough time-to-60 model, shared by the route generators and for comparing routes.

The same simple model is used for every route, so the numbers are good for
comparing routes with each other, not as a promise of real play time:

- Moving inside a zone: map distance x seconds per map unit (walking below 40,
  mounted from 40), times 1.3 for paths that aren't straight lines.
- Changing zone on foot: a flat 6 minutes. Right after a "fly to" step or a
  hearthstone step: 0 (the flight or hearth covers it).
- Talking (accept, turn in, train, learn a flight path, bind): 0.3 minutes.
- Objectives: 4 minutes per kill or collect step, 1.5 for anything else.
  Dungeon objectives: an optional one (a side trip, as in the campaign) is 6
  minutes, a share of a run; one the route sends you to (the dungeon leveling
  route, the group route) is done on a dungeon run (below): the first one of a
  visit costs a whole run and gives the run's kill XP, and the others done
  there on that visit, or on the runs of a level-up stop just before, cost
  nothing more.
- Flying: 3 minutes per flight. Hearthstone: 0.5 minutes.
- Level-up stops: the XP still needed divided by a grind rate (one same-level
  kill a minute, (5 x level + 45) XP each), or by the dungeon's run rate
  (below) when the stop is a dungeon run.
- Gathering loops (the gathering routes' GATHER_LOOP stops): walking the loop,
  0.1 minutes per node, and one node (one skill point) per stop each time round,
  round again until the loop's skill; skill gathered on the way isn't counted.
- XP: each turn-in gives the quest's XP (QuestieDB's table; Forever's new
  zones use the same estimate as build_new_zones.py) with the usual drop-off
  for low quests, doubled for the monsters killed on the way (KILL_XP_FACTOR),
  except a quest done on a modelled run: its kills are the run's.

Dungeon runs. One run of a dungeon at your level gives each of the five players
  RUN_MINUTES x KILLS_PER_MINUTE kills x (the average XP of one of its monsters)
  x FOREVER_DUNGEON_KILL_XP x GROUP_BONUS / PARTY
of kill XP, plus the XP of the dungeon's quests the route hands in (QuestieDB's
quest XP times FOREVER_DUNGEON_QUEST_XP), and takes RUN_MINUTES plus DUNGEON_OVERHEAD
(finding a group, getting there).
- The monsters: every hostile creature QuestieDB places in the dungeon (its
  level range and elite rank), each kind counted once; XP per kill by the
  classic formula for your level against its level (more for higher monsters,
  less down to nothing for grey ones), doubled for elites. QuestieDB has no
  spawn counts inside dungeons, so the number of kills comes from the run's
  length (KILLS_PER_MINUTE), not from the data. Forever's new dungeons have no
  creatures in QuestieDB: their monsters count as elites at your level.
- FOREVER_DUNGEON_KILL_XP: Forever gives 60% of Classic Era's dungeon kill XP
  since its 8 November 2026 hotfix (up from 40%; guided.news, "WoW Forever:
  Dungeon Kill XP Climbs to 60% of Classic Era").
- FOREVER_DUNGEON_QUEST_XP: Forever pays dungeon quests more than Classic
  (QuestieDB's XP table is Classic's): "more than double Classic" even after
  the 1 October cut, e.g. Deviate Hides 1,600 -> 3,100 XP (method.gg, "WoW
  Forever dungeon XP explained"); 1.9, rounded down from that example. It
  applies to every quest with an objective in a dungeon on the route, run or
  side trip; Forever's new dungeons' quests keep their own estimate.
- PARTY, GROUP_BONUS: kill XP is shared by the 5 players, with classic's group
  bonus for five (1.4 times the monster's XP, before the split). Quest XP isn't
  shared.
- RUN_MINUTES (conservative: the slow end of what players report): a full run
  by a pickup group at the dungeon's level. Ragefire Chasm, Wailing Caverns,
  the Deadmines, Shadowfang Keep, Blackfathom Deeps, the Stockade (the slowest
  figure given) and Gnomeregan are the times players gave in the WoW Classic
  forums thread "WoW Classic Dungeons: how much time should I calculate for X"
  (eu.forums.blizzard.com/en/wow/t/82677); the Scarlet Monastery figure is one
  wing, above the 15-30 minutes the same thread gives for the Graveyard and
  the Library. The others are our own rounded-up estimates in line with those
  (one wing of Dire Maul or Lower Blackrock Spire, part of Blackrock Depths).
- KILLS_PER_MINUTE: our conservative estimate for a pickup group, bosses,
  trash, drinking and walking together.
With these numbers a run gives less XP a minute than killing monsters alone at
most levels (Forever's cut to dungeon kill XP), so the routes only send you to
a dungeon for levels where the model says it's faster (routes.FastTravel) or
where the route is about dungeons (the dungeon leveling, group and healer
routes).

Usage: python3 tools/packs/estimate.py --questiedb PATH  (compares every route file)
"""
import argparse
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_route as br  # noqa: E402
import corrections  # noqa: E402

TALK = 0.3
KILL_STEP = 4.0
OTHER_STEP = 1.5
DUNGEON_STEP = 6.0             # one dungeon objective's share of a run, for comparing quests
ZONE_CHANGE = 6.0
FLIGHT = 3.0
HEARTH_USE = 0.5
DUNGEON_OVERHEAD = 10.0        # minutes per run: finding a group and getting there
PATH_FACTOR = 1.3
GATHER_NODE = 0.1

# Dungeon runs (see "Dungeon runs" above for where each number comes from).
RUN_MINUTES = {
    "Ragefire Chasm": 30, "Wailing Caverns": 75, "The Deadmines": 60, "Shadowfang Keep": 45,
    "Blackfathom Deeps": 60, "The Stockade": 60, "Gnomeregan": 90,            # forum thread
    "Scarlet Monastery": 45,                                                  # one wing; thread: 15-30
    "Zul'Farrak": 60, "Razorfen Kraul": 75, "Razorfen Downs": 75, "Uldaman": 90, "Maraudon": 90,
    "The Temple of Atal'Hakkar": 120, "Blackrock Depths": 120, "Dire Maul": 60,
    "Blackrock Spire": 90,                                                    # our estimates
}
RUN_MINUTES_OTHER = 60          # a dungeon not in the table (Forever's new ones)
KILLS_PER_MINUTE = 2.5
FOREVER_DUNGEON_KILL_XP = 0.6
FOREVER_DUNGEON_QUEST_XP = 1.9
PARTY = 5
GROUP_BONUS = 1.4               # classic: a full group's kills give 1.4 times the XP, split five ways
RUN_RADIUS = 10.0               # map units: steps this close to the way in are still at the dungeon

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
    """Minutes for one objective step. `dungeon`: one objective's share of a run, for
    comparing single quests (routes.quest_minutes); the Clock times whole runs instead."""
    if dungeon:
        return DUNGEON_STEP
    n = (note or "").lower()
    return KILL_STEP if ("do the objectives" in n or ": kill" in n or ": collect" in n or "kill " in n or "collect " in n) else OTHER_STEP


def grind_rate(level):
    """XP a minute from killing same-level monsters alone."""
    return 5 * level + 45


def zero_difference(level):
    """Classic's zero-difference value: how many levels under you a monster's XP fades over."""
    for top, zd in ((7, 5), (9, 6), (11, 7), (15, 8), (19, 9), (29, 11), (39, 12), (44, 13), (49, 14),
                    (54, 15), (59, 16)):
        if level <= top:
            return zd
    return 17


def grey_level(level):
    """Classic: monsters at or under this level give no XP."""
    if level <= 5:
        return 0
    return level - level // 10 - 5 if level < 40 else level - level // 5 - 1


def kill_xp(level, mob_level):
    """Classic XP for killing one normal monster of mob_level at your level."""
    base = 5 * level + 45
    if mob_level >= level:
        return base * (1 + 0.05 * min(mob_level - level, 4))
    if mob_level <= grey_level(level):
        return 0.0
    return base * (1 - (level - mob_level) / zero_difference(level))


_MOBS = {}


def dungeon_mobs(db, name):
    """[(level, XP multiplier)] for each hostile creature QuestieDB places in the dungeon."""
    if name not in _MOBS:
        areas = set()
        for area, (dname, alts, _, _) in db.dungeons.items():
            if dname == name:
                areas |= {area, *alts}
        out = []
        for nid, n in sorted(db.npcs.items()) if areas else ():
            lo = n.get("minLevel") or 0
            if lo <= 5 or n.get("friendlyToFaction") or n.get("npcFlags") or not db.spawn_areas("npc", nid) & areas:
                continue
            out.append(((lo + (n.get("maxLevel") or lo)) / 2, 2 if n.get("rank") in (1, 2, 3) else 1))
        _MOBS[name] = out
    return _MOBS[name]


def run_minutes(name):
    """Minutes for one run, with finding the group and getting there."""
    return RUN_MINUTES.get(name, RUN_MINUTES_OTHER) + DUNGEON_OVERHEAD


def run_xp(db, name, level):
    """Kill XP one run gives each of the five players."""
    mobs = dungeon_mobs(db, name) if db is not None else []
    per = (sum(kill_xp(level, m) * e for m, e in mobs) / len(mobs)) if mobs else kill_xp(level, level) * 2
    kills = RUN_MINUTES.get(name, RUN_MINUTES_OTHER) * KILLS_PER_MINUTE
    return kills * per * FOREVER_DUNGEON_KILL_XP * GROUP_BONUS / PARTY


def run_rate(db, name, level):
    """XP a minute from running the dungeon at this level, waits included."""
    return run_xp(db, name, level) / run_minutes(name)


def dungeon_of(s):
    """The dungeon a step's objective is in, or None."""
    if s.get("dungeon"):
        return s["dungeon"]
    m = re.search(r"Dungeon \(([^)]+)\)", s.get("note") or "")
    return m.group(1) if m else None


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
        self.run = None              # the dungeon run under way: (dungeon, (mapId, x, y) of the way in)
        self.on_runs = set()         # quests whose objectives were done on a modelled run
        self.in_dungeons = set()     # quests with an objective in a dungeon (Forever pays them more)

    def add_xp(self, amount):
        self.xp += amount
        while self.level < 60 and self.xp >= br.XP_TO_NEXT[self.level]:
            self.xp -= br.XP_TO_NEXT[self.level]
            self.level += 1
        if self.level >= 60 and self.at_60 is None:
            self.at_60 = self.minutes

    def grind_to(self, target, dungeon=None):
        """Kill monsters (or run the dungeon named) until `target`; returns the minutes it took.
        A dungeon whose monsters are all grey to you gives nothing: you'd kill monsters alone."""
        if self.level >= min(target, 60):
            return 0.0
        start = self.minutes
        while self.level < min(target, 60):
            need = br.XP_TO_NEXT[self.level] - self.xp
            rate = run_rate(self.db, dungeon, self.level) if dungeon else 0.0
            self.minutes += need / (rate if rate > 0 else grind_rate(self.level))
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
            if self.run and (point[0] != self.run[1][0] or
                             math.hypot(point[1] - self.run[1][1], point[2] - self.run[1][2]) > RUN_RADIUS):
                self.run = None          # left the dungeon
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
            name = dungeon_of(s)
            if name:
                self.in_dungeons.add(s.get("questId"))
            if not name:
                self.minutes += objective_minutes(s.get("note"))
            elif self.run and self.run[0] == name:
                self.on_runs.add(s.get("questId"))         # done on the run under way
            elif s.get("optional"):
                self.minutes += DUNGEON_STEP                # a side trip: a share of someone's run
            else:
                # The first objective of this visit: a whole run, with its kill XP.
                self.minutes += run_minutes(name)
                self.add_xp(run_xp(self.db, name, self.level))
                self.run = (name, point or self.pos or (None, 0, 0))
                self.on_runs.add(s.get("questId"))
        elif a == "GRIND":
            self.grind_to(int(s.get("level") or self.level), dungeon=s.get("dungeon"))
            if s.get("dungeon"):
                self.run = (s["dungeon"], point or self.pos or (None, 0, 0))
        if a == "TURNIN" and s.get("questId"):
            xp = quest_xp(self.db, s["questId"], self.level)
            if s["questId"] in self.on_runs:
                xp /= br.KILL_XP_FACTOR      # the kills were the run's
            if s["questId"] in self.in_dungeons and s["questId"] not in NEW_ZONE_QUESTS:
                xp *= FOREVER_DUNGEON_QUEST_XP
            self.add_xp(xp)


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
