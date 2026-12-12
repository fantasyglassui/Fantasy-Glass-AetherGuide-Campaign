"""Shared helpers for guide packs and the campaign's extra guides.

Packs reuse the campaign's data loader (tools/questdata.py) and planner
helpers (tools/build_route.py): quest givers, objective spots and dungeon
entrances all come from QuestieDB's Forever data. This file adds:

- Router: plans a fixed set of quests (an attunement chain, a reputation's
  quests, a dungeon's quests) in a sensible order anywhere in the world,
  pulling in the quests that lead up to them.
- Item lookups by name (QuestieDB items, then AllTheThings' item export) so
  BUY steps only ever use item IDs that are in the data.
- Lua writers for guides, packs and TOCs.
"""
import math
import pathlib
import re
import sys

TOOLS = pathlib.Path(__file__).resolve().parent.parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import build_route as br  # noqa: E402
import questdata as qd  # noqa: E402

# Kalimdor's zone maps (uiMapId); everything else counts as the Eastern Kingdoms.
# Only used to order travel (staying on one continent before crossing over).
KALIMDOR = {1411, 1412, 1413, 1438, 1439, 1440, 1441, 1442, 1443, 1444, 1445, 1446, 1447, 1448, 1449,
            1450, 1451, 1452, 1454, 1456, 1457, 2482}
# Raids (QuestieDB area IDs): quests that need a raid kill aren't "before raiding".
RAID_AREAS = {2717, 2677, 2159, 1977, 19, 3429, 3428, 3456}   # 19: older Zul'Gurub quests
PVP_AREAS = {2597, 3277, 3358}
CAPITALS = {"Alliance": [1537, 1519, 1657], "Horde": [1637, 1497, 1638]}

ATT_ITEMS = ".contrib/.db/forever/.config/exports/ItemDB.lua"


def continent(map_id):
    return "K" if map_id in KALIMDOR else "E"


def load_att_items(att_root):
    """{itemId: {name, q (quality), iLvl, class, ...}} from AllTheThings' item export (read as text)."""
    path = pathlib.Path(att_root) / ATT_ITEMS
    out = {}
    for m in re.finditer(r'^\[(\d+)\]=\{(.*)\},?\s*$', path.read_text(), re.M):
        d = {}
        for k, v in re.findall(r'(\w+)=("(?:[^"\\]|\\.)*"|[^,]+)', m.group(2)):
            if v.startswith('"'):
                d[k] = v[1:-1].replace('\\"', '"')
            elif re.fullmatch(r"-?\d+", v):
                d[k] = int(v)
            else:
                d[k] = v
        out[int(m.group(1))] = d
    return out


def find_item(db, att, name):
    """The item ID for an exact item name, from QuestieDB's items or AllTheThings' export.
    Raises if the name isn't in either (never guess an ID)."""
    ids = sorted(i for i, it in db.items.items() if it.get("name") == name)
    if not ids and att:
        ids = sorted(i for i, it in att.items() if it.get("name") == name)
    if not ids:
        raise KeyError(f"item not in the data: {name}")
    return ids[0]


def item_name(db, att, iid):
    it = db.items.get(iid) or {}
    return it.get("name") or (att or {}).get(iid, {}).get("name") or f"item {iid}"


def dist(a, b):
    return math.hypot(a[1] - b[1], a[2] - b[2])


class Router:
    """Plans a set of quests for one faction anywhere in the world.

    Greedy, nearest first: pickups, objectives and turn-ins in the current
    zone, then the same continent, then the other one. Objectives inside a
    dungeon point at its entrance (build_route's rule), and so do quest givers
    and turn-ins only met inside one. Quests that start from a dropped item
    point at where the item drops.
    """

    def __init__(self, db, faction, dungeon_optional=True, att_world=None):
        self.db, self.faction = db, faction
        # AllTheThings' quest giver positions (campaign PR #8's att_world.json), used
        # only where QuestieDB has no position for a quest's giver.
        self.att_world = att_world or {}
        self.p = br.Planner(db, faction, areas=[], visits=[(0, 99)], level_range=(1, 60),
                            extra_areas=set(db.area_to_map) | set(db.dungeon_area))
        self.dungeon_optional = dungeon_optional
        self.skipped = {}
        self._info = {}
        self.att_placed = set()     # (qid, label) objectives placed at AllTheThings' coord
        self.raid_names = {db.dungeons[a][0] for a in RAID_AREAS if a in db.dungeons}
        # Dungeon bundles: pick everything up before going in.
        self.hold_dungeon = False
        self.entrances = {(z, x, y) for _, _, _, locs in db.dungeons.values() for z, x, y in locs}

    # -- places ------------------------------------------------------------
    def place(self, kind, eid, near=None):
        """(point, dungeon name or None) for an NPC or object; dungeon entrance if only met inside."""
        if kind == "npc" and not self.usable_npc(eid):
            return None, None
        # build_route.NEAR_ENTRANCE NPCs (Franclorn) stand by a dungeon's entrance:
        # keep them labelled as that dungeon's, as below.
        pt = None if (kind, eid) in br.NEAR_ENTRANCE else self.p.npc_point(kind, eid, near=near)
        if pt:
            return pt, None
        for area in sorted(self.db.spawn_areas(kind, eid)):
            d = self.db.dungeon_area.get(area)
            if d:
                name, _, _, locs = self.db.dungeons[d]
                if locs:
                    z, x, y = locs[0]
                    return (z, x, y), name
        return None, None

    def usable_npc(self, eid):
        """Friendly to us, or neutral with no faction given (Emberstrife and other
        quest dragons): QuestieDB leaves those blank. Never the other faction's NPCs."""
        f = ((self.db.npcs.get(eid) or {}).get("friendlyToFaction") or "").strip()
        return f == "" or ("A" if self.faction == "Alliance" else "H") in f

    def att_point(self, qid):
        """(point, giver name) from AllTheThings for this quest's giver, or (None, None)."""
        q = self.att_world.get(str(qid))
        if not q:
            return None, None
        for m, x, y in q.get("points") or []:
            area = self.db.map_to_area.get(m)
            if area:
                return (area, x, y), q.get("giverName")
        return None, None

    def att_objective(self, qid, target):
        """An objective QuestieDB has no spawn for is put at the quest giver
        (build_route's at_giver). Where AllTheThings says where it's done (the
        objective's coord: Dagun the Ravenous in Dustwallow Marsh), go there
        instead; otherwise the step keeps the giver and carries gameWaypoint."""
        label = target[0]
        if (qid, str(label)) not in self.p.at_giver or not label[1]:
            return target
        q = self.att_world.get(str(qid)) or {}
        for o in q.get("objectives") or []:
            names = {self.db.name("npc", n) for n in o.get("npcs") or []}
            names |= {(self.db.items.get(i) or {}).get("name") for i in o.get("items") or []}
            names |= {self.db.name("object", x) for x in o.get("objects") or []}
            if label[1] not in names:
                continue
            for m, x, y in o.get("points") or []:
                area = self.db.map_to_area.get(m)
                if area:
                    self.att_placed.add((qid, str(label)))
                    return (label, (area, x, y), target[2])
        return target

    def guessed(self, qid, labels):
        """gameWaypoint for objectives we could only put at the quest giver."""
        return True if any((qid, str(lb)) in self.p.at_giver and (qid, str(lb)) not in self.att_placed
                           for lb in labels) else None

    def quest_dungeon(self, qid):
        """(entrance point, dungeon name) when the quest's own zone is a dungeon or raid."""
        z = (self.db.quest(qid) or {}).get("zoneOrSort") or 0
        d = self.db.dungeon_area.get(z)
        if d and self.db.dungeons[d][3]:
            zz, x, y = self.db.dungeons[d][3][0]
            return (zz, x, y), self.db.dungeons[d][0]
        return None, None

    def item_source(self, iid):
        """(point, dungeon name, dropped-by name) for a quest-starting item."""
        item = self.db.items.get(iid) or {}
        for kind, key in (("npc", "npcDrops"), ("object", "objectDrops")):
            for eid in item.get(key) or []:
                pts = self.p.entity_points(kind, eid)
                if pts:
                    return pts[0], None, self.db.name(kind, eid)
                for area in sorted(self.db.spawn_areas(kind, eid)):
                    d = self.db.dungeon_area.get(area)
                    if d and self.db.dungeons[d][3]:
                        z, x, y = self.db.dungeons[d][3][0]
                        return (z, x, y), self.db.dungeons[d][0], self.db.name(kind, eid)
        return None, None, None

    # -- quests --------------------------------------------------------------
    def info(self, qid):
        if qid in self._info:
            return self._info[qid]
        self._info[qid] = None
        db, q = self.db, self.db.quest(qid)
        why = None
        if not q:
            why = "not in the data"
        elif not db.faction_ok(qid, self.faction):
            why = "other faction"
        if why:
            self.skipped[qid] = why
            return None
        starts = []
        for k, e in db.starters(qid):
            if k == "item":
                pt, dn, who = self.item_source(e)
                if not pt:
                    drops = [self.db.name("npc", n) for n in (self.db.items.get(e) or {}).get("npcDrops") or []]
                    # A dungeon quest's item drops inside it; otherwise AllTheThings' spot.
                    pt, dn = self.quest_dungeon(qid)
                    who2 = None
                    if not pt:
                        pt, who2 = self.att_point(qid)
                    who = drops[0] if drops else (who2 or "monsters here")
                if pt:
                    starts.append({"kind": k, "id": e, "point": pt, "inside": dn, "from": who})
            else:
                pt, dn = self.place(k, e)
                if pt:
                    starts.append({"kind": k, "id": e, "point": pt, "inside": dn})
        if not starts:
            # QuestieDB has no position for the giver: AllTheThings' position, else
            # the entrance of the dungeon the quest belongs to.
            for k, e in db.starters(qid):
                if k == "item" or (k == "npc" and not self.usable_npc(e)):
                    continue
                pt, who = self.att_point(qid)
                if pt:
                    starts.append({"kind": k, "id": e, "point": pt, "inside": None, "source": "att"})
                    break
                pt, dn = self.quest_dungeon(qid)
                if pt:
                    starts.append({"kind": k, "id": e, "point": pt, "inside": dn, "source": "entrance"})
                    break
        ends = []
        for k, e in db.enders(qid):
            pt, dn = self.place(k, e)
            if pt:
                ends.append({"kind": k, "id": e, "point": pt, "inside": dn})
        if not ends:
            for k, e in db.enders(qid):
                if k == "npc" and not self.usable_npc(e):
                    continue
                # The same NPC gives this or another quest at a known spot.
                same = [s for s in starts if (s["kind"], s["id"]) == (k, e)]
                if not same:
                    for other in ((self.db.npcs if k == "npc" else self.db.objects).get(e) or {}).get("questStarts") or []:
                        pt, _ = self.att_point(other)
                        if pt and other != qid:
                            same = [{"point": pt, "inside": None, "source": "att"}]
                            break
                if same:
                    ends.append({"kind": k, "id": e, "point": same[0]["point"], "inside": same[0]["inside"],
                                 "source": same[0].get("source", "att")})
                    break
                pt, dn = self.quest_dungeon(qid)
                if pt:
                    ends.append({"kind": k, "id": e, "point": pt, "inside": dn, "source": "entrance"})
                    break
        targets = self.p.objective_targets(qid)
        if targets:
            targets = [self.att_objective(qid, t) for t in targets]
        entrance, dname = self.quest_dungeon(qid)
        if entrance:
            locs = self.db.dungeons[self.db.dungeon_area[q["zoneOrSort"]]][3]
            spots = {(z, x, y) for z, x, y in locs}
            if targets is None:
                # A dungeon quest whose objectives have no positions: they're inside.
                self.p.dungeon_of[qid] = dname
                targets = [(("do", f"Do the objectives inside {dname}"), entrance, False)]
            elif any(t[1] in spots for t in targets):
                # Part of it is inside the dungeon: the rest is too (an outdoor NPC
                # sharing a name with the dungeon one isn't the target).
                targets = [(t[0], t[1] if t[1] in spots else entrance, t[2]) for t in targets]
        races = self.p.race_filter(qid)
        if not starts:
            why = "no quest giver we can reach"
        elif not ends:
            why = "no turn-in we can reach"
        elif targets is None:
            why = "objectives can't be placed"
        elif races == []:
            why = "race restriction we can't express"
        if why:
            self.skipped[qid] = why
            return None
        # Plain NPC givers first: item starts are a fallback.
        starts.sort(key=lambda s: (s["kind"] == "item", s["inside"] is not None))
        classes = [n for b, n in qd.CLASS_BITS.items() if (q["requiredClasses"] or 0) & b]
        dungeon = self.p.dungeon_of.get(qid) or next((s["inside"] for s in starts + ends if s["inside"]), None)
        c = {"races": races, "classes": classes or None, "dungeon": dungeon, "warn": br.QUEST_WARN.get(qid),
             "group": any(t[2] for t in targets) and not dungeon,
             "starts": starts, "ends": ends, "targets": targets}
        self._info[qid] = c
        return c

    def prereqs(self, qid):
        q = self.db.quest(qid)
        group = [p for p in (q["preQuestGroup"] or []) if self.db.quest(p) and self.db.faction_ok(p, self.faction)]
        single = [p for p in (q["preQuestSingle"] or []) if self.db.quest(p) and self.db.faction_ok(p, self.faction)]
        return group, single

    def closure(self, targets, done=()):
        """Targets plus everything they need, in dependency order. Quests that
        can't be routed (and anything that needs them) are left out and listed
        in self.skipped."""
        order, state = [], {}

        def visit(qid):
            if qid in done:
                return True
            if qid in state:
                return state[qid]
            state[qid] = False
            if not self.info(qid):
                return False
            group, single = self.prereqs(qid)
            ok = all(visit(p) for p in group)
            if ok and single:
                ok = any(p in order or p in done for p in single) or any(visit(p) for p in single)
            if not ok:
                self.skipped.setdefault(qid, "needs a quest that can't be routed")
                return False
            state[qid] = True
            order.append(qid)
            return True

        for t in targets:
            visit(t)
        return order

    # -- notes ---------------------------------------------------------------
    def prefix(self, c):
        if c.get("dungeon") in self.raid_names:
            head = f"Raid ({c['dungeon']}): "
        elif c.get("dungeon"):
            head = f"Dungeon ({c['dungeon']}): "
        elif c.get("group"):
            head = "Group quest: "
        else:
            head = ""
        if c.get("classes"):
            head = "/".join(qd.CLASS_NAMES[x] for x in c["classes"]) + ": " + head
        return head

    def fields(self, c):
        f = {"race": c["races"]}
        if c.get("classes"):
            f["class"] = c["classes"][0] if len(c["classes"]) == 1 else c["classes"]
        if c.get("warn"):
            f["warn"] = c["warn"]
        if c.get("dungeon"):
            f["dungeon"] = c["dungeon"]
            if self.dungeon_optional:
                f["optional"] = True
        elif c.get("group"):
            f["groupSize"] = 5
            f["optional"] = True if self.dungeon_optional else None
        return f

    # -- planning ------------------------------------------------------------
    def route(self, quests, done=(), start=None, extra_notes=None):
        """Steps for `quests` (already in dependency order, e.g. from closure())."""
        db = self.db
        extra_notes = extra_notes or {}
        cands = {q: self.info(q) for q in quests if self.info(q)}
        done = set(done)
        active, ready, steps = {}, set(), []
        pos = start
        has_accept = False

        def emit(action, point, **kw):
            s = {"action": action, "zoneMapId": db.area_to_map.get(point[0]),
                 "x": round(point[1], 1), "y": round(point[2], 1)}
            s.update({k: v for k, v in kw.items() if v is not None})
            steps.append(s)

        def available(qid):
            if qid in done or qid in active:
                return False
            q = db.quest(qid)
            group, single = self.prereqs(qid)
            group = [p for p in group if p in cands or p in done]
            single_known = [p for p in single if p in cands or p in done]
            if not all(p in done for p in group):
                return False
            if single_known and not any(p in done for p in single_known):
                return False
            if any(e in done or e in active for e in (q["exclusiveTo"] or [])):
                return False
            if q.get("parentQuest") and q["parentQuest"] not in active:
                return False
            return True

        def cost(pt, kind):
            if pos is None:
                d = 0
            elif pt[0] == pos[0]:
                d = dist(pt, pos)
            elif continent(db.area_to_map.get(pt[0])) == continent(db.area_to_map.get(pos[0])):
                d = 300
            else:
                d = 600
            if self.hold_dungeon and has_accept and (kind != 1 or pt in self.entrances):
                d += 10000          # take every pickup first
            return d * (0.8 if kind == 0 else 1.0)

        def where(s):
            if s.get("source") == "entrance":
                return f", near the way into {s['inside']}."
            return f" inside {s['inside']}." if s["inside"] else "."

        def accept(qid, s):
            c = cands[qid]
            q = db.quest(qid)
            if s["kind"] == "item":
                inside = f" inside {s['inside']}" if s["inside"] else ""
                note = (f"Loot {item_name(db, None, s['id'])} from {s['from']}{inside}, then right-click it "
                        f"to start {q['name']}.")
                emit("ACCEPT", s["point"], questId=qid, item=s["id"], **self.fields(c),
                     note=self.prefix(c) + note)
            else:
                note = f"Accept {q['name']} from {db.name(s['kind'], s['id'])}" + where(s)
                emit("ACCEPT", s["point"], questId=qid, **self.fields(c),
                     note=extra_notes.get(("ACCEPT", qid)) or self.prefix(c) + note)
            active[qid] = list(range(len(c["targets"])))
            if not c["targets"]:
                ready.add(qid)

        def turnin(qid, e):
            c = cands[qid]
            q = db.quest(qid)
            note = f"Turn in {q['name']} to {db.name(e['kind'], e['id'])}" + where(e)
            extra = extra_notes.get(("TURNIN", qid))
            emit("TURNIN", e["point"], questId=qid, **self.fields(c),
                 note=self.prefix(c) + note + (" " + extra if extra else ""))
            ready.discard(qid)
            active.pop(qid, None)
            done.add(qid)

        def nameable(t):
            """A target that gets its own COMPLETE step when the quest has others left."""
            return t[0][0] in ("kill", "collect", "do", "use") and bool(t[0][1])

        def here(point):
            progress = True
            while progress:
                progress = False
                for qid in sorted(ready):
                    for e in cands[qid]["ends"]:
                        if e["point"][0] == point[0] and dist(e["point"], point) <= br.NEAR:
                            turnin(qid, e)
                            progress = True
                            break
                for qid in sorted(active):
                    if qid in ready:
                        continue
                    tg = cands[qid]["targets"]
                    at = [i for i in active[qid] if tg[i][1][0] == point[0] and dist(tg[i][1], point) <= br.NEAR]
                    # An objective a step can't name on its own (explore an area) is
                    # left for the quest's last COMPLETE step, which names it
                    # (unless everything left is done right here).
                    if len(at) < len(active[qid]) and any(nameable(tg[i]) for i in active[qid]):
                        at = [i for i in at if nameable(tg[i])]
                    elif at:
                        at = list(active[qid])      # the rest are done together, from here
                    if not at:
                        continue
                    left = [i for i in active[qid] if i not in at]
                    c = cands[qid]
                    if left:
                        for i in at:
                            label = tg[i][0]
                            if label[0] in ("kill", "collect", "do") and label[1]:
                                okind, oslot = self.p.objective_slot(qid, label)
                                emit("COMPLETE", point, questId=qid, objective=label[1], objectiveType=okind,
                                     objectiveSlot=oslot, **self.fields(c), gameWaypoint=self.guessed(qid, [label]),
                                     note=self.prefix(c) + self.p.objective_note(qid, [tg[i]]))
                            elif label[0] == "use" and label[1]:
                                # Objects to use (Midsummer's flames): one step per place,
                                # done when that objective is.
                                slot = 1 + sum(1 for j in range(i) if tg[j][0][0] == "use")
                                emit("COMPLETE", point, questId=qid, objective=label[1], objectiveType="object",
                                     objectiveSlot=slot, **self.fields(c), gameWaypoint=self.guessed(qid, [label]),
                                     note=self.prefix(c) + self.p.objective_note(qid, [tg[i]]))
                    else:
                        last = [tg[i] for i in at] if len(at) < len(tg) else tg
                        emit("COMPLETE", point, questId=qid, **self.fields(c),
                             gameWaypoint=self.guessed(qid, [t[0] for t in last]),
                             note=extra_notes.get(("COMPLETE", qid)) or
                             self.prefix(c) + self.p.objective_note(qid, last))
                        ready.add(qid)
                    active[qid] = left
                    progress = True
                for qid in quests:
                    if qid not in cands or not available(qid):
                        continue
                    for s in cands[qid]["starts"]:
                        if s["point"][0] == point[0] and dist(s["point"], point) <= br.NEAR:
                            accept(qid, s)
                            progress = True
                            break

        def state():
            # Everything here() can change: a step, a pickup, an objective done,
            # a quest ready or handed in.
            return len(steps), len(done), len(ready), tuple(sorted((q, tuple(v)) for q, v in active.items()))

        guard = 0
        while guard < 5000:
            guard += 1
            options = []
            for qid in quests:
                if qid in cands and available(qid) and len(active) < br.LOG_LIMIT:
                    for s in cands[qid]["starts"]:
                        options.append((s["point"], 1))
            for qid, left in active.items():
                if qid in ready:
                    options += [(e["point"], 0) for e in cands[qid]["ends"]]
                else:
                    tg = cands[qid]["targets"]
                    named = [i for i in left if nameable(tg[i])]
                    options += [(tg[i][1], 2) for i in (named or left)]
            if not options:
                break
            has_accept = any(o[1] == 1 and o[0] not in self.entrances for o in options)
            target = min(options, key=lambda o: cost(o[0], o[1]))[0]
            pos = target
            before = state()
            here(pos)
            if state() == before:
                break               # nothing could happen there after all
        self.unrouted = [q for q in quests if q in cands and q not in done]
        return steps


# -- Lua output ------------------------------------------------------------------
STEP_ORDER = ["action", "factionId", "questId", "objective", "objectiveType", "objectiveSlot", "itemId", "count", "item",
              "itemName", "object", "objectName",
              "zoneMapId", "x", "y", "level", "hearth", "radius", "class", "race", "faction", "rep", "dungeon",
              "groupSize", "optional", "gameWaypoint", "minLevel", "pre", "preNeed", "excl", "warn", "repGoal",
              "repReward", "sells", "rewardItems", "luck", "look", "note"]
GUIDE_ORDER = ["id", "title", "category", "pack", "kind", "purpose", "reputationFactionId", "autoSelect", "faction", "minLevel", "maxLevel", "nextGuideId",
               "protected", "repeatable", "eventTitle", "rewards"]


def val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(val(x) for x in v) + " }"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {val(x)}" for k, x in v.items()) + " }"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


def guide_lua(guide, steps):
    lines = ["AetherGuide:RegisterGuide({"]
    for k in GUIDE_ORDER:
        if guide.get(k) is not None:
            lines.append(f"    {k} = {val(guide[k])},")
    lines.append("    steps = {")
    for s in steps:
        unknown = set(s) - set(STEP_ORDER) - {"_level"}
        assert not unknown, f"unknown step fields {unknown}"
        parts = [f"{k} = {val(s[k])}" for k in STEP_ORDER if s.get(k) is not None]
        lines.append("        { " + ", ".join(parts) + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)


def file_header(path_label, generator):
    return (f"-- {path_label}\n"
            f"-- Generated by {generator} from QuestieDB's Forever data. Edit the generator, not this file.\n"
            "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n")


def pack_lua(meta, guide_ids):
    m = dict(meta, guides=list(guide_ids))
    lines = ["AetherGuide:RegisterPack({"]
    for k in ("id", "title", "version", "kind", "addon", "routeSchema", "author", "guides"):
        if m.get(k) is not None:
            lines.append(f"    {k} = {val(m[k])},")
    lines.append("})")
    return "\n".join(lines)


def add_requirements(db, faction, steps):
    """pre/preNeed/excl/minLevel on each ACCEPT (same rule as the campaign)."""
    import generate
    generate.add_requirements(db, faction, steps, {})
    # A quest can't be taken before its prerequisites can (Ruined Kegs, 8409, says 25
    # but needs Rotten Eggs at 30): raise minLevel to the lowest level that could
    # have finished enough of them.
    for s in steps:
        pre = s.get("pre") if s["action"] == "ACCEPT" else None
        if not pre or not s.get("minLevel"):  # no level in the data: leave it open
            continue
        lv = sorted(((db.quest(q) or {}).get("requiredLevel") or 0) for q in pre)
        need = min(s.get("preNeed") or len(lv), len(lv))
        floor = lv[need - 1]
        if floor > (s.get("minLevel") or 0):
            s["minLevel"] = floor


def check_coords(steps):
    for s in steps:
        assert s.get("zoneMapId"), s
        assert 0 <= s["x"] <= 100 and 0 <= s["y"] <= 100, s
