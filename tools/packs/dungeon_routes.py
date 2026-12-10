"""Boss order and the way from boss to boss, from the dungeon floor data.

tools/data/dungeons/DungeonFloorData.lua (ForeverDungeonRoutes, see the pack's
THIRD_PARTY_NOTICES.txt) holds, per instance, one or more routes (a wing, or a
way through such as Maraudon's sides), each with its floors; a floor has drawn
paths ("main" and "side" polylines, 0-1000 across and down the floor map) and
stops (a boss, optional boss or rare, with its spot). This module reads it
(as Lua, with lupa) and works out:

  - which route and floor each boss of a walkthrough is on (by name);
  - the way from one boss to the next (in the walkthrough's own order: the
    floor data's numbered stops are grouped by floor, so they don't give the
    order you kill bosses in): the same floor (with the drawn path's main bend
    when it winds), a floor change (with where it is when a drawn path ends
    where the next floor's path starts, as in Blackrock Spire), or another wing.

Nothing is guessed: a boss the floor data doesn't name has no spot and no way
to it, and the caller reports it as missing. Spots are only used as map
positions on floors whose ID is a real map ID (`real_map`): Forever's new
dungeons are drawn on stand-in floor IDs and marked approximate, so they get
floor names but no positions. The generator also leaves out floors that aren't among
the dungeon's maps in QuestieDB (it has only some floors of each dungeon), since those
floor IDs can't be checked as maps the game has.
"""
import heapq
import math
import pathlib
import re
from dataclasses import dataclass, field

HERE = pathlib.Path(__file__).resolve().parent
FLOORS = HERE.parent / "data" / "dungeons" / "DungeonFloorData.lua"

LINK = 8          # floor units (0-1000): a path end this close to a path end on another floor is a floor change
JOIN = 25         # a path end this close to another path on the same floor joins it (side paths)
BEND = 150        # a same-floor way this long (and much longer than straight) gets a step at its bend


@dataclass
class Floor:
    id: int
    name: str
    paths: list            # [(kind, [(x, y), ...])]
    stops: list            # [(name, kind, x, y)]


@dataclass
class Route:
    name: str
    approximate: bool
    floors: list = field(default_factory=list)


def _py(v):
    if hasattr(v, "items"):
        d = {k: _py(x) for k, x in v.items()}
        if d and set(d) == set(range(1, len(d) + 1)):
            return [d[i] for i in range(1, len(d) + 1)]
        return d
    return v


def load_floors(path=FLOORS):
    """{instance ID: [Route]} from DungeonFloorData.lua."""
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute("AetherGuide = {}")
    rt.execute(pathlib.Path(path).read_text(encoding="utf-8"))
    raw = _py(rt.globals().AetherGuide.DungeonFloors)
    if isinstance(raw, list):
        raw = dict(enumerate(raw, 1))
    out = {}
    for iid, routes in raw.items():
        out[int(iid)] = []
        for r in routes:
            route = Route(r["name"], bool(r.get("approximate")))
            for f in r.get("floors") or []:
                paths = []
                for p in f.get("paths") or []:
                    pts = [(p[i], p[i + 1]) for i in range(1, len(p) - 1, 2)]
                    paths.append((p[0], pts))
                stops = [(s[0], s[1], s[2], s[3]) for s in f.get("stops") or []]
                route.floors.append(Floor(int(f["id"]), f["name"], paths, stops))
            out[int(iid)].append(route)
    return out


def real_map(route, floor, maps=None):
    """Can this floor's spots be used as map positions? A real uiMapID, not a stand-in, and
    (when maps is given) one of the dungeon's maps in QuestieDB, so it's a map the game has."""
    return not route.approximate and floor.id < 1000000 and (maps is None or floor.id in maps)


def norm(s):
    s = re.sub(r"^the ", "", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", "", s)


def stop_names(name):
    """A stop can name several creatures: "Warder Stilgiss & Verek", "A, B"."""
    return [norm(x) for x in re.split(r"\s*(?:&|,| and )\s*", name) if x.strip()]


# --------------------------------------------------------------------------- the graph
class RouteGraph:
    """The drawn paths of one route as a graph: path vertices joined along each path,
    path ends joined to any vertex of another path on the same floor within LINK,
    and to the start or end of a path on another floor within LINK (a floor change)."""

    def __init__(self, route):
        self.route = route
        self.pos = {}           # node -> (floor index, x, y)
        self.adj = {}           # node -> [(node, weight, floor change)]
        for fi, f in enumerate(route.floors):
            for pi, (_, pts) in enumerate(f.paths):
                for vi, (x, y) in enumerate(pts):
                    n = (fi, pi, vi)
                    self.pos[n] = (fi, x, y)
                    self.adj.setdefault(n, [])
                    if vi:
                        self._edge((fi, pi, vi - 1), n, math.hypot(x - pts[vi - 1][0], y - pts[vi - 1][1]))
        ends = [(fi, pi, vi) for fi, f in enumerate(route.floors) for pi, (_, pts) in enumerate(f.paths)
                for vi in {0, len(pts) - 1} if pts]
        for a in ends:
            fa, xa, ya = self.pos[a]
            near = {}
            for b, (fb, xb, yb) in self.pos.items():
                d = math.hypot(xa - xb, ya - yb)
                if b[:2] == a[:2]:
                    continue
                if fa == fb and d <= JOIN and (b[:2] not in near or d < near[b[:2]][0]):
                    near[b[:2]] = (d, b)
                elif fa != fb and d <= LINK and b in ends:
                    self._edge(a, b, 0, change=True)
            for d, b in near.values():
                self._edge(a, b, d)

    def _edge(self, a, b, w, change=False):
        self.adj.setdefault(a, []).append((b, w, change))
        self.adj.setdefault(b, []).append((a, w, change))

    def _dijkstra(self, src):
        dist, prev = {src: 0.0}, {}
        heap = [(0.0, src)]
        while heap:
            d, n = heapq.heappop(heap)
            if d > dist.get(n, math.inf):
                continue
            for m, w, _ in self.adj.get(n, []):
                nd = d + w + 1e-6
                if nd < dist.get(m, math.inf):
                    dist[m], prev[m] = nd, n
                    heapq.heappush(heap, (nd, m))
        return dist, prev

    def locate(self, fi, x, y):
        """The path vertex nearest a spot on floor fi, and how far off the path the spot is."""
        best = min(((math.hypot(px - x, py - y), n) for n, (f, px, py) in self.pos.items() if f == fi),
                   default=(None, None))
        return best[1], best[0]

    def nodes_between(self, a, b):
        """The path vertices from node a to node b along the drawn paths, or None."""
        dist, prev = self._dijkstra(a)
        if b not in dist:
            return None
        nodes = [b]
        while nodes[-1] != a:
            nodes.append(prev[nodes[-1]])
        nodes.reverse()
        return nodes

    def way(self, a, b):
        """[(from floor index, exit (x, y), to floor index)] between two nodes, or None if
        the drawn paths don't join them."""
        nodes = self.nodes_between(a, b)
        if nodes is None:
            return None
        return [(self.pos[u][0], self.pos[u][1:], self.pos[v][0])
                for u, v in zip(nodes, nodes[1:]) if self.pos[u][0] != self.pos[v][0]]

    def bend(self, a, b):
        """The point of the drawn way from a to b (same floor) furthest from the straight
        line between them, when the way is long and winds (BEND, 1.5 times straight)."""
        nodes = self.nodes_between(a, b)
        if not nodes or len(nodes) < 3:
            return None
        pts = [self.pos[n][1:] for n in nodes]
        walk = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))
        (x1, y1), (x2, y2) = pts[0], pts[-1]
        straight = math.hypot(x2 - x1, y2 - y1)
        if walk < BEND or walk < 1.5 * max(straight, 1):
            return None

        def off(p):
            if straight < 1:
                return math.hypot(p[0] - x1, p[1] - y1)
            return abs((x2 - x1) * (y1 - p[1]) - (x1 - p[0]) * (y2 - y1)) / straight
        return max(pts[1:-1], key=off)


# --------------------------------------------------------------------------- bosses
@dataclass
class Spot:
    route: int              # index in the instance's routes
    floor: int              # index in the route's floors
    kind: str               # "boss", "optional" or "rare" (the floor data's)
    x: float
    y: float
    stop: str               # the stop's own label
    node: tuple = None
    off: float = None       # how far from the drawn path


def find(routes, name):
    """[(route index, floor index, stop)] for every stop that names this boss."""
    want = norm(name)
    out = []
    for ri, r in enumerate(routes):
        for fi, f in enumerate(r.floors):
            for st in f.stops:
                if want in stop_names(st[0]) or want == norm(st[0]):
                    out.append((ri, fi, st))
    return out


def plan(routes, bosses):
    """Where each boss is: [Spot or None] in the order given (bosses: [name]).
    A boss in several routes (Maraudon's sides, Dire Maul North's two runs) goes to
    the route that holds the most of the guide's bosses. Returns (spots, graphs)."""
    graphs = [RouteGraph(r) for r in routes]
    found = [find(routes, n) for n in bosses]
    holds = [sum(1 for f in found if any(ri == i for ri, _, _ in f)) for i in range(len(routes))]
    spots = []
    for f in found:
        if not f:
            spots.append(None)
            continue
        ri, fi, st = max(f, key=lambda t: (holds[t[0]], -t[0]))
        node, off = graphs[ri].locate(fi, st[2], st[3])
        spots.append(Spot(ri, fi, st[1], st[2], st[3], st[0], node, off))
    return spots, graphs


def leg(routes, graphs, a, b):
    """The way from spot a to spot b: dict(kind, changes, bend).

    kind: "same floor" (bend: the drawn way's main bend, or None), "floors" (changes:
    [(from floor index, (x, y) where you leave it or None, to floor index)]: the spot is
    known when the drawn paths join there), "wing" (b is in another route; to_route
    names it) or "unknown" (a boss has no spot in the floor data)."""
    if a is None or b is None:
        return dict(kind="unknown", changes=[], bend=None)
    if a.route != b.route:
        return dict(kind="wing", changes=[], bend=None, to_route=routes[b.route].name)
    g = graphs[a.route]
    if a.floor == b.floor:
        return dict(kind="same floor", changes=[], bend=g.bend(a.node, b.node))
    w = g.way(a.node, b.node)
    if w:
        return dict(kind="floors", changes=w, bend=None)
    return dict(kind="floors", changes=[(a.floor, None, b.floor)], bend=None)
