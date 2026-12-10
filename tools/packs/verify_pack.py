"""Check guide packs (packs/<AddonFolder>/).

Without --questiedb it checks structure only:
  - the TOC: Interface, Dependencies: AetherGuide, LoadOnDemand: 1, X-Part-Of,
    Version, and that it lists every Lua file in the folder and nothing missing
  - RegisterPack is called once with id, title, version, kind = "pack" and
    lists exactly the guides the pack registers; every guide has pack = <id>
  - guide IDs are unique across all packs and the campaign routes
  - every step has a known action, a map ID and coordinates in range;
    ACCEPT before COMPLETE before TURNIN; BUY steps have an itemId;
    profession is a known profession and minSkill (1-300) only comes with one

With --questiedb it also checks each step against the data:
  - every step stands on a real spawn point of an NPC or object
    (an ACCEPT or TURNIN on its quest giver, a BUY on a vendor that sells the
    item, a TRAIN on a trainer), so no coordinate is made up
  - quests exist, suit the guide's faction, and their prerequisites come
    earlier in the guide; minSkill on quest steps matches the quest's skill

Usage: python3 tools/packs/verify_pack.py [--questiedb PATH] [packs/AddonFolder ...]
Exits non-zero if anything fails.
"""
import argparse
import pathlib
import re
import sys

from lupa import LuaRuntime

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))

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
               "EVENT_WAIT", "HANDIN", "BOSS"}  # BOSS: ticked off by the encounter, no position


def no_position(s):
    return s.get("action") in NO_POSITION and s.get("zoneMapId") is None and s.get("x") is None \
        and s.get("y") is None and not s.get("gameWaypoint")
PROFESSIONS = {"Mining", "Herbalism", "Skinning", "First Aid", "Cooking", "Fishing", "Alchemy", "Blacksmithing",
               "Enchanting", "Engineering", "Leatherworking", "Tailoring"}
SKILL_IDS = {186: "Mining", 182: "Herbalism", 393: "Skinning", 129: "First Aid", 185: "Cooking", 356: "Fishing"}


def lua_list(v):
    if v is None or isinstance(v, (str, int, float)):
        return v
    return [lua_list(x) for x in v.values()]


def load_pack(folder):
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        guides, packs = {}, {}
        AetherGuide = { API_VERSION = 1, ENGINE_VERSION = 30000 }
        function AetherGuide:RegisterGuide(g) table.insert(guides, g) end
        function AetherGuide:RegisterPack(p) table.insert(packs, p) end
        -- Packs with code (Short sessions) also add settings, commands and note
        -- lines: anything else the engine offers is a no-op here.
        setmetatable(AetherGuide, { __index = function() return function() end end })
    """)
    toc = folder / f"{folder.name}.toc"
    files = [ln.strip() for ln in toc.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    for f in files:
        if (folder / f).exists():
            lua.execute((folder / f).read_text())
    g = lua.globals()
    guides = []
    for gd in g.guides.values():
        steps = []
        for s in gd.steps.values():
            d = {k: lua_list(v) for k, v in s.items()}
            steps.append(d)
        guides.append({k: gd[k] for k in ("id", "title", "category", "faction", "minLevel", "maxLevel", "pack",
                                          "kind", "nextGuideId")} | {"steps": steps})
    packs = []
    for p in g.packs.values():
        packs.append({"id": p.id, "title": p.title, "version": p.version, "kind": p.kind,
                      "guides": lua_list(p.guides) or []})
    return toc, files, guides, packs


# Guides for quests you already have, picked up outside the guide: dungeon
# walkthroughs (quests taken before going in) and the Forever extras writ and
# crate guides (writs and crates start from items; their steps show only while
# the quest is in your log). COMPLETE and TURNIN may come without an ACCEPT.
IN_LOG_PACKS = {"forever_extras"}
# Route packs that start where the free starter routes end, like the campaign:
# their first part hands in quests the starter took (Report to Gryan
# Stoutmantle). tools/verify.py checks them against the starter routes.
FROM_STARTER_PACKS = set()  # none since the group routes moved into the campaign (3.1)


def in_log_guide(g):
    return (g.get("kind") == "walkthrough" or g.get("pack") in IN_LOG_PACKS
            or (g.get("pack") in FROM_STARTER_PACKS and g.get("minLevel") == 12))


def waypoint_only(g, s):
    """Steps the game's own quest marker guides (gameWaypoint) may have no map or
    coordinates: objectives and turn-ins, and anything inside a dungeon in a walkthrough."""
    return bool(s.get("gameWaypoint")) and (s.get("action") in ("COMPLETE", "TURNIN", "CRAFT", "HANDIN")
                                            or g.get("kind") == "walkthrough")


# Packs built on spawn points from the data, which --questiedb checks step by step.
SPAWN_PACKS = {"AetherGuide_Professions"}


def campaign_ids():
    ids = set()
    for f in list(ROOT.glob("*.lua")) + list(ROOT.glob("AetherGuide_Campaign_*/*.lua")):
        ids |= set(re.findall(r'^\s*id = "([^"]+)"', f.read_text(), re.M))
    return ids


def check_toc(folder, toc, files, problems):
    text = toc.read_text()
    for need in ("## Interface: 16001", "## Dependencies: AetherGuide", "## LoadOnDemand: 1",
                 "## X-Part-Of: AetherGuide"):
        if need not in text:
            problems.append(f"{toc}: missing '{need}'")
    if not re.search(r"^## Version: \d+\.\d+\.\d+$", text, re.M):
        problems.append(f"{toc}: missing '## Version: x.y.z'")
    for f in files:
        if not (folder / f).exists():
            problems.append(f"{toc}: lists {f}, which doesn't exist")
    for f in sorted(folder.glob("*.lua")):
        if f.name not in files:
            problems.append(f"{toc}: doesn't list {f.name}")


def check_structure(folder, guides, packs, seen_ids, problems):
    if len(packs) != 1:
        problems.append(f"{folder.name}: RegisterPack called {len(packs)} times (want 1)")
        return
    p = packs[0]
    for k in ("id", "title", "version"):
        if not isinstance(p[k], str) or not p[k]:
            problems.append(f"{folder.name}: RegisterPack has no {k}")
    if p["kind"] != "pack":
        problems.append(f"{folder.name}: RegisterPack kind is {p['kind']!r}, want 'pack'")
    ids = [g["id"] for g in guides]
    if sorted(ids) != sorted(p["guides"]):
        problems.append(f"{folder.name}: RegisterPack guides don't match the guides registered "
                        f"({set(ids) ^ set(p['guides'])})")
    for g in guides:
        gid = g["id"]
        if gid in seen_ids:
            problems.append(f"{gid}: guide ID used twice")
        seen_ids.add(gid)
        if g["pack"] != p["id"]:
            problems.append(f"{gid}: pack = {g['pack']!r}, want {p['id']!r}")
        if g["faction"] not in ("Alliance", "Horde", "Both"):
            problems.append(f"{gid}: bad faction {g['faction']}")
        accepted = set()
        for i, s in enumerate(g["steps"], 1):
            where = f"{gid} #{i}"
            a = s.get("action")
            if a not in VALID:
                problems.append(f"{where}: bad action {a}")
            if (not isinstance(s.get("zoneMapId"), int) or s["zoneMapId"] <= 0) and not no_position(s):
                if not waypoint_only(g, s):
                    problems.append(f"{where}: missing map ID")
            for c in ("x", "y"):
                if (not isinstance(s.get(c), (int, float)) or not 0 <= s[c] <= 100) and not no_position(s):
                    if not waypoint_only(g, s):
                        problems.append(f"{where}: {c} out of range: {s.get(c)}")
            if a == "BUY" and not s.get("itemId"):
                problems.append(f"{where}: BUY without itemId")
            if a == "GRIND" and not s.get("level"):
                problems.append(f"{where}: GRIND without level")
            prof = s.get("profession")
            profs = prof if isinstance(prof, list) else [prof] if prof else []
            for pr in profs:
                if pr not in PROFESSIONS:
                    problems.append(f"{where}: unknown profession {pr!r}")
            ms = s.get("minSkill")
            if ms is not None and (not profs or not isinstance(ms, int) or not 1 <= ms <= 300):
                problems.append(f"{where}: minSkill {ms!r} needs a profession and 1-300")
            if not s.get("note"):
                problems.append(f"{where}: no note")
            q = s.get("questId")
            if a == "ACCEPT":
                accepted.add(q)
            elif a in ("COMPLETE", "TURNIN") and q not in accepted and not in_log_guide(g):
                problems.append(f"{where}: {a} {q} before it was accepted")


def check_data(guides, db, problems):
    import questdata as qd
    # Every spawn point in the data, by map: {(map, x, y): [(kind, id)]}.
    spots = {}
    for kind, table in (("npc", db.npcs), ("object", db.objects)):
        for eid in table:
            for area, pts in db.spawns(kind, eid).items():
                mid = db.area_to_map.get(area)
                for p in pts:
                    spots.setdefault((mid, round(p[0], 2), round(p[1], 2)), []).append((kind, eid))
    # Objectives inside a dungeon point at its entrance (dungeon = "<name>").
    entrances = {}
    for name, _, _, locs in db.dungeons.values():
        for z, x, y in locs or []:
            entrances.setdefault((db.area_to_map.get(z), round(x, 2), round(y, 2)), set()).add(name)
    for g in guides:
        done = set()
        artisan_npcs = set()
        for i, s in enumerate(g["steps"], 1):
            a, q = s["action"], s.get("questId")
            where = f"{g['id']} #{i} ({a}{' ' + str(q) if q else ''})"
            if no_position(s):
                continue
            here = spots.get((s["zoneMapId"], round(s["x"], 2), round(s["y"], 2)), [])
            if not here and not (a == "COMPLETE" and s.get("dungeon") in entrances.get(
                    (s["zoneMapId"], round(s["x"], 2), round(s["y"], 2)), ())):
                problems.append(f"{where}: {s['x']}, {s['y']} on map {s['zoneMapId']} isn't a spawn point in the data")
                continue
            if a in ("ACCEPT", "COMPLETE", "TURNIN"):
                quest = db.quest(q)
                if not quest:
                    problems.append(f"{where}: quest not in the data")
                    continue
                if g["faction"] != "Both" and not db.faction_ok(q, g["faction"]):
                    problems.append(f"{where}: not available to {g['faction']}")
                rs = quest.get("requiredSkill")
                if isinstance(rs, list) and len(rs) > 1 and rs[0] in SKILL_IDS and (rs[1] or 0) > 1:
                    if s.get("minSkill") != rs[1] or s.get("profession") != SKILL_IDS[rs[0]]:
                        problems.append(f"{where}: needs profession {SKILL_IDS[rs[0]]} minSkill {rs[1]}")
            if a == "ACCEPT":
                single, group = quest["preQuestSingle"] or [], quest["preQuestGroup"] or []
                fac = g["faction"]

                def ok(p):
                    return db.quest(p) and (fac == "Both" or db.faction_ok(p, fac))
                single, group = [p for p in single if ok(p)], [p for p in group if ok(p)]
                if single and not any(p in done for p in single):
                    problems.append(f"{where}: needs one of {single} turned in first")
                if group and not all(p in done for p in group):
                    problems.append(f"{where}: needs all of {group} turned in first")
                if not set(here) & set(db.starters(q)):
                    problems.append(f"{where}: no quest giver stands here")
            elif a == "TURNIN":
                done.add(q)
                if not set(here) & set(db.enders(q)):
                    problems.append(f"{where}: the turn-in NPC doesn't stand here")
                artisan_npcs |= {e for k, e in here if k == "npc"}
            elif a == "BUY":
                vendors = set((db.items.get(s["itemId"]) or {}).get("vendors") or [])
                if not vendors & {e for k, e in here if k == "npc"}:
                    problems.append(f"{where}: nobody here sells item {s['itemId']}")
            elif a == "TRAIN":
                trainers = {e for k, e in here if k == "npc" and (db.npcs[e].get("npcFlags") or 0) & qd.NPC_TRAINER}
                if not trainers and not ({e for k, e in here if k == "npc"} & artisan_npcs):
                    problems.append(f"{where}: no trainer stands here")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb")
    ap.add_argument("folders", nargs="*")
    args = ap.parse_args()
    folders = [pathlib.Path(f) for f in args.folders] or sorted(p for p in (ROOT / "packs").iterdir() if p.is_dir())
    db = None
    if args.questiedb:
        import questdata as qd
        db = qd.DB(args.questiedb)
    problems = []
    seen = campaign_ids()
    for folder in folders:
        toc = folder / f"{folder.name}.toc"
        if not toc.exists():
            problems.append(f"{folder}: no {folder.name}.toc")
            continue
        toc, files, guides, packs = load_pack(folder)
        n = sum(len(g["steps"]) for g in guides)
        print(f"{folder.name}: {len(guides)} guides, {n} steps")
        check_toc(folder, toc, files, problems)
        check_structure(folder, guides, packs, seen, problems)
        if db and folder.name in SPAWN_PACKS:
            check_data(guides, db, problems)
        elif db:
            print(f"  (not built on spawn points: data checked by verify_packs.py or its own verifier)")
    for p in problems:
        print("FAIL " + p)
    print(f"{len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
