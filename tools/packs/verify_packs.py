"""Check guide packs (packs/*/) and the campaign's extra guide files.

Structure (runs in CI, needs only lupa):
  - each pack folder has one TOC: Interface 16001, Dependencies: AetherGuide,
    LoadOnDemand: 1, a Version, and every file it lists exists
  - exactly one RegisterPack with id, title, version (same as the TOC), kind = "pack",
    and a guides list that matches the guides the pack registers
  - every guide has guide.pack = the pack's id, is protected, and has an id no
    other pack or campaign file uses
  - every step has a valid action, a map ID and coordinates in range; COMPLETE and
    TURNIN come after the quest's ACCEPT; BUY steps have an itemId and count

With --questiedb (and optionally --att for AllTheThings' item export and
--att-world for its quest givers) it also checks every quest exists and suits
the guide's faction, each ACCEPT's prerequisites are turned in earlier or
written on the step (`pre`, so the add-on can tell), ACCEPT and TURNIN stand
where the NPC does (QuestieDB, AllTheThings, or a dungeon entrance when the
note says so), and every itemId is a real item.

Usage: python3 tools/packs/verify_packs.py [--questiedb PATH] [--att PATH] [--att-world PATH]
Exits non-zero if anything fails.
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
sys.path.insert(0, str(HERE.parent))
import layout  # noqa: E402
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
# Campaign files whose guide ids must not clash with packs; the dungeon quest
# files are checked like packs (but have no pack).
CAMPAIGN = ["Alliance_Campaign_12_60.lua", "Horde_Campaign_12_60.lua", "Speed_Alliance.lua", "Speed_Horde.lua",
            "Alt_Alliance.lua", "Alt_Horde.lua", "Hardcore_Alliance.lua", "Hardcore_Horde.lua"]
EXTRA = ["Alliance_Dungeon_Quests.lua", "Horde_Dungeon_Quests.lua"]
# Packs whose quests are checked against the data by their own verifier only: the
# Dungeons and classes pack's walkthrough steps have no coordinates (the data has
# no positions inside dungeons).
# The Forever extras quests (writs, crates, library books) aren't in QuestieDB at
# all: they come from AllTheThings, and forever_extras.py cross-checks the writ
# customers QuestieDB also knows when it generates.
OWN_DATA_CHECK = {"dungeons_classes": "tools/packs/verify_dungeons_classes.py --questiedb",
                  "forever_extras": "tools/packs/forever_extras.py (AllTheThings data, not in QuestieDB)"}


def lua_list(v):
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    return [lua_list(x) for x in v.values()]


def load(files):
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        guides, packs = {}, {}
        AetherGuide = { API_VERSION = 1 }
        function AetherGuide:RegisterGuide(g) table.insert(guides, g) end
        function AetherGuide:RegisterPack(p) table.insert(packs, p) end
        -- Packs with code of their own (Short sessions) also call the engine's
        -- other extension points at load; those do nothing here.
        local noop = function() end
        setmetatable(AetherGuide, { __index = function(_, k)
            if type(k) == "string" and k:match("^Register") then return noop end
        end })
    """)
    for f in files:
        lua.execute(pathlib.Path(f).read_text())
    g = lua.globals()
    guides = []
    for gd in g.guides.values():
        steps = []
        for s in gd.steps.values():
            d = {k: (lua_list(v) if not isinstance(v, (str, int, float, bool)) else v) for k, v in s.items()}
            if isinstance(d.get("rep"), list):
                d["rep"] = dict(s["rep"].items())
            steps.append(d)
        meta = {k: gd[k] for k in ("id", "title", "category", "pack", "kind", "faction", "minLevel", "maxLevel",
                                     "nextGuideId", "protected")}
        guides.append(meta | {"steps": steps})
    packs = [{"id": p.id, "title": p.title, "version": p.version, "kind": p.kind,
              "guides": lua_list(p.guides) or []} for p in g.packs.values()]
    return guides, packs


def read_toc(path):
    fields, files = {}, []
    for line in path.read_text().splitlines():
        line = line.strip()
        m = re.match(r"^##\s*([\w-]+):\s*(.*)$", line)
        if m:
            fields[m.group(1)] = m.group(2).strip()
        elif line and not line.startswith("#"):
            files.append(line)
    return fields, files


# Guides for quests you already have, picked up outside the guide: dungeon
# walkthroughs (quests taken before going in) and the Forever extras writ and
# crate guides (writs and crates start from items; their steps show only while
# the quest is in your log). COMPLETE and TURNIN may come without an ACCEPT.
IN_LOG_PACKS = {"forever_extras"}


# 12-60 route packs: tools/verify.py checks their quest order along each route
# choice (and against the starter routes), as for the campaign. (None since the
# group routes moved into the campaign in 3.1.)
ROUTE_PACKS = set()


def in_log_guide(g):
    return g.get("kind") == "walkthrough" or g.get("pack") in IN_LOG_PACKS | ROUTE_PACKS


def waypoint_only(g, s):
    """Steps the game's own quest marker guides (gameWaypoint) may have no map or
    coordinates: objectives and turn-ins, and anything inside a dungeon in a walkthrough.
    A walkthrough's BOSS steps have none either."""
    if s.get("action") == "BOSS" and s.get("bossIndex") and g.get("kind") == "walkthrough":
        return True   # done when that boss dies; the floor diagram shows where (the engine refuses a map here)
    return bool(s.get("gameWaypoint")) and (s.get("action") in ("COMPLETE", "TURNIN", "CRAFT", "HANDIN")
                                            or g.get("kind") == "walkthrough")


def check_steps(g, problems):
    accepted = set()
    for i, s in enumerate(g["steps"], 1):
        where = f"{g['id']} #{i}"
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
        if not s.get("note"):
            problems.append(f"{where}: no note")
        q = s.get("questId")
        if a in ("ACCEPT", "COMPLETE", "TURNIN") and not (isinstance(q, int) and q > 0):
            problems.append(f"{where}: {a} without a questId")
        if a == "ACCEPT":
            accepted.add(q)
        elif a in ("COMPLETE", "TURNIN") and q not in accepted and not in_log_guide(g):
            problems.append(f"{where}: {a} {q} before it was accepted")
        if a == "BUY" and not (isinstance(s.get("itemId"), int) and s.get("count")):
            problems.append(f"{where}: BUY needs itemId and count")
        if a == "GRIND" and not s.get("level"):
            problems.append(f"{where}: GRIND without level")


def check_db(g, db, att, att_world, new_zone, problems):
    faction = g["faction"]
    done = set()
    entrances = {(db.area_to_map.get(z), round(x, 1), round(y, 1))
                 for _, _, _, locs in db.dungeons.values() for z, x, y in locs}
    for i, s in enumerate(g["steps"], 1):
        a, q = s.get("action"), s.get("questId")
        where = f"{g['id']} #{i} ({a} {q})"
        if s.get("itemId") or s.get("item"):
            iid = s.get("itemId") or s.get("item")
            if iid not in db.items and iid not in (att or {}):
                problems.append(f"{where}: item {iid} isn't in the data")
        if a not in ("ACCEPT", "COMPLETE", "TURNIN"):
            continue
        if q in new_zone:
            nz = new_zone[q]
            if nz["faction"] not in (None, faction):
                problems.append(f"{where}: not available to {faction}")
            if a == "ACCEPT" and not s.get("item"):   # an item start points at where it drops
                near = min((math.hypot(p[1] - s["x"], p[2] - s["y"]) for p in nz["points"]
                            if p[0] == s["zoneMapId"]), default=None)
                if near is None or near > 1.0:
                    problems.append(f"{where}: no quest giver at {s['x']}, {s['y']}")
            if a == "TURNIN":
                done.add(q)
            continue
        quest = db.quest(q)
        if not quest and att_world and (q in att_world or str(q) in att_world):
            continue            # Forever's own quests in classic zones: AllTheThings' data
        if not quest:
            problems.append(f"{where}: quest not in the data")
            continue
        if not db.faction_ok(q, faction):
            problems.append(f"{where}: not available to {faction}")
        if a == "ACCEPT":
            written = set(s.get("pre") or [])
            single = [p for p in quest["preQuestSingle"] or [] if db.faction_ok(p, faction)]
            group = [p for p in quest["preQuestGroup"] or [] if db.faction_ok(p, faction)]
            if single and not any(p in done for p in single) and not written & set(single):
                problems.append(f"{where}: needs one of {single} first, and the step doesn't say so")
            missing = [p for p in group if p not in done and p not in written]
            if missing:
                problems.append(f"{where}: needs {missing} first, and the step doesn't say so")
            givers = [x for x in db.starters(q) if x[0] != "item"]
        else:
            if a == "TURNIN":
                done.add(q)
                givers = db.enders(q)
            else:
                continue
        if s.get("item"):
            continue                    # starts from a dropped item: points at where it drops
        if (s["zoneMapId"], round(s["x"], 1), round(s["y"], 1)) in entrances and \
                (" inside " in s["note"] or "near the way into" in s["note"]):
            continue                    # met inside a dungeon: points at its entrance
        area = db.map_to_area.get(s["zoneMapId"])
        pts = [p for k, e in givers for p in (db.spawns(k, e).get(area) or [])]
        aw = (att_world or {}).get(str(q)) or {}
        if a == "TURNIN":
            # A turn-in NPC with no position of its own: where it gives another quest.
            for k, e in givers:
                rec = (db.npcs if k == "npc" else db.objects).get(e) or {}
                for other in rec.get("questStarts") or []:
                    pts += [(p[1], p[2]) for p in ((att_world or {}).get(str(other)) or {}).get("points") or []
                            if p[0] == s["zoneMapId"]]
        else:
            pts += [(p[1], p[2]) for p in aw.get("points") or [] if p[0] == s["zoneMapId"]]
        near = min((math.hypot(p[0] - s["x"], p[1] - s["y"]) for p in pts), default=None)
        if near is None or near > 1.0:
            problems.append(f"{where}: no quest giver at {s['x']}, {s['y']} (nearest {near})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb")
    ap.add_argument("--att")
    ap.add_argument("--att-world")
    args = ap.parse_args()
    problems = []
    taken = {}
    all_guides = []
    for f in CAMPAIGN:
        for g in load([layout.route_path(f)])[0]:
            taken[g["id"]] = f
    for toc in sorted((ROOT / "packs").glob("*/*.toc")):
        folder = toc.parent
        name = folder.name
        if toc.stem != name:
            problems.append(f"{name}: TOC should be named {name}.toc")
        fields, files = read_toc(toc)
        for k, want in (("Interface", "16001"), ("Dependencies", "AetherGuide"), ("LoadOnDemand", "1")):
            if fields.get(k) != want:
                problems.append(f"{name}: TOC needs ## {k}: {want}")
        if not re.fullmatch(r"\d+\.\d+\.\d+", fields.get("Version", "")):
            problems.append(f"{name}: TOC needs a Version like 1.0.0")
        paths = [folder / f for f in files]
        for p in paths:
            if not p.exists():
                problems.append(f"{name}: TOC lists {p.name}, which doesn't exist")
        listed = {p.name for p in paths}
        for p in folder.glob("*.lua"):
            if p.name not in listed:
                problems.append(f"{name}: {p.name} isn't in the TOC")
        guides, packs = load([p for p in paths if p.exists()])
        if len(packs) != 1:
            problems.append(f"{name}: needs exactly one RegisterPack (found {len(packs)})")
            continue
        pack = packs[0]
        if pack["kind"] != "pack" or not pack["title"]:
            problems.append(f"{name}: RegisterPack needs a title and kind = \"pack\"")
        if pack["version"] != fields.get("Version"):
            problems.append(f"{name}: pack version {pack['version']} isn't the TOC's {fields.get('Version')}")
        ids = [g["id"] for g in guides]
        if pack["guides"] != ids:
            problems.append(f"{name}: RegisterPack's guides list doesn't match the guides registered")
        print(f"{name}: pack {pack['id']} {pack['version']}, {len(guides)} guides, "
              f"{sum(len(g['steps']) for g in guides)} steps")
        for g in guides:
            if g["pack"] != pack["id"]:
                problems.append(f"{g['id']}: guide.pack is {g['pack']}, not {pack['id']}")
            g["_file"] = name
        all_guides += guides
    for f in EXTRA:
        if layout.route_path(f).exists():
            guides = load([layout.route_path(f)])[0]
            print(f"{f}: {len(guides)} guides, {sum(len(g['steps']) for g in guides)} steps")
            for g in guides:
                if g["pack"]:
                    problems.append(f"{g['id']}: campaign guide with a pack field")
                g["_file"] = f
            all_guides += guides
    for g in all_guides:
        if g["id"] in taken:
            problems.append(f"{g['id']}: id used twice ({taken[g['id']]} and {g['_file']})")
        taken[g["id"]] = g["_file"]
        if not g["protected"]:
            problems.append(f"{g['id']}: not protected")
        if g["faction"] not in ("Alliance", "Horde", "Both"):
            problems.append(f"{g['id']}: bad faction {g['faction']}")
        if g["nextGuideId"] and g["nextGuideId"] not in taken and \
                not any(x["id"] == g["nextGuideId"] for x in all_guides):
            problems.append(f"{g['id']}: nextGuideId {g['nextGuideId']} doesn't exist")
        check_steps(g, problems)
    if args.questiedb:
        import questdata as qd
        db = qd.DB(args.questiedb)
        att = None
        if args.att:
            import packlib
            att = packlib.load_att_items(args.att)
        import corrections
        att_world = corrections.load_att_world(args.att_world)["quests"] if args.att_world else None
        import corrections
        nz = corrections.load_new_zones()
        new_zone = {q["id"]: q for z in nz["zones"].values() for q in z["quests"]}
        for g in all_guides:
            if g.get("pack") in OWN_DATA_CHECK:
                continue
            check_db(g, db, att, att_world, new_zone, problems)
        for pid, tool in OWN_DATA_CHECK.items():
            print(f"(pack {pid}: data checked by {tool})")
    for p in problems:
        print("FAIL " + p)
    print(f"{len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
