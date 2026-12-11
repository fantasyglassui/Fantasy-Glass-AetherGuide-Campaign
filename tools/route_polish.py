"""Fewer trips between zones, then shorter walks inside each zone visit, after the route is planned.

First zone_regroup.regroup moves short visits to a zone into another visit to
the same zone (see zone_regroup.py), then this file's own pass shortens the
walks inside each visit.

The planner (build_route.py) goes to the nearest useful thing next, which is
quick to plan but leaves zig-zags: it walks past a giver to reach something
slightly nearer, then comes back. This pass takes each run of quest steps in
one zone (one visit) and moves steps, alone or in short blocks, to where they
make the walk shorter, as long as everything still happens in an order that
works:

- a quest is accepted before its objectives, and all of its objectives are
  done before it's turned in (not just one of them);
- a quest's prerequisites (QuestieDB, and the step's own `pre` for Forever's
  new zones) are turned in before it's accepted;
- an accept that needs a level (minLevel) still comes after enough turn-ins
  to reach it, by the time model (packs/estimate.py).

Only steps everyone follows move (not class or race steps, which stay where
they were fitted in), and the first and last step of a visit stay put, so the
way in and out of the zone doesn't change. Steps of different route choices,
reputation sections, level-up stops, training, flights and hearths end a run.
"""
import math
import os
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "packs"))
import estimate  # noqa: E402
import zone_regroup  # noqa: E402
import objective_group  # noqa: E402

MOVABLE = {"ACCEPT", "COMPLETE", "TURNIN"}
MAX_BLOCK = 3
MAX_ROUNDS = 40


def point(s):
    return (s.get("zoneMapId"), s.get("x"), s.get("y"))


def d(a, b):
    if a is None or b is None or a[0] != b[0]:
        return 0.0
    return math.hypot(a[1] - b[1], a[2] - b[2])


def movable(s):
    return (s["action"] in MOVABLE and not s.get("class") and not s.get("race") and not s.get("rep")
            and s.get("x") is not None)


def runs(steps):
    """(start, end) index ranges (end exclusive) of movable steps in one zone and one choice."""
    out, i = [], 0
    while i < len(steps):
        if not movable(steps[i]):
            i += 1
            continue
        j = i + 1
        while (j < len(steps) and movable(steps[j]) and steps[j]["zoneMapId"] == steps[i]["zoneMapId"]
               and steps[j].get("choice") == steps[i].get("choice")
               and steps[j].get("optional") == steps[i].get("optional")):
            j += 1
        if j - i >= 4:
            out.append((i, j))
        i = j
    return out


class Order:
    """Checks a run's order: quest stages and prerequisites, and levels."""

    def __init__(self, db, run, level, xp):
        self.db, self.level, self.xp = db, level, xp
        self.in_run = {}
        self.completes = {}             # questId -> objective steps for it in this run
        for s in run:
            q = s.get("questId")
            if q:
                self.in_run.setdefault(q, set()).add(s["action"])
                if s["action"] == "COMPLETE":
                    self.completes[q] = self.completes.get(q, 0) + 1

    def ok(self, seq):
        stage = {}                      # questId -> furthest stage seen in this run
        done = {}                       # questId -> objective steps done so far
        turned = set()
        level, xp = self.level, self.xp
        for s in seq:
            q, a = s.get("questId"), s["action"]
            have = self.in_run.get(q, set())
            if a == "ACCEPT":
                if (s.get("minLevel") or 0) > level:
                    return False
                qd = self.db.quest(q) or {}
                pres = (qd.get("preQuestSingle") or []) + (qd.get("preQuestGroup") or []) + list(s.get("pre") or [])
                for pre in pres:
                    if pre in self.in_run and "TURNIN" in self.in_run[pre] and pre not in turned:
                        return False
                stage[q] = max(stage.get(q, 0), 1)
            elif a == "COMPLETE":
                if "ACCEPT" in have and stage.get(q, 0) < 1:
                    return False
                if q in turned:
                    return False
                done[q] = done.get(q, 0) + 1
                stage[q] = max(stage.get(q, 0), 2)
            elif a == "TURNIN":
                if "ACCEPT" in have and stage.get(q, 0) < 1:
                    return False
                # Every objective step for it first, not just one of them.
                if done.get(q, 0) < self.completes.get(q, 0):
                    return False
                turned.add(q)
                xp += estimate.quest_xp(self.db, q, level)
                while level < 60 and xp >= estimate.br.XP_TO_NEXT[level]:
                    xp -= estimate.br.XP_TO_NEXT[level]
                    level += 1
        return True


def length(seq, before, after):
    total, prev = 0.0, before
    for s in seq:
        p = point(s)
        total += d(prev, p)
        prev = p
    return total + d(prev, after)


def improve(seq, before, after, order):
    """Or-opt: move blocks of 1-3 steps (not the first or last) to a better place."""
    best = length(seq, before, after)
    for _ in range(MAX_ROUNDS):
        better = False
        n = len(seq)
        for size in range(1, MAX_BLOCK + 1):
            i = 1
            while i + size <= n - 1:
                block, rest = seq[i:i + size], seq[:i] + seq[i + size:]
                for j in range(1, len(rest)):
                    if j == i:
                        continue
                    cand = rest[:j] + block + rest[j:]
                    cl = length(cand, before, after)
                    if cl < best - 0.05 and order.ok(cand):
                        seq, best, better = cand, cl, True
                        break
                i += 1
        if not better:
            break
    return seq


def polish(db, parts, start_level=12, regroup=True, group=True):
    """parts: [(guide, steps)] for one faction, in route order. Returns new parts, and
    the map units of walking saved. Short visits to a zone move into another visit
    to it first (zone_regroup.py; regroup=False leaves them). The model character's
    level is followed along the default path, so a run is checked at the level it
    starts at. Last, objective steps a few map units apart but split by a walk away
    go next to each other where that shortens the walk (objective_group.py;
    group=False leaves them)."""
    if regroup:
        parts, _, _ = zone_regroup.regroup(db, parts, start_level)
    clock = estimate.Clock(db, level=start_level)
    saved, out = 0.0, []
    for g, steps in parts:
        steps = list(steps)
        defaults = {c["options"][0]["id"] for c in g.get("choices") or [] if c["options"]}

        def on_path(s):
            return not s.get("rep") and s.get("choice") in (None, *defaults) and estimate.applies(s)

        starts = dict(runs(steps))
        i = 0
        while i < len(steps):
            if i in starts:
                a, b = i, starts[i]
                run = steps[a:b]
                zone = run[0]["zoneMapId"]
                before = point(steps[a - 1]) if a > 0 else None
                after = point(steps[b]) if b < len(steps) else None
                before = before if before and before[0] == zone else None
                after = after if after and after[0] == zone else None
                # Runs off the default path start from roughly the same level.
                order = Order(db, run, clock.level, clock.xp)
                if order.ok(run):
                    new = improve(run, before, after, order)
                    saved += length(run, before, after) - length(new, before, after)
                    steps[a:b] = new
                for s in steps[a:b]:
                    if on_path(s):
                        clock.step(s)
                i = b
                continue
            if on_path(steps[i]):
                clock.step(steps[i])
            i += 1
        out.append((g, steps))
    if group:
        log = []
        out, _, _ = objective_group.group(db, out, start_level, log=log)
        if os.environ.get("AG_GROUP_LOG"):
            for line in log:
                print("  objective_group:", *line, file=sys.stderr)
    return out, saved
