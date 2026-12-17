"""Check the campaign route files (the campaign, speed, alt and hardcore-safe families; tools/layout.py).

Without --questiedb it checks structure only (used in CI):
  - every step has an action, a map ID and coordinates in range
  - quest steps come in order: ACCEPT before COMPLETE before TURNIN, along every
    route choice (each option is checked as its own path through the guide)
  - route choices are well formed, every step's choice is one of its guide's
    options, and each option after the first hands in every quest it picks up
  - rep and vendor fields have the right shape
  - nextGuideId links point at guides in the same file, and every guide is protected
  - Manifest.lua and the family TOCs match the route files (tools/layout.py)

With --questiedb it also checks each quest against the database:
  - the quest exists and this faction can take it
  - its prerequisites were turned in earlier in the route (or in the starter routes),
    along each route choice
  - new-zone quests that need a reputation carry a matching rep field
  - ACCEPT and TURNIN coordinates are where the quest giver actually stands
  - every correction in tools/data/corrections.json still matches QuestieDB
  - the steps in tools/data/owner_confirmed.json (positions the owner confirmed
    in game, Dec 2026, where QuestieDB or AllTheThings says otherwise) are
    accepted at exactly the listed position; nothing else gets a wider tolerance
  - quests of Forever's new dungeons (tools/data/new_dungeons.json, from
    AllTheThings) are checked the same way once att_dungeons.py adds them;
    their guessed turn-ins must carry gameWaypoint, and a pickup from an item
    (item = <id>) must be at the entrance of the dungeon the item drops in

Usage: python3 tools/verify.py [--questiedb PATH --starter PATH]
(--starter: the engine repo or its AetherGuide_Starter folder; required with --questiedb)
Exits non-zero if anything fails.
"""
import argparse
import json
import math
import pathlib
import re
import sys

from lupa import LuaRuntime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import corrections  # noqa: E402
import layout  # noqa: E402
import owner_confirmed  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
VALID = {"ACCEPT", "COMPLETE", "TURNIN", "TRAVEL", "FLY", "HEARTH", "TRAIN", "GRIND", "BUY"}
# The gathering routes' profession steps (the engine's AdaptiveProgress.lua).
VALID |= {"LEARN_PROFESSION", "TRAIN_RANK", "GATHER_LOOP"}


def route_files():
    """Every 12-60 route file the campaign loads (the campaign and the speed, alt
    hardcore-safe and group families; tools/layout.py), in catalog order. The dungeon
    quest guides are stand-alone guides, checked by tools/packs/verify_packs.py instead."""
    return layout.files(layout.ROUTE_FAMILIES)


# The route each guide category is, so a player can tell them apart.
CATEGORIES = {"Complete Campaign (12-60)", "Speed route (12-60)", "Alt route (12-60)", "Hardcore-safe route (12-60)",
              "Group route (12-60)"}
# 4.1 routes-41b.
CATEGORIES |= {"Duo route (12-60)", "Hardcore duo route (12-60)", "Healer route (12-60)",
               "PvP realm route (12-60)", "Quiet route (12-60)"}
# 4.1 routes-41a.
CATEGORIES |= {"Dungeon leveling route (12-60)", "No-grind route (12-60)", "Mining route (12-60)",
               "Herbalism route (12-60)"}


# Key order of the rep and vendor tables, as generate.py and vendors.py write them.
FIELD_ORDER = ("factionId", "standing", "food", "water", "ammo", "reagents")


def load_guides(path):
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        guides = {}
        AetherGuide = { API_VERSION = 1 }
        function AetherGuide:RegisterGuide(g) table.insert(guides, g) end
    """)
    lua.execute(path.read_text())
    out = []
    for g in lua.globals().guides.values():
        steps = [dict(s.items()) for s in g.steps.values()]
        for s in steps:
            for k in ("race", "class", "pre", "excl"):
                if s.get(k) is not None and not isinstance(s[k], str):
                    s[k] = list(s[k].values())
            for k in ("rep", "vendor"):
                if s.get(k) is not None and not isinstance(s[k], (str, int, float, bool)):
                    # Lua's table order changes from run to run: keep the order the generators write.
                    s[k] = dict(sorted(s[k].items(), key=lambda kv: (FIELD_ORDER.index(kv[0])
                                                                     if kv[0] in FIELD_ORDER else 99, str(kv[0]))))
        choices = []
        if g.choices is not None:
            for c in g.choices.values():
                opts = [dict(o.items()) for o in c.options.values()] if c.options is not None else []
                choices.append({"group": c.group, "text": c.text, "options": opts})
        out.append({k: g[k] for k in ("id", "title", "category", "faction", "minLevel", "maxLevel", "nextGuideId",
                                      "protected")}
                   | {"steps": steps, "choices": choices})
    return out


VENDOR_KINDS = {"food", "water", "ammo", "reagents"}


def option_ids(g):
    return [o.get("id") for c in g["choices"] for o in c["options"]]


def paths(g):
    """[(option id or None, [(step number, step), ...])]: one path through the guide
    per route choice (steps without a choice are on every path), or one path."""
    numbered = list(enumerate(g["steps"], 1))
    ids = option_ids(g)
    if not ids:
        return [(None, numbered)]
    return [(o, [(i, s) for i, s in numbered if s.get("choice") in (None, o)]) for o in ids]


def check_choices(g, problems):
    ids = option_ids(g)
    for c in g["choices"]:
        if not c.get("group") or not c.get("text"):
            problems.append(f"{g['id']}: a route choice without group or text")
        if len(c["options"]) < 2:
            problems.append(f"{g['id']}: route choice {c.get('group')} has fewer than two options")
        for o in c["options"]:
            if not isinstance(o.get("id"), str) or not o["id"] or not o.get("text"):
                problems.append(f"{g['id']}: route choice option without id or text: {o}")
    if len(ids) != len(set(ids)):
        problems.append(f"{g['id']}: route choice option ids repeat: {ids}")
    used = {s.get("choice") for s in g["steps"]} - {None}
    for i, s in enumerate(g["steps"], 1):
        if s.get("choice") is not None and s["choice"] not in ids:
            problems.append(f"{g['id']} #{i}: choice {s['choice']} isn't one of the guide's options")
    for o in ids:
        if o not in used:
            problems.append(f"{g['id']}: option {o} has no steps")
    # Every option but the first (the default, which hands open quests on to the
    # next part like any other) must hand in every quest it picks up.
    defaults = {c["options"][0].get("id") for c in g["choices"] if c["options"]}
    for o in ids:
        if o in defaults:
            continue
        own = [s for s in g["steps"] if s.get("choice") == o]
        accepted = {s.get("questId") for s in own if s.get("action") == "ACCEPT"}
        turned = {s.get("questId") for s in own if s.get("action") == "TURNIN"}
        for q in sorted(accepted - turned):
            problems.append(f"{g['id']}: option {o} picks up {q} but never hands it in")


def check_fields(where, s, problems):
    rep = s.get("rep")
    if rep is not None:
        if not isinstance(rep, dict) or not isinstance(rep.get("factionId"), int) \
                or not isinstance(rep.get("standing"), int) or not 1 <= rep["standing"] <= 8:
            problems.append(f"{where}: bad rep {rep}")
    vendor = s.get("vendor")
    if vendor is not None:
        if not isinstance(vendor, dict) or not vendor or set(vendor) - VENDOR_KINDS \
                or any(v is not True for v in vendor.values()):
            problems.append(f"{where}: bad vendor {vendor}")


def check_structure(name, guides, problems):
    ids = {g["id"] for g in guides}
    accepted_main = set()
    for g in guides:
        if not g["protected"]:
            problems.append(f"{g['id']}: not protected")
        if g["category"] not in CATEGORIES:
            problems.append(f"{g['id']}: unknown category {g['category']}")
        if g["nextGuideId"] and g["nextGuideId"] not in ids:
            problems.append(f"{g['id']}: nextGuideId {g['nextGuideId']} isn't in {name}")
        check_choices(g, problems)
        for i, s in enumerate(g["steps"], 1):
            where = f"{g['id']} #{i}"
            if s.get("action") not in VALID:
                problems.append(f"{where}: bad action {s.get('action')}")
            if not isinstance(s.get("zoneMapId"), int) or s["zoneMapId"] <= 0:
                problems.append(f"{where}: missing map ID")
            for c in ("x", "y"):
                if s.get("gameWaypoint") and s.get("action") == "COMPLETE" and s.get(c) is None:
                    continue                    # the game's quest waypoint guides this one
                if not isinstance(s.get(c), (int, float)) or not 0 <= s[c] <= 100:
                    problems.append(f"{where}: {c} out of range: {s.get(c)}")
            if s.get("action") == "GRIND" and not s.get("level"):
                problems.append(f"{where}: GRIND without level")
            if s.get("warn") is not None and (not isinstance(s["warn"], str) or not s["warn"].strip()):
                problems.append(f"{where}: warn must be text")
            if s.get("dungeon") is not None and not isinstance(s["dungeon"], str):
                problems.append(f"{where}: dungeon must be a name")
            check_fields(where, s, problems)
        # Quest order along each route choice; the next guide follows the first option.
        after = None
        for option, steps in paths(g):
            accepted = set(accepted_main)
            for i, s in steps:
                where = f"{g['id']} #{i}" + (f" ({option})" if option else "")
                q = s.get("questId")
                if s.get("action") == "ACCEPT":
                    accepted.add(q)
                elif s.get("action") == "COMPLETE" and q not in accepted:
                    problems.append(f"{where}: COMPLETE {q} before it was accepted")
                elif s.get("action") == "TURNIN" and q not in accepted and q not in CARRY_IN:
                    problems.append(f"{where}: TURNIN {q} never accepted")
            if after is None:
                after = accepted
        accepted_main = after


CARRY_IN = {109}   # Report to Gryan Stoutmantle: accepted at the end of the Elwynn starter route


def load_new_zone_quests():
    path = pathlib.Path(__file__).parent / "data/new_zones.json"
    if not path.exists():
        return {}
    data = corrections.load_new_zones(path)
    return {q["id"]: q for z in data["zones"].values() for q in z["quests"]}


NEW_ZONE_QUESTS = load_new_zone_quests()


def check_new_zone(where, s, q, faction, done, problems):
    """Quests from AllTheThings' data: faction, prerequisites and the giver's spot."""
    a = s["action"]
    if q["faction"] not in (None, faction):
        problems.append(f"{where}: not available to {faction}")
    if a == "ACCEPT":
        need = q["preNeeded"] or len(q["pre"])
        # Reputation quests: the chains that earn the reputation (outside this zone)
        # aren't on the route. The step lists them in pre, so the add-on only offers
        # the pickup to players who did them.
        have = sum(1 for p in q["pre"] if p in done
                   or (s.get("rep") and p not in NEW_ZONE_QUESTS and p in (s.get("pre") or [])))
        if q["pre"] and have < need:
            problems.append(f"{where}: needs {q['pre']} turned in first")
        near = min((math.hypot(p[1] - s["x"], p[2] - s["y"]) for p in q["points"] if p[0] == s["zoneMapId"]),
                   default=None)
        if (near is None or near > 1.0) and not owner_confirmed.position_ok(s["questId"], a, s["zoneMapId"],
                                                                            s["x"], s["y"]):
            problems.append(f"{where}: no quest giver at {s['x']}, {s['y']} (nearest {near})")
    elif a == "TURNIN":
        if not s.get("gameWaypoint"):
            problems.append(f"{where}: inferred turn-in without gameWaypoint")
        done.add(s["questId"])


def check_item_start(where, s, q, db, problems):
    """A pickup from a quest-start item: the item starts the quest, and the step is at
    the entrance of the dungeon the item drops in."""
    if ("item", s["item"]) not in db.starters(q):
        problems.append(f"{where}: item {s['item']} doesn't start this quest")
        return
    area = getattr(db, "item_dungeon", {}).get(s["item"])
    d = db.dungeons.get(area)
    ok = d and any(db.area_to_map.get(z) == s["zoneMapId"] and math.hypot(x - s["x"], y - s["y"]) <= 1.0
                   for z, x, y in d[3])
    if not ok:
        problems.append(f"{where}: item {s['item']} pickup isn't at its dungeon's entrance")


def check_against_db(name, guides, db, starter_done, problems, branch_ids):
    import questdata as qd  # noqa: F401
    faction = guides[0]["faction"]
    done_main = set(starter_done)
    for g in guides:
        start = set(starter_done) if g["id"] in branch_ids else done_main
        first_done = None
        for option, steps in paths(g):
            done = set(start)
            check_path_against_db(g, option, steps, db, faction, done, problems)
            if first_done is None:
                first_done = done
        if g["id"] not in branch_ids:
            done_main = first_done


REP_FACTIONS = {"FACTION_GELKIS_CLAN_CENTAUR": 92, "FACTION_MAGRAM_CLAN_CENTAUR": 93}
STANDINGS = {"NEUTRAL": 4, "FRIENDLY": 5, "HONORED": 6, "REVERED": 7, "EXALTED": 8}


def check_path_against_db(g, option, steps, db, faction, done, problems):
    for i, s in steps:
        q, a = s.get("questId"), s.get("action")
        if a not in ("ACCEPT", "COMPLETE", "TURNIN"):
            continue
        where = f"{g['id']} #{i} ({a} {q})" + (f" [{option}]" if option else "")
        if q in NEW_ZONE_QUESTS and q not in getattr(db, "att_quests", ()):
            nq = NEW_ZONE_QUESTS[q]
            need = nq.get("minReputation")
            if need:
                want = {"factionId": REP_FACTIONS.get(need[0]), "standing": STANDINGS.get(need[1])}
                if s.get("rep") != want:
                    problems.append(f"{where}: needs {need[0]} {need[1]} but has rep {s.get('rep')}")
            elif s.get("rep"):
                problems.append(f"{where}: rep {s['rep']} on a quest that needs no reputation")
            check_new_zone(where, s, nq, faction, done, problems)
            continue
        quest = db.quest(q)
        if not quest:
            problems.append(f"{where}: quest not in the database")
            continue
        if not db.faction_ok(q, faction):
            problems.append(f"{where}: not available to {faction}")
        if a == "ACCEPT":
            single = quest["preQuestSingle"] or []
            group = quest["preQuestGroup"] or []
            if single and not any(p in done for p in single):
                problems.append(f"{where}: needs one of {single} turned in first")
            if group and not all(p in done for p in group):
                problems.append(f"{where}: needs all of {group} turned in first")
            givers = [x for x in db.starters(q) if x[0] != "item"]
            if s.get("item"):
                check_item_start(where, s, q, db, problems)
                continue
        elif a == "TURNIN":
            givers = db.enders(q)
            done.add(q)
            if q in getattr(db, "att_inferred_end", ()) and not s.get("gameWaypoint"):
                problems.append(f"{where}: guessed turn-in without gameWaypoint")
        else:
            continue
        area = db.map_to_area.get(s["zoneMapId"])
        near = min((math.hypot(p[0] - s["x"], p[1] - s["y"])
                    for k, e in givers for p in (db.spawns(k, e).get(area) or [])), default=None)
        if near is None:
            # An NPC QuestieDB has no spawn for (one a quest summons, like the
            # Minor Manifestation of Water): the routes use AllTheThings' position.
            import build_route
            att = build_route.att_giver_points(db)
            near = min((math.hypot(att[e][1] - s["x"], att[e][2] - s["y"])
                        for k, e in givers if k == "npc" and e in att and att[e][0] == area), default=None)
        # NPCs only met inside a dungeon have no map position; the step points
        # at the entrance and its note says so.
        inside = " inside " in (s.get("note") or "") and any(not db.spawns(k, e) for k, e in givers)
        if (near is None or near > 1.0) and not inside and not owner_confirmed.position_ok(q, a, s["zoneMapId"],
                                                                                            s["x"], s["y"]):
            problems.append(f"{where}: no quest giver at {s['x']}, {s['y']} (nearest {near})")


def check_hardcore(name, guides, db, problems):
    """Hardcore-safe route: no escorts, no quests whose kill objectives are all elite,
    every pickup at least at its level minus two, and danger warnings present."""
    sys.path.insert(0, str(pathlib.Path(__file__).parent / "packs"))
    import hardcore as hc
    warned = 0
    for g in guides:
        for i, s in enumerate(g["steps"], 1):
            warned += bool(s.get("warn"))
            q = s.get("questId")
            if s.get("action") != "ACCEPT" or not q:
                continue
            where = f"{g['id']} #{i} (ACCEPT {q})"
            if q in NEW_ZONE_QUESTS:
                need = (NEW_ZONE_QUESTS[q]["minLevel"] or 1) + 2 - hc.LEVEL_MARGIN
            elif db.quest(q):
                quest = db.quest(q)
                need = (quest["questLevel"] or 0) - hc.LEVEL_MARGIN
                why = "needs you to die" if q in hc.DEATH_QUESTS else hc.risky(db, q)
                if why and (q in hc.DEATH_QUESTS or "Dungeon (" not in s.get("note", "")):
                    problems.append(f"{where}: {why} in the hardcore route")
            else:
                continue
            if (s.get("minLevel") or 0) < need:
                problems.append(f"{where}: minLevel {s.get('minLevel')} under the quest's level minus {hc.LEVEL_MARGIN}")
    if not warned:
        problems.append(f"{name}: no danger warnings")


def check_hardcore_duo(name, guides, db, problems):
    """Hardcore duo route: the hardcore-safe checks, except that a quest with elite
    objectives is allowed when a pair can do it safely (hardcore_duo.pair_safe), with
    groupSize 2 and a minLevel of at least its elites' level."""
    sys.path.insert(0, str(pathlib.Path(__file__).parent / "packs"))
    import hardcore as hc
    import hardcore_duo as hd
    warned = pairs = 0
    for g in guides:
        for i, s in enumerate(g["steps"], 1):
            warned += bool(s.get("warn"))
            q = s.get("questId")
            if s.get("action") != "ACCEPT" or not q:
                continue
            where = f"{g['id']} #{i} (ACCEPT {q})"
            if q in NEW_ZONE_QUESTS:
                need = (NEW_ZONE_QUESTS[q]["minLevel"] or 1) + 2 - hc.LEVEL_MARGIN
            elif db.quest(q):
                need = (db.quest(q)["questLevel"] or 0) - hc.LEVEL_MARGIN
                why = "needs you to die" if q in hc.DEATH_QUESTS else hc.risky(db, q)
                if s.get("dungeon") or "Dungeon (" in s.get("note", ""):
                    pass                                     # optional dungeon quests, as in the hardcore route
                elif why == "elite objectives" and hd.pair_safe(db, q):
                    pairs += 1
                    need = hd.pair_level(db, q)
                    if s.get("groupSize") != 2:
                        problems.append(f"{where}: pair quest without groupSize 2")
                elif why and (q in hc.DEATH_QUESTS or "Dungeon (" not in s.get("note", "")):
                    problems.append(f"{where}: {why} in the hardcore duo route")
            else:
                continue
            if (s.get("minLevel") or 0) < need:
                problems.append(f"{where}: minLevel {s.get('minLevel')} under {need}")
    if not warned:
        problems.append(f"{name}: no danger warnings")
    if not pairs:
        problems.append(f"{name}: no pair quests (the duo part of the route is missing)")


def main():
    ap = argparse.ArgumentParser()
    import starter_dir
    ap.add_argument("--questiedb")
    ap.add_argument("--starter", type=starter_dir.resolve)
    args = ap.parse_args()
    if args.questiedb and not args.starter:
        # Without the starter routes every quest they hand in looks missing.
        ap.error("--questiedb needs --starter (the engine repo or its AetherGuide_Starter folder)")
    problems = []
    db = None
    if args.questiedb:
        sys.path.insert(0, str(pathlib.Path(__file__).parent))
        import questdata as qd
        import att_dungeons
        db = qd.DB(args.questiedb)
        att_dungeons.inject(db)
        import forever_class_quests
        forever_class_quests.inject(db)
    problems += layout.check()
    problems += owner_confirmed.problems()
    if db:
        problems += corrections.check(db)
    seen_ids = {}
    for path in route_files():
        guides = load_guides(path)
        faction = guides[0]["faction"]
        n = sum(len(g["steps"]) for g in guides)
        print(f"{path.parent.name}/{path.name}: {len(guides)} guides, {n} steps")
        for g in guides:
            if g["id"] in seen_ids:
                problems.append(f"{g['id']}: guide id used in both {seen_ids[g['id']]} and {path.name}")
            seen_ids[g["id"]] = path.name
            if g["faction"] != faction:
                problems.append(f"{g['id']}: {g['faction']} guide in a {faction} file")
        check_structure(path.name, guides, problems)
        if db:
            starter_done = set()
            if args.starter:
                for f in list(pathlib.Path(args.starter).glob(f"{faction}_*.lua")) + \
                        list(pathlib.Path(args.starter).glob("Skyborne_*.lua")):
                    starter_done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', f.read_text())}
            # Side branches (Horde Silverpine) start fresh from the starter routes.
            pointed = {g["nextGuideId"] for g in guides}
            branch = {g["id"] for g in guides[1:] if g["id"] not in pointed}
            check_against_db(path.name, guides, db, starter_done, problems, branch)
            if path.name.startswith("Hardcore_"):
                check_hardcore(path.name, guides, db, problems)
            if path.name.startswith("HardcoreDuo_"):
                check_hardcore_duo(path.name, guides, db, problems)
    for p in problems:
        print("FAIL " + p)
    print(f"{len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
