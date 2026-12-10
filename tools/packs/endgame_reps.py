"""Reputation turn-in math for the Endgame pack (4.5).

What a repeatable hand-in takes and gives, for the engine's reputation planner
(RepMath.lua): the reputation each hand-in gives (QuestieDB's reputationReward),
the items and how many of each (AllTheThings' cost, or the "0/5 ..." objective),
and the standings it works between (QuestieDB's requiredMinRep/MaxRep, or
AllTheThings' min/maxReputation). Forever's own hand-ins (Ekkal's Blackmaw
pouches and Legashi horns) are only in AllTheThings, which has no reputation
amounts: they carry no amount and the engine learns it the first time you
hand one in. Everything is read as text, never run.
"""
import pathlib
import re

ATT_FOREVER = ".contrib/.db/forever"
FACTION_TOKENS = {"FACTION_ARGENT_DAWN": 529, "FACTION_TIMBERMAW_HOLD": 576, "FACTION_CENARION_CIRCLE": 609,
                  "FACTION_HYDRAXIAN_WATERLORDS": 749, "FACTION_THORIUM_BROTHERHOOD": 59}
STANDING_NUM = {"HATED": 1, "HOSTILE": 2, "UNFRIENDLY": 3, "NEUTRAL": 4, "FRIENDLY": 5, "HONORED": 6,
                "REVERED": 7, "EXALTED": 8}
# QuestieDB's requiredMinRep/MaxRep are raw points from Neutral; the standing each starts at.
RAW_STARTS = [(42000, 8), (21000, 7), (9000, 6), (3000, 5), (0, 4)]

Q_HEAD = re.compile(r"^(\t*)(?:\w+QuestData = )?q\((\d+), \{")
COST = re.compile(r'\{\s*"i",\s*(\d+),\s*(\d+)\s*\}')
REP = re.compile(r"(min|max)Reputation = \{\s*(FACTION_\w+),\s*(\w+)\s*\}")
COUNT = re.compile(r"objective\(\d+, \{\s*-- 0/(\d+) ")
PROVIDER = re.compile(r'provider = \{ "i", (\d+) \}')


def standing_from_raw(raw):
    for start, num in RAW_STARTS:
        if raw >= start:
            return num
    return 4


def _indent(line):
    return len(line) - len(line.lstrip("\t"))


def att_quest_facts(att_root):
    """{questId: {"cost": [(item, n)], "min": (factionId, standing), "max": (...), "repeatable": bool}}."""
    out = {}
    for path in sorted((pathlib.Path(att_root) / ATT_FOREVER).rglob("*.lua")):
        lines = path.read_text(errors="replace").splitlines()
        for i, line in enumerate(lines):
            m = Q_HEAD.match(line)
            if not m:
                continue
            d, qid = len(m.group(1)), int(m.group(2))
            body = []
            for nxt in lines[i + 1:]:
                if nxt.strip() and _indent(nxt) <= d:
                    break
                body.append(nxt)
            if "QuestData = q(" in line:
                # Faction-split quests: what they share is in the parent block, at the same depth.
                for nxt in lines[i + 1:]:
                    if nxt.strip() and _indent(nxt) < d:
                        break
                    if _indent(nxt) == d and not nxt.strip().startswith(("}", "allianceQuestData", "hordeQuestData")):
                        body.append(nxt)
            text = "\n".join(body)
            f = out.setdefault(qid, {"cost": [], "repeatable": False})
            # Only this quest's own lines count (not quests nested in its groups).
            own = []
            for b in body:
                if Q_HEAD.match(b):
                    break
                own.append(b)
            text = "\n".join(own)
            for item, n in COST.findall(text):
                if (int(item), int(n)) not in f["cost"]:
                    f["cost"].append((int(item), int(n)))
            if not f["cost"]:
                cm, pm = COUNT.search(text), PROVIDER.search(text)
                if cm and pm:
                    f["cost"].append((int(pm.group(1)), int(cm.group(1))))
            for kind, tok, standing in REP.findall(text):
                if tok in FACTION_TOKENS and standing in STANDING_NUM:
                    f[kind] = (FACTION_TOKENS[tok], STANDING_NUM[standing])
            if "repeatable = true" in text:
                f["repeatable"] = True
    return out


def turnin(db, facts, qid, faction_id):
    """The engine's repTurnins row for one hand-in: {questId, factionId, rep, items, from, upTo}."""
    v = db.quest(qid)
    f = facts.get(qid) or {}
    row = {"questId": qid, "factionId": faction_id}
    gain = sum(x[1] for x in ((v or {}).get("reputationReward") or []) if x[0] == faction_id)
    if gain > 0:
        row["rep"] = gain
    if f.get("cost"):
        row["items"] = [[i, n] for i, n in f["cost"]]
    lo = (v or {}).get("requiredMinRep")
    hi = (v or {}).get("requiredMaxRep")
    if lo and lo[0] == faction_id and lo[1] > 0:
        row["from"] = standing_from_raw(lo[1])
    elif f.get("min") and f["min"][0] == faction_id:
        row["from"] = f["min"][1]
    if hi and hi[0] == faction_id:
        row["upTo"] = standing_from_raw(hi[1] + 1)
    elif f.get("max") and f["max"][0] == faction_id:
        row["upTo"] = f["max"][1]
    return row


def forever_turnins(att_world, facts, faction_id, faction, known):
    """Repeatable hand-ins for the faction that only AllTheThings knows (Forever's own):
    [(questId, (uiMap, x, y), name, items)]. A quest with no giver uses its lead-in's giver,
    where AllTheThings says it's handed in."""
    out = []
    for qid, f in sorted(facts.items()):
        if qid in known or not f.get("repeatable"):
            continue
        if (f.get("max") or f.get("min") or (None,))[0] != faction_id:
            continue
        q = att_world.get(qid) or att_world.get(str(qid))
        if not q:
            continue
        pts = q.get("points") or []
        lead = None
        for p in q.get("pre") or []:
            lead = att_world.get(p) or att_world.get(str(p))
            if not pts and lead:
                pts = lead.get("points") or []
        side = q.get("faction") or (lead or {}).get("faction")
        if side and side != faction:
            continue
        if not pts:
            continue
        name = (q.get("name") or "").replace(" (Repeatable)", "")
        out.append((qid, tuple(pts[0]), name, f.get("cost") or []))
    return out
