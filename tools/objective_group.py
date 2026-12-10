"""Nearby objectives done together (route_polish.polish runs it last).

audit_guides.py reports a "split" hint: two objective steps a few map units
apart (SPLIT_NEAR), for quests you hold at both, with a long walk away
(SPLIT_AWAY) in between, so you come back to a spot you already stood on. For
each such pair, along each path through a guide (the default one and each
route choice), this pass tries moving the later objective step, alone or with
the one or two steps after it, next to the earlier one; or the earlier one,
with the one or two steps before it, next to the later one. A move is kept
when the walk along every path through the guide that has the moved steps gets
no longer and their total gets shorter (zone_regroup.leg: border crossings
and walking minutes), and the whole chain of guides still keeps the order
rules zone_regroup.Checker enforces:

- a quest is accepted before its objectives (so an objective only moves to
  where the quest is already held), and all of its objectives are done before
  it's turned in;
- a quest's prerequisites are turned in before it's accepted;
- an accept with minLevel comes after enough turn-ins to reach it, by the
  time model (packs/estimate.py);
- the quest log never holds more than build_route.LOG_LIMIT (20), or the most
  the route as planned already holds;
- a pickup from an item never moves earlier.

Only quest steps every class and race follows move (zone_regroup.movable): class,
race, reputation, travel, flight, training and level-up steps stay put, and
steps never leave their guide.
"""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "packs"))
import zone_regroup as zr  # noqa: E402

SPLIT_NEAR, SPLIT_AWAY, SPLIT_WINDOW = 4.0, 25.0, 25    # audit_guides.py
MAX_BLOCK = 3           # steps that move together
NEAR_SLOTS = 3          # places next to the other step a block may land
MIN_SAVING = 0.05       # minutes
MAX_MOVES = 200
SAME_PATH = ("choice", "class", "race", "rep")


def pt(s):
    return (s.get("zoneMapId"), s.get("x"), s.get("y"))


def dist(a, b):
    if a[0] != b[0] or a[1] is None or b[1] is None:
        return 1e9
    return math.hypot(a[1] - b[1], a[2] - b[2])


def same_path(a, b):
    return all(str(a.get(k)) == str(b.get(k)) for k in SAME_PATH)


def splits(steps, held_only=True):
    """(i, j) pairs in steps, as audit_guides.py finds them: COMPLETE at i, COMPLETE
    of another quest at j, under SPLIT_NEAR apart, with a step over SPLIT_AWAY from i
    in between (within SPLIT_WINDOW steps). held_only: only a quest picked up before
    i in steps (the audit's rule, which reads a guide's steps as listed, every path
    at once); the pass looks at one path and leaves the pickup to the order check,
    so a quest picked up just after i can still be done there."""
    out, held = [], set()
    for i, s in enumerate(steps):
        if s.get("action") == "ACCEPT":
            held.add(s.get("questId"))
        if s.get("action") != "COMPLETE" or s.get("x") is None:
            continue
        away = False
        for j in range(i + 1, min(len(steps), i + SPLIT_WINDOW)):
            t = steps[j]
            if not same_path(t, s):
                continue
            if dist(pt(t), pt(s)) > SPLIT_AWAY:
                away = True
            elif away and t.get("action") == "COMPLETE" and (t.get("questId") in held or not held_only) \
                    and t.get("questId") != s.get("questId") and dist(pt(t), pt(s)) < SPLIT_NEAR:
                out.append((i, j))
                break
    return out


def options(meta):
    """Each path through a guide, as the set of route-choice options it takes: the
    default, then each other option with the rest at their defaults."""
    dflt = zr.defaults_of(meta)
    out = [frozenset(dflt)]
    for c in meta.get("choices") or []:
        first = c["options"][0]["id"] if c.get("options") else None
        for o in (c.get("options") or [])[1:]:
            out.append(frozenset((dflt - {first}) | {o["id"]}))
    return out


def on_path(s, active):
    return not s.get("rep") and s.get("choice") in (None, *active)


def walk(steps, level):
    """Minutes along steps (every class), by zone_regroup.leg."""
    path = [s for s in steps if zr.universal(s) and s.get("zoneMapId")]
    return sum(zr.leg(path[k], path[k + 1], level) for k in range(len(path) - 1))


def carry(steps, lo, hi, quests):
    """The hand-ins and other objective steps for quests among steps[lo:hi]: they
    have to move along when a block for those quests moves later, past them."""
    return [s for s in steps[lo:hi]
            if s.get("questId") in quests and s.get("action") in ("COMPLETE", "TURNIN")]


def candidates(steps, i, j):
    """(block, anchor, before) moves for a split pair (i, j) in steps (one path): the
    block of steps goes right after anchor (or right before it, if before). Moving
    the earlier objective later takes its quest's hand-in along if it would pass it
    (only one in the same zone: a block never leaves its zone); nothing moves earlier
    than its quest's pickup (the order check sees to that)."""
    out = []
    for k in range(1, MAX_BLOCK + 1):
        # The later objective (and what follows it) next to the earlier one.
        block = steps[j:j + k]
        if len(block) == k and all(zr.movable(s) for s in block) \
                and all(s["zoneMapId"] == steps[j]["zoneMapId"] for s in block):
            for o in range(0, NEAR_SLOTS):
                if i + o < j:
                    out.append((block, steps[i + o], False))
            out.append((block, steps[i], True))
        # The earlier objective (and what leads up to it) next to the later one.
        block = steps[i - k + 1:i + 1] if i - k + 1 >= 0 else []
        if len(block) == k and all(zr.movable(s) for s in block) \
                and all(s["zoneMapId"] == steps[i]["zoneMapId"] for s in block):
            quests = {s.get("questId") for s in block if s.get("action") != "TURNIN"}
            for p, before in [(j, True)] + [(j + o, False) for o in range(0, NEAR_SLOTS - 1)]:
                if p >= len(steps):
                    continue
                more = carry(steps, i + 1, p + (0 if before else 1), quests)
                if any(m is steps[p] for m in more) or not all(
                        zr.movable(s) and s["zoneMapId"] == steps[p]["zoneMapId"] for s in more):
                    continue
                out.append((block + more, steps[p], before))
    return out


class Pass:
    def __init__(self, db, parts, chain, start_level, cls="WARRIOR"):
        self.db, self.parts, self.chain = db, parts, chain
        self.flat = [[gi, s] for gi in chain for s in parts[gi][1]]
        self.checker = zr.Checker(db, start_level=start_level, cls=cls)
        self.paths = {gi: options(parts[gi][0]) for gi in chain}
        self.base = {}
        peak = 0
        for gi in chain:
            for act in self.paths[gi]:
                self.checker.run(self.seq(self.flat, gi, act))
                peak = max(peak, self.checker.peak)
        self.checker.log_limit = max(self.checker.log_limit, peak)
        for gi in chain:
            for act in self.paths[gi]:
                self.base[(gi, act)] = self.checker.run(self.seq(self.flat, gi, act))[0]

    def seq(self, flat, gi, act):
        """The whole chain along path act through guide gi (default elsewhere)."""
        return [s for g, s in flat
                if on_path(s, act if g == gi else zr.defaults_of(self.parts[g][0]))]

    def guide_path(self, flat, gi, act):
        return [s for g, s in flat if g == gi and on_path(s, act)]

    def walked(self, flat, gi, act):
        """The guide's path with the step before it and the step after it in the
        chain, so a move at either end counts the way in and out."""
        seq = self.seq(flat, gi, act)
        mine = {id(s) for g, s in flat if g == gi}
        at = [k for k, s in enumerate(seq) if id(s) in mine]
        return seq[max(0, at[0] - 1):at[-1] + 2] if at else []

    @staticmethod
    def moved(flat, block, anchor, before):
        ids = {id(s) for s in block}
        keep = [e for e in flat if id(e[1]) not in ids]
        moving = [e for e in flat if id(e[1]) in ids]
        at = next(k for k, e in enumerate(keep) if e[1] is anchor) + (0 if before else 1)
        return keep[:at] + moving + keep[at:]

    def try_move(self, gi, block, anchor, before, level):
        if any(s["zoneMapId"] != anchor.get("zoneMapId") for s in block):
            return None
        old_pos = {id(e[1]): k for k, e in enumerate(self.flat)}
        new = self.moved(self.flat, block, anchor, before)
        new_pos = {id(e[1]): k for k, e in enumerate(new)}
        if any(s.get("action") == "ACCEPT" and s.get("item") and new_pos[id(s)] < old_pos[id(s)]
               for s in block):
            return None
        ids = {id(s) for s in block}
        gain = 0.0
        for act in self.paths[gi]:
            old = self.guide_path(self.flat, gi, act)
            if not any(id(s) in ids for s in old):
                continue
            delta = walk(self.walked(self.flat, gi, act), level) - walk(self.walked(new, gi, act), level)
            if delta < -1e-9:
                return None
            gain += delta
        if gain < MIN_SAVING:
            return None
        for act in self.paths[gi]:
            if not any(id(s) in ids for s in self.guide_path(self.flat, gi, act)):
                continue
            bad, _, _ = self.checker.run(self.seq(new, gi, act))
            if not bad <= self.base[(gi, act)]:
                return None
        return new, gain

    def run(self, log=None):
        saved, moves, tried = 0.0, 0, set()
        while moves < MAX_MOVES:
            done = False
            for gi in self.chain:
                dflt_seq = self.seq(self.flat, gi, self.paths[gi][0])
                mine = {id(s) for g, s in self.flat if g == gi}
                _, _, levels = self.checker.run(dflt_seq)
                level = next((levels[k] for k, s in enumerate(dflt_seq) if id(s) in mine), 12)
                for act in self.paths[gi]:
                    steps = self.guide_path(self.flat, gi, act)
                    for i, j in splits(steps, held_only=False):
                        key = (id(steps[i]), id(steps[j]))
                        if key in tried:
                            continue
                        tried.add(key)
                        best = None
                        for block, anchor, before in candidates(steps, i, j):
                            got = self.try_move(gi, block, anchor, before, level)
                            if got and (best is None or got[1] > best[1]):
                                best = (got[0], got[1], block)
                        if best:
                            self.flat = best[0]
                            saved += best[1]
                            moves += 1
                            done = True
                            if log is not None:
                                log.append((self.parts[gi][0]["id"],
                                            [f"{s['action']} {s.get('questId')}" for s in best[2]],
                                            round(best[1], 2)))
                            break
                    if done:
                        break
                if done:
                    break
            if not done:
                break
        return {gi: [s for g, s in self.flat if g == gi] for gi in self.chain}, saved, moves


def group(db, parts, start_level=12, log=None):
    """parts: [(guide, steps)] for one faction, in route order. Returns (new parts,
    walking minutes saved by the model, moves made)."""
    parts = [(m, list(steps)) for m, steps in parts]
    total, moves = 0.0, 0
    for n, chain in enumerate(zr.chains(parts)):
        level = start_level if n == 0 else int(parts[chain[0]][0].get("minLevel") or start_level)
        new, saved, k = Pass(db, parts, chain, level).run(log)
        for gi, steps in new.items():
            parts[gi] = (parts[gi][0], steps)
        total += saved
        moves += k
    return parts, total, moves


def count(parts):
    """Split pairs as audit_guides.py counts them (each guide's steps as listed)."""
    return sum(len(splits(steps)) for _, steps in parts)
