"""Notes for quests that start from a rare drop.

Quests that begin from an item a monster drops only now and then aren't routed:
nobody can plan on the drop. Instead, the step where the route already sends you
to kill a monster that drops such an item gets a line in its note:
"If a <item> drops, it starts <quest>; it's worth taking."

What counts (all from QuestieDB's item and quest data, read as text):
- the quest starts from an item that two or more kinds of monster drop (a drop
  from one named monster is usually certain, so it isn't a rare drop);
- the quest is for this faction and every race of it, not a class, profession,
  repeatable, holiday or event quest, and isn't on the route already;
- it suits the character at that step: level at least the quest's required
  level, and the quest not more than DROP_LEVEL_OVER over the character or more
  than DROP_LEVEL_UNDER under it (a variant can change this, see
  generate.Hooks.drop_note_ok), with its prerequisites handed in earlier.

At most one note per item per guide, on every path through the guide's route
choices (and reputation sections): the step that is seen by everyone on that path
comes first (no class or race filter, not optional), then optional steps, then
class or race steps (one per filter) if those are the only ones there.
"""
import math

import questdata as qd
import build_route as br

DROP_LEVEL_OVER = 4         # quest at most this many levels over the character
DROP_LEVEL_UNDER = 5        # and at most this many under (still worth the XP)
NEAR_STEP = 10.0            # map units: a monster counts as killed at a step if it lives this close
MIN_DROPPERS = 2            # kinds of monster that drop the item: fewer is a named monster's certain drop
INVASION_SORT = -368        # Scourge invasion: event quests


def article(item):
    """'a Westfall Deed', 'an Old History Book', 'A Talking Head', 'Captain Sander's Treasure Map'."""
    first = item.split(" ", 1)[0]
    if first in ("A", "An", "The") or "'s " in item or "s' " in item:
        return item
    return ("an " if item[0].lower() in "aeiou" else "a ") + item


def note_text(item, quest):
    return f"If {article(item)} drops, it starts {quest}; it's worth taking."


def drop_quests(db, faction):
    """{npc id: [(item id, quest id)]} for rare-drop quest starters this faction can take."""
    fmask = qd.ALLIANCE_MASK if faction == "Alliance" else qd.HORDE_MASK
    out = {}
    for qid, q in db.quests.items():
        if not db.faction_ok(qid, faction) or q["requiredClasses"]:
            continue
        if q["requiredSkill"] or q["requiredSpecialization"] or q["requiredRanks"]:
            continue
        if (q["specialFlags"] or 0) & 1 or q["name"] in br.NOT_LEVELING:
            continue
        if (q["zoneOrSort"] or 0) in br.HOLIDAY_SORTS | br.EVENT_SORTS | {INVASION_SORT}:
            continue
        mask = q["requiredRaces"] or 0
        if mask and (mask & fmask) != fmask:
            continue
        if not db.enders(qid):
            continue
        for kind, iid in db.starters(qid):
            if kind != "item":
                continue
            item = db.items.get(iid) or {}
            drops = [n for n in (item.get("npcDrops") or []) if n in db.npcs]
            if len(drops) < MIN_DROPPERS:
                continue
            for n in drops:
                out.setdefault(n, []).append((iid, qid))
    return out


def objective_entries(db, qid):
    """[(objective name, monster ids killed for it)] for the quest's kill and loot objectives."""
    q = db.quest(qid)
    if not q:
        return []
    objs = q["objectives"] or []
    objs = qd._seq(objs, 6) if objs else [None] * 6
    out = []
    for entry in objs[0] or []:
        cid = entry[0] if isinstance(entry, list) else entry
        if isinstance(entry, list) and len(entry) > 1 and isinstance(entry[1], str):
            continue                      # its own wording ("Heal ...", "Use ... on ..."): not a kill
        out.append((db.name("npc", cid), {cid}))
    for entry in objs[2] or []:
        iid = entry[0] if isinstance(entry, list) else entry
        item = db.items.get(iid) or {}
        drops = [n for n in (item.get("npcDrops") or []) if n in db.npcs]
        plain = [n for n in drops if ((db.npcs[n].get("rank") or 0) not in (1, 2))]
        out.append((item.get("name"), set(plain or drops)))
    for entry in objs[4] or []:
        ids = entry[0] if isinstance(entry, list) and isinstance(entry[0], list) else []
        base = entry[1] if isinstance(entry, list) and len(entry) > 1 else None
        out.append((db.name("npc", base) if base else None, set(ids)))
    return out


def near(db, npc, area, x, y):
    if area is None or x is None:
        return False
    pts = db.spawns("npc", npc).get(area) or []
    return any(math.hypot(p[0] - x, p[1] - y) <= NEAR_STEP for p in pts)


def path_key(meta, s):
    """None for steps every player of the guide sees (and the default route choice),
    else the route choice id or "rep:<factionId>" (as tools/packs/routes.py)."""
    if s.get("rep"):
        return f"rep:{s['rep']['factionId']}"
    c = s.get("choice")
    if c is None:
        return None
    defaults = {ch["options"][0]["id"] for ch in meta.get("choices") or []}
    return None if c in defaults else c


def tier(s):
    """Which steps get the note first: seen by everyone, then optional, then filtered."""
    if s.get("class") or s.get("race"):
        return 2
    return 1 if s.get("optional") else 0


def add_drop_notes(db, faction, parts, base_done, ok=None):
    """Add the rare-drop lines to the route's notes. `parts` is [(guide, steps)];
    `ok(qid, level)` is the variant's suitability check (generate.Hooks.drop_note_ok).
    Returns (parts, [(guide id, item, quest, step note)]) for the summary."""
    ok = ok or (lambda qid, level: True)
    droppers = drop_quests(db, faction)
    routed = {s.get("questId") for _, steps in parts for s in steps if s.get("questId")}
    pointed = {m.get("nextGuideId") for m, _ in parts}
    added = []
    done_main = set(base_done)               # handed in along the default path before this guide
    for gi, (meta, steps) in enumerate(parts):
        side = gi > 0 and meta["id"] not in pointed     # a side branch (Silverpine) starts fresh
        before = set(base_done) if side else set(done_main)
        keys = [None] + sorted({path_key(meta, s) for s in steps} - {None})
        noted = {}                           # item id -> step indexes with its note
        for k in keys:
            on_path = [i for i, s in enumerate(steps) if path_key(meta, s) in (None, k)]
            done, level = set(before), meta.get("minLevel") or 1
            partial = {}                     # quest -> objective names done by earlier steps
            best = {}                        # item -> {filter: (tier, index, quest)}
            for i in on_path:
                s = steps[i]
                level = s.get("_level") or level
                if s.get("action") == "TURNIN" and s.get("questId"):
                    done.add(s["questId"])
                if s.get("action") != "COMPLETE" or not s.get("questId"):
                    continue
                qid = s["questId"]
                entries = objective_entries(db, qid)
                if s.get("objective"):
                    mine = [e for e in entries if e[0] == s["objective"]]
                    partial.setdefault(qid, set()).add(s["objective"])
                else:
                    mine = [e for e in entries if e[0] not in partial.get(qid, set())]
                killed = set().union(*[e[1] for e in mine]) if mine else set()
                # Only the monsters that live where the step sends you (Linen Cloth drops everywhere).
                area = db.map_to_area.get(s.get("zoneMapId"))
                killed = {n for n in killed if near(db, n, area, s.get("x"), s.get("y"))}
                for n in sorted(killed):
                    for iid, dq in droppers.get(n, []):
                        if dq in routed or dq in done:
                            continue
                        q = db.quest(dq)
                        if (q["requiredLevel"] or 0) > level:
                            continue
                        ql = q["questLevel"] or level
                        if ql > level + DROP_LEVEL_OVER or ql < level - DROP_LEVEL_UNDER:
                            continue
                        single, group = q["preQuestSingle"] or [], q["preQuestGroup"] or []
                        if (single and not any(p in done for p in single)) or not all(p in done for p in group):
                            continue
                        if any(e in done for e in (q["exclusiveTo"] or [])):
                            continue
                        if not ok(dq, level):
                            continue
                        t = tier(s)
                        filt = None if t < 2 else (str(s.get("class")), str(s.get("race")))
                        slot = best.setdefault(iid, {})
                        if filt not in slot or t < slot[filt][0]:
                            slot[filt] = (t, i, dq)
            for iid, by_filter in best.items():
                # Already noted on a step this path's players see: once is enough.
                if any(path_key(meta, steps[i]) in (None, k) for i in noted.get(iid, [])):
                    continue
                if None in by_filter:
                    chosen = [by_filter[None]]
                else:
                    chosen = list(by_filter.values())
                for t, i, dq in chosen:
                    noted.setdefault(iid, []).append(i)
                    s = steps[i]
                    item = (db.items.get(iid) or {}).get("name") or "the item"
                    line = note_text(item, db.quest(dq)["name"])
                    s["note"] = f"{s['note']} {line}" if s.get("note") else line
                    added.append((meta["id"], item, db.quest(dq)["name"], s["note"]))
        if not side:
            done_main |= {s["questId"] for s in steps
                          if s.get("action") == "TURNIN" and s.get("questId") and path_key(meta, s) is None}
    return parts, added
