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
ROUTE_DIRS = ["AetherGuide_Campaign_Campaign", "AetherGuide_Campaign_Speed", "AetherGuide_Campaign_Alt",
              "AetherGuide_Campaign_Hardcore", "AetherGuide_Campaign_Group", "AetherGuide_Campaign_Dungeon"]

CELL = 5.0          # map units
MIN_SPAWNS = 8
BAND = 3            # levels a spot's monsters may span
PER_BAND = 3        # spots kept per map and level
CRITTER_FACTIONS = {31, 188}
MIN_CHAIN = 4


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


def lua(v):
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, list):
        return "{ " + ", ".join(lua(x) for x in v) + " }"
    return "{ " + ", ".join(f"{k} = {lua(x)}" if re.match(r"^[A-Za-z_]\w*$", k) else f"[{lua(k)}] = {lua(x)}"
                            for k, x in v.items()) + " }"


def build(db):
    maps, quests = set(), set()
    for _, line in route_steps():
        m, q = field(line, "zoneMapId"), field(line, "questId")
        if m:
            maps.add(int(m))
        if q and int(q) in db.quests:
            quests.add(int(q))
    spots = grind_spots(db, maps)
    ch = chains(db, quests)
    pics, wanted = pictures(db)
    out = ["-- AetherGuide_Campaign/RouteData.lua",
           "-- Generated by tools/route_data.py from QuestieDB's Forever data. Edit the generator, not this file.",
           "-- Grinding spots, quest chains and tricky-spot pictures for AetherGuide 4.0's route features.",
           "if not AetherGuide or AetherGuide.API_VERSION ~= 1 or not AetherGuide.RegisterRouteData then return end",
           "", "AetherGuide:RegisterRouteData({", "    grindSpots = {"]
    out += [f"        {lua(s)}," for s in spots]
    out += ["    },", "    chains = {"]
    out += [f"        {lua(c)}," for c in ch]
    out += ["    },", f"    pictures = {lua(pics)},", "})", ""]
    return "\n".join(out), wanted, len(spots), len(ch)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", default="../QuestieDB")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    db = questdata.load(a.questiedb)
    text, wanted, nspots, nchains = build(db)
    wanted_text = json.dumps(wanted, indent=1, sort_keys=True) + "\n"
    if a.check:
        stale = [p.name for p, t in ((OUT, text), (WANTED, wanted_text)) if not p.exists() or p.read_text() != t]
        if stale:
            sys.exit("STALE: " + ", ".join(stale) + " (run python3 tools/route_data.py)")
        print("route data up to date")
        return
    OUT.write_text(text)
    WANTED.write_text(wanted_text)
    print(f"wrote {OUT.name}: {nspots} grinding spots, {nchains} quest chains; {len(wanted)} picture spots wanted")


if __name__ == "__main__":
    main()
