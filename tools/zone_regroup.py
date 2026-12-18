"""Fewer trips between zones, across the whole route (route_polish.polish runs it first).

The planner follows each guide's zone itinerary and fetches what it needs from
other zones as errands, so a route often goes A, B, A, or drops into B for one
hand-in that could wait until the route goes to B anyway. This pass looks at
every short visit to a zone (up to MAX_VISIT quest steps, along the default
path) and moves the whole visit into another visit to the same zone, in the
same guide or, between guides without route choices, the guides around it,
at the spot where it adds the least walking. A move is kept when it saves
time by the travel model below and the route still works by the same rules
route_polish.Order enforces, checked along the whole default path:

- a quest is accepted before its objectives, and all of its objectives are
  done before it's turned in;
- a quest's prerequisites (QuestieDB, and the step's own `pre`) are turned in
  before it's accepted;
- an accept with minLevel comes after enough turn-ins to reach it, by the time
  model (packs/estimate.py), and isn't moved into a guide whose top level is
  more than 3 under the quest's required level (audit_guides.py's `level`);
- a pickup from an item (`item`) never moves earlier;
- the quest log never holds more than the planner allows (build_route.LOG_LIMIT,
  or the most the route as planned already holds).

Nothing that was already out of order elsewhere counts against a move (the
check compares with the route as planned). Travel: each border crossed
(zone_travel.ZONE_LINKS) costs estimate.ZONE_CHANGE minutes, walking inside a
zone estimate.move_minutes, and XP lost by handing a quest in later (it turns
grey) the minutes it takes to kill monsters for it (estimate.grind_rate).

Only steps every class and race follows move, and only visits made of quest
steps (no travel notes, flight paths, training, hearths or level-up stops), so
those stay where the planner put them.
"""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "packs"))
import estimate  # noqa: E402
import zone_travel as zt  # noqa: E402

MOVABLE = {"ACCEPT", "COMPLETE", "TURNIN"}
MAX_VISIT = 6           # quest steps in a visit that can move as a whole
GUIDE_REACH = 1         # how many guides away (main chain, no route choices) a visit can move
MIN_SAVING = 1.0        # minutes a move has to save
MAX_MOVES = 400
LEVEL_OVER = 3          # audit_guides.LEVEL_OVER


# -- paths ---------------------------------------------------------------------
def defaults_of(meta):
    return {c["options"][0]["id"] for c in meta.get("choices") or [] if c.get("options")}


def on_default(meta, s):
    return not s.get("rep") and s.get("choice") in (None, *defaults_of(meta))


def universal(s):
    return not s.get("class") and not s.get("race")


def movable(s):
    return (s.get("action") in MOVABLE and universal(s) and not s.get("rep") and s.get("x") is not None
            and s.get("zoneMapId") and not s.get("_ownerPlaced"))


def chains(parts):
    """Guide indexes in play order: the main chain (nextGuideId from the first guide
    nobody points to), then each guide off it (a branch) on its own."""
    by_id = {m["id"]: i for i, (m, _) in enumerate(parts)}
    pointed = {m.get("nextGuideId") for m, _ in parts}
    start = next((i for i, (m, _) in enumerate(parts) if m["id"] not in pointed), 0)
    main, seen, i = [], set(), start
    while i is not None and i not in seen and parts:
        seen.add(i)
        main.append(i)
        i = by_id.get(parts[i][0].get("nextGuideId"))
    return [main] + [[i] for i in range(len(parts)) if i not in seen]


# -- the order rules -----------------------------------------------------------
class Checker:
    """Order problems and XP along one path (a list of steps, every class)."""

    def __init__(self, db, start_level=12, start_xp=0.0, cls="WARRIOR", log_limit=None):
        self.db, self.start_level, self.start_xp, self.cls = db, start_level, start_xp, cls
        self.log_limit = estimate.br.LOG_LIMIT if log_limit is None else log_limit
        self.peak = 0                   # the most quests held at once in the last run
        self._xp = {}
        self._pre = {}

    def quest_xp(self, q, level):
        k = (q, level)
        if k not in self._xp:
            self._xp[k] = estimate.quest_xp(self.db, q, level)
        return self._xp[k]

    def pres(self, s):
        q = s.get("questId")
        if q not in self._pre:
            qd = self.db.quest(q) or {}
            self._pre[q] = tuple((qd.get("preQuestSingle") or []) + (qd.get("preQuestGroup") or []))
        return self._pre[q] + tuple(p for p in (s.get("pre") or ()) if isinstance(p, int))

    def run(self, seq):
        """(problems, quest XP gained, level before each step)."""
        first_accept, first_turnin, last_complete = {}, {}, {}
        for p, s in enumerate(seq):
            q, a = s.get("questId"), s.get("action")
            if not q:
                continue
            if a == "ACCEPT":
                first_accept.setdefault(q, p)
            elif a == "TURNIN":
                first_turnin.setdefault(q, p)
            elif a == "COMPLETE":
                last_complete[q] = p
        bad = set()
        level, xp, gained = self.start_level, self.start_xp, 0.0
        levels, held, self.peak = [], set(), 0
        for p, s in enumerate(seq):
            levels.append(level)
            q, a = s.get("questId"), s.get("action")
            mine = estimate.applies(s, cls=self.cls)
            if q and a in ("COMPLETE", "TURNIN") and first_accept.get(q, -1) > p:
                bad.add(("accept", q))
            if q and a == "COMPLETE" and first_turnin.get(q, 1 << 30) < p:
                bad.add(("after", q))
            if q and a == "ACCEPT":
                for pre in self.pres(s):
                    if first_turnin.get(pre, -1) > p:
                        bad.add(("pre", q, pre))
                if mine and (s.get("minLevel") or 0) > level:
                    bad.add(("level", q))
            if not mine:
                continue
            if q and a == "ACCEPT":
                held.add(q)
                self.peak = max(self.peak, len(held))
                if len(held) > self.log_limit:
                    bad.add(("log",))
            if a == "TURNIN" and q:
                held.discard(q)
                got = self.quest_xp(q, level)
                gained += got
                xp += got
            elif a == "GRIND":
                target = min(int(s.get("level") or level), 60)
                while level < target:
                    xp = max(xp, estimate.br.XP_TO_NEXT[level])
                    xp -= estimate.br.XP_TO_NEXT[level]
                    level += 1
            while level < 60 and xp >= estimate.br.XP_TO_NEXT[level]:
                xp -= estimate.br.XP_TO_NEXT[level]
                level += 1
        return bad, gained, levels


# -- travel cost ---------------------------------------------------------------
def point(s):
    return (s["zoneMapId"], s["x"], s["y"]) if s.get("x") is not None else None


def leg(a, b, level):
    """Minutes from step a to step b (either may be None: nothing)."""
    if a is None or b is None:
        return 0.0
    if a["zoneMapId"] != b["zoneMapId"]:
        return zt.hops(a["zoneMapId"], b["zoneMapId"]) * estimate.ZONE_CHANGE
    pa, pb = point(a), point(b)
    if pa is None or pb is None:
        return 0.0
    return estimate.move_minutes(pa, pb, level)


def visits(path):
    """Runs of the same zone along path (a list of steps): [(start, end)], end exclusive."""
    out, i = [], 0
    while i < len(path):
        j = i + 1
        while j < len(path) and path[j]["zoneMapId"] == path[i]["zoneMapId"]:
            j += 1
        out.append((i, j))
        i = j
    return out


# -- the pass ------------------------------------------------------------------
class Route:
    """One chain of guides as a flat list of [guide index, step] entries."""

    def __init__(self, parts, chain):
        self.parts, self.chain = parts, chain
        self.flat = [[gi, s] for gi in chain for s in parts[gi][1]]

    def default(self):
        """Positions in flat on the default path (every class)."""
        return [k for k, (gi, s) in enumerate(self.flat) if on_default(self.parts[gi][0], s)]

    def apply(self, src, dst_after, gi_new):
        """Move the flat entries at positions src (sorted) to just after position dst_after."""
        moving = [self.flat[k] for k in src]
        anchor = self.flat[dst_after]
        gone = set(src)
        keep = [e for k, e in enumerate(self.flat) if k not in gone]
        at = next(k for k, e in enumerate(keep) if e is anchor) + 1
        for e in moving:
            e[0] = gi_new
        self.flat = keep[:at] + moving + keep[at:]

    def steps_of(self, gi):
        return [s for g, s in self.flat if g == gi]


def regroup_chain(db, parts, chain, start_level, cls="WARRIOR", log=None):
    route = Route(parts, chain)
    pos_in_chain = {gi: n for n, gi in enumerate(chain)}
    no_choice = {gi for gi in chain if not parts[gi][0].get("choices")}
    checker = Checker(db, start_level=start_level, cls=cls)
    seq = [route.flat[k][1] for k in route.default()]
    checker.run(seq)
    checker.log_limit = max(checker.log_limit, checker.peak)
    base_bad, _, _ = checker.run(seq)
    saved, moves = 0.0, 0
    tried = set()                       # (first step id, target anchor id) already refused
    while moves < MAX_MOVES:
        dflt = route.default()
        seq = [route.flat[k][1] for k in dflt]
        _, xp_now, levels = checker.run(seq)
        # The every-class default path, as positions into dflt.
        upos = [n for n, k in enumerate(dflt) if universal(route.flat[k][1]) and route.flat[k][1].get("zoneMapId")]
        path = [seq[n] for n in upos]
        gis = [route.flat[dflt[n]][0] for n in upos]
        vs = visits(path)
        by_zone = {}
        for vi, (a, b) in enumerate(vs):
            by_zone.setdefault(path[a]["zoneMapId"], []).append(vi)
        cands = []
        for vi, (a, b) in enumerate(vs):
            if vi == 0 or vi == len(vs) - 1 or b - a > MAX_VISIT:
                continue
            block = path[a:b]
            if not all(movable(s) for s in block):
                continue
            src_gis = set(gis[a:b])
            if len(src_gis) != 1:
                continue
            sg = gis[a]
            lvl = levels[upos[a]]
            prev, nxt = path[a - 1], path[b]
            inner = sum(leg(block[k], block[k + 1], lvl) for k in range(len(block) - 1))
            removed = leg(prev, block[0], lvl) + inner + leg(block[-1], nxt, lvl) - leg(prev, nxt, lvl)
            for wi in by_zone[path[a]["zoneMapId"]]:
                if wi == vi:
                    continue
                wa, wb = vs[wi]
                for t in range(wa - 1, wb):          # insert between path[t] and path[t + 1]
                    if t < 0 or t + 1 >= len(path) or a - 1 <= t < b:
                        continue
                    # The guide the block lands in: that of the step it goes next to in zone B.
                    tg = gis[t] if t >= wa else gis[t + 1]
                    if tg != sg and not (sg in no_choice and tg in no_choice
                                         and abs(pos_in_chain[tg] - pos_in_chain[sg]) <= GUIDE_REACH):
                        continue
                    # Optional steps (a dungeon's quest, a side errand) stay in the guide
                    # that picks the quest up: carried into the next guide, someone who
                    # skipped the pickup is left with its objectives there.
                    if tg != sg and any(s.get("optional") for s in block):
                        continue
                    tl = levels[upos[t]]
                    added = (leg(path[t], block[0], tl) + inner + leg(block[-1], path[t + 1], tl)
                             - leg(path[t], path[t + 1], tl))
                    gain = removed - added
                    if gain >= MIN_SAVING:
                        cands.append((gain, vi, t, tg))
        cands.sort(key=lambda c: -c[0])
        done = False
        for gain, vi, t, tg in cands:
            a, b = vs[vi]
            key = (id(path[a]), id(path[t]))
            if key in tried:
                continue
            tried.add(key)
            block = path[a:b]
            later = t >= b
            if not later and any(s.get("action") == "ACCEPT" and s.get("item") for s in block):
                continue
            meta = parts[tg][0]
            if tg != gis[a] and meta.get("maxLevel") and any(
                    s.get("action") == "ACCEPT" and ((db.quest(s["questId"]) or {}).get("requiredLevel") or 0)
                    > meta["maxLevel"] + LEVEL_OVER for s in block):
                continue
            # The new default path, to check it.
            flat_src = [dflt[upos[n]] for n in range(a, b)]
            ids = {id(s) for s in block}
            new_seq = [s for s in seq if id(s) not in ids]
            at = next(k for k, s in enumerate(new_seq) if s is path[t]) + 1
            new_seq = new_seq[:at] + block + new_seq[at:]
            bad, xp_new, _ = checker.run(new_seq)
            if not bad <= base_bad:
                continue
            lost = max(0.0, xp_now - xp_new) / estimate.grind_rate(levels[upos[a]])
            if gain - lost < MIN_SAVING:
                continue
            route.apply(flat_src, dflt[upos[t]], tg)
            if log is not None:
                log.append((parts[gis[a]][0]["id"], parts[tg][0]["id"], path[a]["zoneMapId"],
                            [f"{s['action']} {s.get('questId')}" for s in block], round(gain - lost, 1)))
            saved += gain - lost
            moves += 1
            done = True
            break
        if not done:
            break
    return {gi: route.steps_of(gi) for gi in chain}, saved, moves


def regroup(db, parts, start_level=12, log=None):
    """parts: [(guide, steps)] for one faction, in route order. Returns (new parts,
    minutes saved by the model, visits moved)."""
    parts = [(m, list(steps)) for m, steps in parts]
    total, moves = 0.0, 0
    for n, chain in enumerate(chains(parts)):
        level = start_level if n == 0 else int(parts[chain[0]][0].get("minLevel") or start_level)
        new, saved, k = regroup_chain(db, parts, chain, level, log=log)
        for gi, steps in new.items():
            parts[gi] = (parts[gi][0], steps)
        total += saved
        moves += k
    return parts, total, moves
