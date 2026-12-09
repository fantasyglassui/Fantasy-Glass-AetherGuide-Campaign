"""Secret quests (4.0), part of the Explorer and achievements pack.

Quests most players miss because no quest giver offers them: they start
from an item you loot (a drop, or something lying in the world) or from an
object (a sign, a book, a grave). QuestieDB says how each quest starts
(startedBy: NPCs, objects, items); a quest counts when nothing but items and
objects start it. Quests inside dungeons and raids, class quests, repeatable
hand-ins and profession quests are left out, and so are quests whose start
the router can't place (an item with no known drop spot).

Per faction, one guide per continent and level band, planned nearest first
with packlib's Router (the quests leading up to them come too). The pickup
note names the item or object and, for a drop, the monster that drops it.
Drop chances aren't in the data, so the notes don't promise one.

Built by tools/packs/explorer.py into AetherGuide_Explorer/Secret_<faction>.lua.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
from routes import ZONE_NAMES, continent  # noqa: E402

PACK = {"id": "explorer"}
CATEGORY = "Secret quests"
BANDS = [(1, 29), (30, 60)]


def hidden_start(db, qid):
    """True when only items and objects start the quest."""
    st = db.starters(qid)
    return bool(st) and all(k in ("item", "object") for k, _ in st)


def candidates(db, faction):
    out = {}
    for qid, v in db.quests.items():
        area = v["zoneOrSort"] or 0
        if area in db.dungeon_area or not hidden_start(db, qid):
            continue
        m = db.area_to_map.get(area)
        if m and m not in ZONE_NAMES:
            continue
        if not db.faction_ok(qid, faction) or v["requiredClasses"] or (v["specialFlags"] or 0) & 1 or v["requiredSkill"]:
            continue
        out[qid] = m
    return out


def start_note(db, c):
    return "Hidden start: no quest giver offers this one."


def placeable(db, c):
    """The start is somewhere we can send you: an object, or an item with a
    known monster or spot (not "monsters here"). Wanted posters are left to
    the Treasure pack's bounty guides."""
    s = c["starts"][0]
    if s["kind"] == "object":
        return not db.name("object", s["id"]).lower().startswith("wanted")
    return bool(s.get("from")) and s["from"] != "monsters here"


def guides(db, faction, att_world, report):
    found = candidates(db, faction)
    out = []
    for cont in ("Eastern Kingdoms", "Kalimdor"):
        for lo, hi in BANDS:
            r = pl.Router(db, faction, att_world=att_world)
            targets = []
            for qid, m in sorted(found.items()):
                q = db.quest(qid)
                lvl = q["requiredLevel"] or q["questLevel"] or 0
                c = r.info(qid)
                if not c or not (lo <= max(1, lvl) <= hi) or not placeable(db, c):
                    continue
                zone = db.area_to_map.get(c["starts"][0]["point"][0])
                if not zone or continent(zone) != cont:
                    continue
                targets.append(qid)
            if not targets:
                continue
            order = r.closure(targets)
            steps = r.route(order)
            if not steps:
                continue
            tset = set(targets)
            for s in steps:
                if s["action"] == "ACCEPT" and s.get("questId") in tset:
                    s["note"] = start_note(db, r.info(s["questId"])) + (" " + s["note"] if s.get("note") else "")
            pl.add_requirements(db, faction, steps)
            pl.check_coords(steps)
            first = steps[0]
            steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                             "radius": 60, "optional": True,
                             "note": f"Quests that start from an item or an object, not a quest giver: "
                                     f"{len(targets)} in {cont} from level {lo} to {hi}. Pickups wait until "
                                     f"you're the level for them."})
            key = "ek" if cont == "Eastern Kingdoms" else "k"
            g = {"id": f"secret_{faction.lower()}_{key}_{lo}_{hi}", "title": f"Secret quests: {cont} ({lo}-{hi})",
                 "category": CATEGORY, "pack": PACK["id"], "faction": faction, "minLevel": lo, "maxLevel": hi,
                 "protected": True}
            out.append((g, steps))
            report.append(f"{faction} secret quests {cont} {lo}-{hi}: {len(targets)} quests, {len(steps)} steps; "
                          f"left out {len(r.skipped)}")
    return out


def build_files(db, att_world, report):
    return [(f"Secret_{faction}.lua", guides(db, faction, att_world, report)) for faction in ("Alliance", "Horde")]
