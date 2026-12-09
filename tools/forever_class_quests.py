"""WoW: Forever's own class quests, from AllTheThings' Forever data (MIT).

QuestieDB's Forever tables have the classic class quests, but not the ones
Forever added for its new race and class pairs: Skyborne druids, hunters,
shamans and warriors, Undead paladins, Dwarf shamans, Gnome priests, Orc
mages, Troll warlocks, Human hunters and the rest. AllTheThings has them.

Import (reads ATT's files as text with att_import's parser; nothing runs):

    python3 tools/forever_class_quests.py --att ../AllTheThings --questiedb ../QuestieDB

writes tools/data/forever_class_quests.json:

  quests    the class quests a player can do on Forever that QuestieDB doesn't
            have, with giver, position, races, level, chain and objectives;
  excluded  the ones left out, each with the reason (for the owner to check).

Which ATT class quests count as Forever quests a player can do (RULE below):
the quest has a class, QuestieDB's Forever data doesn't have it, ATT marks it
(or the zone or header it is filed under) "added 1.60.1" (TIMELINE.ADDED_1_60_1,
Forever's first build; CREATED_ means made but never added), it isn't a hidden
tracking entry ("Completed by spell ...", "<NYI> ...", "REUSE ME", "(Before
2015)", "(Original: ...)" variants, files under .hqt/), it isn't a profession
quest (requireSkill), and it isn't a repeatable one no chain needs.

The generators read the JSON (no ATT checkout needed): the class guides
(tools/packs/dungeons_classes.py), the campaign (build_route.insert_class_quests
through insert_forever) and the free starter routes (starter_routes.py).
ATT doesn't record turn-in NPCs: a quest is handed in to the next quest's giver
when a chain continues, otherwise back at its giver, with gameWaypoint so the
game's own marker leads (as tools/packs/skyborne.py does). Objectives go where
ATT puts them; without a position, at the giver with gameWaypoint.
"""
import argparse
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "data" / "forever_class_quests.json"
DB_DIR = ".contrib/.db/forever"
ZEPHRAS = "zones/zephras isle.lua"

RULE = ("An AllTheThings class quest that QuestieDB's Forever data doesn't have is kept when AllTheThings marks it, "
        "or the zone or header it is filed under, as added in Forever 1.60.1 (TIMELINE.ADDED_1_60_1); it isn't a "
        "hidden tracking entry (Completed by spell, <NYI>, REUSE ME, (Before 2015), (Original: ...), .hqt files); "
        "it isn't a profession quest (requireSkill); and it isn't repeatable unless a kept quest needs it. A kept "
        "quest is routed when it has a quest giver with a position (AllTheThings' or QuestieDB's) and its "
        "prerequisites can be had.")

# ATT race constants -> the race file names UnitRace returns (the engine matches
# "Skyborne" against any race file that starts with it).
RACE_NAMES = {"HUMAN": "Human", "DWARF": "Dwarf", "NIGHTELF": "NightElf", "GNOME": "Gnome",
              "ORC": "Orc", "UNDEAD": "Scourge", "TAUREN": "Tauren", "TROLL": "Troll",
              "SKYBORNE_ALLIANCE": "Skyborne", "SKYBORNE_HORDE": "Skyborne"}
RACE_SIDE = {"HUMAN": "Alliance", "DWARF": "Alliance", "NIGHTELF": "Alliance", "GNOME": "Alliance",
             "SKYBORNE_ALLIANCE": "Alliance", "ORC": "Horde", "UNDEAD": "Horde", "TAUREN": "Horde",
             "TROLL": "Horde", "SKYBORNE_HORDE": "Horde"}
FACTION_RACES = {"Alliance": ["Human", "Dwarf", "NightElf", "Gnome", "Skyborne"],
                 "Horde": ["Orc", "Scourge", "Tauren", "Troll", "Skyborne"]}
# QuestieDB race bits for the same (Skyborne: bit 32 Alliance, 33 Horde).
RACE_BITS = {"HUMAN": 1, "ORC": 2, "DWARF": 4, "NIGHTELF": 8, "UNDEAD": 16, "TAUREN": 32, "GNOME": 64,
             "TROLL": 128, "SKYBORNE_ALLIANCE": 1 << 32, "SKYBORNE_HORDE": 1 << 33}
HIDDEN = re.compile(r"^(Completed by|<NYI>|REUSE ME)|\(Before 20\d\d\)|\(Original:|\(Post 1\.\d", re.I)
CLASSES = ["WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID"]


# --------------------------------------------------------------------------- import
def _race_constants(att_root):
    """ATT's own race groups (ALLIANCE_PALADINS, HORDE_SHAMANS, ...) from .config/constants/races.lua."""
    path = pathlib.Path(att_root) / DB_DIR / ".config/constants/races.lua"
    out = {"ALLIANCE_ONLY": [r for r, s in RACE_SIDE.items() if s == "Alliance"],
           "HORDE_ONLY": [r for r, s in RACE_SIDE.items() if s == "Horde"]}
    if path.exists():
        for m in re.finditer(r"([A-Z_]+)\s*=\s*\{([^}]*)\}", path.read_text()):
            out[m.group(1)] = re.findall(r"[A-Z_]+", re.sub(r"--[^\n]*", "", m.group(2)))
    return out


def _resolve_races(value, consts):
    if value is None:
        return None
    vals = value if isinstance(value, list) else [value]
    out = []
    for v in vals:
        v = str(v)
        out += consts.get(v, [v])
    return [r for r in dict.fromkeys(out) if r in RACE_NAMES] or None


def _walk(node, ctx, out, rel):
    """Every quest in ATT's tree with the timeline, races and classes it inherits."""
    if isinstance(node, list):
        for v in node:
            _walk(v, ctx, out, rel)
        return
    if not isinstance(node, dict):
        return
    here = dict(ctx)
    for key in ("timeline", "races", "classes"):
        if node.get(key) is not None:
            here[key] = node[key]
    if node.get("_kind") == "quest":
        out.append((node, here, rel))
    for k, v in node.items():
        if k not in ("_kind", "_id"):
            _walk(v, here, out, rel)


def _provider(node, kind):
    """The object (kind "o") or item ("i") ATT says starts the quest, or None."""
    prov = node.get("provider")
    if isinstance(prov, list) and len(prov) >= 2 and str(prov[0]).strip("\"'") == kind and isinstance(prov[1], int):
        return prov[1]
    return None


def _provider_name(text, qid, kind):
    """The name ATT's comment gives the quest's own provider ({ "o", 441061 },	-- Name)."""
    sys.path.insert(0, str(HERE / "packs"))
    import skyborne
    body = re.split(r"\bgroups\s*=", skyborne.blocks(text).get(qid, ""))[0]
    m = re.search(r'provider\s*=\s*\{\s*"%s",\s*\d+\s*\},?\s*--\s*([^\n]+)' % kind, body)
    return re.sub(r"\s*\((PQI|QI)!?\)", "", m.group(1)).strip() if m else None


def _objectives(text, qid, uimap):
    """[(objective text, [map, x, y] or None)] from the quest's block, as skyborne.py
    reads them; an objective whose provider is an item reads "collect ..."."""
    sys.path.insert(0, str(HERE / "packs"))
    import skyborne
    body = skyborne.blocks(text).get(qid, "")
    out = []
    for m in re.finditer(r"objective\(\d+,\s*\{\s*--\s*([^\n]+)\n(.*?)\}\),", body, re.S):
        c = re.search(r"coord\s*=\s*\{\s*([\d.]+),\s*([\d.]+),\s*MAP\.([A-Z_]+)", m.group(2))
        pt = [uimap[c.group(3)], float(c.group(1)), float(c.group(2))] if c and c.group(3) in uimap else None
        line = m.group(1).strip()
        if re.search(r"providers?\s*=\s*\{\s*\{?\s*\"i\"", m.group(2)) and re.match(r"0/\d+ ", line) \
                and not line.endswith(" slain"):
            line = "collect:" + line
        out.append((line, pt))
    return out


def import_att(att_root, qdb_ids, aw, qdb_races=None):
    """(quests, excluded) from ATT's Forever files. qdb_ids: quest IDs QuestieDB has;
    qdb_races: {quest id: [ATT race names]} for QuestieDB's race-limited quests.
    aw: the att_world.json import (positions with corrections applied)."""
    import att_import as ai
    import att_world
    root = pathlib.Path(att_root) / DB_DIR
    consts = _race_constants(att_root)
    found, every = {}, {}
    texts = {}
    for path in sorted(root.rglob("*.lua")):
        rel = str(path.relative_to(root))
        if rel.startswith(".config"):
            continue
        text = path.read_text(errors="replace")
        if not re.search(r"\bclasses\s*=", text):
            continue
        texts[rel] = text
        tree = []
        _walk(ai.Parser(text).parse(), {}, tree, rel)
        for node, ctx, rel_ in tree:
            try:
                qid = int(node["_id"])
            except (TypeError, ValueError):
                continue
            if qid in qdb_ids:
                continue
            classes = ctx.get("classes")
            into = found if isinstance(classes, list) and classes else every
            prev = into.get(qid)
            if prev is None or (not prev[0].get("coord") and node.get("coord")):
                into[qid] = (node, ctx, rel_)
    # A quest a class chain needs that ATT gives no class (The Great Windborne Cat Spirit,
    # before its Blessings) belongs to the chain: only that class sees it, as the class
    # guides do with QuestieDB's. Not Zephras Isle's: the free starter route has those.
    chain_class = {}
    changed = True
    while changed:
        changed = False
        for qid, (node, ctx, rel) in list(found.items()):
            for p in (aw.get(str(qid)) or {}).get("pre") or []:
                if p in found or p not in every or every[p][2] == ZEPHRAS:
                    continue
                pnode, pctx, prel = every.pop(p)
                found[p] = (pnode, dict(pctx, classes=list(ctx["classes"])), prel)
                chain_class[p] = qid
                changed = True

    quests, excluded = {}, []

    def exclude(qid, name, classes, rel, why):
        excluded.append({"id": qid, "name": name, "classes": classes, "file": rel, "reason": why})

    for qid, (node, ctx, rel) in sorted(found.items()):
        a = aw.get(str(qid)) or {}
        name = a.get("name") or f"Quest {qid}"
        classes = [str(c) for c in ctx["classes"] if str(c) in CLASSES]
        timeline = [str(t) for t in (ctx.get("timeline") or [])]
        if not classes:
            continue
        if HIDDEN.search(name) or rel.startswith(".hqt"):
            exclude(qid, name, classes, rel, "hidden tracking entry, not a quest players see")
        elif any(t.startswith(("REMOVED", "DELETED")) for t in timeline):
            exclude(qid, name, classes, rel, "AllTheThings marks it removed from Forever")
        elif not any(t.startswith("ADDED") for t in timeline):
            why = ("AllTheThings marks it created but never added on Forever" if timeline else
                   "no Forever timeline in AllTheThings (a classic or Classic Era quest) and QuestieDB's Forever "
                   "data doesn't have it")
            exclude(qid, name, classes, rel, why)
        elif node.get("requireSkill"):
            exclude(qid, name, classes, rel, "profession quest (needs a skill)")
        elif rel.startswith("expansion features/library"):
            exclude(qid, name, classes, rel, "library research entry, not a quest anyone gives")
        else:
            races = _resolve_races(ctx.get("races"), consts)
            if rel == ZEPHRAS:
                # Zephras Isle is the Skyborne starting island: only Skyborne quest there.
                races = [r for r in (races or RACE_SIDE) if r.startswith("SKYBORNE")] or \
                    ["SKYBORNE_ALLIANCE", "SKYBORNE_HORDE"]
            pts = a.get("points") or []
            quests[qid] = {
                "id": qid, "name": name, "classes": classes, "file": rel,
                "races": races,
                "factions": sorted({RACE_SIDE[r] for r in races}) if races else None,
                "minLevel": a.get("minLevel") or (node.get("lvl") if isinstance(node.get("lvl"), int) else None),
                "pre": a.get("pre") or [],
                "preNeeded": a.get("preNeeded"),
                "altQuests": a.get("altQuests") or [],
                "giver": a.get("giver"), "giverName": re.sub(r"\s*<[^>]*>", "", a.get("giverName") or "") or None,
                "givers": a.get("givers") or [],
                "startObject": _provider(node, "o"),
                "startObjectName": _provider_name(texts[rel], qid, "o"),
                "points": pts,
                "breadcrumb": bool(a.get("breadcrumb")),
                "repeatable": bool(a.get("repeatable")),
                "objectives": [{"text": t, "point": p} for t, p in _objectives(texts[rel], qid, att_world.UIMAP)],
            }
            if qid in chain_class:
                quests[qid]["classFrom"] = chain_class[qid]
    # No races in ATT: the chain's own (a follow-up or prerequisite that names them),
    # so a quest from the same giver doesn't widen the chain to every race.
    qdb_races = qdb_races or {}
    changed = True
    while changed:
        changed = False
        for qid, q in quests.items():
            if q["races"]:
                continue
            near = [quests[p]["races"] if p in quests else qdb_races.get(p) for p in q["pre"]]
            near += [f["races"] for f in quests.values() if qid in f["pre"]]
            near = [r for r in near if r]
            if near:
                q["races"] = sorted({r for rs in near for r in rs}, key=list(RACE_NAMES).index)
                q["factions"] = sorted({RACE_SIDE[r] for r in q["races"]})
                q["racesFrom"] = "chain"
                changed = True
    # Repeatable quests no kept quest needs (the Saptas: totems you already have).
    needed = {p for q in quests.values() for p in q["pre"]}
    for qid in [q for q, v in quests.items() if v["repeatable"] and q not in needed]:
        q = quests.pop(qid)
        exclude(qid, q["name"], q["classes"], q["file"], "repeatable, and no chain needs it")
    excluded.sort(key=lambda e: (e["classes"][0], e["id"]))
    return quests, excluded


def write(quests, excluded, not_routed=None, path=DATA):
    data = {"source": "AllTheThings contributor database (MIT licence), https://github.com/ATTWoWAddon/AllTheThings",
            "rule": RULE, "quests": {str(k): v for k, v in sorted(quests.items())}, "excluded": excluded,
            "notRouted": [{"id": k, "name": quests[k]["name"], "classes": quests[k]["classes"], "reason": why}
                          for k, why in sorted((not_routed or {}).items())]}
    pathlib.Path(path).write_text(json.dumps(data, indent=1, sort_keys=False) + "\n")


def load(path=DATA):
    data = json.loads(pathlib.Path(path).read_text())
    return {int(k): v for k, v in data["quests"].items()}


# --------------------------------------------------------------------------- QuestieDB shape
STAND_IN_BASE = 991000000     # objective stand-ins ("where ATT puts the objective"); never game IDs


def inject(db, quests=None):
    """Add the kept quests to a loaded questdata.DB as if QuestieDB had them, so the
    class guides, the campaign and the starter routes place them like any class quest.

    - giver: QuestieDB's NPC when it has a position there, else an NPC record at ATT's point;
    - objectives: one stand-in at the first spot ATT gives (none: at the giver, and
      the step gets gameWaypoint), named with ATT's objective lines;
    - turn-in: the next quest's giver when the chain continues, else the giver; the
      quest IDs are in db.att_inferred_end (steps get gameWaypoint), and the ones
      with no follow-up in db.fcq_end_unknown (the note says the game's marker shows
      where);
    - races: ATT's (Skyborne is QuestieDB's bit 32 or 33), none means every race.
    Sets db.fcq_quests (added IDs) and db.fcq_skipped ({id: reason}). Quests QuestieDB
    already has are never touched."""
    if getattr(db, "fcq_quests", None) is not None:
        return db
    import questdata as qd
    quests = quests if quests is not None else load()
    db.fcq_quests, db.fcq_skipped, db.fcq_end_unknown = set(), {}, set()
    db.att_inferred_end = getattr(db, "att_inferred_end", set())
    class_bits = {n: b for b, n in qd.CLASS_BITS.items()}

    def area_of(pt):
        return db.map_to_area.get(pt[0]) if pt else None

    def has_spot(nid):
        return bool(db.spawns("npc", nid))

    def mask_of(q):
        m = 0
        for r in q["races"] or []:
            m |= RACE_BITS[r]
        return m

    # A prerequisite only other races can do can't be one (ATT's The Great Windborne
    # Cat Spirit, Skyborne Alliance, lists the Tauren The Great Cat Spirit): it's left off.
    quests = {k: dict(v) for k, v in quests.items()}
    db.fcq_pre_dropped = {}
    for qid, q in quests.items():
        mine = mask_of(q)
        keep = []
        for p in q["pre"]:
            other = mask_of(quests[p]) if p in quests else ((db.quests.get(p) or {}).get("requiredRaces") or 0)
            if mine and other and not mine & other:
                db.fcq_pre_dropped.setdefault(qid, []).append(p)
            else:
                keep.append(p)
        if len(keep) != len(q["pre"]):
            q["pre"], q["preNeeded"] = keep, None
    import corrections
    aw = {int(k): v for k, v in corrections.load_att_world()["quests"].items()}
    # Where each ATT-only NPC stands: from quests it alone gives.
    npc_at, npc_name = {}, {}
    for x in aw.values():
        if x.get("giver") and x.get("giverName"):
            npc_name.setdefault(x["giver"], re.sub(r"\s*<[^>]*>", "", x["giverName"]))
    for x in aw.values():
        if x.get("giver") and x.get("points") and area_of(x["points"][0]):
            npc_at.setdefault(x["giver"], x["points"][0])

    def placed(kind, eid, pt, qid, i):
        """(kind, id, point to add or None). QuestieDB's spawn wins when it has the
        NPC or object on ATT's map; on another map only (the Brazier of the Dormant
        Flame is in Durotar there, Loch Modan here) or with no position at all, a
        stand-in at ATT's point."""
        areas = set(db.spawns(kind, eid))
        if areas and (pt is None or area_of(pt) in areas):
            return (kind, eid, None)
        if not area_of(pt):
            return None
        if eid in (db.npcs if kind == "npc" else db.objects):
            # QuestieDB's own record stays as it is (its quests keep their placing).
            return (kind, STAND_IN_BASE + 2000000 + qid * 4 + i, pt)
        return (kind, eid, pt)

    def starters(q):
        """[(kind, id, point to add or None)] for whoever starts the quest."""
        out = []
        ids = [q["giver"]] if q["giver"] else list(q.get("givers") or [])
        for i, nid in enumerate(ids):
            pt = npc_at.get(nid) if len(ids) > 1 else None
            pt = pt or (q["points"][i] if i < len(q["points"]) else None)
            out.append(placed("npc", nid, pt, q["id"], i))
        if not ids and q.get("startObject"):
            out.append(placed("object", q["startObject"], q["points"][0] if q["points"] else None, q["id"], 0))
        return [x for x in out if x]

    # Each NPC's quests, for a quest ATT gives no level (nor its prerequisites):
    # it takes the lowest level of the other quests its giver hands out.
    giver_levels = {}
    for x in list(aw.values()) + list(quests.values()):
        if x.get("giver") and x.get("minLevel"):
            giver_levels.setdefault(x["giver"], []).append(x["minLevel"])
    for x in db.quests.values():
        for nid in ((x.get("startedBy") or [None])[0] or []) if isinstance(x.get("startedBy"), list) else []:
            if x.get("requiredLevel"):
                giver_levels.setdefault(nid, []).append(x["requiredLevel"])

    usable = {}
    for qid, q in sorted(quests.items()):
        if qid in db.quests:
            continue
        if not (q["giver"] or q.get("givers") or q.get("startObject")):
            db.fcq_skipped[qid] = "AllTheThings doesn't say who or what gives it"
        elif not starters(q):
            db.fcq_skipped[qid] = "no position for its quest giver"
        else:
            usable[qid] = q

    def known(p):
        return p in usable or p in db.quests or (p in aw and p not in quests)

    def level_of(p, seen=()):
        if p in usable:
            return quest_level(p, seen)
        if p in db.quests:
            return db.quests[p]["requiredLevel"] or 1
        return (aw.get(p) or {}).get("minLevel") or 1

    def quest_level(qid, seen=()):
        """ATT's level; else the highest of its prerequisites'; else the lowest of its giver's other quests."""
        q = usable[qid]
        if q["minLevel"]:
            return q["minLevel"]
        pre = [p for p in q["pre"] if known(p) and p not in seen]
        if pre:
            return max(level_of(p, seen + (qid,)) or 1 for p in pre)
        mine = [lv for g in ([q["giver"]] if q["giver"] else q.get("givers") or []) for lv in giver_levels.get(g, [])]
        return min(mine) if mine else None

    for qid in list(usable):
        if quest_level(qid) is None:
            db.fcq_skipped[qid] = "no level in AllTheThings, nor for its chain or its giver's other quests"
            del usable[qid]
    # Follow-ups of quests that can't be had can't be had either.
    changed = True
    while changed:
        changed = False
        for qid, q in list(usable.items()):
            ok = [p for p in q["pre"] if known(p)]
            need = min(q["preNeeded"] or len(q["pre"]), len(q["pre"]))
            if q["pre"] and len(ok) < need:
                db.fcq_skipped[qid] = f"needs {[p for p in q['pre'] if p not in ok]}, which can't be had"
                del usable[qid]
                changed = True
    followers = {}
    for qid, q in sorted(usable.items()):
        for p in q["pre"]:
            followers.setdefault(p, []).append(qid)

    levels = {qid: quest_level(qid) for qid in usable}

    for qid, q in sorted(usable.items()):
        letters = "".join({"Alliance": "A", "Horde": "H"}[f] for f in (q["factions"] or ["Alliance", "Horde"]))
        starts = starters(q)
        for kind, eid, pt in starts:
            table = db.npcs if kind == "npc" else db.objects
            rec = table.get(eid)
            if pt:
                if rec is None:
                    real = (q["givers"] or [q["giver"]] or [None])[0] if kind == "npc" else q["startObject"]
                    name = (table.get(real) or {}).get("name") or \
                        (q["giverName"] if kind == "npc" and q["giver"] in (eid, real) else None) or \
                        (npc_name.get(eid) if kind == "npc" else q.get("startObjectName"))
                    rec = {k: None for k in (qd.NKEYS if kind == "npc" else qd.OKEYS)}
                    rec.update(name=name or f"{kind} {eid}", spawns={})
                    if kind == "npc":
                        rec["friendlyToFaction"] = ""
                else:
                    rec = dict(rec)
                    rec["spawns"] = dict(qd.area_dict(rec.get("spawns")))
                have = rec["spawns"].setdefault(area_of(pt), [])
                if [pt[1], pt[2]] not in have:
                    have.append([pt[1], pt[2]])
                if kind == "npc":
                    for c in letters:
                        if c not in (rec.get("friendlyToFaction") or ""):
                            rec["friendlyToFaction"] = (rec.get("friendlyToFaction") or "") + c
                table[eid] = rec
            table[eid]["questStarts"] = list(table[eid].get("questStarts") or []) + [qid]
        objectives = None
        if q["objectives"]:
            spot = next((o["point"] for o in q["objectives"] if o["point"] and area_of(o["point"])), None)
            text = "; ".join(say(o["text"]) for o in q["objectives"])
            sid = STAND_IN_BASE + qid
            stand = {k: None for k in qd.NKEYS}
            stand.update(name=text, spawns={area_of(spot): [[spot[1], spot[2]]]} if spot else {})
            db.npcs[sid] = stand
            objectives = [[[sid, text[0].upper() + text[1:]]], None, None]
        # Turn-in: the next quest's giver (an NPC), else back where it started.
        nxt = [s for f in followers.get(qid, []) for s in starters(usable[f]) if s[0] == "npc"]
        if nxt:
            enders = [[nxt[0][1]], None]
        else:
            k, e, _ = starts[0]
            enders = [[e], None] if k == "npc" else [None, [e]]
            db.fcq_end_unknown.add(qid)
        db.att_inferred_end.add(qid)
        classes = 0
        for c in q["classes"]:
            classes |= class_bits[c]
        pre = [p for p in q["pre"] if known(p)]
        need = q["preNeeded"] or len(q["pre"])
        # A breadcrumb among the prerequisites is one way in, not a must (Call of
        # Earth: the letter or the trainer's breadcrumb).
        if len(pre) > 1 and any((quests.get(p) or aw.get(p) or {}).get("breadcrumb") for p in pre):
            need = 1
        level = levels[qid]
        r = {k: None for k in qd.QKEYS}
        r.update(name=q["name"], requiredLevel=level, questLevel=level,
                 startedBy=[[e for k, e, _ in starts if k == "npc"] or None,
                            [e for k, e, _ in starts if k == "object"] or None],
                 finishedBy=enders, requiredRaces=mask_of(q), requiredClasses=classes, objectives=objectives,
                 preQuestGroup=pre if pre and need >= len(q["pre"]) else None,
                 preQuestSingle=pre if pre and need < len(q["pre"]) else None,
                 exclusiveTo=[a for a in q["altQuests"] if a in usable or a in db.quests] or None,
                 zoneOrSort=area_of(q["points"][0] if q["points"] else None) or 0, specialFlags=0)
        db.quests[qid] = r
        db.fcq_quests.add(qid)
    return db


def say(text):
    """ATT's objective line ("0/6 Frostmane Brute slain") as words ("kill 6 Frostmane Brute")."""
    collect = text.startswith("collect:")
    text = text.removeprefix("collect:")
    m = re.match(r"0/(\d+)\s+(.+?)\s+slain$", text)
    if m:
        return f"kill {m.group(2)}" if m.group(1) == "1" else f"kill {m.group(1)} {m.group(2)}"
    m = re.match(r"0/(\d+)\s+(.+)$", text)
    if m:
        what = m.group(2) if m.group(1) == "1" else f"{m.group(1)} {m.group(2)}"
        return ("collect " if collect else "") + what
    return text.rstrip(".")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--att", required=True, help="AllTheThings checkout")
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att-world", default=str(HERE / "data" / "att_world.json"))
    ap.add_argument("--out", default=str(DATA))
    args = ap.parse_args()
    sys.path.insert(0, str(HERE))
    import corrections
    import questdata as qd
    db = qd.DB(args.questiedb)
    aw = corrections.load_att_world(args.att_world)["quests"]
    qdb_races = {}
    for qid, q in db.quests.items():
        mask = q["requiredRaces"] or 0
        for side in (qd.ALLIANCE_MASK, qd.HORDE_MASK):
            if mask & side and (mask & side) != side:
                qdb_races.setdefault(qid, []).extend(r for r, b in RACE_BITS.items() if mask & b)
    quests, excluded = import_att(args.att, set(db.quests), aw, qdb_races)
    inject(db, quests)
    write(quests, excluded, db.fcq_skipped, args.out)
    by = {}
    for q in quests.values():
        for c in q["classes"]:
            by[c] = by.get(c, 0) + 1
    print(f"{len(quests)} kept ({sum(1 for q in quests.values() if q.get('classFrom'))} of them a chain's "
          f"class-less step), {len(excluded)} left out, {len(db.fcq_skipped)} kept but not routed")
    print("kept by class: " + ", ".join(f"{c.lower()} {by.get(c, 0)}" for c in CLASSES))


if __name__ == "__main__":
    main()
