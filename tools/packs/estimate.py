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

Dungeon runs. One run of a dungeon gives each of the five players
  (its trash kills x the average XP of one of its trash monsters + the XP of
  the bosses killed on the run) x FOREVER_DUNGEON_KILL_XP x GROUP_BONUS / PARTY
of kill XP, plus the XP of the dungeon's quests the route hands in (QuestieDB's
quest XP times FOREVER_DUNGEON_QUEST_XP), and takes RUN_MINUTES plus DUNGEON_OVERHEAD
(finding a group, getting there).
- The monsters: every hostile creature QuestieDB places in the dungeon (its
  level range, health and elite rank), each kind counted once; the bosses are
  the dungeon's boss roster (tools/data/dungeons/encounters.json), the rest is
  trash. XP per kill by the classic formula for your level against its level
  (more for higher monsters, less down to nothing for grey ones), doubled for
  elites. Forever's new dungeons have no creatures in QuestieDB: their monsters
  count as elites at your level.
- RUN_MINUTES: a full run by a pickup group at the dungeon's level. Calibrated
  on the owner's own runs on WoW: Forever: a dungeon at the Deadmines' level
  takes him 45 minutes to an hour, so the Deadmines, Wailing Caverns,
  Shadowfang Keep and Blackfathom Deeps are 52 minutes (the planning value in
  that range). The others keep their size against those four from the earlier
  table (players' figures from the WoW Classic forums thread "WoW Classic
  Dungeons: how much time should I calculate for X", eu.forums.blizzard.com/
  en/wow/t/82677, and our rounded-up estimates), scaled by the same factor:
  those four averaged 60 minutes there, so every other time is 52/60 of its
  old figure (RUN_SCALE; OLD_RUN_MINUTES keeps the old table). The Scarlet
  Monastery figure is one wing, Dire Maul one wing, Blackrock Spire the lower
  part and Blackrock Depths part of it (BOSS_SHARE: the share of the boss
  roster such a run kills).
- Kills a run: QuestieDB (and AllTheThings) have no spawn counts inside
  dungeons, so the kills are worked out from the run's length and the
  monsters' health instead of a flat guess (it was 2.5 kills a minute).
  Five players each deal the damage the solo model uses: one same-level normal
  monster a minute, downtime included, so a group deals PARTY x the health of
  a normal monster at the dungeon's level (the median health of the
  open-world normal monsters of that level in QuestieDB) a minute. The
  dungeon's level is the average level of its trash. The bosses of one run
  take their health over that; the rest of the run kills trash at their
  average health. So a 52-minute Deadmines run (14 kinds of trash at level
  18.5 on average, 12 of them elites, about 1,130 health against 417 for a
  normal level 18 monster; 8 bosses) is about 13 minutes of bosses and 72
  trash kills, 80 kills, 1.5 a minute (the flat guess said 130); the other
  dungeons come out between 1.4 and 2.9 kills a minute
  (`python3 tools/packs/estimate.py --questiedb PATH --runs` lists them).
  The kill count is the same at any level (an overlevelled group is faster,
  which the model doesn't count). Forever's new dungeons have no creature
  data: they kill the median kills a minute of the others for RUN_MINUTES_OTHER.
- FOREVER_DUNGEON_KILL_XP: Forever gives 60% of Classic Era's dungeon kill XP
  since its 8 November 2026 hotfix (up from 40%; guided.news, "WoW Forever:
  Dungeon Kill XP Climbs to 60% of Classic Era"); the owner confirmed in game
  that dungeon kill XP is cut.
- FOREVER_DUNGEON_QUEST_XP: Forever pays dungeon quests more than Classic
  (QuestieDB's XP table is Classic's): "more than double Classic" even after
  the 1 October cut, e.g. Deviate Hides 1,600 -> 3,100 XP (method.gg, "WoW
  Forever dungeon XP explained"); 1.9, rounded down from that example. It
  applies to every quest with an objective in a dungeon on the route, run or
  side trip; Forever's new dungeons' quests keep their own estimate.
- PARTY, GROUP_BONUS: kill XP is shared by the 5 players, with classic's group
  bonus for five (1.4 times the monster's XP, before the split). Quest XP isn't
  shared.
With these numbers a run of any dungeon in the table, one level above its
trash, gives 35-70% of the XP a minute of killing monsters alone at that level
(the 10 minutes to find a group included; it would be about 60-115% at Classic
Era's full dungeon kill XP), so the routes only send you to a dungeon for
levels where the model says it's faster (routes.FastTravel: today nowhere) or
where the route is about dungeons (the dungeon leveling, group and healer
routes).

Usage: python3 tools/packs/estimate.py --questiedb PATH  (compares every route file)
       python3 tools/packs/estimate.py --questiedb PATH --runs  (the dungeon table)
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
OLD_RUN_MINUTES = {
    "Ragefire Chasm": 30, "Wailing Caverns": 75, "The Deadmines": 60, "Shadowfang Keep": 45,
    "Blackfathom Deeps": 60, "The Stockade": 60, "Gnomeregan": 90,            # forum thread
    "Scarlet Monastery": 45,                                                  # one wing; thread: 15-30
    "Zul'Farrak": 60, "Razorfen Kraul": 75, "Razorfen Downs": 75, "Uldaman": 90, "Maraudon": 90,
    "The Temple of Atal'Hakkar": 120, "Blackrock Depths": 120, "Dire Maul": 60,
    "Blackrock Spire": 90,                                                    # our estimates
}
OWNER_RUN = 52                  # the owner's Deadmines-level runs: 45-60 minutes
OWNER_DUNGEONS = ("The Deadmines", "Wailing Caverns", "Shadowfang Keep", "Blackfathom Deeps")
RUN_SCALE = OWNER_RUN / (sum(OLD_RUN_MINUTES[d] for d in OWNER_DUNGEONS) / len(OWNER_DUNGEONS))
RUN_MINUTES = {d: OWNER_RUN if d in OWNER_DUNGEONS else round(m * RUN_SCALE)
               for d, m in OLD_RUN_MINUTES.items()}
RUN_MINUTES_OTHER = OWNER_RUN   # a dungeon not in the table (Forever's new ones)
BOSS_SHARE = {"Scarlet Monastery": 1 / 4, "Dire Maul": 1 / 3,          # one wing of four, of three
              "Blackrock Spire": 1 / 2, "Blackrock Depths": 1 / 2}     # the lower spire; part of it
FOREVER_DUNGEON_KILL_XP = 0.6
FOREVER_DUNGEON_QUEST_XP = 1.9
PARTY = 5
GROUP_BONUS = 1.4               # classic: a full group's kills give 1.4 times the XP, split five ways
RUN_RADIUS = 10.0               # map units: steps this close to the way in are still at the dungeon
ENCOUNTERS = HERE.parent / "data" / "dungeons" / "encounters.json"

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


_MOBS, _NORMAL_HP, _BOSS_IDS = {}, {}, {}


def normal_health(db, level):
    """Median health of QuestieDB's open-world normal (not elite) hostile monsters of this level."""
    if not _NORMAL_HP:
        inside = set(db.dungeon_area)
        by = {}
        for nid, n in db.npcs.items():
            lo, hi = n.get("minLevel") or 0, n.get("maxLevel") or 0
            h1, h2 = n.get("minLevelHealth"), n.get("maxLevelHealth")
            if not lo or not h1 or not h2 or n.get("rank") or n.get("friendlyToFaction") or n.get("npcFlags"):
                continue
            areas = db.spawn_areas("npc", nid)
            if not areas or areas & inside:
                continue
            by.setdefault(lo, []).append(h1)
            if hi != lo:
                by.setdefault(hi, []).append(h2)
        for lvl in range(1, 61):
            v = sorted(by.get(lvl, []))
            if v:
                _NORMAL_HP[lvl] = v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2
    lvl = min(60, max(1, round(level)))
    while lvl not in _NORMAL_HP and lvl < 60:
        lvl += 1
    return _NORMAL_HP.get(lvl, 4000)


def boss_ids(name):
    """NPC ids of the dungeon's boss roster (encounters.json)."""
    if not _BOSS_IDS:
        guides = json.loads(ENCOUNTERS.read_text(encoding="utf-8")).get("guides", {}) if ENCOUNTERS.exists() else {}
        for gid, g in guides.items():
            _BOSS_IDS[gid] = {b["npcId"] for b in g.get("bosses", []) if b.get("npcId")}
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return _BOSS_IDS.get("pack_dc_dungeon_" + slug, set())


def dungeon_mobs(db, name):
    """(trash, bosses) for the dungeon: [(level, XP multiplier, health)] for each hostile
    creature QuestieDB places in it, bosses being the ones on its boss roster."""
    if name not in _MOBS:
        areas = set()
        for area, (dname, alts, _, _) in db.dungeons.items():
            if dname == name:
                areas |= {area, *alts}
        bosses = boss_ids(name)
        trash, boss = [], []
        for nid, n in sorted(db.npcs.items()) if areas else ():
            lo = n.get("minLevel") or 0
            if lo <= 5 or n.get("friendlyToFaction") or n.get("npcFlags") or not db.spawn_areas("npc", nid) & areas:
                continue
            hi = n.get("maxLevel") or lo
            hp = ((n.get("minLevelHealth") or 0) + (n.get("maxLevelHealth") or n.get("minLevelHealth") or 0)) / 2
            mob = ((lo + hi) / 2, 2 if n.get("rank") in (1, 2, 3) else 1, hp)
            (boss if nid in bosses else trash).append(mob)
        _MOBS[name] = (trash, boss)
    return _MOBS[name]


def run_minutes(name):
    """Minutes for one run, with finding the group and getting there."""
    return RUN_MINUTES.get(name, RUN_MINUTES_OTHER) + DUNGEON_OVERHEAD


def run_kills(db, name):
    """(trash kills, bosses killed, the dungeon's level) for one full run, from its length and
    its monsters' health; None for a dungeon with no creature data."""
    trash, boss = dungeon_mobs(db, name)
    trash = [m for m in trash if m[2] > 0] or [m for m in boss if m[2] > 0]
    if not trash:
        return None
    level = sum(m[0] for m in trash) / len(trash)
    dps = PARTY * normal_health(db, level)                  # health the group takes down a minute
    share = BOSS_SHARE.get(name, 1.0)
    boss_minutes = share * sum(m[2] for m in boss) / dps
    trash_minutes = sum(m[2] for m in trash) / len(trash) / dps
    left = max(0.0, RUN_MINUTES.get(name, RUN_MINUTES_OTHER) - boss_minutes)
    return left / trash_minutes, share * len(boss), level


def kills_per_minute(db, name):
    k = run_kills(db, name)
    return (k[0] + k[1]) / RUN_MINUTES.get(name, RUN_MINUTES_OTHER) if k else None


_MEDIAN_KPM = []


def median_kills_per_minute(db):
    if not _MEDIAN_KPM:
        v = sorted(x for x in (kills_per_minute(db, d) for d in RUN_MINUTES) if x)
        _MEDIAN_KPM.append(v[len(v) // 2] if v else 2.0)
    return _MEDIAN_KPM[0]


def run_xp(db, name, level):
    """Kill XP one run gives each of the five players."""
    k = run_kills(db, name) if db is not None else None
    if k is None:
        kpm = median_kills_per_minute(db) if db is not None else 2.0
        xp = RUN_MINUTES.get(name, RUN_MINUTES_OTHER) * kpm * kill_xp(level, level) * 2
    else:
        trash, boss = dungeon_mobs(db, name)
        trash = [m for m in trash if m[2] > 0] or [m for m in boss if m[2] > 0]
        per = sum(kill_xp(level, m[0]) * m[1] for m in trash) / len(trash)
        bosses = BOSS_SHARE.get(name, 1.0) * sum(kill_xp(level, m[0]) * m[1] for m in boss)
        xp = k[0] * per + bosses
    return xp * FOREVER_DUNGEON_KILL_XP * GROUP_BONUS / PARTY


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


def print_runs(db):
    """The dungeon table: run minutes (old -> new), kills worked out, and a run's XP a minute
    against killing monsters alone at the dungeon's level."""
    print("dungeon: minutes (old table), level, trash kills + bosses, kills a minute, "
          "run XP a minute / solo XP a minute at that level")
    for name in RUN_MINUTES:
        k = run_kills(db, name)
        lvl = round(k[2]) if k else 0
        print(f"  {name}: {RUN_MINUTES[name]} ({OLD_RUN_MINUTES[name]}), level {k[2]:.1f}, "
              f"{k[0]:.0f} + {k[1]:.1f}, {kills_per_minute(db, name):.2f}/min, "
              f"{run_rate(db, name, lvl + 1):.0f} / {grind_rate(lvl + 1)} at {lvl + 1}")
    print(f"  (other: {RUN_MINUTES_OTHER} minutes at {median_kills_per_minute(db):.2f} kills a minute)")


def main():
    sys.path.insert(0, str(HERE))
    import questdata as qd
    import verify as vr
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--detail", action="store_true")
    ap.add_argument("--runs", action="store_true", help="list each dungeon's run: minutes, kills, XP a minute")
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    if args.runs:
        print_runs(db)
        return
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
