"""Check the dungeons and classes pack (packs/AetherGuide_DungeonsAndClasses).

Without --questiedb it checks structure only (runs in CI):
  - the TOC: interface, version (dungeons_classes.PACK_VERSION), depends on AetherGuide, load on demand, lists every file
  - every guide has a unique id (not used by the campaign either), pack = "dungeons_classes",
    and Pack.lua registers exactly these guides
  - walkthroughs have kind = "walkthrough", a dungeon name and map IDs; class guides have
    kind = "class" and every step carries that class
  - every step has a known action, a map ID, coordinates in range (or gameWaypoint on a
    quest step inside a dungeon, where the data has no positions), GRIND has a level
  - quest steps come in order: a COMPLETE or TURNIN only after its ACCEPT, unless the quest
    is picked up outside the guide (walkthroughs; one they give inside comes after that pickup)
  - no other guide add-on is named in the text

With --questiedb it also checks the facts against the database:
  - every quest exists (QuestieDB, or AllTheThings' import for the new dungeons) and the
    step's faction can take it
  - class guides: each pickup's prerequisites are turned in earlier in the guide or on the
    free or campaign routes; ACCEPT and TURNIN coordinates are within 1% of the map from where
    the quest giver stands (quests started from an item are exempt)
  - walkthroughs: map IDs, instance ID and entrance match the dungeon data, and boss NPC IDs exist;
    every quest is offered by something (an NPC, object or item); an objective step for a quest
    with more than one objective names the one it covers (the rest may be outside or crafted,
    so the quest isn't ready to hand in there)

Usage: python3 tools/packs/verify_dungeons_classes.py [--questiedb PATH] [--starter PATH] [--att-world PATH]
"""
import argparse
import json
import math
import pathlib
import re
import sys

from lupa import LuaRuntime

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PACK = ROOT / "packs" / "AetherGuide_DungeonsAndClasses"
PACK_ID = "dungeons_classes"
# The version the generator writes (dungeons_classes.py's PACK_VERSION).
PACK_VERSION = re.search(r'^PACK_VERSION = "([^"]+)"', (HERE / "dungeons_classes.py").read_text(), re.M).group(1)
# Every step type the 2.0 engine knows (Core.lua ValidateAllGuides): the 1.x ones,
# the endgame ones (EndgameProgress.lua) and the profession, item and hand-in ones
# (AdaptiveProgress.lua).
VALID = {"ACCEPT", "COMPLETE", "TURNIN", "TRAVEL", "FLY", "HEARTH", "TRAIN", "GRIND", "BUY",
         "CHECKLIST", "ACQUIRE", "EQUIP", "REPUTATION", "ATTUNE", "INSTANCE", "BOSS", "ENCHANT",
         "LEARN_PROFESSION", "TRAIN_RANK", "SKILL_TARGET", "GATHER_LOOP", "GATHER", "CRAFT", "LEARN_RECIPE",
         "EVENT_WAIT", "HANDIN"}
# Steps that may have no map position (RouteCodec.lua ValidateWaypoint): they finish
# from your skill, bags or a hand-in, not from where you stand.
NO_POSITION = {"LEARN_PROFESSION", "TRAIN_RANK", "SKILL_TARGET", "GATHER_LOOP", "GATHER", "CRAFT", "LEARN_RECIPE",
               "EVENT_WAIT", "HANDIN"}


def no_position(s):
    return s.get("action") in NO_POSITION and s.get("zoneMapId") is None and s.get("x") is None \
        and s.get("y") is None and not s.get("gameWaypoint")
CLASSES = {"WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID"}
OTHER_ADDONS = re.compile(r"zygor|restedxp|rested xp|questie|dugi|joana|guidelime|azeroth auto pilot|tourguide",
                          re.I)


def lua_to_py(v):
    if hasattr(v, "items"):
        d = {k: lua_to_py(x) for k, x in v.items()}
        if d and all(isinstance(k, int) for k in d) and set(d) == set(range(1, len(d) + 1)):
            return [d[i] for i in range(1, len(d) + 1)]
        return d
    return v


def load(files):
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        guides, packs = {}, {}
        AetherGuide = { API_VERSION = 1 }
        function AetherGuide:RegisterGuide(g) table.insert(guides, g) end
        function AetherGuide:RegisterPack(p) table.insert(packs, p) end
    """)
    for f in files:
        lua.execute(f.read_text())
    g = lua.globals()
    return [lua_to_py(x) for x in g.guides.values()], [lua_to_py(x) for x in g.packs.values()]


def read_toc(problems):
    tocs = list(PACK.glob("*.toc"))
    if len(tocs) != 1 or tocs[0].stem != PACK.name:
        problems.append(f"{PACK.name}: needs exactly one TOC named {PACK.name}.toc")
        return []
    text = tocs[0].read_text()
    meta = dict(re.findall(r"^## ([\w-]+): (.*)$", text, re.M))
    want = {"Interface": "16001", "Version": PACK_VERSION, "Dependencies": "AetherGuide", "LoadOnDemand": "1",
            "X-Part-Of": "AetherGuide"}
    for k, v in want.items():
        if meta.get(k) != v:
            problems.append(f"TOC: {k} should be {v}, is {meta.get(k)}")
    files = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]
    for f in files:
        if not (PACK / f).exists():
            problems.append(f"TOC lists {f}, which doesn't exist")
    for f in PACK.glob("*.lua"):
        if f.name not in files:
            problems.append(f"{f.name} isn't in the TOC")
    if files and files[-1] != "Pack.lua":
        problems.append("Pack.lua should load last")
    return [PACK / f for f in files if (PACK / f).exists()]


def campaign_ids():
    ids = set()
    for f in ROOT.glob("AetherGuide_Campaign_Campaign/*_Campaign_12_60.lua"):
        ids |= set(re.findall(r'^\s+id = "([^"]+)"', f.read_text(), re.M))
    return ids


def check_structure(guides, packs, problems):
    ids = [g["id"] for g in guides]
    dupes = {i for i in ids if ids.count(i) > 1} | (set(ids) & campaign_ids())
    for d in dupes:
        problems.append(f"{d}: guide id used twice")
    if len(packs) != 1:
        problems.append(f"Pack.lua should register one pack, registers {len(packs)}")
    else:
        p = packs[0]
        if p.get("id") != PACK_ID or p.get("kind") != "pack" or p.get("version") != PACK_VERSION or not p.get("title"):
            problems.append(f"RegisterPack fields wrong: {dict((k, p.get(k)) for k in ('id', 'kind', 'version', 'title'))}")
        if sorted(p.get("guides") or []) != sorted(ids):
            problems.append("RegisterPack guides don't match the guides in the pack")
    for g in guides:
        gid = g["id"]
        if not gid.startswith("pack_dc_"):
            problems.append(f"{gid}: id should start with pack_dc_")
        if g.get("pack") != PACK_ID:
            problems.append(f"{gid}: pack should be {PACK_ID}")
        if not g.get("protected"):
            problems.append(f"{gid}: not protected")
        kind = g.get("kind")
        if kind == "walkthrough":
            if not g.get("dungeon") or not g.get("entrance"):
                problems.append(f"{gid}: walkthrough without dungeon or entrance")
        elif kind == "class":
            if g.get("class") not in CLASSES or g.get("faction") not in ("Alliance", "Horde"):
                problems.append(f"{gid}: class guide needs class and faction")
        elif kind == "class_extra":
            # class_extras.py: epic chains, grinding, pets, weapons, services, escapes.
            if g.get("faction") not in ("Alliance", "Horde") or (g.get("class") and g["class"] not in CLASSES):
                problems.append(f"{gid}: class extra needs a faction (and a known class, if any)")
            if not any(s.get("class") for s in g["steps"]):
                problems.append(f"{gid}: class extra without class steps")
        else:
            problems.append(f"{gid}: unknown kind {kind}")
        accepted = set()
        texts = [g.get("title") or ""]
        for i, s in enumerate(g["steps"], 1):
            where = f"{gid} #{i}"
            a = s.get("action")
            texts += [s.get("note") or "", s.get("warn") or ""]
            if a not in VALID:
                problems.append(f"{where}: bad action {a}")
            if s.get("action") == "BOSS" and s.get("bossIndex") and g.get("kind") == "walkthrough":
                if not 1 <= s["bossIndex"] <= len(g.get("bosses") or []):
                    problems.append(f"{where}: bossIndex {s['bossIndex']} isn't one of the guide's bosses")
                continue   # done when that boss dies; no position (the engine refuses one)
            if (not isinstance(s.get("zoneMapId"), int) or s["zoneMapId"] <= 0) and not no_position(s):
                problems.append(f"{where}: missing map ID")
            inside = s.get("gameWaypoint") and s.get("questId") and s.get("x") is None and s.get("y") is None
            if not inside:
                for c in ("x", "y"):
                    if (not isinstance(s.get(c), (int, float)) or not 0 <= s[c] <= 100) and not no_position(s):
                        problems.append(f"{where}: {c} out of range: {s.get(c)}")
            elif not s.get("dungeon"):
                problems.append(f"{where}: a step without coordinates must be inside a dungeon")
            if a == "GRIND" and not s.get("level"):
                problems.append(f"{where}: GRIND without level")
            if a in ("ACCEPT", "COMPLETE", "TURNIN") and not isinstance(s.get("questId"), int):
                problems.append(f"{where}: {a} without questId")
            cl = s.get("class")
            for c in (cl if isinstance(cl, list) else [cl] if cl else []):
                if c not in CLASSES:
                    problems.append(f"{where}: unknown class {c}")
            if kind == "class" and cl != g.get("class"):
                problems.append(f"{where}: step class {cl} isn't the guide's class")
            q = s.get("questId")
            if a == "ACCEPT":
                accepted.add(q)
            elif a in ("COMPLETE", "TURNIN") and kind == "class" and q not in accepted:
                problems.append(f"{where}: {a} {q} before it was accepted")
            elif a in ("COMPLETE", "TURNIN") and kind == "walkthrough" and q not in accepted \
                    and any(t.get("action") == "ACCEPT" and t.get("questId") == q for t in g["steps"][i:]):
                # Picked up inside: the walkthrough passes its steps until you have it.
                problems.append(f"{where}: {a} {q} comes before the walkthrough's own pickup")
        for t in texts:
            if OTHER_ADDONS.search(t):
                problems.append(f"{gid}: names another add-on: {t[:80]}")


def check_facts(guides, args, problems):
    sys.path.insert(0, str(HERE.parent))
    import questdata as qd
    db = qd.DB(args.questiedb)
    att = {}
    if args.att_world and pathlib.Path(args.att_world).exists():
        sys.path.insert(0, str(HERE.parent))
        import corrections
        att = {q["id"]: q for q in corrections.load_att_world(args.att_world)["quests"].values()}
    import forever_class_quests as fcq
    forever = fcq.load() if fcq.DATA.exists() else {}
    unchecked = set()
    roster_unchecked = []
    for g in guides:
        kind, gid = g.get("kind"), g["id"]
        known = set()
        if kind == "class":
            texts = [(ROOT / "AetherGuide_Campaign_Campaign" / f"{g['faction']}_Campaign_12_60.lua").read_text()]
            if args.starter:
                for f in list(pathlib.Path(args.starter).glob(f"{g['faction']}_*.lua")) + \
                        list(pathlib.Path(args.starter).glob("Skyborne_*.lua")):
                    texts.append(f.read_text())
            for t in texts:
                known |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', t)}
        done = set()
        for i, s in enumerate(g["steps"], 1):
            q, a = s.get("questId"), s.get("action")
            if not q:
                continue
            where = f"{gid} #{i} ({a} {q})"
            quest = db.quest(q)
            if not quest:
                if q in att:
                    f = att[q].get("faction")
                    if s.get("faction") and f and f != s["faction"]:
                        problems.append(f"{where}: faction doesn't match")
                    fc = forever.get(q)
                    if fc and kind == "class":
                        # Forever's own class quests (tools/forever_class_quests.py): class and races.
                        classes = s["class"] if isinstance(s.get("class"), list) else [s.get("class")]
                        if not set(classes) & set(fc["classes"]):
                            problems.append(f"{where}: AllTheThings gives it to {fc['classes']}, not {classes}")
                        want = {fcq.RACE_NAMES[r] for r in fc["races"] or [] if fcq.RACE_SIDE[r] == g["faction"]}
                        if fc["races"] and not want:
                            problems.append(f"{where}: no {g['faction']} race can take it")
                        if s.get("race") and want and not set(s["race"]) <= want:
                            problems.append(f"{where}: race {s['race']} wider than AllTheThings' {sorted(want)}")
                        if fc["races"] and not s.get("race") and want != set(fcq.FACTION_RACES[g["faction"]]):
                            problems.append(f"{where}: no race filter, but only {sorted(want)} can take it")
                    continue
                if not att and s.get("dungeon") and g.get("kind") == "walkthrough" and not g.get("instanceId"):
                    unchecked.add(q)          # a new-dungeon quest; AllTheThings' import isn't here
                    continue
                problems.append(f"{where}: quest not in the data")
                continue
            facs = [s["faction"]] if s.get("faction") else [g["faction"]] if g.get("faction") in ("Alliance", "Horde") \
                else ["Alliance", "Horde"]
            if not any(db.faction_ok(q, f) for f in facs):
                problems.append(f"{where}: not available to {'/'.join(facs)}")
            mask = quest["requiredClasses"] or 0
            if mask and s.get("class"):
                for c in (s["class"] if isinstance(s["class"], list) else [s["class"]]):
                    if not any(n == c and mask & b for b, n in qd.CLASS_BITS.items()):
                        problems.append(f"{where}: {c} can't take this quest")
            if kind == "class" and a == "ACCEPT":
                single, group = quest["preQuestSingle"] or [], quest["preQuestGroup"] or []
                have = done | known
                if single and not any(p in have for p in single):
                    problems.append(f"{where}: needs one of {single} turned in first")
                if group and not all(p in have for p in group if db.quest(p) and db.faction_ok(p, g["faction"])):
                    problems.append(f"{where}: needs all of {group} turned in first")
            if a == "TURNIN":
                done.add(q)
            if kind == "walkthrough":
                if not db.starters(q):
                    problems.append(f"{where}: nothing in the game offers this quest")
                o = quest["objectives"] or []
                o = qd._seq(o, 6) if o else [None] * 6
                count = sum(len(x or []) for x in (o[0], o[1], o[2], o[4]))
                # A step that names everything the quest needs ("bring A, B and C") covers it all.
                names = [db.name(k, e[0] if isinstance(e, list) else e) for k, x in (("npc", o[0]), ("object", o[1]))
                         for e in (x or [])]
                names += [(db.items.get(e[0] if isinstance(e, list) else e) or {}).get("name") or "?" for e in (o[2] or [])]
                whole = len(names) == count and all(n in (s.get("note") or "") for n in names)
                if a == "COMPLETE" and count > 1 and not s.get("objective") and not whole:
                    problems.append(f"{where}: {count} objectives but the step doesn't say which it covers")
            if kind == "class_extra" and s.get("gameWaypoint"):
                continue   # AllTheThings' position or a dungeon entrance: the game's marker leads
            if a in ("ACCEPT", "TURNIN") and s.get("x") is not None and not s.get("item"):
                givers = [x for x in db.starters(q) if x[0] != "item"] if a == "ACCEPT" else db.enders(q)
                # NPCs only met inside a dungeon have no position: the step points at its entrance.
                if s.get("dungeon") and " inside " in (s.get("note") or "") and \
                        any(not db.spawns(k, e) and db.spawn_areas(k, e) for k, e in givers):
                    continue
                area = db.map_to_area.get(s["zoneMapId"])
                near = min((math.hypot(p[0] - s["x"], p[1] - s["y"])
                            for k, e in givers for p in (db.spawns(k, e).get(area) or [])), default=None)
                if near is None or near > 1.0:
                    problems.append(f"{where}: no quest giver at {s['x']}, {s['y']} (nearest {near})")
        if kind == "walkthrough":
            match = [a for a, d in db.dungeons.items() if d[0] == g["dungeon"]]
            if not match:
                problems.append(f"{gid}: dungeon {g['dungeon']} not in the data")
                continue
            areas = {a for a, d in db.dungeon_area.items() if d in match}
            maps = {db.area_to_map.get(a) for a in areas}
            for m in g.get("mapIds") or []:
                if m not in maps:
                    problems.append(f"{gid}: map {m} isn't one of the dungeon's maps")
            e = g["entrance"]
            locs = [l for a in match for l in db.dungeons[a][3]]
            if not any(db.area_to_map.get(z) == e["zoneMapId"] and abs(x - e["x"]) <= 0.1 and abs(y - e["y"]) <= 0.1
                       for z, x, y in locs):
                problems.append(f"{gid}: entrance isn't the data's entrance")
            for b in g.get("bosses") or []:
                nid = b.get("npcId")
                if not nid:
                    continue
                if nid not in db.npcs:
                    # Encounter rosters come from the client's encounter records, newer than QuestieDB.
                    if g.get("encounterRoster"):
                        roster_unchecked.append(f"{gid}: {b['name']}")
                    else:
                        problems.append(f"{gid}: boss {b['name']} has an unknown NPC ID")
                elif db.npcs[nid]["name"] not in (b["name"], b.get("encounterName")):
                    problems.append(f"{gid}: boss {b['name']} NPC ID is {db.npcs[nid]['name']}")
    if roster_unchecked:
        print(f"note: {len(roster_unchecked)} encounter-roster bosses aren't in QuestieDB yet, not checked")
    if unchecked:
        print(f"note: {len(unchecked)} quests in Forever's new dungeons not checked "
              "(pass --att-world with the AllTheThings import to check them)")


def main():
    ap = argparse.ArgumentParser()
    sys.path.insert(0, str(HERE.parent))
    import starter_dir
    ap.add_argument("--questiedb")
    ap.add_argument("--starter", type=starter_dir.resolve)
    ap.add_argument("--att-world", default=str(HERE.parent / "data" / "att_world.json"))
    args = ap.parse_args()
    problems = []
    files = read_toc(problems)
    guides, packs = load(files)
    kinds = {}
    for g in guides:
        kinds[g.get("kind")] = kinds.get(g.get("kind"), 0) + 1
    print(f"{PACK.name}: {len(guides)} guides ({', '.join(f'{v} {k}' for k, v in sorted(kinds.items()))}), "
          f"{sum(len(g['steps']) for g in guides)} steps")
    check_structure(guides, packs, problems)
    if args.questiedb:
        check_facts(guides, args, problems)
    for p in problems:
        print("FAIL " + p)
    print(f"{len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
