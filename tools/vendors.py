"""Shopping stops: mark route steps at towns with a food, water, ammo or reagent vendor.

What each vendor sells comes from QuestieDB's item data (each item lists the
NPCs that sell it). Friendly vendors standing close together make a town. The
first step of each visit to a town gets `vendor = { food = true, ... }` with what
the town sells. A visit lasts until the route has been out of the town for more
than a few steps, so a quick trip to a nearby objective and back isn't a new one.
"""
import math

# The everyday drinks and foods sold across Azeroth (all levels).
WATER = {159, 1179, 1205, 1708, 1645, 8766}
FOOD = {117, 2287, 3770, 3771, 4599, 8952,                    # meat
        4540, 4541, 4542, 4544, 4601, 8950,                    # bread
        414, 422, 1707, 2070, 3927, 8932,                      # cheese
        4536, 4537, 4538, 4539, 4602, 8953,                    # fruit
        4604, 4605, 4606, 4607, 4608, 8948,                    # mushrooms
        787, 4592, 4593, 4594, 8957, 21552}                    # fish
# Class spell reagents (mage, priest, paladin, druid, shaman, warlock).
REAGENTS = {17020, 17031, 17032, 17021, 17026, 17034, 17035, 17036, 17037, 17038,
            17028, 17029, 17033, 21177, 17030, 5565, 16583}
KINDS = ("food", "water", "ammo", "reagents")
NPC_VENDOR = 4      # npcFlags bit: sells things
NEAR = 4.0          # map units: a vendor this close to a step is "in town"
TOWN = 8.0          # vendors this close together are the same town
SAME_VISIT = 8      # back in the same town within this many steps: still the same visit


def vendor_kinds(db):
    """{npcId: set of kinds} for every NPC that sells food, water, ammo or reagents."""
    out = {}
    for iid, item in db.items.items():
        sellers = item.get("vendors") or []
        if not sellers:
            continue
        if iid in WATER:
            kind = "water"
        elif iid in FOOD:
            kind = "food"
        elif item.get("class") == 6 and item.get("subClass") in (2, 3):
            kind = "ammo"
        elif iid in REAGENTS:
            kind = "reagents"
        else:
            continue
        for nid in sellers:
            out.setdefault(nid, set()).add(kind)
    return out


class VendorIndex:
    """Vendors grouped into towns: vendors within TOWN map units of each other
    (chained) are one town, and a step within NEAR of any of them is in it."""

    def __init__(self, db, faction):
        self.db = db
        spots = {}                  # area -> [(x, y, kinds)]
        for nid, kinds in vendor_kinds(db).items():
            npc = db.npcs.get(nid)
            if not npc or not (npc.get("npcFlags") or 0) & NPC_VENDOR or not db.friendly("npc", nid, faction):
                continue
            for area, pts in db.spawns("npc", nid).items():
                for p in pts:
                    spots.setdefault(area, []).append((p[0], p[1], kinds))
        self.towns = {}             # area -> [(points, kinds)]
        for area, pts in spots.items():
            left = list(pts)
            while left:
                group = [left.pop()]
                grew = True
                while grew:
                    grew = False
                    for p in list(left):
                        if any(math.hypot(p[0] - q[0], p[1] - q[1]) <= TOWN for q in group):
                            group.append(p)
                            left.remove(p)
                            grew = True
                self.towns.setdefault(area, []).append(
                    ([(x, y) for x, y, _ in group], set().union(*(k for _, _, k in group))))

    def town_at(self, step):
        """(area, town index, kinds) for the town a step is in, or None."""
        area = self.db.map_to_area.get(step.get("zoneMapId"))
        if area is None or step.get("x") is None:
            return None
        best = None
        for i, (pts, kinds) in enumerate(self.towns.get(area, [])):
            d = min(math.hypot(x - step["x"], y - step["y"]) for x, y in pts)
            if d <= NEAR and (best is None or d < best[0]):
                best = (d, (area, i, kinds))
        return best and best[1]


def tag_vendors(index, steps):
    """Add `vendor` to the first step of each town visit that passes a vendor.
    Steps that only one route choice (or one reputation) follows are tracked
    separately, so each option gets its own shopping stops."""
    seen = {}                        # (choice, rep faction) -> {town: index of the last step in it}
    tagged = 0
    for i, s in enumerate(steps):
        if s.get("action") == "TRAVEL" and (s.get("radius") or 0) >= 60:
            continue                 # "head to the next zone": the spot is only roughly where you arrive
        key = (s.get("choice"), (s.get("rep") or {}).get("factionId"))
        town = index.town_at(s)
        if not town:
            continue
        last = seen.setdefault(key, {})
        where = town[:2]
        # A short trip out of town and back (a few steps) is the same visit.
        if where not in last or i - last[where] > SAME_VISIT:
            s["vendor"] = {k: True for k in KINDS if k in town[2]}
            tagged += 1
        last[where] = i
    return tagged
