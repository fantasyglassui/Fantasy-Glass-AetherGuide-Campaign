"""Write RouteData.lua: grinding spots, quest chains and tricky-spot pictures
for the engine's 4.0 route features (AetherGuide:RegisterRouteData).

    python3 tools/route_data.py --questiedb ../QuestieDB
    python3 tools/route_data.py --questiedb ../QuestieDB --check   # fails if RouteData.lua is stale

From QuestieDB's Forever tables (individual facts only: positions, levels, names):

* Grinding spots (engine GrindSpots.lua): in every zone the 12-60 routes visit,
  hostile or neutral monsters of normal rank (no elites, rares or bosses, no
  quest givers, vendors or critters) are counted on a grid of 5 map units.
  A cell is a spot when it holds at least MIN_SPAWNS spawn points of monsters
  within a 3-level band and no elite or rare spawns. The spot is the middle of
  those spawns; per map and level band the busiest few are kept. Respawn times
  aren't in the data, so busy means spawn points, nothing more.
* Quest chains (engine QuestChains.lua): quests on the routes linked by
  QuestieDB's prerequisites (preQuestSingle, preQuestGroup) and nextQuestInChain;
  linked groups of four or more, in an order where every quest comes after the
  ones it needs.
* Pictures (engine SpotPictures.lua): art in Art/Spots/ (one file per key, see
  tools/data/spot_pictures.json for hints) is listed so the engine can show it.
  The keys the routes could use, with where each spot is, go to
  tools/data/spot_pictures_wanted.json: dungeon entrances, objects a quest
  starts from and objectives that are objects. No pictures are made here: they
  have to be taken in game.
* Zone mastery tips (engine ZoneTips.lua, 4.5): per zone of each campaign guide
  (both factions, every route choice), the three things that save the most
  time by the time model (tools/packs/estimate.py): monsters that count for two
  quests' objectives, a quest item that drops from monsters another quest has
  you kill (an item fewer than ten kinds of monster drop), and the slowest
  quest, when it earns less XP a minute than killing monsters of its level and
  no later quest on the route needs it. Only monsters that live on that map
  count. Each tip lists its quests, and the engine shows it only on a guide that
  has all of them, so the other route families get the tips that fit them.
* Other spots (engine AltSpots, 5.0 #37): for every quest a route has an
  objective step for, the busiest places on that step's map where the
  monsters it needs live (the ones to kill, and the ones that drop its
  items), counted on the same 5-unit grid; cells with an elite or rare among
  those monsters don't count. Up to ALT_KEEP per quest and map, each with at
  least ALT_MIN spawn points. The engine offers the busiest one that's away
  from where the step points, for when that spot is camped or too hard.
* Time estimates (engine RouteReview.lua, 4.5): for every guide of every route
  family, the time model's minutes, steps and starting level in each zone along
  the default path (the steps the model character, a warrior of the faction's
  first race, sees) as { minutes, steps, level }, keyed like the engine's pace log, which logs the time each
  step is current by guide and zone.
* Quest experience (engine LevelingLab.lua, 8.0): for every quest any route
  family has a step for, QuestieDB's XP table entry { quest level, full XP }
  (what the quest gives a character up to five levels above it). The engine's
  leveling lab plays routes forward with it; quests the table doesn't have are
  left out, never guessed.
"""
import argparse
import collections
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import questdata  # noqa: E402

OUT = ROOT / "RouteData.lua"
ART = ROOT / "Art" / "Spots"
HINTS = ROOT / "tools" / "data" / "spot_pictures.json"
WANTED = ROOT / "tools" / "data" / "spot_pictures_wanted.json"
TIP_DIRS = ["AetherGuide_Campaign_Campaign"]
TIPS_PER_ZONE = 3
SHARED_DROP_MAX = 10   # an item more kinds of monster drop than this (Linen Cloth...) isn't a tip
ROUTE_DIRS = ["AetherGuide_Campaign_Campaign", "AetherGuide_Campaign_Speed", "AetherGuide_Campaign_Alt",
              "AetherGuide_Campaign_Hardcore", "AetherGuide_Campaign_Group", "AetherGuide_Campaign_Dungeon"]

CELL = 5.0          # map units
MIN_SPAWNS = 8
BAND = 3            # levels a spot's monsters may span
PER_BAND = 3        # spots kept per map and level
CRITTER_FACTIONS = {31, 188}
MIN_CHAIN = 4
ALT_MIN = 4         # spawn points for another spot
ALT_KEEP = 3        # spots kept per quest and map


def route_steps():
    """(file, step text) for every step line of the route files."""
    for d in ROUTE_DIRS:
        for f in sorted((ROOT / d).glob("*.lua")):
            for line in f.read_text().splitlines():
                if line.strip().startswith("{ action ="):
                    yield f.name, line


def field(line, name):
    m = re.search(r"\b%s = (\"(?:[^\"\\]|\\.)*\"|[-\d.]+)" % name, line)
    if not m:
        return None
    v = m.group(1)
    return v[1:-1] if v.startswith('"') else float(v) if "." in v else int(v)


def grind_spots(db, maps):
    cells = collections.defaultdict(lambda: collections.defaultdict(list))  # (map, cx, cy) -> npc -> [pts]
    danger = set()
    for nid, n in db.npcs.items():
        lo, hi = n.get("minLevel") or 0, n.get("maxLevel") or 0
        rank = n.get("rank") or 0
        hostile = not (n.get("friendlyToFaction") or "")
        if not hostile or lo < 2:
            continue
        for area, pts in questdata.area_dict(n.get("spawns")).items():
            m = db.area_to_map.get(area)
            if m not in maps:
                continue
            for x, y in ((p[0], p[1]) for p in pts):
                key = (m, int(x // CELL), int(y // CELL))
                if rank != 0:
                    danger.add(key)
                    continue
                if (n.get("questStarts") or n.get("questEnds") or (n.get("npcFlags") or 0)
                        or n.get("subName") or (n.get("factionID") in CRITTER_FACTIONS)):
                    continue
                cells[key][nid].append((x, y))
    spots = []
    for key, npcs in cells.items():
        if key in danger:
            continue
        order = sorted(npcs, key=lambda i: (-len(npcs[i]), i))
        first = db.npcs[order[0]]
        lo, hi = first["minLevel"], first["maxLevel"]
        chosen = []
        for nid in order:
            n = db.npcs[nid]
            nlo, nhi = min(lo, n["minLevel"]), max(hi, n["maxLevel"])
            if nhi - nlo <= BAND - 1:
                lo, hi = nlo, nhi
                chosen.append(nid)
        pts = [p for nid in chosen for p in npcs[nid]]
        if len(pts) < MIN_SPAWNS:
            continue
        names = [db.npcs[i]["name"] for i in sorted(chosen, key=lambda i: (-len(npcs[i]), i))[:2]]
        spots.append(dict(m=key[0], x=round(sum(p[0] for p in pts) / len(pts), 1),
                          y=round(sum(p[1] for p in pts) / len(pts), 1), lo=lo, hi=hi, n=len(pts),
                          mobs=", ".join(names)))
    keep = []
    groups = collections.defaultdict(list)
    for s in spots:
        groups[(s["m"], s["lo"])].append(s)
    for k in sorted(groups):
        keep += sorted(groups[k], key=lambda s: (-s["n"], s["x"], s["y"]))[:PER_BAND]
    return keep


def alt_spots(db, objective_steps):
    """{questId: [{m, x, y, n}]} for (questId, map) pairs that have objective steps."""
    out = {}
    for qid, maps in sorted(objective_steps.items()):
        kills, items = _objectives(db, qid)
        npcs = set(kills) | {n for ds in items.values() for n in ds}
        for m in sorted(maps):
            cells, danger = collections.defaultdict(list), set()
            for nid in npcs:
                n = db.npcs[nid]
                for area, pts in questdata.area_dict(n.get("spawns")).items():
                    if db.area_to_map.get(area) != m:
                        continue
                    for p in pts or []:
                        key = (int(p[0] // CELL), int(p[1] // CELL))
                        if n.get("rank"):
                            danger.add(key)
                        else:
                            cells[key].append((p[0], p[1]))
            best = sorted((c for c in cells.items() if c[0] not in danger and len(c[1]) >= ALT_MIN),
                          key=lambda c: (-len(c[1]), c[0]))[:ALT_KEEP]
            if len(best) < 2:
                continue        # one place only: nothing else to offer
            out.setdefault(qid, [])
            out[qid] += [dict(m=m, x=round(sum(p[0] for p in pts) / len(pts), 1),
                              y=round(sum(p[1] for p in pts) / len(pts), 1), n=len(pts)) for _, pts in best]
    return out


def chains(db, quests):
    adj = collections.defaultdict(set)
    pre = collections.defaultdict(set)
    for q in quests:
        rec = db.quests.get(q) or {}
        for p in (rec.get("preQuestSingle") or []) + (rec.get("preQuestGroup") or []):
            if p in quests and p != q:
                adj[p].add(q); adj[q].add(p); pre[q].add(p)
        nxt = rec.get("nextQuestInChain")
        if nxt in quests and nxt != q:
            adj[q].add(nxt); adj[nxt].add(q); pre[nxt].add(q)
    seen, out = set(), []
    for q in sorted(quests):
        if q in seen or q not in adj:
            continue
        comp, stack = set(), [q]
        while stack:
            c = stack.pop()
            if c in comp:
                continue
            comp.add(c)
            stack += list(adj[c] - comp)
        seen |= comp
        if len(comp) < MIN_CHAIN:
            continue
        # Order: each quest after what it needs; ties by level, then id.
        need = {c: set(pre[c]) & comp for c in comp}
        order = []
        level = lambda c: ((db.quests[c].get("questLevel") or 0), c)  # noqa: E731
        while need:
            ready = sorted([c for c, n in need.items() if not n], key=level)
            if not ready:  # a loop in the data: take the lowest left
                ready = [sorted(need, key=level)[0]]
            c = ready[0]
            order.append(c)
            del need[c]
            for n in need.values():
                n.discard(c)
        out.append(dict(name=db.quests[order[-1]]["name"], quests=order))
    return out


def pictures(db):
    hints = json.loads(HINTS.read_text()) if HINTS.exists() else {}
    have = {}
    if ART.exists():
        for f in sorted(ART.iterdir()):
            if f.suffix.lower() in (".tga", ".blp"):
                have[f.stem] = f.stem
    wanted = {}
    for fname, line in route_steps():
        where = dict(map=field(line, "zoneMapId"), x=field(line, "x"), y=field(line, "y"))
        dungeon = field(line, "dungeon")
        if dungeon:
            key = "dungeon_" + re.sub(r"_+", "_", re.sub(r"[^a-z0-9]", "_", dungeon.lower())).strip("_")
            wanted.setdefault(key, dict(what=f"The way into {dungeon}", **where))
        obj = field(line, "object")
        if obj:
            wanted.setdefault(f"object_{obj}", dict(what=f"{field(line, 'objectName') or db.name('object', obj)} (a quest starts here)", **where))
        if field(line, "objectiveType") == "object" and field(line, "action") == "COMPLETE":
            key = f"quest_{field(line, 'questId')}_{field(line, 'objectiveSlot') or 1}"
            wanted.setdefault(key, dict(what=f"{field(line, 'objective')} (quest objective)", **where))
    for k, v in wanted.items():
        v["have"] = k in have
    return dict(addon="AetherGuide_Campaign", folder="Art\\Spots", have=have,
                hints={k: v for k, v in sorted(hints.items()) if isinstance(v, str)}), wanted


# -- 4.5: zone mastery tips and time estimates ------------------------------------
def _estimate_db(root):
    """A second copy of the data with Forever's new-dungeon and class quests added,
    as the route generators and tools/packs/estimate.py see it (kept apart from
    the one the chains are built from, which has QuestieDB's quests only)."""
    sys.path.insert(0, str(ROOT / "tools" / "packs"))
    import att_dungeons
    import forever_class_quests
    db = questdata.DB(root)
    att_dungeons.inject(db)
    forever_class_quests.inject(db)
    return db


def _guides(dirs):
    import verify
    for d in dirs:
        for f in sorted((ROOT / d).glob("*.lua")):
            for g in verify.load_guides(f):
                yield f, g


def _on_default_path(g, s):
    defaults = {c["options"][0]["id"] for c in g.get("choices") or [] if c["options"]}
    return not s.get("rep") and s.get("choice") in (None, *defaults)


def pace_estimates(edb):
    """{guide id: {map: {m, n, l}}} along each guide's default path (the time model)."""
    sys.path.insert(0, str(ROOT / "tools" / "packs"))
    import estimate
    out = {}
    for f, g in _guides(sorted(p.name for p in ROOT.glob("AetherGuide_Campaign_*") if p.is_dir())):
        race = "Human" if g.get("faction") == "Alliance" else "Orc"
        clock = estimate.Clock(edb, level=int(g.get("minLevel") or 12))
        zones = {}
        for s in g["steps"]:
            if not _on_default_path(g, s) or not estimate.applies(s, race=race) or not s.get("zoneMapId"):
                continue
            m = int(s["zoneMapId"])
            z = zones.setdefault(m, dict(m=0.0, n=0, l=clock.level))
            before = clock.minutes
            clock.step(s)
            z["m"] += clock.minutes - before
            z["n"] += 1
        # { minutes, steps, level }, positional to keep the file small (348 guides).
        out[g["id"]] = {m: [round(z["m"]), z["n"], z["l"]] for m, z in sorted(zones.items())
                        if z["n"] >= 2 and z["m"] >= 1}
    return out


def _plural(name):
    for end, rep in (("y", "ies"), ("s", "ses"), ("x", "xes"), ("sh", "shes"), ("ch", "ches"), ("f", "ves"), ("man", "men")):
        if name.endswith(end) and not (end == "y" and name[-2:-1] in "aeiou"):
            return name[: -len(end)] + rep
    return name + "s"


def _objectives(db, qid):
    """(kill npc ids, {collect item id: droppers})."""
    q = db.quest(qid) or {}
    objs = q.get("objectives") or []
    objs = questdata._seq(objs, 6) if objs else [None] * 6
    kills = [e[0] if isinstance(e, list) else e for e in objs[0] or []]
    items = {}
    for e in objs[2] or []:
        iid = e[0] if isinstance(e, list) else e
        items[iid] = [n for n in ((db.items.get(iid) or {}).get("npcDrops") or []) if n in db.npcs]
    return [n for n in kills if n in db.npcs], items


def _lives_on(db, nid, m):
    return any(db.area_to_map.get(a) == m and pts for a, pts in questdata.area_dict(db.npcs[nid].get("spawns")).items())


def zone_tips(edb):
    """[{m, q, t, s}] the three best tips per zone of each campaign guide (see the module doc)."""
    sys.path.insert(0, str(ROOT / "tools" / "packs"))
    import estimate
    db = edb
    tips = {}
    for f, g in _guides(TIP_DIRS):
        steps = g["steps"]
        route_quests = {s["questId"] for s in steps if s.get("questId")}
        needed = set()
        for q in route_quests:
            rec = db.quest(q) or {}
            needed |= set((rec.get("preQuestSingle") or []) + (rec.get("preQuestGroup") or []))
        # The quests each zone visit works on: kill or collect objectives done on that map.
        by_map = {}
        for s in steps:
            if s["action"] == "COMPLETE" and s.get("questId") and not s.get("class") and not s.get("dungeon") \
                    and not s.get("optional") and db.quest(s["questId"]):
                by_map.setdefault(s["zoneMapId"], []).append(s)
        for m, comp in by_map.items():
            quests = list(dict.fromkeys(s["questId"] for s in comp))
            found = []
            obj = {q: _objectives(db, q) for q in quests}
            for i, a in enumerate(quests):
                for b in quests[i + 1:]:
                    ka, ia = obj[a]
                    kb, ib = obj[b]
                    na, nb = db.quest(a)["name"], db.quest(b)["name"]
                    shared = [n for n in ka if n in kb and _lives_on(db, n, m)]
                    if shared:
                        mob = _plural(db.npcs[shared[0]]["name"])
                        found.append((estimate.KILL_STEP, [a, b], f"{mob} count for both {na} and {nb}: "
                                      f"have both quests before you start on them."))
                        continue
                    for (x, kx, iy, qy, nx, ny) in ((a, ka, ib, b, na, nb), (b, kb, ia, a, nb, na)):
                        hit = next(((iid, n) for iid, drops in sorted(iy.items()) if len(drops) <= SHARED_DROP_MAX
                                    for n in kx if n in drops and _lives_on(db, n, m)), None)
                        if hit:
                            item = (db.items.get(hit[0]) or {}).get("name") or "the quest item"
                            found.append((estimate.KILL_STEP, [x, qy], f"{item} for {ny} drops from the "
                                          f"{_plural(db.npcs[hit[1]]['name'])} you kill for {nx}: take both quests first and loot every one."))
                            break
                    else:
                        both = next(((i1, i2, n) for i1, d1 in sorted(ia.items()) for i2, d2 in sorted(ib.items())
                                     if i1 != i2 and len(d1) <= SHARED_DROP_MAX and len(d2) <= SHARED_DROP_MAX
                                     for n in d1 if n in d2 and _lives_on(db, n, m)), None)
                        if both:
                            i1, i2, n = both
                            found.append((estimate.KILL_STEP, [a, b], f"{_plural(db.npcs[n]['name'])} drop both "
                                          f"{db.items[i1]['name']} ({na}) and {db.items[i2]['name']} ({nb}): collect them together."))
            # The slowest quest here: less XP a minute than killing monsters, and nothing later needs it.
            slow = None
            for q in quests:
                if q in needed:
                    continue
                acc = next((s for s in steps if s["action"] == "ACCEPT" and s.get("questId") == q), None)
                tin = next((s for s in steps if s["action"] == "TURNIN" and s.get("questId") == q), None)
                if not acc or not tin or acc.get("class") or acc.get("optional"):
                    continue
                lvl = db.quest(q)["questLevel"] or g.get("minLevel") or 12
                pts = [acc] + [s for s in comp if s["questId"] == q] + [tin]
                minutes = 2 * estimate.TALK + sum(estimate.objective_minutes(s.get("note")) for s in pts[1:-1])
                minutes += sum(estimate.move_minutes((p1["zoneMapId"], p1["x"], p1["y"]), (p2["zoneMapId"], p2["x"], p2["y"]), lvl)
                               for p1, p2 in zip(pts, pts[1:]))
                xp = estimate.quest_xp(db, q, lvl)
                saved = minutes - xp / estimate.grind_rate(lvl)
                if xp and saved > 0 and (slow is None or saved > slow[0]):
                    slow = (saved, q, minutes, xp)
            if slow:
                saved, q, minutes, xp = slow
                found.append((round(saved, 1), [q], f"Slowest quest here: {db.quest(q)['name']} (about {minutes:.0f} minutes "
                              f"for {xp:.0f} XP by our time model). Short of time? Skip it: killing monsters earns that XP faster."))
            found.sort(key=lambda t: (-t[0], t[2]))
            for saved, qs, text in found[:TIPS_PER_ZONE]:
                key = (m, tuple(sorted(qs)), text)
                tips.setdefault(key, dict(m=m, q=sorted(qs), t=text, s=round(saved, 1)))
    return [tips[k] for k in sorted(tips, key=lambda k: (k[0], k[1], k[2]))]


def quest_xp(db):
    """{ questId: [level, xp] } for every quest a route family has a step for."""
    out = {}
    for d in sorted(ROOT.glob("AetherGuide_Campaign_*")):
        for f in sorted(d.glob("*.lua")):
            for line in f.read_text().splitlines():
                if not line.strip().startswith("{ action ="):
                    continue
                q = field(line, "questId")
                if not isinstance(q, int):
                    continue
                v = db.xp.get(q)
                if isinstance(v, (list, tuple)) and len(v) >= 2 and int(v[1] or 0) > 0 and int(v[0] or 0) > 0:
                    out[q] = [int(v[0]), int(v[1])]
    return out


def lua(v):
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, list):
        return "{ " + ", ".join(lua(x) for x in v) + " }"
    if isinstance(v, dict) and v and all(isinstance(k, int) for k in v):
        return "{ " + ", ".join(f"[{k}] = {lua(x)}" for k, x in v.items()) + " }"
    return "{ " + ", ".join(f"{k} = {lua(x)}" if re.match(r"^[A-Za-z_]\w*$", k) else f"[{lua(k)}] = {lua(x)}"
                            for k, x in v.items()) + " }"


def build(db, edb):
    maps, quests, objective_steps = set(), set(), collections.defaultdict(set)
    for _, line in route_steps():
        m, q = field(line, "zoneMapId"), field(line, "questId")
        if m:
            maps.add(int(m))
        if q and int(q) in db.quests:
            quests.add(int(q))
            if m and field(line, "action") == "COMPLETE":
                objective_steps[int(q)].add(int(m))
    spots = grind_spots(db, maps)
    ch = chains(db, quests)
    pics, wanted = pictures(db)
    tips = zone_tips(edb)
    est = pace_estimates(edb)
    alts = alt_spots(db, objective_steps)
    xp = quest_xp(db)
    out = ["-- AetherGuide_Campaign/RouteData.lua",
           "-- Generated by tools/route_data.py from QuestieDB's Forever data. Edit the generator, not this file.",
           "-- Grinding spots, quest chains and tricky-spot pictures for AetherGuide 4.0's route features.",
           "if not AetherGuide or AetherGuide.API_VERSION ~= 1 or not AetherGuide.RegisterRouteData then return end",
           "", "AetherGuide:RegisterRouteData({", "    grindSpots = {"]
    out += [f"        {lua(s)}," for s in spots]
    out += ["    },", "    chains = {"]
    out += [f"        {lua(c)}," for c in ch]
    out += ["    },", f"    pictures = {lua(pics)},", "    zoneTips = {"]
    out += [f"        {lua(t)}," for t in tips]
    out += ["    },", "    altSpots = {"]
    out += [f"        [{q}] = {lua(v)}," for q, v in sorted(alts.items())]
    out += ["    },", "    paceEstimates = {"]
    out += [f"        [{lua(gid)}] = {lua(z)}," for gid, z in sorted(est.items())]
    out += ["    },", "    questXP = {"]
    ids = sorted(xp)
    for i in range(0, len(ids), 8):
        out.append("        " + " ".join(f"[{q}] = {{ {xp[q][0]}, {xp[q][1]} }}," for q in ids[i:i + 8]))
    out += ["    },", "})", ""]
    return "\n".join(out), wanted, len(spots), len(ch), len(tips), len(est), len(xp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", default="../QuestieDB")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    db = questdata.load(a.questiedb)
    text, wanted, nspots, nchains, ntips, nest, nxp = build(db, _estimate_db(a.questiedb))
    wanted_text = json.dumps(wanted, indent=1, sort_keys=True) + "\n"
    if a.check:
        stale = [p.name for p, t in ((OUT, text), (WANTED, wanted_text)) if not p.exists() or p.read_text() != t]
        if stale:
            sys.exit("STALE: " + ", ".join(stale) + " (run python3 tools/route_data.py)")
        print("route data up to date")
        return
    OUT.write_text(text)
    WANTED.write_text(wanted_text)
    print(f"wrote {OUT.name}: {nspots} grinding spots, {nchains} quest chains, {ntips} zone tips, "
          f"time estimates for {nest} guides, quest XP for {nxp} quests; {len(wanted)} picture spots wanted")


if __name__ == "__main__":
    main()
