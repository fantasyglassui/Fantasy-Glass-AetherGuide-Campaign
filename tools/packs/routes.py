"""Shared builder for the route variants (speed, alt, hardcore-safe).

Each variant plans its guides the same way tools/generate.py plans the 12-60
campaign (same zones, same planner in build_route.py, same new-zone router in
build_new_zones.py), with hooks a variant overrides to change which quests go
in and what's added to the steps. The plain Variant with no changes reproduces
the campaign files exactly (`python3 tools/packs/routes.py --questiedb ... --starter ...`
checks that), so the variants differ from the campaign only by their own rules.
"""
import copy
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(HERE))
import build_new_zones as bnz  # noqa: E402
import build_route as br  # noqa: E402
import estimate  # noqa: E402
import generate as gen  # noqa: E402
import questdata as qd  # noqa: E402

ROOT = TOOLS.parent

# Which continent each zone (uiMapId) is on, for flights.
KALIMDOR = {1411, 1412, 1413, 1438, 1439, 1440, 1441, 1442, 1443, 1444, 1445, 1446, 1447, 1448, 1449, 1450,
            1451, 1452, 1454, 1456, 1457, 2652, 2482}
EASTERN_KINGDOMS = {1416, 1417, 1418, 1419, 1420, 1421, 1422, 1423, 1424, 1425, 1426, 1427, 1428, 1429, 1430,
                    1431, 1432, 1433, 1434, 1435, 1436, 1437, 1453, 1455, 1458, 2548}
ZONE_NAMES = {
    1411: "Durotar", 1412: "Mulgore", 1413: "the Barrens", 1438: "Teldrassil", 1439: "Darkshore",
    1440: "Ashenvale", 1441: "Thousand Needles", 1442: "the Stonetalon Mountains", 1443: "Desolace",
    1444: "Feralas", 1445: "Dustwallow Marsh", 1446: "Tanaris", 1447: "Azshara", 1448: "Felwood",
    1449: "Un'Goro Crater", 1450: "Moonglade", 1451: "Silithus", 1452: "Winterspring", 1454: "Orgrimmar",
    1456: "Thunder Bluff", 1457: "Darnassus", 1416: "the Alterac Mountains", 1417: "the Arathi Highlands",
    1418: "the Badlands", 1419: "the Blasted Lands", 1420: "Tirisfal Glades", 1421: "Silverpine Forest",
    1422: "the Western Plaguelands", 1423: "the Eastern Plaguelands", 1424: "Hillsbrad Foothills",
    1425: "the Hinterlands", 1426: "Dun Morogh", 1427: "the Searing Gorge", 1428: "the Burning Steppes",
    1429: "Elwynn Forest", 1430: "Deadwind Pass", 1431: "Duskwood", 1432: "Loch Modan",
    1433: "the Redridge Mountains", 1434: "Stranglethorn Vale", 1435: "the Swamp of Sorrows", 1436: "Westfall",
    1437: "the Wetlands", 1453: "Stormwind", 1455: "Ironforge", 1458: "the Undercity",
    2548: "the Riverglades", 2652: "Shen'dralas", 2482: "Mount Hyjal",
}


def continent(map_id):
    if map_id in KALIMDOR:
        return "Kalimdor"
    if map_id in EASTERN_KINGDOMS:
        return "Eastern Kingdoms"
    return None


def zone_name(map_id):
    return ZONE_NAMES.get(map_id, "the next zone")


# -- quest value -------------------------------------------------------------
def quest_minutes(planner, qid, c):
    """Estimated minutes for one quest on its own: walk from the giver past each
    objective (nearest first) to the turn-in, plus talking and objective time
    (the tools/packs/estimate.py model)."""
    db = planner.db
    sp = [planner.npc_point(k, e) for k, e in c["starts"]]
    sp = [p for p in sp if p]
    if not sp:
        return None
    pos = sp[0]
    lvl = db.quest(qid)["questLevel"] or planner.lo
    total = 2 * estimate.TALK
    left = [t for t in c["targets"]]
    while left:
        t = min(left, key=lambda t: br.dist(t[1], pos))
        left.remove(t)
        total += estimate.move_minutes(pos, t[1], lvl)
        kind = t[0][0]
        total += estimate.objective_minutes(f"{kind} ", dungeon=bool(c.get("dungeon"))) \
            if kind in ("kill", "collect") else (estimate.DUNGEON_STEP if c.get("dungeon") else estimate.OTHER_STEP)
        pos = t[1]
    ep = [planner.npc_point(k, e, near=pos) for k, e in c["ends"]]
    ep = [p for p in ep if p]
    if ep:
        total += estimate.move_minutes(pos, min(ep, key=lambda p: br.dist(p, pos)), lvl)
    return total


def quest_rate(planner, qid, c):
    """(XP, minutes, XP a minute) for a candidate quest, XP at the quest's own level."""
    db = planner.db
    lvl = db.quest(qid)["questLevel"] or planner.lo
    xp = estimate.quest_xp(db, qid, lvl)
    m = quest_minutes(planner, qid, c)
    if not m:
        return xp, None, None
    return xp, m, xp / m


def prereqs(db, qid):
    q = db.quest(qid) or {}
    return list((q.get("preQuestSingle") or []) + (q.get("preQuestGroup") or []))


def with_ancestors(db, keep, pool):
    """`keep` plus every quest in `pool` that leads to one of them (so chains stay whole)."""
    out = set(keep)
    stack = list(keep)
    while stack:
        for p in prereqs(db, stack.pop()):
            if p in pool and p not in out:
                out.add(p)
                stack.append(p)
    return out


def median(xs):
    xs = sorted(xs)
    if not xs:
        return 0
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


class Variant:
    """The 12-60 campaign itself; subclasses change it."""
    key = "campaign"                       # guide id prefix
    stem = None                            # output file: <stem>_<Faction>.lua
    category = "Complete Campaign (12-60)"
    title_prefix = ""                      # e.g. "Speed: ", so titles stay clear outside the category list
    planner_cls = br.Planner
    zone_cls = bnz.ZoneRoute

    def __init__(self, db):
        self.db = db

    # -- hooks ------------------------------------------------------------
    def guides(self, faction):
        """The guide list (generate.GUIDES), with this variant's ids."""
        out = copy.deepcopy(gen.GUIDES[faction])
        for g in out:
            g["id"] = self.rename(g["id"])
        return out

    def rename(self, gid):
        return gid if self.key == "campaign" else gid.replace("campaign_", self.key + "_", 1)

    def planner_db(self):
        """The database the planner sees (hardcore raises quest levels)."""
        return self.db

    def new_zone(self, name, data):
        """The new-zone data the router sees (hardcore drops quests from it)."""
        return data

    def new_zone_quests(self):
        """Quest facts written on new-zone ACCEPT steps (pre, minLevel)."""
        return gen.NEW_ZONE_QUESTS

    def planner_kwargs(self, g):
        return {}

    def after_guide(self, faction, g, steps, planner):
        """Change one guide's steps after planning, before class quests go in."""
        return steps

    def class_quests(self, faction, steps, added):
        """Change the steps after class quests went in."""
        return steps

    def after_route(self, faction, parts):
        """Change the whole faction route: parts is [(guide meta, steps)]."""
        return parts

    def grind_note(self, level):
        return (f"Reach level {level} before the next part: kill monsters "
                f"near here, or run a dungeon at your level.")

    # -- build ------------------------------------------------------------
    def build(self, faction, starter_dir, new_zones):
        """Mirrors generate.build_faction, with the hooks above."""
        db = self.planner_db()
        guides = self.guides(faction)
        base_done = gen.starter_turnins(starter_dir, faction)
        parts, summary = [], []
        done, level = set(base_done), None
        last_zone = None
        class_done, new_done = set(), set()
        for i, g in enumerate(guides):
            nxt = None
            for later in guides[i + 1:]:
                if not later.get("branch"):
                    nxt = later["id"]
                    break
            if g.get("branch"):
                start_done, start_level = set(base_done), g["levels"][0]
            else:
                start_done, start_level = done, level
            meta = {"id": g["id"], "title": self.title_prefix + g["title"], "category": self.category, "faction": faction,
                    "minLevel": g["levels"][0], "maxLevel": g["levels"][1], "nextGuideId": nxt, "protected": True}
            if g.get("new_zone"):
                data = self.new_zone(g["new_zone"], new_zones["zones"][g["new_zone"]])
                z = self.zone_cls(g["new_zone"], data, faction, max(start_level or g["levels"][0], g["levels"][0]),
                                  new_done)
                before = set(new_done)
                steps = z.plan(g["entry"])
                new_done |= z.done
                gen.add_requirements(db, faction, steps, self.new_zone_quests())
                steps = self.after_guide(faction, g, steps, z)
                parts.append((meta, steps))
                summary.append(f"{g['id']}: {len(steps)} steps, {len(z.done) - len(before)} quests (new zone), "
                               f"ends at level {z.level}")
                level = z.level
                last_zone = steps[-1]["zoneMapId"] if steps else last_zone
                continue
            notes = {("TRAVEL", a): f"Head to {gen.AREA_NAMES.get(a, 'the next zone')}."
                     for a in (g.get("areas") or [v[0] for v in g["visits"]])}
            areas = g.get("areas") or list(dict.fromkeys(a for a, _ in g["visits"]))
            p = self.planner_cls(db, faction, areas=areas, visits=g.get("visits"), level_range=g["levels"],
                                 done=start_done, start_level=max(start_level or g["levels"][0], g["levels"][0]),
                                 extra_areas=g.get("extra", []) + gen.CITIES[faction],
                                 carry_in=g.get("carry_in", []), include=g.get("carry_in", []), notes=notes,
                                 **self.planner_kwargs(g))
            steps = p.plan()
            if steps and last_zone and not g.get("branch") and steps[0]["zoneMapId"] != last_zone:
                first = steps[0]
                area = db.map_to_area.get(first["zoneMapId"])
                name = gen.AREA_NAMES.get(area) or gen.db_zone_name(db, first["zoneMapId"])
                steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                                 "radius": 60, "optional": True,
                                 "note": f"Head to {name} for this part of the route." if name else
                                         "Head to the first stop of this part of the route."})
            top = g["levels"][1]
            if p.level < top and steps:
                last = steps[-1]
                steps.append({"action": "GRIND", "zoneMapId": last["zoneMapId"], "x": last["x"], "y": last["y"],
                              "level": top, "_level": p.level, "note": self.grind_note(top)})
                p.level = top
            steps = self.after_guide(faction, g, steps, p)
            steps, added, _ = br.insert_class_quests(
                db, faction, steps, g.get("class_levels", g["levels"]), start_done,
                set() if g.get("branch") else class_done)
            steps = self.class_quests(faction, steps, added)
            if not g.get("branch"):
                class_done |= added
            gen.add_requirements(db, faction, steps, self.new_zone_quests())
            parts.append((meta, steps))
            quests = {s["questId"] for s in steps if s.get("questId")}
            summary.append(f"{g['id']}: {len(steps)} steps, {len(quests)} quests ({len(added)} class), "
                           f"{sum(1 for s in steps if s['action'] == 'GRIND')} level-up stops, ends at level {p.level}")
            if not g.get("branch"):
                done, level = p.done_after, p.level
                last_zone = steps[-1]["zoneMapId"] if steps else last_zone
        parts = self.after_route(faction, parts)
        return parts, summary

    def lua(self, faction, parts):
        name = f"{self.stem}_{faction}.lua" if self.stem else f"{faction}_Campaign_12_60.lua"
        gen_by = f"tools/packs/{self.key}.py" if self.stem else "tools/generate.py"
        header = (f"-- AetherGuide_Campaign/{name}\n"
                  f"-- Generated by {gen_by} from QuestieDB's Forever data. Edit the generator, not this file.\n"
                  "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n")
        return name, header + "\n\n".join(br.to_lua(m, s) for m, s in parts) + "\n"


# -- dungeon runs and travel (speed and alt routes) ---------------------------------
# Dungeon level windows for runs (Forever's published ranges where generate.py
# lists them, the usual ones otherwise), and which faction can use them easily.
DUNGEONS = [
    ("Ragefire Chasm", 13, 18, "Horde"), ("Wailing Caverns", 17, 24, None), ("The Deadmines", 17, 26, "Alliance"),
    ("Shadowfang Keep", 22, 30, None), ("Blackfathom Deeps", 24, 32, None), ("The Stockade", 24, 32, "Alliance"),
    ("Gnomeregan", 29, 38, None), ("Razorfen Kraul", 29, 38, None), ("Scarlet Monastery", 30, 46, None),
    ("Razorfen Downs", 37, 46, None), ("Uldaman", 41, 51, None), ("Zul'Farrak", 44, 54, None),
    ("Maraudon", 46, 55, None), ("The Temple of Atal'Hakkar", 50, 60, None), ("Blackrock Depths", 52, 60, None),
    ("Dire Maul", 54, 60, None), ("Blackrock Spire", 55, 60, None),
]
HEARTH_COOLDOWN = 60.0          # minutes



class FastTravel:
    """Level-up stops become dungeon runs; flights and hearthstones between zones."""

    def grind_note(self, level):
        return f"Reach level {level} before the next part: kill monsters near here."

    def after_guide(self, faction, g, steps, planner):
        return [self.dungeon_run(faction, s) if s["action"] == "GRIND" else s for s in steps]

    def dungeon_run(self, faction, s):
        """A level-up stop becomes a dungeon run when a dungeon at that level is on the same continent."""
        start = s.get("_level") or s["level"] - 1
        here = (s["zoneMapId"], s["x"], s["y"])
        cont = continent(s["zoneMapId"])
        best = None
        for name, lo, hi, side in DUNGEONS:
            if side not in (None, faction) or not lo <= start < hi:
                continue
            for area, (dname, _, _, locs) in self.db.dungeons.items():
                if dname != name:
                    continue
                for z, x, y in locs:
                    m = self.db.area_to_map.get(z)
                    if not m or continent(m) != cont:
                        continue
                    d = br.dist((m, x, y), here)
                    if best is None or d < best[0]:
                        best = (d, name, m, x, y)
        if not best:
            return s
        _, name, m, x, y = best
        return dict(s, zoneMapId=m, x=round(x, 1), y=round(y, 1), dungeon=name,
                    note=f"Run {name} with a group until you reach level {s['level']}: it's faster than "
                         f"killing monsters alone. Solo? Kill monsters at your level instead.")

    def after_route(self, faction, parts):
        return tighten_travel(self.db, parts)


def universal(s):
    return not s.get("class") and not s.get("race")


def tighten_travel(db, parts):
    """Flights and hearthstones between zones (see tools/README.md)."""
    flat = [(gi, s) for gi, (_, steps) in enumerate(parts) for s in steps]
    # Zones the route visits from each position onward, to know whether binding pays off.
    zones_after = [None] * len(flat)
    seen = set()
    for i in range(len(flat) - 1, -1, -1):
        zones_after[i] = set(seen)
        if universal(flat[i][1]):
            seen.add(flat[i][1]["zoneMapId"])
    learned = []                         # (map, x, y, name) flight masters learned so far
    clock = estimate.Clock(db)
    bind, last_hearth = None, -1e9
    out = [[] for _ in parts]
    pos = None
    for i, (gi, s) in enumerate(flat):
        a = s["action"]
        if a == "HEARTH" and s.get("hearth") == "SET":
            # Bind only where the route comes back after leaving.
            left_and_back = s["zoneMapId"] in zones_after[i] and any(
                universal(t) and t["zoneMapId"] != s["zoneMapId"] for _, t in flat[i + 1:i + 400])
            if not left_and_back or (bind and bind[0] == s["zoneMapId"]):
                continue
            inn = s["note"].replace("Optional: make ", "").replace(" your home so you can hearth back here.", "")
            s = dict(s, optional=None, note=f"Make {inn} your home: the route comes back here later.")
            bind = (s["zoneMapId"], s["x"], s["y"], inn)
        m = re.match(r"Talk to (.+?) to learn (?:this|the) flight path", s.get("note") or "")
        if a == "FLY" and m:
            learned.append((s["zoneMapId"], s["x"], s["y"], m.group(1)))
        if universal(s) and pos and s["zoneMapId"] != pos[0]:
            dest = s["zoneMapId"]
            if bind and bind[0] == dest and clock.minutes - last_hearth >= HEARTH_COOLDOWN:
                out[gi].append({"action": "HEARTH", "zoneMapId": bind[0], "x": bind[1], "y": bind[2],
                                "note": f"Use your Hearthstone to go back to {bind[3]} in {zone_name(dest)} "
                                        f"(on cooldown? fly or ride there instead)."})
                last_hearth = clock.minutes
                clock.step(out[gi][-1])
            else:
                cont = continent(pos[0])
                src = [f for f in learned if f[0] == pos[0]]
                dst = [f for f in learned if f[0] == dest]
                if cont and cont == continent(dest) and src and dst:
                    a_fm = min(src, key=lambda f: br.dist(f[:3], pos))
                    b_fm = min(dst, key=lambda f: br.dist(f[:3], (dest, s["x"], s["y"])))
                    if a_fm[:3] != b_fm[:3]:
                        out[gi].append({"action": "FLY", "zoneMapId": a_fm[0], "x": a_fm[1], "y": a_fm[2],
                                        "note": f"Fly to {zone_name(dest)} ({b_fm[3]})."})
                        clock.step(out[gi][-1])
        out[gi].append(s)
        if universal(s):
            clock.step(s)
            pos = (s["zoneMapId"], s["x"], s["y"])
    return [(meta, steps) for (meta, _), steps in zip(parts, out)]


def write(variant_cls, argv=None):
    """Command line for a variant generator: plan both factions and write the files."""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--starter", required=True)
    ap.add_argument("--out", default=str(ROOT))
    args = ap.parse_args(argv)
    db = qd.DB(args.questiedb)
    new_zones = json.loads((TOOLS / "data/new_zones.json").read_text())
    v = variant_cls(db)
    out = {}
    for faction in ("Alliance", "Horde"):
        parts, summary = v.build(faction, args.starter, new_zones)
        name, text = v.lua(faction, parts)
        (pathlib.Path(args.out) / name).write_text(text)
        out[faction] = parts
        minutes, _ = estimate.time_route(db, [dict(m, steps=s) for m, s in parts], faction)
        print(f"{faction}: wrote {name} ({sum(len(s) for _, s in parts)} steps, "
              f"about {minutes / 60:.1f} hours to 60 by tools/packs/estimate.py)")
        for line in summary:
            print("  " + line)
    return v, out


if __name__ == "__main__":
    # Self-check: the plain variant must reproduce the campaign files.
    import tempfile
    tmp = tempfile.mkdtemp()
    write(Variant, sys.argv[1:] + ["--out", tmp])
    bad = [f for f in ("Alliance_Campaign_12_60.lua", "Horde_Campaign_12_60.lua")
           if (pathlib.Path(tmp) / f).read_text() != (ROOT / f).read_text()]
    print("routes.py reproduces the campaign files" if not bad else f"DIFFERS from the campaign: {bad}")
    sys.exit(1 if bad else 0)
