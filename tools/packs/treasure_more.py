"""Treasure and rare hunter pack, 4.5 additions (1.3.0).

- Chest routes (#P24): for each zone, a loop through every spot QuestieDB
  knows a world chest can spawn (Battered, Solid and the large chests,
  outside dungeons), ordered into a short closed loop. Repeatable, so the
  engine walks it again from the first spot. How often chests come back
  isn't in the data, so the notes don't say.

Built by tools/packs/treasure.py.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C  # noqa: E402
import packlib as pl  # noqa: E402

PACK = {"id": "treasure"}
CHESTS = {"Battered Chest", "Solid Chest", "Large Battered Chest", "Large Iron Bound Chest", "Large Solid Chest",
          "Large Mithril Bound Chest"}
MIN_SPOTS = 6
MERGE = 1.0     # spots closer than this (map units) are one stop


def chest_spots(db):
    """{uiMap: [((x, y), {chest names})]} outside dungeons and raids."""
    from routes import ZONE_NAMES
    out = {}
    for oid, o in db.objects.items():
        name = o.get("name") or ""
        sp = o.get("spawns")
        if name not in CHESTS or not isinstance(sp, dict):
            continue
        for area, pts in sp.items():
            if area in db.dungeon_area:
                continue
            m = db.area_to_map.get(area)
            if m not in ZONE_NAMES:
                continue
            spots = out.setdefault(m, [])
            for x, y in pts:
                if not (0 <= x <= 100 and 0 <= y <= 100):
                    continue
                near = next((s for s in spots if C.d2(s[0], (x, y)) < MERGE * MERGE), None)
                if near:
                    near[1].add(name)
                else:
                    spots.append(((x, y), {name}))
    return out


def chest_files(db, report):
    from routes import ZONE_NAMES, continent
    import explorer as X
    spots = chest_spots(db)
    guides = []
    zones = sorted((m for m in spots if len(spots[m]) >= MIN_SPOTS),
                   key=lambda m: (continent(m), X.LEVELS.get(m, 99), m))
    for m in zones:
        zname = ZONE_NAMES[m]
        order = C.tour([(p, [names]) for p, names in spots[m]])
        steps = []
        for i, (p, (names,)) in enumerate(order, 1):
            kinds = " or ".join(sorted(names))
            steps.append({"action": "TRAVEL", "zoneMapId": m, "x": round(p[0], 1), "y": round(p[1], 1), "radius": 15,
                          "note": f"Chest spot {i} of {len(order)}: a {kinds} can spawn here. No chest? Move on to "
                                  f"the next spot."})
        first = steps[0]
        steps.insert(0, {"action": "TRAVEL", "zoneMapId": m, "x": first["x"], "y": first["y"], "radius": 60,
                         "optional": True,
                         "note": f"Chest route: {zname}. A loop through all {len(order)} spots where a chest can "
                                 f"spawn, back to the start. When you finish, it starts again from the first spot."})
        lvl = X.LEVELS.get(m, 1)
        title = zname[0].upper() + zname[1:]
        g = {"id": f"chests_{m}", "title": f"Chest route: {title}", "category": "Chest routes",
             "pack": PACK["id"], "faction": "Both", "minLevel": max(1, lvl), "maxLevel": 60,
             "repeatable": True, "protected": True}
        guides.append((g, steps))
        report.append(f"Chest route {zname}: {len(order)} spots")
    return [("Chests.lua", guides)]
