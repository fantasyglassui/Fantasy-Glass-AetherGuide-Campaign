"""No-grind route (12-60): quests only, with no level-up stops, for players who
would rather take a little longer than stop to kill monsters for XP. Rules are in
tools/README.md ("No-grind route rules").

The campaign's zones and order (routes.Variant), planned with a careful XP model,
so a player who levels a little slower than the campaign assumes still never runs
out of quests:

1. Dungeon and group quests stay on the route as optional steps, but count for no
   XP (a solo player may skip them all); kills on the way count 1.5 times the
   quest's XP, not twice (NOGRIND_KILL_FACTOR).
2. No level-up stops: a part doesn't end with "reach level N", and the next part
   starts at the level the character really has, not the level the part is for.
3. Where the planner would have to stop for levels (nothing left to do in the
   part's zones at the character's level), it adds the zone with the most quest XP
   at that level (a zone the part doesn't visit yet, safe for the faction, the same
   continent first) to the part, and plans the part again; up to MAX_FILLERS times.

    python3 tools/packs/nogrind.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes NoGrind_Alliance.lua and NoGrind_Horde.lua in AetherGuide_Campaign_Nogrind/ (tools/layout.py).
"""
import sys

import routes as rt
from routes import br, gen
import common as C

MAX_FILLERS = 10
# Quests a filler zone is picked for: this many levels around the character (quests up to
# five levels under you still give full XP).
FILLER_BELOW, FILLER_ABOVE = 5, 4


def zone_xp(db, faction, area, level, done):
    """Quest XP a character of `level` could pick up in `area`: quests started by a
    friendly NPC there, for every race of the faction, near the level."""
    total = 0
    for qid, q in db.quests.items():
        if qid in done or not db.faction_ok(qid, faction):
            continue
        if q["requiredClasses"] or q["requiredSkill"] or q["requiredRaces"] or (q["specialFlags"] or 0) & 1:
            continue
        if (q["zoneOrSort"] or 0) in br.HOLIDAY_SORTS | br.EVENT_SORTS or q["name"] in br.NOT_LEVELING:
            continue
        ql, rl = q["questLevel"] or 0, q["requiredLevel"] or 0
        if rl > level or not level - FILLER_BELOW <= ql <= level + FILLER_ABOVE:
            continue
        if not any(area in db.spawn_areas(k, e) and db.friendly(k, e, faction) for k, e in db.starters(qid)):
            continue
        base = db.xp.get(qid) or [0, 0]
        total += base[1] if isinstance(base, list) and len(base) > 1 else 0
    return total


class NoGrindPlanner(br.Planner):
    faction_fillers = ()                 # set per faction: classic zones safe for the faction

    def __init__(self, db, faction, areas, level_range, true_start=None, min_end=None, **kw):
        if true_start is not None:
            kw["start_level"] = true_start
        self.min_end = min_end
        self._args = (db, faction, list(areas), level_range, dict(kw))
        self.fillers_added = []
        super().__init__(db, faction, areas, level_range, **kw)

    def visit_index_at(self, steps, grind):
        """The visit the planner was on when it stopped for levels: follow its
        "head to the next zone" steps forward through the itinerary."""
        j = 0
        for s in steps:
            if s is grind:
                break
            if s["action"] == "TRAVEL":
                area = self.db.map_to_area.get(s["zoneMapId"])
                for k in range(j + 1, len(self.visits)):
                    if self.visits[k][0] == area:
                        j = k
                        break
        return j

    def plan(self, start_point=None):
        added = []
        while True:
            steps = super().plan(start_point)
            grind = next((s for s in steps if s["action"] == "GRIND"), None)
            short = grind is None and self.min_end and self.level < self.min_end
            if (grind is None and not short) or len(added) >= MAX_FILLERS:
                self.fillers_added = added
                return steps
            # Stopped for levels part-way, or ends under the level the next part (a new
            # zone, which can't take more quests in) needs: add a zone with more quests.
            last = grind or steps[-1]
            level = grind["_level"] if grind else self.level
            here = self.db.map_to_area.get(last["zoneMapId"])
            cont = C.continent(here) if here else None
            # A zone the part doesn't visit yet comes first; then a second visit to one
            # it does, for the quests that were too high the first time.
            used = set(self.areas)
            done = self.done_so_far(steps)
            scored = []
            for a in self.faction_fillers:
                if a in added:
                    continue
                xp = zone_xp(self.db, self.faction, a, level, done)
                if xp:
                    scored.append((a in used, C.continent(a) != cont, -xp, a))
            if not scored:
                self.fillers_added = added
                return steps
            area = min(scored)[3]
            db, faction, areas, level_range, kw = self._args
            visits = list(kw.get("visits") or [(a, 99) for a in areas])
            at = self.visit_index_at(steps, grind) + 1 if grind else len(visits)
            visits.insert(at, (area, level + FILLER_ABOVE))
            kw = dict(kw, visits=visits, start_level=self._args[4].get("start_level"))
            notes = dict(kw.get("notes") or {})
            notes[("TRAVEL", area)] = (f"Back to {C.zone_name(area)} for the quests that were too high last time."
                                       if area in used else
                                       f"Head to {C.zone_name(area)}: more quests at your level, so you don't "
                                       f"have to stop and level up.")
            kw["notes"] = notes
            added.append(area)
            areas = areas if area in areas else areas + [area]
            self._args = (db, faction, areas, level_range, kw)
            min_end = self.min_end
            super().__init__(db, faction, areas, level_range, **kw)
            self.min_end = min_end

    def done_so_far(self, steps):
        return set(self.done) | {s["questId"] for s in steps if s["action"] == "TURNIN" and s.get("questId")}


class NoGrind(rt.Variant):
    key, stem, category = "nogrind", "NoGrind", "No-grind route (12-60)"
    title_prefix = "No-grind: "

    def __init__(self, db):
        super().__init__(db)
        self.true_level = None
        self.starts = {}
        self.fillers = {}

    def guides(self, faction):
        out = super().guides(faction)
        # One way through each part: the other route choices are the campaign's
        # "fewer quests, more grinding" ways, or would need these same filler zones.
        for g in out:
            g.pop("choices", None)
        # A part followed by one of Forever's new zones has to reach that zone's
        # level by quests: the new zone can't take more quests in.
        self.min_end = {}
        for i, g in enumerate(out):
            if g.get("new_zone") or g.get("branch"):
                continue
            need = None
            for later in out[i + 1:]:
                if later.get("branch"):
                    continue
                if not later.get("new_zone"):
                    break
                need = max(need or 0, later["levels"][0])
            if need:
                self.min_end[g["id"]] = need
        fillers = [a for a in C.ZONES if C.safe_for(a, faction) and C.ZONES[a][2] > 12]
        self.planner_cls = type("NoGrindPlanner" + faction, (NoGrindPlanner,), {"faction_fillers": fillers})
        self.true_level, self.starts = None, {}
        return out

    def planner_kwargs(self, g):
        if g.get("branch"):
            return {}
        if g["id"] not in self.starts:
            self.starts[g["id"]] = self.true_level
        return {"true_start": self.starts[g["id"]], "min_end": self.min_end.get(g["id"])}

    def zone_cls(self, zone, data, faction, level, done, **kw):
        # A new zone starts at the level the character really has.
        if self.true_level is not None and not kw.get("include_rep"):
            level = self.true_level
        return gen.bnz.ZoneRoute(zone, data, faction, level, done, **kw)

    def grind_note(self, level):
        return ""

    def after_guide(self, faction, g, steps, planner):
        level = planner.level
        # A new zone that still had to stop for levels starts with that stop, with no
        # position yet: put it where the zone's first step is.
        for i, s in enumerate(steps):
            if s["action"] == "GRIND" and s.get("x") is None:
                nxt = next((t for t in steps[i + 1:] if t.get("x") is not None), None)
                if nxt:
                    s.update(zoneMapId=nxt["zoneMapId"], x=nxt["x"], y=nxt["y"])
        if steps and steps[-1]["action"] == "GRIND" and not steps[-1]["note"]:
            level = steps[-1]["_level"]           # the part-end level-up stop: not on this route
            steps = steps[:-1]
        if not g.get("branch") and g["id"] not in self.done_parts:
            self.true_level = level
            self.done_parts.add(g["id"])
        added = getattr(planner, "fillers_added", [])
        if added:
            self.fillers.setdefault(faction, []).append((g["id"], [C.zone_name(a) for a in added]))
        return steps

    done_parts = set()

    def build(self, faction, starter_dir, new_zones):
        self.done_parts = set()
        return super().build(faction, starter_dir, new_zones)


if __name__ == "__main__":
    v, parts = rt.write(NoGrind, sys.argv[1:])
    for faction in ("Alliance", "Horde"):
        left = sum(1 for _, steps in parts[faction] for s in steps if s["action"] == "GRIND")
        print(f"{faction}: zones added for quests instead of level-up stops: "
              + ("; ".join(f"{gid}: {', '.join(z)}" for gid, z in v.fillers.get(faction, [])) or "none")
              + f"; level-up stops left: {left}")
