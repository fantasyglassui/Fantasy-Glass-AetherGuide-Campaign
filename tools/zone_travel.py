"""How much a route travels between zones.

For each route family file (tools/layout.py ROUTE_FAMILIES), follows every
guide's default path (the first option of each route choice, no reputation
sections, steps every class and race follows) and counts:

- zone changes: consecutive steps on different maps;
- hops: map-to-map borders crossed on foot or by boat for those changes, the
  shortest way through ZONE_LINKS (a change right after a "Fly to" step or onto a
  hearthstone step costs no hops);
- flights ("Fly to" steps) and hearthstones used;
- minutes: hops x 6 (estimate.py's ZONE_CHANGE), 3.3 per flight, 0.5 per hearth.

Prints a table per file and guide, and writes tools/audit/ZONE_TRAVEL.md.

Usage: python3 tools/zone_travel.py [--files PATH ...] [--out tools/audit/ZONE_TRAVEL.md]
"""
import argparse
import collections
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "packs"))
import layout  # noqa: E402

ROOT = HERE.parent
HOP_MINUTES = 6.0
FLIGHT_MINUTES = 3.3
HEARTH_MINUTES = 0.5

# Which maps (uiMapId) you can walk, ride or sail between directly: zone borders,
# the Deeprun Tram, boats and zeppelins, and Forever's new zones' ways in.
ZONE_LINKS = [
    # Eastern Kingdoms
    (1453, 1429), (1453, 1455), (1429, 1436), (1429, 1431), (1429, 1433), (1436, 1431), (1431, 1433),
    (1431, 1430), (1431, 1434), (1430, 1435), (1435, 1419), (1433, 1428), (1433, 2548), (1428, 1427),
    (1427, 1418), (1427, 1432), (1418, 1432), (1432, 1426), (1426, 1455), (1432, 1437), (1437, 1417),
    (1417, 1424), (1417, 1425), (1417, 1416), (1424, 1416), (1424, 1421), (1424, 1425), (1416, 1421),
    (1416, 1422), (1421, 1420), (1420, 1458), (1420, 1422), (1422, 1423),
    # Kalimdor
    (1411, 1454), (1411, 1413), (1413, 1412), (1412, 1456), (1413, 1440), (1413, 1442), (1413, 1445),
    (1413, 1441), (1442, 1440), (1442, 1443), (1440, 1439), (1440, 1448), (1440, 1447), (1439, 1438),
    (1438, 1457), (1443, 1444), (1443, 2652), (1444, 1441), (1441, 1446), (1446, 1449), (1449, 1451),
    (1448, 1452), (1448, 1450), (1452, 1450), (1452, 2482),
    # Boats and zeppelins
    (1437, 1439), (1437, 1445), (1434, 1413), (1420, 1411), (1434, 1411), (1420, 1434), (1446, 2548),
]
GRAPH = collections.defaultdict(set)
for _a, _b in ZONE_LINKS:
    GRAPH[_a].add(_b)
    GRAPH[_b].add(_a)
_HOPS = {}
UNKNOWN = set()


def hops(a, b):
    """Borders crossed going from map a to map b (1 when either map isn't in ZONE_LINKS)."""
    if a == b:
        return 0
    key = (a, b) if a < b else (b, a)
    if key in _HOPS:
        return _HOPS[key]
    if a not in GRAPH or b not in GRAPH:
        UNKNOWN.update(m for m in (a, b) if m not in GRAPH)
        _HOPS[key] = 1
        return 1
    seen, frontier, n = {a}, [a], 0
    while frontier:
        n += 1
        nxt = []
        for m in frontier:
            for o in GRAPH[m]:
                if o == b:
                    _HOPS[key] = n
                    return n
                if o not in seen:
                    seen.add(o)
                    nxt.append(o)
        frontier = nxt
    _HOPS[key] = 1
    return 1


def is_flight(s):
    return s.get("action") == "FLY" and (s.get("note") or "").startswith("Fly to ")


def is_hearth(s):
    return s.get("action") == "HEARTH" and s.get("hearth") != "SET" and (s.get("note") or "").startswith("Use your")


def default_steps(g):
    """The guide's default path: every class and race, default route choices, no reputation sections."""
    defaults = {c["options"][0]["id"] for c in g.get("choices") or [] if c.get("options")}
    return [s for s in g["steps"]
            if not s.get("rep") and s.get("choice") in (None, *defaults)
            and not s.get("class") and not s.get("race") and s.get("zoneMapId")]


class Tally:
    def __init__(self):
        self.changes = self.hops = self.flights = self.hearths = 0

    def minutes(self):
        return self.hops * HOP_MINUTES + self.flights * FLIGHT_MINUTES + self.hearths * HEARTH_MINUTES

    def add(self, o):
        self.changes += o.changes
        self.hops += o.hops
        self.flights += o.flights
        self.hearths += o.hearths


def travel(steps, prev=None):
    """Tally the zone travel along steps (already filtered to one path). prev: the
    step before the first one (the end of the previous guide), or None."""
    t = Tally()
    for s in steps:
        if is_flight(s):
            t.flights += 1
        if is_hearth(s):
            t.hearths += 1
        if prev is not None and s["zoneMapId"] != prev["zoneMapId"]:
            t.changes += 1
            if not (is_flight(prev) or is_hearth(s)):
                t.hops += hops(prev["zoneMapId"], s["zoneMapId"])
        prev = s
    return t


def chain(guides):
    """Guides in play order: from the first nobody points to along nextGuideId, then
    any left over (branches) in file order."""
    by_id = {g["id"]: g for g in guides}
    pointed = {g.get("nextGuideId") for g in guides}
    order, seen = [], set()
    g = next((g for g in guides if g["id"] not in pointed), guides[0] if guides else None)
    while g and g["id"] not in seen:
        seen.add(g["id"])
        order.append(g)
        g = by_id.get(g.get("nextGuideId"))
    return order, [g for g in guides if g["id"] not in seen]


def measure(path):
    """[(guide id, Tally)] for one route file, in play order, branches last."""
    import verify
    guides = verify.load_guides(path)
    order, branches = chain(guides)
    out, last = [], None
    for g in order:
        st = default_steps(g)
        out.append((g["id"], travel(st, last)))
        last = st[-1] if st else last
    for g in branches:
        out.append((g["id"] + " (branch)", travel(default_steps(g))))
    return out


def table(results):
    lines = ["| File | Guide | Zone changes | Hops | Flights | Hearths | Minutes |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for name, rows in results.items():
        total = Tally()
        for gid, t in rows:
            total.add(t)
            lines.append(f"| {name} | {gid} | {t.changes} | {t.hops} | {t.flights} | {t.hearths} | {t.minutes():.0f} |")
        lines.append(f"| **{name}** | **all** | **{total.changes}** | **{total.hops}** | **{total.flights}** | "
                     f"**{total.hearths}** | **{total.minutes():.0f}** |")
    return lines


def summary(results):
    lines = ["| File | Zone changes | Hops | Flights | Hearths | Minutes |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for name, rows in results.items():
        total = Tally()
        for _, t in rows:
            total.add(t)
        lines.append(f"| {name} | {total.changes} | {total.hops} | {total.flights} | {total.hearths} | "
                     f"{total.minutes():.0f} |")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--files", nargs="*", help="route files (default: every route family file)")
    ap.add_argument("--out", default=str(HERE / "audit" / "ZONE_TRAVEL.md"))
    args = ap.parse_args(argv)
    files = [pathlib.Path(f).resolve() for f in args.files] if args.files else layout.files(layout.ROUTE_FAMILIES)
    results = {}
    for path in files:
        name = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name
        results[name] = measure(path)
    head = summary(results)
    print("\n".join(head))
    doc = ["# Zone travel", "",
           "Along each guide's default path (first route choice, no reputation sections, steps every class "
           "and race follows), from `python3 tools/zone_travel.py`. Hops are borders crossed on foot or by "
           "boat (`ZONE_LINKS`); a change right after a flight or onto a hearthstone costs none. Minutes: "
           f"{HOP_MINUTES:g} a hop, {FLIGHT_MINUTES:g} a flight, {HEARTH_MINUTES:g} a hearthstone.", "",
           "## Totals", ""] + head + ["", "## Per guide", ""] + table(results)
    if UNKNOWN:
        doc += ["", f"Maps not in ZONE_LINKS (counted as one hop): {', '.join(map(str, sorted(UNKNOWN)))}"]
        print(f"maps not in ZONE_LINKS: {sorted(UNKNOWN)}")
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(doc) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
