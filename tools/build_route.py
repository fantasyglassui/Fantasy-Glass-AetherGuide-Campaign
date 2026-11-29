"""Build AetherGuide campaign routes from QuestieDB's Forever data.

A route is planned by simulating a character: it walks between quest givers,
objective areas and turn-ins, always taking the nearest useful thing in the
current zone, tracking XP so level-gated quests appear when they should, and
adding flight path, hearthstone and level-up steps along the way.

Every quest ID, NPC and coordinate in the output comes from the database;
the notes are written here from NPC, item and creature names.
"""
import math

import questdata as qd

# XP needed to go from level L to L+1 (Classic Era table).
XP_TO_NEXT = [0, 400, 900, 1400, 2100, 2800, 3600, 4500, 5400, 6500, 7600, 8800, 10100, 11400, 12900,
              14400, 16000, 17700, 19400, 21300, 23200, 25200, 27300, 29400, 31700, 34000, 36400, 38900,
              41400, 44300, 47400, 50800, 54500, 58600, 62800, 67100, 71600, 76100, 80800, 85700, 90700,
              95800, 101000, 106300, 111800, 117500, 123200, 129100, 135100, 141200, 147500, 153900,
              160400, 167100, 173900, 180800, 187900, 195000, 202300, 209800, 0]
# Kills on the way to objectives add roughly this much on top of quest XP.
KILL_XP_FACTOR = 2.0
LOG_LIMIT = 20
NEAR = 4.0          # map units (percent) that count as "the same spot"
CLUSTER_RADIUS = 7.0


def dist(a, b):
    if a[0] != b[0]:
        return 1000.0
    return math.hypot(a[1] - b[1], a[2] - b[2])


def densest(points, radius=CLUSTER_RADIUS):
    """Centroid of the densest group of (x, y) points, and how many are in it."""
    best, best_n = None, 0
    for p in points:
        group = [q for q in points if math.hypot(q[0] - p[0], q[1] - p[1]) <= radius]
        if len(group) > best_n:
            best, best_n = group, len(group)
    if not best:
        return None, 0
    return (round(sum(q[0] for q in best) / len(best), 1), round(sum(q[1] for q in best) / len(best), 1)), best_n


class Planner:
    def __init__(self, db, faction, areas, level_range, done=(), start_level=None, extra_areas=(),
                 include=(), exclude=(), notes=None, skip_flight=(), carry_in=(), visits=None):
        self.db, self.faction = db, faction
        # visits: ordered [(area, max quest level to start there), ...]. Without
        # it, each area is one visit with no cap.
        self.visits = list(visits) if visits else [(a, 99) for a in areas]
        self.areas = list(dict.fromkeys(a for a, _ in self.visits))
        self.allowed = set(areas) | set(extra_areas)
        self.lo, self.hi = level_range
        self.done = set(done)
        self.include, self.exclude = set(include), set(exclude)
        self.level = start_level or self.lo
        self.xp = 0
        self.notes = notes or {}
        self.learned_fp = set(skip_flight)
        self.hearth_zone = set()
        self.steps = []
        self.skipped = {}                          # qid -> reason
        self.carry_in = list(carry_in)             # quests already in the log, ready to turn in

    # -- locations -----------------------------------------------------
    def entity_points(self, kind, eid):
        out = []
        for area, pts in self.db.spawns(kind, eid).items():
            if area in self.allowed:
                out += [(area, p[0], p[1]) for p in (pts or []) if p and p[0] is not None]
        return out

    def objective_targets(self, qid):
        """List of (label, (area, x, y), elite) per objective, or None if one can't be placed."""
        q = self.db.quest(qid)
        objs = q["objectives"] or []
        objs = qd._seq(objs, 6) if objs else [None] * 6
        out = []

        def place(label, sources):
            by_area = {}
            placeable = [(k, e) for k, e in sources if self.entity_points(k, e)]
            elite = bool(placeable) and all(
                k == "npc" and ((self.db.npcs.get(e) or {}).get("rank") or 0) in (1, 2) for k, e in placeable)
            for kind, eid in sources:
                if kind == "npc" and ((self.db.npcs.get(eid) or {}).get("rank") or 0) in (1, 2):
                    continue                               # send players to the non-elite sources
                for area, x, y in self.entity_points(kind, eid):
                    by_area.setdefault(area, []).append((x, y))
            if not by_area and elite:
                for kind, eid in placeable:
                    for area, x, y in self.entity_points(kind, eid):
                        by_area.setdefault(area, []).append((x, y))
            if not by_area:
                return False
            # Prefer the quest's own zone, then our zones in play order, then most spawns.
            home = q["zoneOrSort"] if (q["zoneOrSort"] or 0) > 0 else None
            if home in by_area:
                area = home
            else:
                ordered = [a for a in self.areas if a in by_area]
                area = ordered[0] if ordered else max(by_area, key=lambda a: len(by_area[a]))
            c, _ = densest(by_area[area])
            out.append((label, (area, c[0], c[1]), elite))
            return True

        for entry in objs[0] or []:                       # creatures
            cid = entry[0] if isinstance(entry, list) else entry
            if not place(("kill", self.db.name("npc", cid)), [("npc", cid)]):
                return None
        for entry in objs[1] or []:                       # objects
            oid = entry[0] if isinstance(entry, list) else entry
            if not place(("use", self.db.name("object", oid)), [("object", oid)]):
                return None
        for entry in objs[2] or []:                       # items
            iid = entry[0] if isinstance(entry, list) else entry
            item = self.db.items.get(iid) or {}
            sources = [("npc", n) for n in (item.get("npcDrops") or [])]
            sources += [("object", o) for o in (item.get("objectDrops") or [])]
            if not sources and iid == q.get("sourceItemId"):
                continue                                   # given by the quest giver
            plain = [(k, e) for k, e in sources
                     if not (k == "npc" and ((self.db.npcs.get(e) or {}).get("rank") or 0) in (1, 2))
                     and self.entity_points(k, e)]
            named = plain or sources
            if not place(("collect", item.get("name") or f"item {iid}",
                          [self.db.name(k, e) for k, e in named[:2]]), sources):
                return None
        for entry in objs[4] or []:                       # kill credit
            ids = entry[0] if isinstance(entry, list) and isinstance(entry[0], list) else []
            base = entry[1] if isinstance(entry, list) and len(entry) > 1 else None
            if not place(("kill", self.db.name("npc", base) if base else "targets"),
                         [("npc", i) for i in ids]):
                return None
        trig = q.get("triggerEnd")
        if trig:
            trig = qd._seq(trig, 2)
            for area, pts in qd.area_dict(trig[1]).items():
                if area in self.allowed and pts:
                    c, _ = densest([(p[0], p[1]) for p in pts])
                    out.append((("explore", trig[0] or "the marked area"), (area, c[0], c[1]), False))
                    break
            else:
                return None
        return out

    def npc_point(self, kind, eid, near=None):
        pts = self.entity_points(kind, eid)
        if not pts:
            return None
        if near:
            return min(pts, key=lambda p: dist(p, near))
        return pts[0]

    # -- quest selection -----------------------------------------------
    def eligible(self, qid):
        db, q = self.db, self.db.quest(qid)
        if qid in self.exclude:
            return "excluded"
        if not db.faction_ok(qid, self.faction):
            return "other faction"
        if q["requiredClasses"]:
            return "class quest"
        if q["requiredSkill"] or q["requiredSpecialization"] or q["requiredRanks"]:
            return "profession quest"
        if (q["specialFlags"] or 0) & 1:
            return "repeatable"
        if qid in self.include:
            return None
        ql, rl = q["questLevel"] or 0, q["requiredLevel"] or 0
        if ql < self.lo - 3 or ql > self.hi + 2 or rl >= self.hi:
            return "level"
        return None

    def candidates(self):
        found = {}
        for qid in list(self.db.quests):
            if qid in self.done:
                continue
            why = self.eligible(qid)
            if why:
                continue
            starts = [s for s in self.db.starters(qid) if s[0] != "item"]
            ends = self.db.enders(qid)
            if not starts or not ends:
                continue
            spt = [self.npc_point(k, e) for k, e in starts if self.db.friendly(k, e, self.faction)]
            spt = [p for p in spt if p]
            ept = [self.npc_point(k, e) for k, e in ends if self.db.friendly(k, e, self.faction)]
            ept = [p for p in ept if p]
            if not spt or not ept:
                continue
            if not any(p[0] in self.areas for p in spt) and qid not in self.include:
                continue
            targets = self.objective_targets(qid)
            if targets is None:
                self.skipped[qid] = "objective outside these zones"
                continue
            if any(t[2] for t in targets) and qid not in self.include:
                self.skipped[qid] = "elite (group) objective"
                continue
            races = self.race_filter(qid)
            if races == []:
                self.skipped[qid] = "race restriction we can't express"
                continue
            found[qid] = {"races": races, "starts": [(k, e) for k, e in starts if self.db.friendly(k, e, self.faction)],
                          "ends": [(k, e) for k, e in ends if self.db.friendly(k, e, self.faction)],
                          "targets": targets}
        return found

    RACE_NAMES = {1: "Human", 2: "Orc", 4: "Dwarf", 8: "NightElf", 16: "Scourge", 32: "Tauren",
                  64: "Gnome", 128: "Troll"}

    def race_filter(self, qid):
        """None if every race of our faction can take the quest, else the list of race names."""
        mask = self.db.quest(qid)["requiredRaces"] or 0
        fmask = qd.ALLIANCE_MASK if self.faction == "Alliance" else qd.HORDE_MASK
        if mask == 0 or (mask & fmask) == fmask:
            return None
        allowed = mask & fmask
        names = [n for bit, n in self.RACE_NAMES.items() if allowed & bit]
        if allowed & ~sum(self.RACE_NAMES):        # Skyborne bits: no file name known yet
            return []
        return names

    def prereqs_met(self, qid, done):
        q = self.db.quest(qid)
        single = q["preQuestSingle"] or []
        group = q["preQuestGroup"] or []
        if single and not any(p in done for p in single):
            return False
        if group and not all(p in done for p in group):
            return False
        if q["exclusiveTo"] and any(e in done or e in self.active for e in q["exclusiveTo"]):
            return False
        parent = q.get("parentQuest")
        if parent and parent not in self.active:
            return False
        return True

    # -- XP ---------------------------------------------------------------
    def gain(self, qid):
        q = self.db.quest(qid)
        base = (self.db.xp.get(qid) or [0, 0])
        base = base[1] if isinstance(base, list) and len(base) > 1 else 0
        diff = self.level - (q["questLevel"] or self.level)
        factor = 1.0 if diff <= 5 else {6: 0.8, 7: 0.6, 8: 0.4, 9: 0.2}.get(diff, 0.1)
        self.add_xp(base * factor * KILL_XP_FACTOR)

    def add_xp(self, amount):
        self.xp += amount
        while self.level < 60 and self.xp >= XP_TO_NEXT[self.level]:
            self.xp -= XP_TO_NEXT[self.level]
            self.level += 1

    # -- planning ---------------------------------------------------------
    def emit(self, action, point, **fields):
        area, x, y = point
        step = {"action": action, "zoneMapId": self.db.area_to_map.get(area), "x": round(x, 1), "y": round(y, 1)}
        step.update(fields)
        self.steps.append(step)

    def visit_services(self, point):
        """Flight path and hearthstone at a hub we just reached."""
        area = point[0]
        for nid, n in self.db.npcs.items():
            flags = n.get("npcFlags") or 0
            if not flags & (qd.NPC_FLIGHTMASTER | qd.NPC_INNKEEPER):
                continue
            if not self.db.friendly("npc", nid, self.faction):
                continue
            for p in qd.area_dict(n.get("spawns")).get(area, []) or []:
                spot = (area, p[0], p[1])
                if dist(spot, point) > 9:
                    continue
                if flags & qd.NPC_FLIGHTMASTER and nid not in self.learned_fp:
                    self.learned_fp.add(nid)
                    self.emit("FLY", spot, note=f"Talk to {n['name']} to learn this flight path.")
                if flags & qd.NPC_INNKEEPER and area not in self.hearth_zone and area in self.areas:
                    self.hearth_zone.add(area)
                    self.emit("HEARTH", spot, hearth="SET", optional=True,
                              note=f"Optional: make {n['name']} your home so you can hearth back here.")

    def objective_note(self, qid, targets):
        parts = []
        for label, _, _ in targets:
            if label[0] == "kill":
                parts.append(f"kill {label[1]}")
            elif label[0] == "use":
                parts.append(f"find {label[1]}")
            elif label[0] == "collect":
                src = " and ".join(label[2]) if label[2] else ""
                parts.append(f"collect {label[1]}" + (f" from {src}" if src else ""))
            elif label[0] == "explore":
                parts.append(label[1][0].lower() + label[1][1:] if label[1] else "explore the area")
        name = self.db.quest(qid)["name"]
        text = "; ".join(parts) if parts else "finish the objectives"
        return f"{name}: {text[0].upper() + text[1:]}."

    def busiest_hub(self, cands, area):
        """Quest giver in `area` who starts the most of our quests."""
        counts = {}
        for qid, c in cands.items():
            for k, e in c["starts"]:
                p = self.npc_point(k, e)
                if p and p[0] == area:
                    counts[(k, e, p)] = counts.get((k, e, p), 0) + 1
        if not counts:
            return None
        return max(counts, key=counts.get)[2]

    def can_start(self, qid, area, visit_idx):
        """A quest may be started on this visit if it's in this visit's zone and under its cap,
        or anywhere outside the main zones (cities)."""
        varea, cap = self.visits[visit_idx]
        if area not in self.areas:
            return True
        return area == varea and (self.db.quest(qid)["questLevel"] or 0) <= cap

    def plan(self, start_point=None):
        cands = self.candidates()
        if start_point is None:
            start_point = self.busiest_hub(cands, self.areas[0])
        pos = start_point
        done = set(self.done)
        self.active = {}                 # qid -> list of remaining target indexes
        ready = set()
        zone_idx = 0
        for qid in self.carry_in:
            if qid in cands:
                self.active[qid] = []
                ready.add(qid)

        def accept_here(point):
            n = 0
            for qid, c in sorted(cands.items()):
                if qid in done or qid in self.active or len(self.active) >= LOG_LIMIT:
                    continue
                if (self.db.quest(qid)["requiredLevel"] or 0) > self.level:
                    continue
                if not self.prereqs_met(qid, done):
                    continue
                for k, e in c["starts"]:
                    p = self.npc_point(k, e, near=point)
                    if p and dist(p, point) <= NEAR and self.can_start(qid, p[0], zone_idx):
                        self.emit("ACCEPT", p, questId=qid, race=c["races"],
                                  note=self.notes.get(("ACCEPT", qid)) or
                                  f"Accept {self.db.quest(qid)['name']} from {self.db.name(k, e)}.")
                        self.active[qid] = list(range(len(c["targets"])))
                        if not c["targets"]:
                            ready.add(qid)
                        n += 1
                        break
            return n

        def turnin_here(point):
            n = 0
            for qid in sorted(list(ready)):
                for k, e in cands[qid]["ends"]:
                    p = self.npc_point(k, e, near=point)
                    if p and dist(p, point) <= NEAR:
                        self.emit("TURNIN", p, questId=qid, race=cands[qid]["races"],
                                  note=self.notes.get(("TURNIN", qid)) or
                                  f"Turn in {self.db.quest(qid)['name']} to {self.db.name(k, e)}.")
                        ready.discard(qid)
                        self.active.pop(qid, None)
                        done.add(qid)
                        self.gain(qid)
                        n += 1
                        break
            return n

        def objectives_here(point):
            for qid in sorted(list(self.active)):
                if qid in ready:
                    continue
                targets = cands[qid]["targets"]
                left = [i for i in self.active[qid] if dist(targets[i][1], point) > NEAR]
                here = [i for i in self.active[qid] if i not in left]
                if here:
                    self.active[qid] = left
                    if left:
                        # Part of the quest is done here; name each objective so
                        # the step finishes when that objective does.
                        for i in here:
                            label = targets[i][0]
                            if label[0] in ("kill", "collect") and label[1]:
                                self.emit("COMPLETE", point, questId=qid, race=cands[qid]["races"],
                                          objective=label[1],
                                          note=self.objective_note(qid, [targets[i]]))
                    if not left:
                        last = [targets[i] for i in here] if len(here) < len(targets) else targets
                        self.emit("COMPLETE", point, questId=qid, race=cands[qid]["races"],
                                  note=self.notes.get(("COMPLETE", qid)) or self.objective_note(qid, last))
                        ready.add(qid)

        guard = 0
        while guard < 2000:
            guard += 1
            zone = self.visits[zone_idx][0]
            options = []
            for qid, c in cands.items():
                if qid in done or qid in self.active:
                    continue
                if (self.db.quest(qid)["requiredLevel"] or 0) > self.level or not self.prereqs_met(qid, done):
                    continue
                if len(self.active) >= LOG_LIMIT:
                    continue
                for k, e in c["starts"]:
                    p = self.npc_point(k, e, near=pos)
                    if p and self.can_start(qid, p[0], zone_idx):
                        options.append((p, 1))
            for qid, left in self.active.items():
                if qid in ready:
                    for k, e in cands[qid]["ends"]:
                        p = self.npc_point(k, e, near=pos)
                        if p:
                            options.append((p, 0))
                else:
                    options += [(cands[qid]["targets"][i][1], 2) for i in left]
            in_zone = [o for o in options if o[0][0] == zone]

            def cost(o):
                d = dist(o[0], pos) if o[0][0] == pos[0] else 150.0
                return d * (0.8 if o[1] == 0 else 1.0)

            def startable(qid, j, ignore_level=False):
                c = cands[qid]
                if qid in done or qid in self.active:
                    return None
                if not ignore_level and (self.db.quest(qid)["requiredLevel"] or 0) > self.level:
                    return None
                if not self.prereqs_met(qid, done):
                    return None
                for k, e in c["starts"]:
                    sp = self.npc_point(k, e, near=pos)
                    if sp and sp[0] == self.visits[j][0] and self.can_start(qid, sp[0], j):
                        return sp
                return None

            def visit_has_work(j):
                varea = self.visits[j][0]
                if any(o[0][0] == varea and o[1] != 1 for o in options):
                    return min((o for o in options if o[0][0] == varea and o[1] != 1), key=lambda o: o[1])[0]
                if len(self.active) < LOG_LIMIT:
                    for qid in cands:
                        sp = startable(qid, j)
                        if sp:
                            return sp
                return None

            if in_zone:
                target = min(in_zone, key=cost)[0]
            else:
                errands = [o for o in options if o[0][0] not in self.areas and o[1] == 0]
                if errands:
                    target = min(errands, key=lambda o: (o[0][0], dist(o[0], pos)))[0]
                else:
                    moved = False
                    for j in range(zone_idx + 1, len(self.visits)):
                        first = visit_has_work(j)
                        if first:
                            zone_idx = j
                            varea = self.visits[j][0]
                            self.emit("TRAVEL", first, radius=60, optional=True,
                                      note=self.notes.get(("TRAVEL", varea)) or "Head to the next zone.")
                            pos = first
                            moved = True
                            break
                    if moved:
                        continue
                    finishing = [o for o in options if o[1] != 1]
                    if finishing:
                        target = min(finishing, key=lambda o: (o[0][0], o[1], dist(o[0], pos)))[0]
                    else:
                        # Nothing to do at this level: level up for the nearest blocked quest
                        # in this visit or a later one.
                        blocked = None
                        for j in range(zone_idx, len(self.visits)):
                            qs = [q for q in cands if startable(q, j, ignore_level=True)]
                            if qs:
                                blocked = qs
                                break
                        if not blocked or self.level >= self.hi:
                            break
                        need = min(self.db.quest(q)["requiredLevel"] for q in blocked)
                        first = next(q for q in blocked if self.db.quest(q)["requiredLevel"] == need)
                        k, e = cands[first]["starts"][0]
                        local = [t for t in cands[first]["targets"] if t[1][0] == pos[0]]
                        grind_at = local[0][1] if local else pos
                        self.emit("GRIND", grind_at, level=need,
                                  note=f"Kill monsters around here until you reach level {need}.")
                        pos = grind_at
                        while self.level < need:
                            self.add_xp(XP_TO_NEXT[self.level])
                        continue
            pos = target
            self.visit_services(pos)
            before = len(self.steps)
            turnin_here(pos)
            objectives_here(pos)
            turnin_here(pos)
            accept_here(pos)
            if len(self.steps) == before:
                # Nothing could happen here after all (e.g. log full); stop this target.
                options = [o for o in options if dist(o[0], pos) > NEAR]
                if not options:
                    break
        # Hand anything still open to the next guide by not marking it done.
        self.done_after = done
        return self.steps


def to_lua(guide, steps):
    def val(v):
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return repr(v)
        if isinstance(v, (list, tuple)):
            return "{ " + ", ".join(val(x) for x in v) + " }"
        return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'

    order = ["action", "questId", "objective", "zoneMapId", "x", "y", "level", "hearth", "radius", "class",
             "race", "optional", "placeholder", "note"]
    lines = ["AetherGuide:RegisterGuide({"]
    for k in ["id", "title", "category", "faction", "minLevel", "maxLevel", "nextGuideId", "protected"]:
        if guide.get(k) is not None:
            lines.append(f"    {k} = {val(guide[k])},")
    lines.append("    steps = {")
    for s in steps:
        parts = [f"{k} = {val(s[k])}" for k in order if k in s and s[k] is not None]
        lines.append("        { " + ", ".join(parts) + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)
