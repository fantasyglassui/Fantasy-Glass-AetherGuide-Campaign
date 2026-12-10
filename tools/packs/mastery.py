"""Field notes from the monster data, shared by the 4.5 route notes: Hardcore-safe
pulls and danger spots (hardcore.py, hardcore_duo.py), safe grinding spots for the
hardcore level-up stops, speed route pull plans and item use (speed.py), raid group
splits (group.py) and alt bank planning (alt.py). Zone mastery tips for every route
are in tools/route_data.py.

Everything comes from QuestieDB's Forever tables: NPC spawn points, levels, rank
(elite, rare, boss) and which faction they're friendly to, and the quests'
objectives. Distances in yards use the map sizes in the engine's
GuideMapDimensions.lua (the engine repo next to --starter). Nothing here knows
respawn times, patrol paths, social aggro or quest objective counts: QuestieDB
doesn't have them, so the notes never say anything about them.
"""
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import questdata as qd  # noqa: E402

ELITE_RANKS = {1, 2, 3}          # elite, rare elite, boss
RARE_RANK = 4
CRITTER_FACTIONS = {31, 188}     # as tools/route_data.py
NEAR_YARDS = 150.0               # a step's surroundings
AGGRO_YARDS = 20.0               # a same-level monster's aggro range in the classic game
DANGER_OVER = 3                  # monsters this many levels over you count as a danger spot
DANGER_MIN_SPAWNS = 6            # ... when at least this many spawn points stand together
DANGER_CELL = 5.0                # map units, as route_data.py's grid
ELITE_UNDER = 3                  # elites down to this many levels under you count (as hardcore.py)
CAPITALS = {1453, 1454, 1455, 1456, 1457, 1458}   # no danger spots in the capitals (the Stormwind canals' rare...)


def map_yards(starter):
    """{uiMapId: (width, height) in yards} from the engine's GuideMapDimensions.lua."""
    engine = pathlib.Path(starter).resolve().parent
    f = engine / "GuideMapDimensions.lua"
    if not f.is_file():
        raise SystemExit(f"{f}: not found (--starter must be in the engine repo, which has the map sizes)")
    out = {}
    for m, w, h in re.findall(r"\[(\d+)\]=\{([\d.]+),([\d.]+)\}", f.read_text()):
        out[int(m)] = (float(w), float(h))
    return out


class Field:
    """Monster spawns by map, for one faction, with distances in yards."""

    def __init__(self, db, faction, dims):
        self.db, self.faction, self.dims = db, faction, dims
        self.side = "A" if faction == "Alliance" else "H"
        self._by_map = None

    def yards(self, m, a, b):
        """Yards between two (x, y) points (0-100) on map m, or None without its size."""
        d = self.dims.get(m)
        if not d:
            return None
        return math.hypot((a[0] - b[0]) / 100.0 * d[0], (a[1] - b[1]) / 100.0 * d[1])

    def hostile(self, nid):
        n = self.db.npcs.get(nid) or {}
        if self.side in (n.get("friendlyToFaction") or ""):
            return False
        if n.get("npcFlags") or n.get("subName") or n.get("factionID") in CRITTER_FACTIONS:
            return False
        return (n.get("minLevel") or 0) >= 2

    def by_map(self):
        """{map: [(nid, x, y)]} for every hostile monster spawn point."""
        if self._by_map is None:
            out = {}
            for nid in self.db.npcs:
                if not self.hostile(nid):
                    continue
                for area, pts in qd.area_dict(self.db.npcs[nid].get("spawns")).items():
                    m = self.db.area_to_map.get(area)
                    if m is None:
                        continue
                    for p in pts:
                        if p and p[0] is not None and p[0] >= 0:
                            out.setdefault(m, []).append((nid, p[0], p[1]))
            self._by_map = out
        return self._by_map

    def near(self, m, x, y, yards=NEAR_YARDS):
        """[(nid, x, y)] hostile spawn points within `yards` of (x, y) on map m."""
        if m not in self.dims:
            return []
        return [(n, px, py) for n, px, py in self.by_map().get(m, [])
                if self.yards(m, (x, y), (px, py)) <= yards]

    def level(self, nid):
        n = self.db.npcs[nid]
        return n.get("minLevel") or 0, n.get("maxLevel") or n.get("minLevel") or 0

    def rank(self, nid):
        return (self.db.npcs.get(nid) or {}).get("rank") or 0

    def name(self, nid):
        return self.db.npcs[nid]["name"]

    def spacing(self, m, pts):
        """Median yards from each spawn point to its nearest neighbour, or None."""
        if len(pts) < 3:
            return None
        gaps = []
        for i, a in enumerate(pts):
            gaps.append(min(self.yards(m, a, b) for j, b in enumerate(pts) if j != i))
        gaps.sort()
        return gaps[len(gaps) // 2]


def levels(lo, hi):
    return f"level {lo}" if lo == hi else f"level {lo}-{hi}"


def plural(name, n=2):
    if n == 1:
        return name
    for end, rep in (("y", "ies"), ("s", "ses"), ("x", "xes"), ("sh", "shes"), ("ch", "ches"), ("f", "ves"), ("man", "men")):
        if name.endswith(end) and not (end == "y" and name[-2:-1] in "aeiou"):
            return name[: -len(end)] + rep
    return name + "s"


def objective_npcs(db, qid):
    """NPC ids behind a quest's kill and collect objectives (as hardcore.mob_sources)."""
    q = db.quest(qid)
    if not q:
        return []
    objs = q["objectives"] or []
    objs = qd._seq(objs, 6) if objs else [None] * 6
    out = []
    for entry in objs[0] or []:
        out.append(entry[0] if isinstance(entry, list) else entry)
    for entry in objs[2] or []:
        iid = entry[0] if isinstance(entry, list) else entry
        out += (db.items.get(iid) or {}).get("npcDrops") or []
    for entry in objs[4] or []:
        if isinstance(entry, list) and isinstance(entry[0], list):
            out += entry[0]
    return [n for n in dict.fromkeys(out) if n in db.npcs]


# -- Hardcore-safe pulls (P37) ---------------------------------------------------
def pull_note(field, step, level):
    """'Pulls: ...' for a kill or collect step whose monsters are risky at `level`, or None.

    Risky: objective monsters over your level, packed closer than a monster's aggro
    range (median nearest-neighbour spacing of their spawn points), or other hostile
    monsters at your level or higher among them. Only spawn points within 150 yards of
    the step count."""
    q, m = step.get("questId"), step.get("zoneMapId")
    if step.get("action") != "COMPLETE" or not q or step.get("dungeon") or m not in field.dims:
        return None
    mobs = set(objective_npcs(field.db, q))
    if not mobs:
        return None
    around = field.near(m, step["x"], step["y"])
    obj = [(n, x, y) for n, x, y in around if n in mobs and field.rank(n) == 0]
    if not obj:
        return None
    lo = min(field.level(n)[0] for n, _, _ in obj)
    hi = max(field.level(n)[1] for n, _, _ in obj)
    names = sorted({n for n, _, _ in obj}, key=lambda n: (-sum(1 for o in obj if o[0] == n), n))
    gap = field.spacing(m, [(x, y) for _, x, y in obj])
    others = {}
    for n, _, _ in around:
        if n in mobs or field.rank(n) in ELITE_RANKS or field.rank(n) == RARE_RANK:
            continue
        if field.level(n)[1] >= level:
            others[n] = others.get(n, 0) + 1
    packed = gap is not None and gap < AGGRO_YARDS
    over = hi > level
    if not (packed or over or others):
        return None
    who = plural(field.name(names[0]))
    if len(names) > 1:
        who += " and " + plural(field.name(names[1]))
    parts = [f"{who} ({levels(lo, hi)}, {len(obj)} spawn points here)"]
    if packed:
        parts.append(f"stand about {round(gap / 5) * 5 or 5} yards apart, inside each other's aggro range "
                     f"(about {int(AGGRO_YARDS)} yards at your level): pull the outside ones first, with a ranged "
                     f"attack if you have one, and fight where you came from")
    elif gap is not None:
        parts.append(f"stand about {round(gap / 5) * 5} yards apart: one at a time")
    if over:
        parts.append(f"up to {hi - level} level{'s' if hi - level > 1 else ''} over you: rest to full between pulls")
    if others:
        top = sorted(others, key=lambda n: (-others[n], n))[0]
        olo, ohi = field.level(top)
        parts.append(f"{plural(field.name(top))} ({levels(olo, ohi)}) stand among them and aren't for the quest: "
                     f"clear the ones in your way, or go round")
    return "Pulls: " + "; ".join(parts) + "."


def nearby_top_level(field, step, mobs):
    """Highest level of the objective monsters spawning near the step, or None."""
    m = step.get("zoneMapId")
    if m not in field.dims or step.get("x") is None:
        return None
    mobs = set(mobs)
    near = [n for n, _, _ in field.near(m, step["x"], step["y"]) if n in mobs]
    return max((field.level(n)[1] for n in near), default=None)


# -- Hardcore danger spots (P5) ------------------------------------------------------
def danger_spots(field, m, level, route_pts, limit=3):
    """Spots near the route on map m that are dangerous at `level`, worst first:
    [(x, y, text)]. A spot (a 5-map-unit cell) is dangerous when it holds hostile
    elites or rares no more than 3 levels under you, or 6 or more spawn points of
    monsters 3 or more levels over you. Only cells within 150 yards of a route step
    on that map count."""
    if m not in field.dims or not route_pts or m in CAPITALS:
        return []
    cells = {}
    for n, x, y in field.by_map().get(m, []):
        lo, hi = field.level(n)
        r = field.rank(n)
        elite = r in ELITE_RANKS and hi >= level - ELITE_UNDER
        rare = r == RARE_RANK and hi >= level
        high = r == 0 and lo >= level + DANGER_OVER
        if not (elite or rare or high):
            continue
        key = (int(x // DANGER_CELL), int(y // DANGER_CELL))
        cells.setdefault(key, []).append((n, x, y, "elite" if elite else "rare" if rare else "high"))
    out = []
    for key, pts in cells.items():
        elites = [p for p in pts if p[3] == "elite"]
        rares = [p for p in pts if p[3] == "rare"]
        high = [p for p in pts if p[3] == "high"]
        if not elites and not rares and len(high) < DANGER_MIN_SPAWNS:
            continue
        cx = sum(p[1] for p in pts) / len(pts)
        cy = sum(p[2] for p in pts) / len(pts)
        if min(field.yards(m, (cx, cy), p) for p in route_pts) > NEAR_YARDS:
            continue
        score = 10 * len(elites) + 5 * len(rares) + len(high)
        if elites:
            top = max(elites, key=lambda p: (field.level(p[0])[1], -p[0]))[0]
            lo, hi = field.level(top)
            kinds = len({p[0] for p in elites})
            more = f" and {kinds - 1} other kind{'s' if kinds > 2 else ''} of elite" if kinds > 1 else ""
            text = f"{field.name(top)} (elite, {levels(lo, hi)}){more}"
        elif rares:
            top = rares[0][0]
            text = f"{field.name(top)} (rare, {levels(*field.level(top))})"
        else:
            counts = {}
            for p in high:
                counts[p[0]] = counts.get(p[0], 0) + 1
            top = sorted(counts, key=lambda n: (-counts[n], n))[0]
            lo = min(field.level(p[0])[0] for p in high)
            hi = max(field.level(p[0])[1] for p in high)
            text = f"{len(high)} spawn points of {plural(field.name(top))} and others ({levels(lo, hi)})"
        out.append((score, round(cx, 1), round(cy, 1), text))
    out.sort(key=lambda t: (-t[0], t[1], t[2]))
    seen, keep = set(), []
    for _, x, y, t in out:
        if t in seen:
            continue                  # the same monsters over two cells: the worst one is enough
        seen.add(t)
        keep.append((x, y, t))
    return keep[:limit]


def danger_line(field, m, level, route_pts):
    spots = danger_spots(field, m, level, route_pts)
    if not spots:
        return None
    return ("Danger spots by this zone's steps (elites, rares, or packs of monsters 3 or more levels over you, "
            "from the monster data): " + "; ".join(f"{x:.0f}, {y:.0f}: {t}" for x, y, t in spots) + ".")


# -- Safe grinding spots (P5) -------------------------------------------------------
def safe_spot(spots, m, level, near):
    """The nearest grinding spot (route_data.grind_spots: no elites or rares in it) on
    map m whose monsters are all at or under `level` and no more than 4 under it."""
    best = None
    for s in spots:
        if s["m"] != m or s["hi"] > level or s["lo"] < level - 4:
            continue
        d = math.hypot(s["x"] - near[0], s["y"] - near[1])
        if best is None or d < best[0]:
            best = (d, s)
    return best[1] if best else None


# -- Quest items to use (P4) ----------------------------------------------------------
def used_item(db, qid):
    """The item a quest gives you to use for its objective, or None: the quest's
    source item, when an objective is something only using it can do (a kill-credit
    or object objective with its own text, such as 'Sickly Deer cured', or an item
    nothing drops, such as a filled sample)."""
    q = db.quest(qid)
    if not q or not q.get("sourceItemId"):
        return None
    src = q["sourceItemId"]
    if src not in db.items:
        return None
    # Papers you carry or read (instructions, reports, letters) and packs you open
    # aren't used on anything: no button.
    if re.search(r"Instructions|Reports?\b|Parchment|Letter|Note\b|Orders|Pack\b", db.items[src]["name"] or ""):
        return None
    objs = q["objectives"] or []
    objs = qd._seq(objs, 6) if objs else [None] * 6
    for entry in (objs[0] or []) + (objs[1] or []):
        if isinstance(entry, list) and len(entry) > 1 and entry[1]:
            return src
    for entry in objs[2] or []:
        iid = entry[0] if isinstance(entry, list) else entry
        it = db.items.get(iid) or {}
        if iid != src and not it.get("npcDrops") and not it.get("objectDrops") and not it.get("vendors"):
            return src
    return None
