"""Routes through Forever's new zones (Riverglades, Shen'dralas, Mount Hyjal).

These zones aren't in QuestieDB yet, so they come from AllTheThings' data
(tools/data/new_zones.json, made by att_import.py). That data has each quest's
giver and where the giver stands, but not the turn-in NPC or where the
objectives are, so:

- turn-ins: when another quest follows this one, the next quest's giver is
  where this one is handed in (that's how chains work); otherwise the quest
  goes back to its own giver. Steps are marked gameWaypoint, so in game the
  arrow follows the quest's own waypoint and only falls back to this guess.
- objectives: COMPLETE steps point at the quest giver's area (Forever has no quest
  objective markers for add-ons), and keep gameWaypoint in case it gets them.

Play is hub by hub: take every quest a hub offers, do them, hand them in,
then move to the nearest hub with work.
"""
import math

import build_route as br

LOG_LIMIT = 20
HUB = 6.0                 # map units: quest givers this close count as one hub
# Group quests named by Wowhead and the zone guides as elite.
ELITE = {"King of the Wild Plains", "Hail the Dragonslayer", "Twilight No More!", "Bloodmaster's Ring",
         "Bring Me His Head"}


def dist(a, b):
    if a[0] != b[0]:
        return 1000.0
    return math.hypot(a[1] - b[1], a[2] - b[2])


class ZoneRoute:
    def __init__(self, zone, data, faction, level, done, xp=0, include_rep=False, dungeon_quests=()):
        self.zone, self.faction = zone, faction
        self.map = data["uiMapId"]
        self.level, self.xp = level, xp
        self.done = set(done)
        self.steps = []
        quests = list(data["quests"]) + [q for q in dungeon_quests if not q.get("notInGame")]
        allq = {q["id"]: q for q in quests}
        self.quests = {}
        for q in quests:
            if q["faction"] not in (None, faction) or q["repeatable"] or q["classes"]:
                continue
            if q["minReputation"] and not include_rep:
                continue
            if not q["points"]:
                continue
            self.quests[q["id"]] = q
        # Prerequisites that can never be met here (rep-gated, other faction) drop their follow-ups.
        changed = True
        while changed:
            changed = False
            for qid, q in list(self.quests.items()):
                if any(p not in self.quests and p not in self.done and p in allq for p in q["pre"]):
                    del self.quests[qid]
                    changed = True
        self.followers = {}
        for q in self.quests.values():
            for p in q["pre"]:
                self.followers.setdefault(p, []).append(q)
        self.fps = [f for f in data.get("flightPoints", []) if f["faction"] in (None, faction)]

    # -- quest facts ---------------------------------------------------------
    def giver_point(self, q, near=None):
        pts = [p for p in q["points"] if p[0] == self.map] or q["points"]
        return min(pts, key=lambda p: dist(p, near)) if near else pts[0]

    def turnin(self, q):
        """(point, npc name or None, inferred from a follow-up?)"""
        if q.get("turninTo"):
            return q["turninTo"][0], q["turninTo"][1], True
        nxt = [f for f in self.followers.get(q["id"], []) if f["giver"] and not f["giverIsItem"]]
        if nxt:
            f = nxt[0]
            return self.giver_point(f), f.get("giverName"), True
        return self.giver_point(q), q.get("giverName") if q["giver"] else None, False

    def available(self, q, active):
        if q["id"] in self.done or q["id"] in active:
            return False
        if (q["minLevel"] or 0) > self.level:
            return False
        if any(a in self.done or a in active for a in q["altQuests"]):
            return False
        pre = q["pre"]
        if pre:
            have = sum(1 for p in pre if p in self.done)
            need = q["preNeeded"] or len(pre)
            if have < need:
                return False
        return True

    def gain(self, q):
        qlvl = (q["minLevel"] or self.level) + 2          # ATT has the minimum level; quests sit ~2 above it
        full = 2100 + max(0, qlvl - 30) * 130 + max(0, qlvl - 40) * 70
        if not q["objectives"]:
            full *= 0.15                                   # talk-to and delivery quests pay a fraction
        diff = self.level - qlvl
        factor = 1.0 if diff <= 5 else {6: 0.8, 7: 0.6, 8: 0.4, 9: 0.2}.get(diff, 0.1)
        self.xp += full * factor * br.KILL_XP_FACTOR
        while self.level < 60 and self.xp >= br.XP_TO_NEXT[self.level]:
            self.xp -= br.XP_TO_NEXT[self.level]
            self.level += 1

    # -- steps ---------------------------------------------------------------
    def emit(self, action, point, **kw):
        s = {"action": action}
        if point:
            s.update(zoneMapId=point[0], x=round(point[1], 1), y=round(point[2], 1))
        else:
            s["zoneMapId"] = self.map
        s.update({k: v for k, v in kw.items() if v is not None})
        self.steps.append(s)

    def flags(self, q):
        if q.get("dungeon"):
            return {"optional": True, "dungeon": q["dungeon"]}
        if q["name"] in ELITE:
            return {"optional": True, "warn": "Elite enemies: bring a group."}
        return {}

    def label(self, q):
        if q.get("dungeon"):
            return f"Dungeon ({q['dungeon']}): "
        return ("Group quest (skip if you're solo): " if q["name"] in ELITE else "")

    @staticmethod
    def start_fields(q):
        """item/object on a pickup that starts from an item or an object."""
        if q.get("giverItem"):
            return {"item": q["giverItem"], "itemName": q.get("giverItemName")}
        if q.get("giverObject"):
            return {"object": q["giverObject"], "objectName": q.get("giverObjectName")}
        return {}

    def plan(self, entry_note):
        active, ready = {}, set()
        pos = None
        learned_fp = False
        guard = 0
        while guard < 5000:
            guard += 1
            avail = [q for q in self.quests.values() if self.available(q, active)]
            options = []
            if len(active) < LOG_LIMIT:
                options += [(self.giver_point(q, pos), "accept", q) for q in avail]
            options += [(self.turnin(self.quests[qid])[0], "turnin", self.quests[qid]) for qid in ready]
            if not options:
                pending = [qid for qid in active if qid not in ready]
                if pending:
                    self.do_objectives(pending, ready)
                    continue
                blocked = [q for q in self.quests.values()
                           if q["id"] not in self.done and q["id"] not in active
                           and (q["minLevel"] or 0) > self.level
                           and all(p in self.done for p in q["pre"][: q["preNeeded"] or len(q["pre"])])]
                if blocked:
                    need = min(q["minLevel"] for q in blocked)
                    self.emit("GRIND", pos, level=need,
                              note=f"Kill monsters around here until you reach level {need}.")
                    while self.level < need:
                        self.xp = 0
                        self.level += 1
                    continue
                break
            if pos is None:
                first = min(options, key=lambda o: (o[1] != "accept", o[0][1]))[0]
                self.emit("TRAVEL", first, radius=60, optional=True, note=entry_note)
                pos = first
            point, kind, _ = min(options, key=lambda o: (dist(o[0], pos) * (0.8 if o[1] == "turnin" else 1.0)))
            # Moving to a new hub with quests still to do: do them first.
            pending = [qid for qid in active if qid not in ready]
            if pending and dist(point, pos) > HUB and kind == "accept":
                self.do_objectives(pending, ready)
                continue
            pos = point
            if not learned_fp:
                for f in self.fps:
                    if dist(f["point"], pos) <= HUB * 2:
                        self.emit("FLY", f["point"], optional=True,
                                  note=f"Talk to {f['name']} to learn the flight path.")
                        learned_fp = True
                        break
            # Everything at this hub: turn-ins first (they unlock follow-ups), then accepts.
            progress = True
            while progress:
                progress = False
                for qid in sorted(ready, key=lambda i: dist(self.turnin(self.quests[i])[0], pos)):
                    q = self.quests[qid]
                    tp, npc, inferred = self.turnin(q)
                    if dist(tp, pos) > HUB:
                        continue
                    who = f" to {npc}" if npc else ""
                    self.emit("TURNIN", tp, questId=qid, gameWaypoint=True, **self.flags(q),
                              note=self.label(q) + f"Turn in {q['name']}{who}.")
                    ready.discard(qid)
                    del active[qid]
                    self.done.add(qid)
                    self.gain(q)
                    progress = True
                for q in sorted((q for q in self.quests.values() if self.available(q, active)),
                                key=lambda q: dist(self.giver_point(q, pos), pos)):
                    gp = self.giver_point(q, pos)
                    if dist(gp, pos) > HUB or len(active) >= LOG_LIMIT:
                        continue
                    if q["giver"] and not q["giverIsItem"]:
                        how = f"from {q['giverName']}" if q.get("giverName") else "from the quest giver where the arrow points"
                        note = f"Accept {q['name']} {how}" + (f" inside {q['dungeon']}." if q.get("giverInside") else ".")
                    elif q.get("giverItem") and q.get("dungeon"):
                        note = (f"Loot {q.get('giverItemName') or 'the item'} inside {q['dungeon']} "
                                f"and use it to start {q['name']}.")
                    elif q.get("giverObject"):
                        note = f"Click the {q.get('giverObjectName') or 'object'} where the arrow points to accept {q['name']}."
                    else:
                        note = f"Accept {q['name']}: it starts from an item or object where the arrow points."
                    self.emit("ACCEPT", gp, questId=q["id"], **self.flags(q), **self.start_fields(q),
                              note=self.label(q) + note)
                    active[q["id"]] = True
                    if not q["objectives"]:
                        ready.add(q["id"])        # talk-to and delivery quests: go straight to the turn-in
                    progress = True
        return self.steps

    def do_objectives(self, pending, ready):
        for qid in pending:
            q = self.quests[qid]
            # WoW: Forever doesn't give add-ons quest objective markers, so point at
            # where the quest was given: objectives in these zones are close by.
            # gameWaypoint stays on in case a later client adds the markers.
            if q.get("dungeon"):
                self.emit("COMPLETE", q["entrance"], questId=qid, **self.flags(q),
                          note=self.label(q) + f"{q['name']}: do the objectives in your quest log "
                                               f"inside {q['dungeon']}.")
                ready.add(qid)
                continue
            spot = self.giver_point(q) if q["points"] else None
            self.emit("COMPLETE", spot, questId=qid, gameWaypoint=True, **self.flags(q),
                      note=self.label(q) + f"{q['name']}: do the objectives in your quest log. "
                                           f"They're in the area around where you got the quest.")
            ready.add(qid)


def dungeon_quests(data, name, entrance, zone_map):
    """Quests of one of Forever's new dungeons (att_import.py's new_dungeons.json),
    in this module's quest shape, for a dungeon inside a new zone (Krol'dok
    Stronghold in the Riverglades). Objectives point at the entrance; a giver
    with no position is met inside; a quest that starts from an item drops
    inside. Quests whose giver stands outside this zone are left out."""
    out = []
    for q in data["dungeons"][name]["quests"]:
        if q.get("notInGame") or q["repeatable"] or q.get("minReputation"):
            continue
        points = [p for p in q["points"] if p[0] == zone_map]
        if q["points"] and not points:
            continue
        inside = not points
        if inside and not q["giver"] and not q.get("startItem"):
            continue
        out.append({
            "id": q["id"], "name": q["name"], "zone": name, "giver": q["giver"], "giverName": q["giverName"],
            "giverIsItem": not q["giver"], "giverItem": q.get("startItem"),
            "giverItemName": q.get("startItemName"), "giverObject": None, "giverInside": bool(inside and q["giver"]),
            "points": points or [list(entrance)], "faction": q["faction"], "minLevel": q["minLevel"],
            "pre": q["pre"], "preNeeded": q["preNeeded"], "repeatable": False, "breadcrumb": False,
            "altQuests": q["altQuests"], "minReputation": None, "objectives": len(q["objectives"]),
            "classes": q["classes"], "dungeon": name, "entrance": list(entrance),
        })
    # Turn-in: the next quest's giver (worked out before talk-to quests are dropped,
    # so it matches att_dungeons.py), else back to the giver.
    for q in out:
        nxt = [f for f in out if q["id"] in f["pre"] and f["giver"]]
        if nxt:
            q["turninTo"] = (nxt[0]["points"][0], nxt[0]["giverName"])
    # A talk-to quest with no follow-up: ATT doesn't say who takes it, so leave it out.
    led = {p for q in out for p in q["pre"]}
    return [q for q in out if q["objectives"] or q["id"] in led]
