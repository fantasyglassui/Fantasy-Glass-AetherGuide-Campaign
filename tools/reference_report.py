"""Reference data report: where the sources the routes stand on disagree, what's
missing, how complete the data is, what changed between versions and which
guides a change touches. The repo side of the engine's /ag studio data screens
(AetherGuide 8.0 phase 24, DataSources.lua and DataIntel.lua).

Usage (from the repo root):
    python3 tools/reference_report.py conflicts [--questiedb PATH]
    python3 tools/reference_report.py missing [--questiedb PATH]
    python3 tools/reference_report.py coverage [--questiedb PATH]
    python3 tools/reference_report.py snapshot OUT.json [--questiedb PATH]
    python3 tools/reference_report.py compare OLD.json [--questiedb PATH]
    python3 tools/reference_report.py affected quest|object|item|zone ID
    python3 tools/reference_report.py corrections PASTE.txt
Add --json for machine-readable output, --limit N to cut long lists.

Sources, as the engine weighs them:
  routes        the route files of every family (tools/layout.py), trust 0.9
  att           tools/data/att_world.json quest giver points (corrections.json applied), 0.6
  new_zones     tools/data/new_zones.json quest giver points (corrections.json applied), 0.6
  questiedb     with --questiedb: the giver's and the ender's spawn when the NPC
                stands in one spot (at most three spawns within a map unit), 0.6
Spots more than 1.0 map unit apart disagree (the engine's DataLayer SAME rule).
Each side's routes are compared among themselves: a quest both sides share can
be given by a different NPC to each (class quests).

`corrections` reads what players paste from /ag studio data export ("AGFIX 1"
lines) and lists them as candidates; nothing is applied. A giver move still
goes through tools/data/corrections.json and QuestieDB, as tools/README.md says.
"""
import argparse
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "tools" / "data"
TOL = 1.0
TRUST = {"routes": 0.9, "att": 0.6, "new_zones": 0.6, "questiedb": 0.6}
SNAPSHOT_FORMAT = 1


def side_of(guide):
    f = guide.get("faction")
    return "A" if f == "Alliance" else ("H" if f == "Horde" else "B")


def near(a, b, tol=TOL):
    return a[0] == b[0] and abs(a[1] - b[1]) <= tol and abs(a[2] - b[2]) <= tol


def spot(s):
    m, x, y = s.get("zoneMapId"), s.get("x"), s.get("y")
    if m is None or x is None or y is None:
        return None
    return (int(m), float(x), float(y))


# -- routes ---------------------------------------------------------------
def index_routes(guides):
    """guides: [guide dicts with id, faction, steps]. Returns { "quests": {qid: {
    accept: [(spot, side, guide, idx)], turnin: [...], noSpot: {"ACCEPT","TURNIN"},
    uses, zone}}, "objects": {id: {...}}, "items": {...}, "zones": {map: set(qids)} }."""
    ix = {"quests": {}, "objects": {}, "items": {}, "zones": {}}
    for g in guides:
        side = side_of(g)
        for i, s in enumerate(g["steps"], 1):
            sp = spot(s)
            qid = s.get("questId")
            zone = int(s["zoneMapId"]) if s.get("zoneMapId") is not None else None
            if zone is not None:
                ix["zones"].setdefault(zone, set())
            if qid:
                q = ix["quests"].setdefault(int(qid), {"accept": [], "turnin": [], "noSpot": set(), "uses": 0, "zone": None})
                q["uses"] += 1
                if q["zone"] is None:
                    q["zone"] = zone
                if zone is not None:
                    ix["zones"][zone].add(int(qid))
                a = s.get("action")
                if a in ("ACCEPT", "TURNIN"):
                    key = "accept" if a == "ACCEPT" else "turnin"
                    if sp:
                        q[key].append((sp, side, g["id"], i))
                    else:
                        q["noSpot"].add(a)
            for kind, field in (("objects", "object"), ("items", "item"), ("items", "itemId")):
                eid = s.get(field)
                if eid:
                    e = ix[kind].setdefault(int(eid), {"uses": 0, "quests": set(), "name": None})
                    e["uses"] += 1
                    e["name"] = e["name"] or s.get("objectName") or s.get("itemName")
                    if qid:
                        e["quests"].add(int(qid))
    return ix


def top_spot(entries):
    """The spot most steps use: (spot, count)."""
    counts = {}
    for sp, *_ in entries:
        key = (sp[0], round(sp[1], 1), round(sp[2], 1))
        counts[key] = counts.get(key, 0) + 1
    if not counts:
        return None, 0
    best = max(counts.items(), key=lambda kv: (kv[1], -kv[0][0], -kv[0][1], -kv[0][2]))
    return best


def route_spread(entries, tol=TOL):
    """Steps of one side that put the quest somewhere else than that side's most
    used spot: [(spot, side, guide, idx), ...] including the top ones, or []."""
    out = []
    by_side = {}
    for e in entries:
        by_side.setdefault(e[1], []).append(e)
    for side, lst in sorted(by_side.items()):
        top, _ = top_spot(lst)
        far = [e for e in lst if not near(e[0], top, tol)]
        if far:
            out.append(next(e for e in lst if near(e[0], top, 0.05)))
            seen = set()
            for e in far:
                key = (e[0][0], round(e[0][1], 1), round(e[0][2], 1))
                if key not in seen:
                    seen.add(key)
                    out.append(e)
    return out


# -- other sources --------------------------------------------------------
def unique_spot(spots, tol=TOL):
    """One spot for an NPC that stands in one place: at most three spawns, all close."""
    if not spots or len(spots) > 3:
        return None
    a = spots[0]
    return a if all(near(a, b, tol) for b in spots[1:]) else None


def reference(att=None, new_zones=None, db=None):
    """{qid: {"names": {src: name}, "start": {src: [spots]}, "end": {src: [spots]}}}."""
    ref = {}

    def put(qid, src, name=None, start=None, end=None):
        r = ref.setdefault(int(qid), {"names": {}, "start": {}, "end": {}})
        if name:
            r["names"][src] = name
        if start:
            r["start"].setdefault(src, []).extend(start)
        if end:
            r["end"].setdefault(src, []).extend(end)

    for q in (att or {}).get("quests", {}).values():
        put(q["id"], "att", q.get("name"), [tuple(p) for p in q.get("points") or []])
    for z in (new_zones or {}).get("zones", {}).values():
        for q in z.get("quests", []):
            put(q["id"], "new_zones", q.get("name"), [tuple(p) for p in q.get("points") or []])
    if db is not None:
        for qid in list(db.quests):
            rec = db.quests[qid]
            starts, ends = [], []
            for kind, eid in db.starters(qid):
                if kind == "npc":
                    s = unique_spot(npc_spots(db, eid))
                    if s:
                        starts.append(s)
            for kind, eid in db.enders(qid):
                if kind == "npc":
                    s = unique_spot(npc_spots(db, eid))
                    if s:
                        ends.append(s)
            put(qid, "questiedb", rec.get("name"), starts, ends)
    return ref


def npc_spots(db, eid):
    out = []
    for area, pts in (db.spawns("npc", eid) or {}).items():
        m = db.area_to_map.get(area)
        for p in pts or []:
            if m and p and p[0] is not None and p[0] >= 0:
                out.append((m, float(p[0]), float(p[1])))
    return out


# -- reports --------------------------------------------------------------
def conflicts(ix, ref, tol=TOL):
    """[{quest, name, uses, field: pickup|handin, routes: [...], sources: {src: [spots]}}]."""
    out = []
    for qid, q in ix["quests"].items():
        r = ref.get(qid, {"names": {}, "start": {}, "end": {}})
        for field, key, rkey in (("pickup", "accept", "start"), ("handin", "turnin", "end")):
            spread = route_spread(q[key], tol)
            disagree = {}
            if q[key]:
                top, _ = top_spot(q[key])
                for src, spots in sorted(r[rkey].items()):
                    # A source that only knows other maps doesn't disagree about this one.
                    same_map = [s for s in spots if s[0] == top[0]]
                    if same_map and not any(near(top, s, tol) for s in same_map):
                        disagree[src] = same_map
            if spread or disagree:
                out.append({"quest": qid, "name": name_of(r), "uses": q["uses"], "field": field,
                            "routes": [{"spot": list(e[0]), "side": e[1], "guide": e[2], "step": e[3]} for e in spread]
                            or [{"spot": list(top_spot(q[key])[0])}],
                            "sources": {k: [list(s) for s in v] for k, v in disagree.items()}})
    out.sort(key=lambda c: (-c["uses"], c["quest"], c["field"]))
    return out


def name_of(r):
    for src in ("questiedb", "att", "new_zones"):
        if r["names"].get(src):
            return r["names"][src]
    return None


def missing(ix, ref):
    """[{quest, uses, why: [...]}]: no name in any source, or a pickup or hand-in
    step without a spot that no source can place."""
    out = []
    for qid, q in ix["quests"].items():
        r = ref.get(qid, {"names": {}, "start": {}, "end": {}})
        why = []
        if not name_of(r):
            why.append("noName")
        if "ACCEPT" in q["noSpot"] and not q["accept"] and not any(r["start"].values()):
            why.append("noPickup")
        if "TURNIN" in q["noSpot"] and not q["turnin"] and not any(r["end"].values()):
            why.append("noHandIn")
        if why:
            out.append({"quest": qid, "uses": q["uses"], "why": why})
    out.sort(key=lambda m: (-m["uses"], m["quest"]))
    return out


def coverage(ix, ref, tol=TOL):
    """{"zones": [{map, quests, placed, confirmed}], "kinds": {...}}. placed: a spot
    from any source; confirmed: the routes' pickup agrees with another source."""
    zones = {}
    totals = {"quests": 0, "named": 0, "placed": 0, "confirmed": 0}
    for qid, q in ix["quests"].items():
        r = ref.get(qid, {"names": {}, "start": {}, "end": {}})
        placed = bool(q["accept"] or q["turnin"] or any(r["start"].values()) or any(r["end"].values()))
        top, _ = top_spot(q["accept"])
        confirmed = bool(top) and any(near(top, s, tol) for spots in r["start"].values() for s in spots)
        totals["quests"] += 1
        totals["named"] += 1 if name_of(r) else 0
        totals["placed"] += 1 if placed else 0
        totals["confirmed"] += 1 if confirmed else 0
        if q["zone"] is not None:
            z = zones.setdefault(q["zone"], {"map": q["zone"], "quests": 0, "placed": 0, "confirmed": 0})
            z["quests"] += 1
            z["placed"] += 1 if placed else 0
            z["confirmed"] += 1 if confirmed else 0
    kinds = {"quest": totals,
             "object": {"total": len(ix["objects"]), "named": sum(1 for o in ix["objects"].values() if o["name"])},
             "item": {"total": len(ix["items"]), "named": sum(1 for o in ix["items"].values() if o["name"])}}
    return {"zones": sorted(zones.values(), key=lambda z: z["map"]), "kinds": kinds}


def snapshot(ix, ref, version="?"):
    """The reference fields of every quest the routes use, for compare()."""
    quests = {}
    for qid, q in sorted(ix["quests"].items()):
        a, _ = top_spot(q["accept"])
        t, _ = top_spot(q["turnin"])
        quests[str(qid)] = {"name": name_of(ref.get(qid, {"names": {}})) if qid in ref else None,
                            "pickup": list(a) if a else None, "handin": list(t) if t else None}
    return {"format": SNAPSHOT_FORMAT, "version": version, "quests": quests}


def compare(old, new):
    """[{quest, field, old, new}] for quests both snapshots have."""
    out = []
    for qid, b in new["quests"].items():
        a = old.get("quests", {}).get(qid)
        if a is None:
            continue
        for field in ("name", "pickup", "handin"):
            if a.get(field) != b.get(field):
                out.append({"quest": int(qid), "field": field, "old": a.get(field), "new": b.get(field)})
    out.sort(key=lambda c: (c["quest"], c["field"]))
    return out


def affected(guides, kind, eid):
    """[{guide, steps: [n, ...]}] for the guides whose steps use the entity."""
    field = {"quest": ("questId",), "object": ("object",), "item": ("item", "itemId"), "zone": ("zoneMapId",)}[kind]
    out = []
    for g in guides:
        steps = [i for i, s in enumerate(g["steps"], 1) if any(s.get(f) is not None and int(s.get(f)) == int(eid) for f in field)]
        if steps:
            out.append({"guide": g["id"], "steps": steps})
    out.sort(key=lambda a: (-len(a["steps"]), a["guide"]))
    return out


def parse_corrections(text):
    """'AGFIX 1 | kind id | field | key value | ...' lines -> [{kind, id, field, ...}]."""
    out = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.strip().split(" | ")]
        if len(parts) < 3 or parts[0] != "AGFIX 1":
            continue
        head = parts[1].split(" ", 1)
        if len(head) != 2:
            continue
        rec = {"kind": head[0], "id": head[1], "field": parts[2]}
        for p in parts[3:]:
            k, _, v = p.partition(" ")
            if k and v and k not in rec:
                rec[k] = v
        for k in ("data", "seen", "stood"):
            if k in rec:
                rec[k + "Spot"] = parse_spot(rec[k])
        out.append(rec)
    return out


def parse_spot(text):
    """'1436 56.3, 47.5 ...' -> (1436, 56.3, 47.5) or None."""
    try:
        m, rest = text.split(" ", 1)
        x, y = rest.split(",", 1)
        return int(m), float(x), float(y.split()[0])
    except (ValueError, IndexError):
        return None


# -- loading --------------------------------------------------------------
def load_all(questiedb=None):
    import corrections
    import layout
    import verify
    guides = []
    for path in layout.files():
        if path.exists():
            guides.extend(verify.load_guides(path))
    att = corrections.load_att_world(DATA / "att_world.json") if (DATA / "att_world.json").exists() else None
    nz = corrections.load_new_zones(DATA / "new_zones.json") if (DATA / "new_zones.json").exists() else None
    db = None
    if questiedb:
        import questdata
        db = questdata.load(questiedb)
    return guides, reference(att, nz, db), layout.version()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("report", choices=["conflicts", "missing", "coverage", "snapshot", "compare", "affected", "corrections"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--questiedb")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)

    if a.report == "corrections":
        if not a.args:
            ap.error("corrections needs the pasted file")
        rows = parse_corrections(pathlib.Path(a.args[0]).read_text())
        if a.json:
            print(json.dumps(rows, indent=1))
        else:
            for r in rows:
                print(f"{r['kind']} {r['id']} {r['field']}: " + ", ".join(f"{k} {v}" for k, v in r.items()
                                                                       if k not in ("kind", "id", "field")))
            print(f"{len(rows)} corrections (candidates only: check them against QuestieDB before tools/data/corrections.json)")
        return 0

    guides, ref, version = load_all(a.questiedb)
    ix = index_routes(guides)

    def cut(rows):
        return rows[:a.limit] if a.limit else rows

    if a.report == "conflicts":
        rows = conflicts(ix, ref)
        if a.json:
            print(json.dumps(cut(rows), indent=1))
        else:
            for c in cut(rows):
                print(f"quest {c['quest']} {c['name'] or '?'} ({c['uses']} steps) {c['field']}:")
                for r in c["routes"]:
                    print(f"   routes {r.get('guide', '')} {r['spot']}")
                for src, spots in c["sources"].items():
                    print(f"   {src} {spots}")
            print(f"{len(rows)} conflicts")
    elif a.report == "missing":
        rows = missing(ix, ref)
        if a.json:
            print(json.dumps(cut(rows), indent=1))
        else:
            for m in cut(rows):
                print(f"quest {m['quest']} ({m['uses']} steps): {', '.join(m['why'])}")
            print(f"{len(rows)} quests need looking into")
    elif a.report == "coverage":
        cov = coverage(ix, ref)
        if a.json:
            print(json.dumps(cov, indent=1))
        else:
            k = cov["kinds"]["quest"]
            print(f"quests {k['quests']}: named {k['named']}, placed {k['placed']}, confirmed by a second source {k['confirmed']}")
            for z in cov["zones"]:
                pct = 100 * z["confirmed"] // max(1, z["quests"])
                print(f"   map {z['map']}: {z['quests']} quests, {z['placed']} placed, {z['confirmed']} confirmed ({pct}%)")
            for kind in ("object", "item"):
                print(f"{kind}s {cov['kinds'][kind]['total']}: named {cov['kinds'][kind]['named']}")
    elif a.report == "snapshot":
        if not a.args:
            ap.error("snapshot needs an output file")
        snap = snapshot(ix, ref, version)
        pathlib.Path(a.args[0]).write_text(json.dumps(snap, indent=0, sort_keys=True) + "\n")
        print(f"{len(snap['quests'])} quests written to {a.args[0]} (version {version})")
    elif a.report == "compare":
        if not a.args:
            ap.error("compare needs an older snapshot")
        old = json.loads(pathlib.Path(a.args[0]).read_text())
        rows = compare(old, snapshot(ix, ref, version))
        touched = {}
        for c in rows:
            for g in affected(guides, "quest", c["quest"]):
                touched.setdefault(g["guide"], set()).update(g["steps"])
        if a.json:
            print(json.dumps({"changes": cut(rows), "guides": {g: sorted(s) for g, s in touched.items()}}, indent=1))
        else:
            for c in cut(rows):
                print(f"quest {c['quest']} {c['field']}: {c['old']} -> {c['new']}")
            print(f"{len(rows)} changes since {old.get('version', '?')}, in {len(touched)} guides:")
            for g, steps in sorted(touched.items(), key=lambda kv: (-len(kv[1]), kv[0])):
                print(f"   {g}: {len(steps)} steps")
    elif a.report == "affected":
        if len(a.args) != 2 or a.args[0] not in ("quest", "object", "item", "zone"):
            ap.error("affected needs quest|object|item|zone and an id")
        rows = affected(guides, a.args[0], a.args[1])
        if a.json:
            print(json.dumps(rows, indent=1))
        else:
            for r in rows:
                print(f"{r['guide']}: steps {', '.join(map(str, r['steps'][:20]))}{' ...' if len(r['steps']) > 20 else ''}")
            print(f"{len(rows)} guides")
    return 0


if __name__ == "__main__":
    sys.exit(main())
