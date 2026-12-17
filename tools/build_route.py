"""Build AetherGuide campaign routes from QuestieDB's Forever data.

A route is planned by simulating a character: it walks between quest givers,
objective areas and turn-ins, always taking the nearest useful thing in the
current zone, tracking XP so level-gated quests appear when they should, and
adding flight path, hearthstone and level-up steps along the way.

Every quest ID, NPC and coordinate in the output comes from the database;
the notes are written here from NPC, item and creature names.
"""
import math
import re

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
DUNGEON_GRACE = 8    # dungeon quests can be this many levels under a bracket
NEAR = 4.0          # map units (percent) that count as "the same spot"
CLUSTER_RADIUS = 7.0
TOO_LOW = 5          # quests this many levels under a bracket still give full XP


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
                 include=(), exclude=(), notes=None, skip_flight=(), carry_in=(), visits=None, dungeon_only=()):
        self.db, self.faction = db, faction
        # visits: ordered [(area, max quest level to start there), ...]. Without
        # it, each area is one visit with no cap.
        self.visits = list(visits) if visits else [(a, 99) for a in areas]
        self.areas = list(dict.fromkeys(a for a, _ in self.visits))
        self.allowed = set(areas) | set(extra_areas) | set(dungeon_only)
        # Zones added only for a dungeon's entrance or its givers: no other quests there.
        self.dungeon_only = set(dungeon_only)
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
        self.dungeon_of = {}                       # qid -> dungeon name, for quests done inside one
        self.point_override = {}                   # (kind, id) -> point, for NPCs only met inside a dungeon
        self.inside = {}                           # (kind, id) -> dungeon name, for turn-in notes
        self.inside_dungeon = {}                   # (kind, id) -> dungeon, where inside names a place instead
        self.objective_meta = {}                   # (qid, objective name or str(label)) -> (WoW objective type, slot among that type)
        self.at_giver = set()                      # (qid, label): objectives with no known place, put at the giver
        self.lead_ins = self.dungeon_lead_ins()
        self.last_trained = {}                     # class -> level at the last trainer visit
        # Forever's new dungeons (att_dungeons.py): givers met inside one, and
        # quest-start items that drop inside one, point at its entrance.
        for (kind, eid), area in (getattr(db, "att_inside", None) or {}).items():
            spot = self.entrance(area)
            if spot:
                self.point_override[(kind, eid)] = spot
                self.inside[(kind, eid)] = self.db.dungeons[area][0]
        for iid, area in (getattr(db, "item_dungeon", None) or {}).items():
            spot = self.entrance(area)
            if spot:
                self.point_override[("item", iid)] = spot
                self.inside[("item", iid)] = self.db.dungeons[area][0]
        # NPCs QuestieDB has no position for, who stand by a dungeon's entrance.
        for (kind, eid), area in NEAR_ENTRANCE.items():
            spot = self.entrance(area)
            if spot:
                self.point_override[(kind, eid)] = spot
                self.inside[(kind, eid)] = NEAR_ENTRANCE_PLACE.get(area, self.db.dungeons[area][0])
                self.inside_dungeon[(kind, eid)] = self.db.dungeons[area][0]

    def entrance(self, area):
        """The dungeon's entrance in one of our zones, as (area, x, y), or None."""
        d = self.db.dungeons.get(self.db.dungeon_area.get(area, area))
        for z, x, y in (d[3] if d else []):
            if z in self.allowed:
                return (z, x, y)
        return None

    def new_dungeon_related(self, qid):
        """A quest of Forever's new dungeons (or leading to one) whose pickup, turn-in
        or chain is tied to the dungeon, though its objectives aren't inside."""
        if qid not in (getattr(self.db, "att_quests", None) or ()):
            return False
        ends = [e for e in self.db.enders(qid) if e in self.inside]
        return qid in self.lead_ins or bool(ends) or any(s in self.inside for s in self.start_entities(qid))

    def outside_dungeon_only(self, qid, points, targets):
        """True if the quest touches a dungeon-only zone without being a dungeon quest."""
        if not self.dungeon_only or self.dungeon_of.get(qid) or self.new_dungeon_related(qid) \
                or qid in (getattr(self.db, "att_quests", None) or ()) or qid in self.include:
            return False
        spots = list(points) + [t[1] for t in (targets or [])]
        return any(p[0] in self.dungeon_only for p in spots)

    def inside_end(self, qid):
        """The dungeon a new-dungeon quest belongs to: handed in inside it, or filed under it."""
        if qid not in (getattr(self.db, "att_quests", None) or ()):
            return None
        for e in self.db.enders(qid):
            if e in self.inside:
                return self.inside_dungeon.get(e, self.inside[e])
        # Filed under the dungeon by AllTheThings (a talk-to step of its chain).
        d = self.db.dungeons.get(self.db.quest(qid)["zoneOrSort"] or 0)
        return d[0] if d else None

    def start_entities(self, qid):
        """Who starts the quest: NPCs and objects, plus quest-start items that drop
        inside a dungeon we can point at (Forever's new dungeons)."""
        return [s for s in self.db.starters(qid) if s[0] != "item" or s in self.point_override]

    # -- locations -----------------------------------------------------
    def entity_points(self, kind, eid):
        out = []
        for area, pts in self.db.spawns(kind, eid).items():
            if area in self.allowed:
                out += [(area, p[0], p[1]) for p in (pts or []) if p and p[0] is not None]
        return out

    def objective_slot(self, qid, label):
        """(WoW objective type, slot among that type) for an objective target's label."""
        return self.objective_meta.get((qid, str(label))) or self.objective_meta.get((qid, label[1]), (None, None))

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
                # Objectives inside a dungeon: send players to its entrance.
                for kind, eid in sources:
                    for area in self.db.spawn_areas(kind, eid):
                        d = self.db.dungeon_area.get(area)
                        if not d or d in BATTLEGROUNDS:
                            continue
                        name, _, _, locs = self.db.dungeons[d]
                        for z, x, y in locs:
                            if z in self.allowed:
                                self.dungeon_of[qid] = name
                                out.append((label, (z, x, y), False))
                                return True
            if not by_area and not any(self.db.spawn_areas(k, e) for k, e in sources):
                # Nothing to place anywhere (summoned or scripted): do it at the quest giver.
                for k, e in self.db.starters(qid):
                    if k != "item":
                        pt = self.npc_point(k, e)
                        if pt:
                            out.append((label, pt, False))
                            # We don't know where it really is: the arrow follows the
                            # game's own quest marker when there is one.
                            self.at_giver.add((qid, str(label)))
                            return True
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

        def own_text(entry):
            """The objective's own wording, when it isn't a plain kill (e.g. "Heal and fortify ...")."""
            return entry[1] if isinstance(entry, list) and len(entry) > 1 and isinstance(entry[1], str) else None

        # The game lists objectives by type in the same order as these lists, so
        # (type, place among that type) finds one without its English name.
        def note_slot(label, kind, slot):
            if label[1]:
                self.objective_meta[(qid, label[1])] = (kind, slot)
                # By the whole label too: a quest can ask for items of the same name
                # (The Nightmare's Corruption's four Fragments), each its own slot.
                self.objective_meta[(qid, str(label))] = (kind, slot)

        for slot, entry in enumerate(objs[0] or [], 1):   # creatures
            cid = entry[0] if isinstance(entry, list) else entry
            text = own_text(entry)
            label = ("do", text) if text else ("kill", self.db.name("npc", cid))
            note_slot(label, "monster", slot)
            if not place(label, [("npc", cid)]):
                return None
        for slot, entry in enumerate(objs[1] or [], 1):   # objects
            oid = entry[0] if isinstance(entry, list) else entry
            text = own_text(entry)
            label = ("do", text) if text else ("use", self.db.name("object", oid))
            note_slot(label, "object", slot)
            if not place(label, [("object", oid)]):
                return None
        item_slot = 0
        for entry in objs[2] or []:                       # items
            iid = entry[0] if isinstance(entry, list) else entry
            item_slot += 1
            item = self.db.items.get(iid) or {}
            sources = [("npc", n) for n in (item.get("npcDrops") or [])]
            sources += [("object", o) for o in (item.get("objectDrops") or [])]
            if not sources and iid == q.get("sourceItemId"):
                continue                                   # given by the quest giver
            plain = [(k, e) for k, e in sources
                     if not (k == "npc" and ((self.db.npcs.get(e) or {}).get("rank") or 0) in (1, 2))
                     and self.entity_points(k, e)]
            named = plain or sources
            note_slot(("collect", item.get("name")), "item", item_slot)
            label = ("collect", item.get("name") or f"item {iid}", [self.db.name(k, e) for k, e in named[:2]])
            note_slot(label, "item", item_slot)
            if not place(label, sources):
                return None
        for entry in objs[4] or []:                       # kill credit
            ids = entry[0] if isinstance(entry, list) and isinstance(entry[0], list) else []
            base = entry[1] if isinstance(entry, list) and len(entry) > 1 else None
            if not place(("kill", self.db.name("npc", base) if base else "targets"),
                         [("npc", i) for i in ids]):
                return None
        if not out and (q.get("specialFlags") or 0) & 2 and not q.get("triggerEnd"):
            for k, e in self.db.starters(qid):
                if k != "item":
                    pt = self.npc_point(k, e)
                    if pt:
                        out.append((("task", q["name"]), pt, False))
                        break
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

    def dungeon_turnin(self, qid, ends):
        """Some turn-in NPCs only appear inside the dungeon (Celebras the Redeemed in
        Maraudon) and have no map position. Point at the dungeon entrance instead."""
        targets = self.objective_targets(qid)
        dungeon = self.dungeon_of.get(qid)
        if not targets or not dungeon:
            return []
        entrance = targets[0][1]
        out = []
        for k, e in ends:
            areas = self.db.spawn_areas(k, e)
            in_dungeon = all(a in self.db.dungeon_area for a in areas) and not self.db.spawns(k, e)
            if (not areas or in_dungeon) and self.db.friendly(k, e, self.faction):
                self.point_override[(k, e)] = entrance
                self.inside[(k, e)] = dungeon
                out.append(entrance)
        return out

    def npc_point(self, kind, eid, near=None):
        if (kind, eid) in self.point_override:
            return self.point_override[(kind, eid)]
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
            return "class quest"           # added afterwards by insert_class_quests
        if q["requiredSkill"] or q["requiredSpecialization"] or q["requiredRanks"]:
            return "profession quest"
        if (q["specialFlags"] or 0) & 1:
            return "repeatable"
        if (q["zoneOrSort"] or 0) in HOLIDAY_SORTS | EVENT_SORTS or q["name"] in NOT_LEVELING:
            return "event or level-60 upgrade quest"
        if qid in self.include:
            return None
        ql, rl = q["questLevel"] or 0, q["requiredLevel"] or 0
        # Dungeon quests stay worth doing a few levels longer (checked in candidates()).
        if qid in self.lead_ins:
            if ql < self.lo - 12 or ql > self.hi + 5 or rl >= self.hi:
                return "level"
            return None
        if ql < self.lo - DUNGEON_GRACE or ql > self.hi + 2 or rl >= self.hi:
            return "level"
        return None

    def dungeon_lead_ins(self):
        """Quests in a chain with a dungeon quest for this bracket: the steps leading
        to it and the ones after it. They get the same few levels of grace as the
        dungeon quest itself, so the chain isn't cut short on either side."""
        dungeon_zones = set(self.db.dungeon_area)
        follow_ups = {}
        for qid, q in self.db.quests.items():
            for pre in (q["preQuestSingle"] or []) + (q["preQuestGroup"] or []):
                follow_ups.setdefault(pre, []).append(qid)
        lead_ins = set()
        for qid, q in self.db.quests.items():
            if (q["zoneOrSort"] or 0) not in dungeon_zones:
                continue
            ql = q["questLevel"] or 0
            # The dungeon quest itself may come in the next part of the route.
            if ql < self.lo - DUNGEON_GRACE or ql > self.hi + 5:
                continue
            stack = list((q["preQuestSingle"] or []) + (q["preQuestGroup"] or []))
            while stack:
                pre = stack.pop()
                if pre in lead_ins or not self.db.quest(pre):
                    continue
                lead_ins.add(pre)
                pq = self.db.quest(pre)
                stack += (pq["preQuestSingle"] or []) + (pq["preQuestGroup"] or [])
            stack = list(follow_ups.get(qid, []))
            while stack:
                nxt = stack.pop()
                if nxt in lead_ins or not self.db.quest(nxt):
                    continue
                lead_ins.add(nxt)
                stack += follow_ups.get(nxt, [])
        return lead_ins

    def too_low(self, qid):
        """Below this bracket, unless it's a dungeon quest or leads to one."""
        return ((self.db.quest(qid)["questLevel"] or 0) < self.lo - TOO_LOW and not self.dungeon_of.get(qid)
                and qid not in self.lead_ins and not self.new_dungeon_related(qid))

    def candidates(self):
        found = {}
        later = []
        for qid in list(self.db.quests):
            if qid in self.done:
                continue
            why = self.eligible(qid)
            if why:
                continue
            starts = self.start_entities(qid)
            ends = self.db.enders(qid)
            if not starts or not ends:
                continue
            spt = [self.npc_point(k, e) for k, e in starts if self.db.friendly(k, e, self.faction)]
            spt = [p for p in spt if p]
            ept = [self.npc_point(k, e) for k, e in ends if self.db.friendly(k, e, self.faction)]
            ept = [p for p in ept if p]
            if spt and not ept and ends:
                ept = self.dungeon_turnin(qid, ends)
            if not spt or not ept:
                continue
            starts_here = any(p[0] in self.areas for p in spt) or qid in self.include
            targets = self.objective_targets(qid)
            if not starts_here:
                # Outside our zones: only dungeon quests, and follow-ups of chains we're on
                # (checked once everything else is known, below).
                new_lead_in = self.new_dungeon_related(qid)
                if targets is not None and (self.dungeon_of.get(qid) or self.db.quest(qid)["preQuestSingle"]
                                            or self.db.quest(qid)["preQuestGroup"] or new_lead_in):
                    later.append(qid)
                continue
            if targets is None:
                self.skipped[qid] = "objective outside these zones"
                continue
            if self.too_low(qid) or self.outside_dungeon_only(qid, spt + ept, targets):
                continue
            dungeon = self.dungeon_of.get(qid) or self.inside_end(qid)
            group = any(t[2] for t in targets) and not dungeon
            races = self.race_filter(qid)
            if races == []:
                self.skipped[qid] = "race restriction we can't express"
                continue
            classes = [n for b, n in qd.CLASS_BITS.items() if (self.db.quest(qid)["requiredClasses"] or 0) & b]
            found[qid] = {"races": races, "classes": classes or None, "group": group, "dungeon": dungeon,
                          "warn": QUEST_WARN.get(qid),
                          "starts": [(k, e) for k, e in starts if self.db.friendly(k, e, self.faction)],
                          "ends": [(k, e) for k, e in ends if self.db.friendly(k, e, self.faction)],
                          "targets": targets}
        # Quests starting in cities or other zones: keep dungeon quests, and follow-ups
        # of quests already done or already on this route.
        added = True
        while added:
            added = False
            for qid in list(later):
                q = self.db.quest(qid)
                pre = (q["preQuestSingle"] or []) + (q["preQuestGroup"] or [])
                new_lead_in = self.new_dungeon_related(qid)
                if not self.dungeon_of.get(qid) and not new_lead_in and \
                        not any(x in found or x in self.done for x in pre):
                    continue
                later.remove(qid)
                starts = [s for s in self.start_entities(qid) if self.db.friendly(*s, self.faction)]
                ends = [e for e in self.db.enders(qid) if self.db.friendly(*e, self.faction)]
                targets = self.objective_targets(qid)
                races = self.race_filter(qid)
                spots = [self.npc_point(*x) for x in starts + ends]
                if races == [] or targets is None or self.too_low(qid) or \
                        self.outside_dungeon_only(qid, [x for x in spots if x], targets):
                    continue
                dungeon = self.dungeon_of.get(qid) or self.inside_end(qid)
                found[qid] = {"races": races, "classes": None, "dungeon": dungeon, "warn": QUEST_WARN.get(qid),
                              "group": any(t[2] for t in targets) and not dungeon,
                              "starts": starts, "ends": ends, "targets": targets}
                added = True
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
        # Skyborne (bit 32 Alliance, 33 Horde): the engine matches "Skyborne" against
        # any race file that starts with it (SkyborneAlliance, ...).
        if allowed & ((1 << 32) | (1 << 33)):
            names.append("Skyborne")
        if allowed & ~(sum(self.RACE_NAMES) | (1 << 32) | (1 << 33)):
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

    def qfields(self, c):
        """Step fields for a quest: race and class filters, optional for group and dungeon quests."""
        f = {"race": c["races"]}
        if c.get("classes"):
            f["class"] = c["classes"][0] if len(c["classes"]) == 1 else c["classes"]
        if c.get("group") or c.get("dungeon"):
            f["optional"] = True
        if c.get("dungeon"):
            f["dungeon"] = c["dungeon"]
        if c.get("group"):
            f["warn"] = "Elite enemies: bring a group."
        if c.get("warn"):
            f["warn"] = c["warn"]
        return f

    def start_fields(self, qid, kind, eid):
        """item/object on a pickup that starts from an item or an object."""
        if kind == "item":
            return {"item": eid, "itemName": (self.db.items.get(eid) or {}).get("name")}
        if kind == "object":
            return {"object": eid, "objectName": self.db.name("object", eid)}
        return {}

    def giver_text(self, qid, kind, eid):
        name = self.db.quest(qid)["name"]
        if kind == "item":
            item = (self.db.items.get(eid) or {}).get("name") or "the item"
            where = f" inside {self.inside[(kind, eid)]}" if (kind, eid) in self.inside else ""
            return f"Loot {item}{where} and use it to start {name}."
        return (f"Accept {name} from {self.db.name(kind, eid)}"
                + (f" inside {self.inside[(kind, eid)]}." if (kind, eid) in self.inside else "."))

    def prefix(self, c):
        if c.get("dungeon"):
            head = f"Dungeon ({c['dungeon']}): "
        elif c.get("group"):
            head = "Group quest (skip if you're solo): "
        else:
            head = ""
        if c.get("classes"):
            head = "/".join(qd.CLASS_NAMES[x] for x in c["classes"]) + ": " + head
        return head

    # -- XP ---------------------------------------------------------------
    def gain(self, qid, c=None):
        if c and c.get("classes"):
            return                      # only one class does these; don't move everyone's level
        share = 0.5 if c and (c.get("group") or c.get("dungeon")) else 1.0
        q = self.db.quest(qid)
        base = (self.db.xp.get(qid) or [0, 0])
        base = base[1] if isinstance(base, list) and len(base) > 1 else 0
        diff = self.level - (q["questLevel"] or self.level)
        factor = 1.0 if diff <= 5 else {6: 0.8, 7: 0.6, 8: 0.4, 9: 0.2}.get(diff, 0.1)
        self.add_xp(base * factor * KILL_XP_FACTOR * share)

    def add_xp(self, amount):
        self.xp += amount
        while self.level < 60 and self.xp >= XP_TO_NEXT[self.level]:
            self.xp -= XP_TO_NEXT[self.level]
            self.level += 1

    # -- planning ---------------------------------------------------------
    def emit(self, action, point, **fields):
        area, x, y = point
        step = {"action": action, "zoneMapId": self.db.area_to_map.get(area), "x": round(x, 1), "y": round(y, 1),
                "_level": self.level}
        step.update(fields)
        self.steps.append(step)

    def class_trainers(self):
        """{CLASS: [(name, point), ...]} for friendly class trainers in our zones and cities."""
        if hasattr(self, "_trainers"):
            return self._trainers
        names = {v + " Trainer": k for k, v in qd.CLASS_NAMES.items()}
        out = {}
        for nid, n in self.db.npcs.items():
            cls = names.get(n.get("subName") or "")
            if not cls or not (n.get("npcFlags") or 0) & qd.NPC_TRAINER:
                continue
            if not self.db.friendly("npc", nid, self.faction):
                continue
            for area, pts in qd.area_dict(n.get("spawns")).items():
                if area in self.allowed:
                    for pt in pts or []:
                        out.setdefault(cls, []).append((n["name"], (area, pt[0], pt[1])))
        self._trainers = out
        return out

    def train_steps(self, point, detour=False):
        """TRAIN steps for classes due a visit: trainers right here, or (detour) the nearest anywhere."""
        for cls, places in sorted(self.class_trainers().items()):
            last = self.last_trained.get(cls, self.lo)
            if self.level - last < (4 if detour else 2):
                continue
            here = [pl for pl in places if pl[1][0] == point[0] and dist(pl[1], point) <= 9]
            if here:
                name, spot = here[0]
                self.emit("TRAIN", spot, **{"class": cls},
                          note=f"{qd.CLASS_NAMES[cls]}: train your new spells with {name}.")
            elif detour:
                name, spot = min(places, key=lambda pl: (pl[1][0] != point[0], dist(pl[1], point)))
                self.emit("TRAIN", spot, **{"class": cls}, optional=True,
                          note=f"{qd.CLASS_NAMES[cls]}: you have new spells. Visit {name} to train "
                               f"when it suits you (optional detour).")
            else:
                continue
            self.last_trained[cls] = self.level

    def visit_services(self, point):
        """Flight path, hearthstone and class trainers at a hub we just reached."""
        self.train_steps(point)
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
            elif label[0] == "do":
                # 9.0 (9022): progress text ("Kodos Tamed") becomes an instruction.
                import note_clarity
                said = note_clarity.clear_text(label[1], self.db.quest(qid))
                parts.append(said[0].lower() + said[1:])
            elif label[0] == "task":
                # The quest's own objective text says what the task is (an escort,
                # an event); "the task in your quest log" left you to look it up.
                said = task_text(self.db.quest(qid))
                parts.append(said or "do the task in your quest log, then come back")
            elif label[0] == "explore":
                parts.append(label[1][0].lower() + label[1][1:] if label[1] else "explore the area")
        name = self.db.quest(qid)["name"]
        text = "; ".join(parts).rstrip(". ") if parts else "finish the objectives"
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
        if qid in self.lead_ins and not self.objective_targets(qid):
            return True    # a talk-to step in a chain toward a dungeon: pick it up whenever we pass
        if qid in self.lead_ins:
            # Other chain steps toward a dungeon: in any zone of this part, a few
            # levels over that zone's cap, so a late turn-in doesn't strand the chain.
            caps = [c for a, c in self.visits if a == area]
            return (self.db.quest(qid)["questLevel"] or 0) <= max(caps) + 3
        if area != varea:
            return False
        return (self.db.quest(qid)["questLevel"] or 0) <= cap

    def plan(self, start_point=None):
        cands = self.candidates()
        if start_point is None:
            # The first stop may be a dungeon zone with no givers of its own (its quests
            # start in cities): start at the first zone that has a hub.
            for area in self.areas:
                start_point = self.busiest_hub(cands, area)
                if start_point:
                    break
            else:
                start_point = next((self.npc_point(k, e) for c in cands.values() for k, e in c["starts"]
                                    if self.npc_point(k, e)), None)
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
                        if (k, e) in self.inside:
                            c["dungeon"] = c.get("dungeon") or self.inside_dungeon.get((k, e), self.inside[(k, e)])
                        self.emit("ACCEPT", p, questId=qid, **self.qfields(c), **self.start_fields(qid, k, e),
                                  note=self.notes.get(("ACCEPT", qid)) or self.prefix(c) +
                                  self.giver_text(qid, k, e))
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
                        guessed = qid in (getattr(self.db, "att_inferred_end", None) or ())
                        self.emit("TURNIN", p, questId=qid, **self.qfields(cands[qid]),
                                  **({"gameWaypoint": True} if guessed else {}),
                                  note=self.notes.get(("TURNIN", qid)) or self.prefix(cands[qid]) +
                                  f"Turn in {self.db.quest(qid)['name']} to {self.db.name(k, e)}"
                                  + (f" inside {self.inside[(k, e)]}." if (k, e) in self.inside else "."))
                        ready.discard(qid)
                        self.active.pop(qid, None)
                        done.add(qid)
                        self.gain(qid, cands[qid])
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
                            if label[0] in ("kill", "collect", "do") and label[1]:
                                okind, oslot = self.objective_slot(qid, label)
                                self.emit("COMPLETE", point, questId=qid, **self.qfields(cands[qid]),
                                          **({"gameWaypoint": True} if (qid, str(label)) in self.at_giver else {}),
                                          objective=label[1], objectiveType=okind, objectiveSlot=oslot,
                                          note=self.prefix(cands[qid]) + self.objective_note(qid, [targets[i]]))
                    if not left:
                        last = [targets[i] for i in here] if len(here) < len(targets) else targets
                        unknown = any((qid, str(t[0])) in self.at_giver for t in last)
                        self.emit("COMPLETE", point, questId=qid, **self.qfields(cands[qid]),
                                  **({"gameWaypoint": True} if unknown else {}),
                                  note=self.notes.get(("COMPLETE", qid)) or self.prefix(cands[qid]) +
                                  self.objective_note(qid, last))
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
                        options.append((p, 1, qid))
            for qid, left in self.active.items():
                if qid in ready:
                    for k, e in cands[qid]["ends"]:
                        p = self.npc_point(k, e, near=pos)
                        if p:
                            options.append((p, 0, qid))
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
                # Errands: pickups and turn-ins outside our zones, plus dungeon-chain
                # steps back in a zone we've already been through this part.
                visited = {a for a, _ in self.visits[:zone_idx + 1]}
                errands = [o for o in options if o[1] in (0, 1)
                           and (o[0][0] not in self.areas
                                or (len(o) > 2 and o[2] in self.lead_ins and o[0][0] in visited))]
                if errands:
                    target = min(errands, key=lambda o: (o[0][0], dist(o[0], pos)))[0]
                else:
                    moved = False
                    for j in range(zone_idx + 1, len(self.visits)):
                        first = visit_has_work(j)
                        if first:
                            zone_idx = j
                            varea = self.visits[j][0]
                            self.train_steps(pos, detour=True)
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


def lua_value(v):
    """A Python value as Lua source: lists become arrays, dicts become tables with
    their keys in the order given."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua_value(x) for x in v) + " }"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {lua_value(x)}" for k, x in v.items()) + " }"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


SAME_PATH = ("choice", "class", "race", "rep", "optional")


def drop_wasted(steps):
    """Steps that add nothing, found after planning (#36):
    - "Head to Dun Morogh" right before another travel step to the same spot
      ("Gnomeregan key: ..."): the second one says it better;
    - making an innkeeper your home right after you hearthed to them: they
      already are.
    Only between steps on the same path (choice, class, race, reputation section)."""
    def near(a, b):
        return (a.get("zoneMapId") == b.get("zoneMapId") and a.get("x") is not None and b.get("x") is not None
                and math.hypot(a["x"] - b["x"], a["y"] - b["y"]) < 1.5)
    out = []
    for i, st in enumerate(steps):
        nxt = steps[i + 1] if i + 1 < len(steps) else None
        prev = out[-1] if out else None
        if (nxt and st.get("action") == "TRAVEL" and nxt.get("action") == "TRAVEL" and near(st, nxt)
                and not st.get("dungeon") and all(st.get(k) == nxt.get(k) for k in SAME_PATH)):
            continue
        if (prev and st.get("action") == "HEARTH" and st.get("hearth") == "SET" and prev.get("action") == "HEARTH"
                and prev.get("hearth") != "SET" and near(prev, st) and all(st.get(k) == prev.get(k) for k in SAME_PATH[:4])):
            continue
        out.append(st)
    return out


def to_lua(guide, steps):
    val = lua_value
    steps = drop_wasted(steps)
    order = ["action", "skillName", "skillTarget", "skillCap", "loopStart", "itemId", "useItem", "count", "questId", "objective", "objectiveType", "objectiveSlot", "zoneMapId", "x", "y", "level", "hearth", "radius", "class",
             "race", "choice", "rep", "optional", "gameWaypoint", "placeholder", "minLevel", "pre", "preNeed", "excl",
             "dungeon", "groupSize", "item", "itemName", "object", "objectName", "vendor", "profession", "minSkill", "warn",
             "note"]
    lines = ["AetherGuide:RegisterGuide({"]
    for k in ["id", "title", "category", "faction", "minLevel", "maxLevel", "nextGuideId", "protected"]:
        if guide.get(k) is not None:
            lines.append(f"    {k} = {val(guide[k])},")
    # Route choices: one line per stage, so the options read easily in a diff.
    if guide.get("choices"):
        lines.append("    choices = {")
        for c in guide["choices"]:
            lines.append(f"        {val(c)},")
        lines.append("    },")
    lines.append("    steps = {")
    for s in steps:
        parts = [f"{k} = {val(s[k])}" for k in order if k in s and s[k] is not None]
        lines.append("        { " + ", ".join(parts) + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)


# PvP battlegrounds QuestieDB files with the dungeons: not dungeon quests.
BATTLEGROUNDS = {2597, 3277, 3358}
# NPCs with no position in QuestieDB who stand by a dungeon's entrance: (kind, id) -> dungeon area.
NEAR_ENTRANCE = {("npc", 8888): 1584}           # Franclorn Forgewright, Blackrock Mountain (Shadowforge Key)
NEAR_ENTRANCE_PLACE = {1584: "Blackrock Mountain"}
QUEST_WARN = {
    3801: "Franclorn is a spirit: you can only see and talk to him while you're dead.",
    3802: "Franclorn is a spirit: you can only see and talk to him while you're dead.",
}

# Dungeon keys picked up when the route reaches the dungeon (#68): an optional
# step at the entrance, just before the first step there, once the character is
# level enough for the part of the dungeon the key comes from. The Shadowforge
# Key is a quest (Dark Iron Legacy, 3801/3802), so it's routed as one; KEY_QUESTS
# marks its steps with the key's item.
KEYS = [
    dict(dungeon="Scarlet Monastery", item=7146, name="The Scarlet Key", level=33,
         note="Scarlet Monastery key: The Scarlet Key drops from the monks, diviners and chaplains in the "
              "Library wing (and Doan's Strongbox). Keep it: it opens the Armory and the Cathedral."),
    dict(dungeon="Gnomeregan", item=6893, name="Workshop Key", level=29,
         note="Gnomeregan key: the Electrocutioner 6000 drops the Workshop Key. It opens the side doors "
              "to the workshop and the Clean Room, so keep it."),
]
KEY_QUESTS = {3801: (11000, "Shadowforge Key"), 3802: (11000, "Shadowforge Key")}


def add_key_steps(steps):
    """Insert the dungeon key steps (see KEYS) into a planned route; returns the dungeons keyed."""
    keyed = []
    for key in KEYS:
        for i, s in enumerate(steps):
            if s.get("dungeon") == key["dungeon"] and s.get("action") == "COMPLETE" \
                    and (s.get("_level") or 60) >= key["level"]:
                steps.insert(i, {"action": "TRAVEL", "zoneMapId": s["zoneMapId"], "x": s["x"], "y": s["y"],
                                 "radius": 30, "optional": True, "dungeon": key["dungeon"], "item": key["item"],
                                 "itemName": key["name"], "_level": s.get("_level"), "note": key["note"]})
                keyed.append(key["dungeon"])
                break
    for s in steps:
        if s.get("questId") in KEY_QUESTS and s["questId"] != 3801 and s.get("action") != "ACCEPT":
            s["item"], s["itemName"] = KEY_QUESTS[s["questId"]]
    return keyed


HOLIDAY_SORTS = {-22, -284, -364, -366, -369, -370, -376, -1001, -1002, -1003, -1005}
# Ahn'Qiraj war effort and Scourge invasion turn-ins, plus the dungeon set upgrade chain.
EVENT_SORTS = {-365, -369}
NOT_LEVELING = {"An Earnest Proposition"}
def att_giver_points(db):
    """npc id -> (area, x, y) from AllTheThings' quest giver positions, for NPCs
    QuestieDB has no spawn for: the ones a quest summons (the Minor Manifestation
    of Water appears by the Brazier of Everfount for Call of Water)."""
    if getattr(db, "_att_giver_points", None) is None:
        import corrections
        out = {}
        for q in corrections.load_att_world()["quests"].values():
            npc = q.get("giver")
            if not npc or npc in out or db.spawns("npc", npc):
                continue
            for m, x, y in q.get("points") or []:
                area = db.map_to_area.get(m)
                if area:
                    out[npc] = (area, x, y)
                    break
        db._att_giver_points = out
    return db._att_giver_points


def chain_items(db):
    """Class quests started by an item that an earlier quest gives as its reward
    (The Tome of Divinity): quest id -> (item id, quest that gives the item)."""
    if getattr(db, "_chain_items", None) is None:
        out = {}
        for qid, q in db.quests.items():
            if not q["requiredClasses"]:
                continue
            for kind, iid in db.starters(qid):
                if kind != "item":
                    continue
                item = db.items.get(iid) or {}
                if item.get("npcDrops") or item.get("objectDrops") or item.get("vendors"):
                    continue
                pre = (q["preQuestSingle"] or []) + (q["preQuestGroup"] or [])
                giver = [r for r in item.get("questRewards") or [] if r in pre]
                if giver:
                    out[qid] = (iid, giver[0])
                    break
        db._chain_items = out
    return db._chain_items


def task_text(q):
    """A quest's objective text as one plain sentence ("Help Therylune escape, then
    tell Therysil ... that her sister is safe"), or None."""
    t = (q or {}).get("objectivesText")
    # The first paragraph says the task; later ones are asides ("You have 6 minutes...").
    t = next((x for x in (t if isinstance(t, list) else [t]) if isinstance(x, str) and x.strip()), "")
    t = re.sub(r"\s+", " ", t).strip().rstrip(". ")
    if len(t) > 240:
        t = t.split(". ")[0]          # a long one: its first sentence says the task
    if not t or "$" in t or len(t) > 240:
        return None
    return t


TASK_NOTES = {
    "Taming the Beast": "Taming the Beast: use the Taming Rod on the beast named in your quest log "
                        "(it lives nearby), then come back.",
}


def turnin_fields(db, qid, head, kind, eid):
    """The note (and gameWaypoint) of a class quest's TURNIN. Forever's own class quests
    (forever_class_quests.py) have their turn-in worked out from the chain, so the
    game's marker leads; with no follow-up, nobody knows who takes it."""
    q = db.quest(qid)
    if qid in (getattr(db, "fcq_end_unknown", None) or ()):
        return {"gameWaypoint": True, "note": f"{head}turn in {q['name']}: the game's quest marker shows where."}
    out = {"note": f"{head}turn in {q['name']} to {db.name(kind, eid)}."}
    if qid in (getattr(db, "fcq_quests", None) or ()):
        out["gameWaypoint"] = True
    return out


def insert_class_quests(db, faction, steps, level_range, done_before, class_done, min_quest_level=12,
                        prefer_areas=()):
    """Fit class quest chains into a planned route.

    Each chain goes where the route reaches the chain's level, next to the route
    step nearest the quest giver. Class quests can be anywhere in the world, since
    only that class follows them. Returns (new steps, quest ids added, skipped notes).
    Quests at or below min_quest_level are left to the starter routes (which pass 0).
    An objective found in many zones (Linen Cloth) goes in the first of
    prefer_areas that has it (the starter routes pass their zone and capital).
    """
    lo, hi = level_range
    every_area = set(db.area_to_map)
    p = Planner(db, faction, areas=[], visits=[(0, 99)], level_range=level_range, extra_areas=every_area)
    p.areas = list(prefer_areas) + p.areas
    route_turnins = {s["questId"]: i for i, s in enumerate(steps) if s["action"] == "TURNIN" and s.get("questId")}
    att_points = att_giver_points(db)
    items = chain_items(db)
    # A repeatable quest that hands out the item a chain starts from is the way in.
    item_givers = {giver for _, giver in items.values()}

    def point(kind, eid):
        return p.npc_point(kind, eid) or (att_points.get(eid) if kind == "npc" else None)

    chosen, skipped = {}, []
    for qid, q in db.quests.items():
        if not q["requiredClasses"] or qid in done_before or qid in class_done:
            continue
        ql, rl = q["questLevel"] or 0, q["requiredLevel"] or 0
        if ql <= min_quest_level or ql < lo - 2 or ql > hi + 2 or rl >= hi:
            continue
        if not db.faction_ok(qid, faction) or q["requiredSkill"]:
            continue
        if (q["specialFlags"] or 0) & 1 and qid not in item_givers:
            continue
        if (q["zoneOrSort"] or 0) in HOLIDAY_SORTS:
            continue
        starts = [s for s in db.starters(qid) if s[0] != "item" and db.friendly(*s, faction)]
        ends = [e for e in db.enders(qid) if db.friendly(*e, faction)]
        if not starts and qid in items:
            # Started from an item the previous quest gives: it starts where that one ends.
            starts = [e for e in db.enders(items[qid][1]) if db.friendly(*e, faction)]
        sp = [x for x in (point(k, e) for k, e in starts) if x]
        ep = [x for x in (point(k, e) for k, e in ends) if x]
        if not sp or not ep:
            continue
        targets = p.objective_targets(qid)
        if targets is None:
            skipped.append(f"{qid} {q['name']}: objective can't be placed")
            continue
        races = p.race_filter(qid)
        if races == []:
            continue
        chosen[qid] = dict(start=sp[0], end=ep[0], starts=starts, ends=ends, targets=targets, races=races,
                           classes=[n for b, n in qd.CLASS_BITS.items() if q["requiredClasses"] & b],
                           dungeon=p.dungeon_of.get(qid))

    known = set(done_before) | set(class_done) | set(route_turnins)
    changed = True
    while changed:
        changed = False
        for qid in list(chosen):
            q = db.quest(qid)
            single, group = q["preQuestSingle"] or [], q["preQuestGroup"] or []
            if (single and not any(x in known or x in chosen for x in single)) or \
                    not all(x in known or x in chosen for x in group):
                skipped.append(f"{qid} {q['name']}: needs a quest that isn't on the way")
                del chosen[qid]
                changed = True

    def depth(qid, seen=()):
        q = db.quest(qid)
        pre = [x for x in (q["preQuestSingle"] or []) + (q["preQuestGroup"] or []) if x in chosen and x not in seen]
        return 1 + max((depth(x, seen + (qid,)) for x in pre), default=0)
    order = sorted(chosen, key=lambda qid: (depth(qid), db.quest(qid)["requiredLevel"] or 0, qid))

    inserts, placed = {}, {}
    for qid in order:
        c, q = chosen[qid], db.quest(qid)
        need = q["requiredLevel"] or 1
        pre = (q["preQuestSingle"] or []) + (q["preQuestGroup"] or [])
        earliest = max([route_turnins.get(x, 0) for x in pre] + [placed.get(x, 0) for x in pre] + [0])
        eligible = [j for j in range(earliest, len(steps)) if steps[j].get("_level", 0) >= need] or [len(steps) - 1]
        gmap = db.area_to_map.get(c["start"][0])

        def d(j):
            s = steps[j]
            if s["zoneMapId"] != gmap:
                return 500 + j
            return math.hypot(s["x"] - c["start"][1], s["y"] - c["start"][2])
        at = min(eligible[:15], key=d)
        placed[qid] = at
        who = "/".join(qd.CLASS_NAMES[x] for x in c["classes"])
        head = f"{who}: " + (f"Dungeon ({c['dungeon']}): " if c["dungeon"] else "")
        common = {"questId": qid, "class": c["classes"][0] if len(c["classes"]) == 1 else c["classes"]}
        if c["races"]:
            common["race"] = c["races"]
        if c["dungeon"]:
            common["optional"] = True
            common["dungeon"] = c["dungeon"]
        k, e = c["starts"][0]
        if qid in items and not any(k2 != "item" for k2, _ in db.starters(qid)):
            iid = items[qid][0]
            new = [dict(action="ACCEPT", zoneMapId=gmap, x=round(c["start"][1], 1), y=round(c["start"][2], 1),
                        **common, item=iid, note=f"{head}use {db.items[iid]['name']} from your bags to start "
                                                 f"{q['name']}.")]
        else:
            new = [dict(action="ACCEPT", zoneMapId=gmap, x=round(c["start"][1], 1), y=round(c["start"][2], 1),
                        **common, note=f"{head}accept {q['name']} from {db.name(k, e)}.")]
        for n_i, (label, pt, _) in enumerate(c["targets"]):
            note = TASK_NOTES.get(q["name"]) if label[0] == "task" else None
            s = dict(action="COMPLETE", zoneMapId=db.area_to_map.get(pt[0]), x=round(pt[1], 1), y=round(pt[2], 1),
                     **common, note=head + (note or p.objective_note(qid, [(label, pt, False)])))
            if len(c["targets"]) > 1 and n_i < len(c["targets"]) - 1 and label[0] in ("kill", "collect", "do"):
                s["objective"] = label[1]
                s["objectiveType"], s["objectiveSlot"] = p.objective_slot(qid, label)
            if (qid, str(label)) in p.at_giver and qid in (getattr(db, "fcq_quests", None) or ()):
                s["gameWaypoint"] = True       # Forever's own: AllTheThings doesn't say where
            new.append(s)
        ek, ee = c["ends"][0]
        new.append(dict(action="TURNIN", zoneMapId=db.area_to_map.get(c["end"][0]), x=round(c["end"][1], 1),
                        y=round(c["end"][2], 1), **common, **turnin_fields(db, qid, head, ek, ee)))
        # Repeatable pickups that are there to use when you need them, not
        # steps everyone must do (Water Sapta, for a shaman's water totem).
        if qid in OPTIONAL_REPEATABLE:
            for st in new:
                st["optional"] = True
        inserts.setdefault(at, []).extend(new)

    out = []
    for j, s in enumerate(steps):
        out.append(s)
        out.extend(inserts.get(j, []))
    return out, set(chosen), skipped


OPTIONAL_REPEATABLE = {1103}
