"""Quests of Forever's new dungeons, from AllTheThings' data, in QuestieDB's shape.

QuestieDB's Forever tables have the new dungeons' entrances (Hall of Thanes,
Ruins of Lordaeron, City of Dalaran, ...) but none of their quests or NPCs.
AllTheThings (MIT licence) has them: att_import.py writes them to
tools/data/new_dungeons.json, with the zone quests that lead to them. This
module adds those quests to a loaded questdata.DB as if QuestieDB had them,
so the planner routes them like the classic dungeon chains (picked up on the
way, objectives at the entrance, turned in after).

What ATT records and what is worked out here:

- quest giver and where it stands: from ATT. A giver ATT gives no position for
  is met inside the dungeon (ATT files those quests under the dungeon), so the
  step points at the entrance and its note says "inside". Givers QuestieDB
  already knows (classic NPCs) keep QuestieDB's position.
- quests that start from an item (ATT's "qs"): the item drops inside the
  dungeon, so the pickup is at the entrance, with item = <itemId> on the step.
- objectives: ATT names the creatures, items and objects; ones QuestieDB knows
  are placed where QuestieDB has them, the rest are inside the dungeon.
- turn-in NPC: ATT doesn't record it. When another quest follows this one, the
  quest is handed in to the next quest's giver (that's how chains work);
  otherwise it goes back to its own giver. Those steps carry gameWaypoint, as
  in the new zones, and the quest IDs are in DB.att_inferred_end.
- XP: QuestieDB's XP table doesn't have these quests; each gets the median XP
  of QuestieDB's quests of the same level (a quarter of it for talk-to quests).

Quests ATT marks as not in the game yet, reputation-gated and repeatable ones,
and ones whose giver isn't known at all are left out (their follow-ups too).
"""
import json
import pathlib
import statistics

import questdata as qd

DATA = pathlib.Path(__file__).parent / "data/new_dungeons.json"
RACE_BITS = {"HUMAN": 1, "ORC": 2, "DWARF": 4, "NIGHTELF": 8, "UNDEAD": 16, "TAUREN": 32, "GNOME": 64, "TROLL": 128}
CLASS_BITS = {v: k for k, v in qd.CLASS_BITS.items()}
# IDs for stand-ins ("somewhere inside <dungeon>") never collide with game IDs.
INSIDE_BASE = 990000000


def load(path=DATA):
    return json.loads(pathlib.Path(path).read_text())


def all_quests(data):
    """[(quest, dungeon name or None)] for every imported quest."""
    out = [(q, name) for name, d in data["dungeons"].items() for q in d["quests"]]
    return out + [(q, None) for q in data["leadIns"]]


def quests_of(data, dungeons):
    """IDs of the quests filed under these dungeons, and the zone quests leading to them."""
    ids = {q["id"] for name in dungeons for q in data["dungeons"][name]["quests"]}
    lead = {q["id"]: q for q in data["leadIns"]}
    stack = [p for name in dungeons for q in data["dungeons"][name]["quests"] for p in q["pre"]]
    while stack:
        p = stack.pop()
        if p in lead and p not in ids:
            ids.add(p)
            stack += lead[p]["pre"]
    return ids


def every_quest(data):
    return {q["id"] for q, _ in all_quests(data)}


def inject(db, data=None):
    """Add the imported quests (and the NPCs, objects and items they need) to db.
    Sets db.att_quests (added quest IDs), db.att_inferred_end (turn-in guessed),
    db.att_inside ({(kind, id): dungeon area} for givers met inside a dungeon),
    db.item_dungeon ({item id: dungeon area} for quest-start items that drop
    inside one) and db.att_skipped ({quest id: reason})."""
    data = data or load()
    db.att_quests, db.att_inferred_end, db.att_inside = set(), set(), {}
    db.item_dungeon = getattr(db, "item_dungeon", {})
    db.att_skipped = {}
    area_of_dungeon = {name: d["areaId"] for name, d in data["dungeons"].items()}
    # Quests of the new zones are routed by build_new_zones.py from new_zones.json;
    # they count as known prerequisites here.
    nz = pathlib.Path(__file__).parent / "data/new_zones.json"
    zone_ids = {q["id"] for z in json.loads(nz.read_text())["zones"].values() for q in z["quests"]} \
        if nz.exists() else set()
    quests = [(q, d) for q, d in all_quests(data) if q["id"] not in db.quests and q["id"] not in zone_ids]
    by_id = {q["id"]: q for q, _ in quests}

    def skip(q, why):
        db.att_skipped[q["id"]] = why

    usable = {}
    for q, d in quests:
        if q.get("notInGame"):
            skip(q, "not in the game yet")
        elif q["repeatable"]:
            skip(q, "repeatable")
        elif q.get("minReputation"):
            skip(q, "needs reputation")
        elif not q["giver"] and not q.get("startItem"):
            skip(q, "ATT doesn't say who gives it")
        elif not q["giver"] and q.get("startItem") and not d:
            skip(q, "starts from an item ATT doesn't place")
        else:
            usable[q["id"]] = (q, d)

    # Positions: givers from ATT's coordinates (QuestieDB's when it has the NPC).
    synth_npcs = {}

    def npc_area_points(q):
        out = {}
        for m, x, y in q["points"]:
            area = db.map_to_area.get(m)
            if area:
                out.setdefault(area, []).append([x, y])
        return out

    def add_npc(nid, name, spawns, faction):
        rec = synth_npcs.get(nid)
        if rec is None:
            rec = {k: None for k in qd.NKEYS}
            rec.update(name=name or f"npc {nid}", spawns={}, friendlyToFaction="")
            synth_npcs[nid] = rec
        for area, pts in spawns.items():
            have = rec["spawns"].setdefault(area, [])
            have += [p for p in pts if p not in have]
        for f in faction:
            if f not in rec["friendlyToFaction"]:
                rec["friendlyToFaction"] += f
        if name and rec["name"].startswith("npc "):
            rec["name"] = name

    def faction_letters(q):
        return {"Alliance": "A", "Horde": "H"}.get(q["faction"], "AH")

    inside_n = [0]

    def inside(dungeon, name):
        """A stand-in spawned somewhere inside the dungeon (no position)."""
        inside_n[0] += 1
        oid = INSIDE_BASE + inside_n[0]
        rec = {k: None for k in qd.OKEYS}
        rec.update(name=name, spawns={area_of_dungeon[dungeon]: [[-1, -1]]})
        db.objects[oid] = rec
        return oid

    for qid, (q, d) in usable.items():
        g = q["giver"]
        if not g:
            continue
        known = db.npcs.get(g)
        if known and qd.area_dict(known.get("spawns")):
            continue
        spawns = npc_area_points(q)
        if not spawns and d:
            spawns = {area_of_dungeon[d]: [[-1, -1]]}
        if not spawns:
            skip(q, "ATT has no position for its giver")
            continue
        add_npc(g, q["giverName"] or (known or {}).get("name"), spawns, faction_letters(q))
    for nid, rec in synth_npcs.items():
        if nid in db.npcs:
            merged = dict(db.npcs[nid])
            merged.update(spawns=rec["spawns"], friendlyToFaction=db.npcs[nid].get("friendlyToFaction") or
                          rec["friendlyToFaction"])
            db.npcs[nid] = merged
        else:
            db.npcs[nid] = rec
    usable = {k: v for k, v in usable.items() if k not in db.att_skipped}

    def known_spawns(kind, eid):
        rec = (db.npcs if kind == "npc" else db.objects).get(eid)
        return rec is not None and bool(db.spawn_areas(kind, eid))

    # XP by quest level, from QuestieDB's own quests.
    by_level = {}
    for qid, x in db.xp.items():
        q = db.quests.get(qid)
        if q and isinstance(x, list) and len(x) > 1 and x[1] and q["objectives"] and not (q["specialFlags"] or 0) & 1:
            by_level.setdefault(q["questLevel"] or 0, []).append(x[1])
    median_xp = {lvl: statistics.median(v) for lvl, v in by_level.items() if len(v) >= 3}

    followers = {}
    for qid, (q, _) in usable.items():
        for p in q["pre"]:
            followers.setdefault(p, []).append(q)

    for qid, (q, d) in sorted(usable.items()):
        area = area_of_dungeon.get(d)
        names = q.get("names") or {}
        creatures, objects, items = [], [], []
        ok = True
        for o in q["objectives"]:
            if o["items"]:
                iid = o["items"][0]
                rec = db.items.get(iid)
                if rec is None:
                    rec = {k: None for k in qd.IKEYS}
                    rec["name"] = names.get(f"i{iid}") or f"item {iid}"
                    drops = [c for c in o["creatures"] + o["npcs"] if known_spawns("npc", c)]
                    objs = [x for x in o["objects"] if known_spawns("object", x)]
                    if area and not drops and not objs:
                        objs = [inside(d, d)]
                    rec.update(npcDrops=drops or None, objectDrops=objs or None)
                    if not drops and not objs:
                        ok = False
                    db.items[iid] = rec
                items.append([iid])
            elif o["npcs"] or o["creatures"]:
                nid = (o["npcs"] + o["creatures"])[0]
                if not known_spawns("npc", nid):
                    if not area:
                        ok = False
                    else:
                        rec = {k: None for k in qd.NKEYS}
                        rec.update(name=names.get(f"n{nid}") or f"npc {nid}", spawns={area: [[-1, -1]]})
                        db.npcs[nid] = rec
                creatures.append([nid])
            elif o["objects"]:
                oid = o["objects"][0]
                if not known_spawns("object", oid):
                    if not area:
                        ok = False
                    else:
                        rec = {k: None for k in qd.OKEYS}
                        rec.update(name=names.get(f"o{oid}") or d, spawns={area: [[-1, -1]]})
                        db.objects[oid] = rec
                objects.append([oid])
            elif area:
                # ATT lists the objective but not what it is: do it inside.
                creatures.append([-inside(d, d), f"Finish the objectives inside {d}"])
            else:
                ok = False
        if not ok:
            skip(q, "objective ATT doesn't place")
            continue
        # A stand-in object can't be a creature objective; turn it into a positionless NPC.
        fixed = []
        for entry in creatures:
            if entry[0] < 0:
                oid = -entry[0]
                rec = {k: None for k in qd.NKEYS}
                rec.update(name=db.objects[oid]["name"], spawns=db.objects.pop(oid)["spawns"])
                db.npcs[oid] = rec
                fixed.append([oid, entry[1]])
            else:
                fixed.append(entry)
        creatures = fixed

        if q["giver"]:
            started = [[q["giver"]]]
            if q["giver"] not in db.npcs:
                skip(q, "giver unknown")
                continue
            gspawns = (db.npcs[q["giver"]].get("spawns") or {})
            if area and area in gspawns and not qd.area_dict({area: gspawns[area]}):
                db.att_inside[("npc", q["giver"])] = area
        else:
            iid = q["startItem"]
            if iid not in db.items:
                rec = {k: None for k in qd.IKEYS}
                rec["name"] = q.get("startItemName") or f"item {iid}"
                db.items[iid] = rec
            db.item_dungeon[iid] = area
            started = [None, None, [iid]]
        # Turn-in: the next quest's giver, else back to the giver.
        nxt = [f["giver"] for f in followers.get(qid, []) if f["giver"] and f["giver"] in db.npcs]
        has_obj = bool(creatures or objects or items)
        # A talk-to quest goes to someone else; with no follow-up, ATT doesn't say who.
        enders = list(dict.fromkeys(nxt)) or ([q["giver"]] if q["giver"] and has_obj else [])
        if not enders:
            skip(q, "ATT doesn't say where it's handed in, and no quest follows it")
            continue
        db.att_inferred_end.add(qid)

        mask = 0
        if q["faction"] == "Alliance":
            mask = qd.ALLIANCE_MASK
        elif q["faction"] == "Horde":
            mask = qd.HORDE_MASK
        for r in q.get("races") or []:
            mask |= RACE_BITS.get(str(r), 0)
        classes = 0
        for c in q.get("classes") or []:
            classes |= CLASS_BITS.get(str(c), 0)
        level = (q["minLevel"] or 1) + 2
        base = median_xp.get(level) or median_xp.get(min(median_xp, key=lambda l: abs(l - level)))
        db.xp[qid] = [level, int(base if has_obj else base * 0.25)]
        home = area
        if home is None and q["points"]:
            home = db.map_to_area.get(q["points"][0][0])
        rec = {k: None for k in qd.QKEYS}
        rec.update(
            name=q["name"], startedBy=started, finishedBy=[enders], requiredLevel=q["minLevel"] or 1,
            questLevel=level, requiredRaces=mask, requiredClasses=classes or None,
            objectives=[creatures or None, objects or None, items or None] if has_obj else None,
            preQuestGroup=q["pre"] if q["pre"] and (q["preNeeded"] or len(q["pre"])) >= len(q["pre"]) else None,
            preQuestSingle=q["pre"] if q["pre"] and (q["preNeeded"] or len(q["pre"])) < len(q["pre"]) else None,
            exclusiveTo=[a for a in q["altQuests"]] or None, zoneOrSort=home or 0,
        )
        db.quests[qid] = rec
        db.att_quests.add(qid)
    # Follow-ups of quests left out can't be done either.
    changed = True
    while changed:
        changed = False
        for qid in list(db.att_quests):
            q = db.quests[qid]
            pre = (q["preQuestGroup"] or []) + (q["preQuestSingle"] or [])
            missing = [p for p in pre if p not in db.quests and p not in zone_ids]
            if (q["preQuestGroup"] and missing) or (q["preQuestSingle"] and len(missing) == len(pre)):
                db.att_skipped[qid] = f"needs {missing}, which is left out"
                del db.quests[qid]
                db.att_quests.discard(qid)
                changed = True
    return db
