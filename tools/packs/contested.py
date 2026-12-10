"""What the PvP realm and quiet routes know about where the other faction levels,
all from QuestieDB (no player counts, no times of day: the route data has none).

- Zones.quests: quests a faction can take in a zone at a level window (given there,
  or filed under the zone), not counting class, profession or repeatable quests.
  Quests from NPCs friendly to both factions, objects or items count only where that
  faction has a flight master or innkeeper of its own in the zone (a base there):
  otherwise its players rarely come (Horde can take Westfall's Captain Grayson
  quests, but have no base in Westfall). The other faction's count at your levels is
  how likely you are to meet its players there.
- pick_option: for a route choice, the option whose zones have the fewest of the
  other faction's quests for each of your own; swap_choice makes it the default.
- enemy_towns: the other faction's flight masters and innkeepers (their towns, whose
  guards attack you), leaving out neutral towns (an innkeeper both factions use nearby).
"""
import copy
import math

import routes as rt
from routes import gen, qd

# Levels either side of a part's range that still count as "your levels".
LEVEL_SLACK = 2
# Switch a route choice only when another option has at least this many fewer of the
# other faction's quests for each of yours (e.g. 1.11 -> 0.92).
SWITCH_MARGIN = 0.15
# A route that takes this many hours more than the campaign (tools/packs/estimate.py)
# says so on its first step, and why (slower_note).
SLOWER_HOURS = 3.0
# How the note names a switched route choice's zones.
CHOICE_PLACES = {"eastern": "the eastern zones"}
# A zone is contested when the other faction has at least this many quests there at your levels.
CONTESTED_MIN = 5
# Map units around an enemy flight master or innkeeper that count as its town.
TOWN_RADIUS = 6.0
NPC_FLIGHTMASTER, NPC_INNKEEPER = 8, 128


def other(faction):
    return "Horde" if faction == "Alliance" else "Alliance"


def side(faction):
    return "A" if faction == "Alliance" else "H"


class Zones:
    """Quest counts per (faction, zone, level window), cached."""

    def __init__(self, db):
        self.db = db
        self._givers = {}
        self._cache = {}
        self._bases = {}

    def bases(self, faction):
        """Zones where the faction has a flight master or innkeeper friendly to it alone."""
        if faction not in self._bases:
            out = set()
            for n in self.db.npcs.values():
                if (n.get("friendlyToFaction") or "") == side(faction) and \
                        (n.get("npcFlags") or 0) & (NPC_FLIGHTMASTER | NPC_INNKEEPER):
                    out |= set(qd.area_dict(n.get("spawns")))
            self._bases[faction] = out
        return self._bases[faction]

    def giver_areas(self, faction, qid):
        """(zones where an NPC friendly to the faction alone gives the quest, zones where
        anyone else does: an NPC friendly to both, an object)."""
        key = (faction, qid)
        if key not in self._givers:
            own, shared = set(), set()
            for k, e in self.db.starters(qid):
                if k == "item":
                    continue
                f = (self.db.npcs.get(e) or {}).get("friendlyToFaction") or "" if k == "npc" else "AH"
                if f == side(faction):
                    own |= set(self.db.spawns(k, e))
                elif side(faction) in f:
                    shared |= set(self.db.spawns(k, e))
            self._givers[key] = (own, shared)
        return self._givers[key]

    def quests(self, faction, area, lo, hi, need_base=True):
        """Quests the faction can take in the zone at these levels. need_base=False counts
        quests from shared givers wherever they are (your own count: you're there anyway)."""
        key = (faction, area, lo, hi, need_base)
        if key in self._cache:
            return self._cache[key]
        n = 0
        for qid, q in self.db.quests.items():
            if not self.db.faction_ok(qid, faction):
                continue
            if q["requiredClasses"] or q["requiredSkill"] or (q["specialFlags"] or 0) & 1:
                continue
            lvl = q["questLevel"] or 0
            if not lo - LEVEL_SLACK <= lvl <= hi + LEVEL_SLACK:
                continue
            own, shared = self.giver_areas(faction, qid)
            if area in own:
                n += 1
            elif (area in shared or q["zoneOrSort"] == area) and (not need_base or area in self.bases(faction)):
                n += 1
        self._cache[key] = n
        return n

    def share(self, faction, areas, lo, hi):
        """(other faction's quests, your quests, ratio) over a list of zones."""
        theirs = sum(self.quests(other(faction), a, lo, hi) for a in areas)
        mine = sum(self.quests(faction, a, lo, hi, need_base=False) for a in areas)
        return theirs, mine, theirs / max(mine, 1)


def option_areas(g, opt):
    zones = opt.get("areas") or [a for a, _ in opt.get("visits") or []] \
        or g.get("areas") or [a for a, _ in g.get("visits") or []]
    return list(dict.fromkeys(zones))


def pick_option(zones, faction, g):
    """(index of the option with the least of the other faction, [(option id, theirs, mine, ratio)])."""
    lo, hi = g["levels"]
    rows = []
    for o in g["choices"]["options"]:
        t, m, r = zones.share(faction, option_areas(g, o), lo, hi)
        rows.append((o["id"], t, m, r))
    best = min(range(len(rows)), key=lambda i: (rows[i][3], -rows[i][2]))
    if rows[best][3] > rows[0][3] - SWITCH_MARGIN:
        best = 0
    return best, rows


PLAN_KEYS = ("areas", "visits", "extra")


def swap_choice(g, k):
    """The guide with option k as its default plan and the old default as an alternative.
    carry_in (quests carried from the part before) stays with the old default's zones:
    alternatives never take it (generate.plan_alternative)."""
    if not k:
        return g
    g = copy.deepcopy(g)
    opts = g["choices"]["options"]
    new = opts[k]
    old = {"id": opts[0]["id"], "text": opts[0]["text"]}
    for key in PLAN_KEYS:
        if key in g:
            old[key] = g[key]
    for key in PLAN_KEYS:
        g.pop(key, None)
    for key, v in new.items():
        if key not in ("id", "text"):
            g[key] = v
    if "extra" not in g:
        g["extra"] = []
    g.pop("carry_in", None)
    g["choices"]["options"] = [{"id": new["id"], "text": new["text"]}, old] + \
        [o for i, o in enumerate(opts) if i not in (0, k)]
    return g


def enemy_towns(db, faction):
    """{area: [(x, y, npc name, role)]} for the other faction's flight masters and innkeepers
    that aren't in a neutral town."""
    them = side(other(faction))
    neutral = {}
    for n in db.npcs.values():
        if (n.get("friendlyToFaction") or "") == "AH" and (n.get("npcFlags") or 0) & NPC_INNKEEPER:
            for area, pts in qd.area_dict(n.get("spawns")).items():
                neutral.setdefault(area, []).extend(pts)
    out = {}
    for n in db.npcs.values():
        flags = n.get("npcFlags") or 0
        if (n.get("friendlyToFaction") or "") != them or not flags & (NPC_FLIGHTMASTER | NPC_INNKEEPER):
            continue
        role = n.get("subName") or ("Flight master" if flags & NPC_FLIGHTMASTER else "Innkeeper")
        for area, pts in qd.area_dict(n.get("spawns")).items():
            for p in pts:
                if any(math.hypot(p[0] - q[0], p[1] - q[1]) <= TOWN_RADIUS for q in neutral.get(area, [])):
                    continue
                out.setdefault(area, []).append((p[0], p[1], n["name"], role))
    return out


def town_near(db, towns, s):
    """The nearest enemy town anchor within TOWN_RADIUS of a step, or None."""
    area = db.map_to_area.get(s.get("zoneMapId"))
    if area is None or s.get("x") is None:
        return None
    near = [(math.hypot(t[0] - s["x"], t[1] - s["y"]), t) for t in towns.get(area, [])]
    near = [x for x in near if x[0] <= TOWN_RADIUS]
    return min(near)[1] if near else None


def area_name(db, map_id):
    return rt.ZONE_NAMES.get(map_id) or gen.AREA_NAMES.get(db.map_to_area.get(map_id)) or "this zone"


def slower_note(db, faction, parts, switched):
    """A sentence for the first step when this route takes clearly longer to 60 than the
    campaign by the time model (estimate.py) because of the route choices it switched,
    with both hour figures; "" when it doesn't."""
    import verify
    from routes import estimate, layout
    if not switched:
        return ""
    mine, _ = estimate.time_route(db, [dict(m, steps=s) for m, s in rt.default_path(parts)], faction)
    camp, _ = estimate.time_route(db, verify.load_guides(layout.route_path(f"{faction}_Campaign_12_60.lua")), faction)
    if not mine or not camp or (mine - camp) / 60 < SLOWER_HOURS:
        return ""
    metas = {m["id"]: m for m, _ in parts}
    where = []
    for gid, opt, _ in switched:
        m = metas.get(gid)
        if not m:
            continue
        text = next((o["text"] for o in (m.get("choices") or [{}])[0].get("options", []) if o["id"] == opt), "")
        text = text.split(" (")[0]
        text = "t" + text[1:] if text.startswith("The ") else text
        place = CHOICE_PLACES.get(opt)
        where.append(f"at {m['minLevel']}-{m['maxLevel']} it goes through "
                     + (f"{place} ({text})" if place else text))
    if not where:
        return ""
    return (f"It takes longer than the campaign: about {mine / 60:.0f} hours to 60 against about {camp / 60:.0f} "
            f"by our time model, because {' and '.join(where)}, where there are fewer quests and more leveling "
            f"up between them. The campaign's way is still in the path picker.")
