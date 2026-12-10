"""Shared helpers for guide pack generators (tools/packs/<pack_id>.py).

Every coordinate a helper returns is a spawn point taken from QuestieDB's
Forever data (an NPC or object position), never a made-up spot. Loops and
farm spots pick real spawn points: the one closest to the middle of each
busy group of spawns.
"""
import math
import re
import pathlib
import sys

TOOLS = pathlib.Path(__file__).resolve().parent.parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import questdata as qd  # noqa: E402

# Classic zones by area ID: (name, lowest level, highest level, side).
# side: "A" Alliance land, "H" Horde land, "C" contested.
ZONES = {
    1: ("Dun Morogh", 1, 10, "A"), 12: ("Elwynn Forest", 1, 10, "A"), 141: ("Teldrassil", 1, 10, "A"),
    14: ("Durotar", 1, 10, "H"), 215: ("Mulgore", 1, 10, "H"), 85: ("Tirisfal Glades", 1, 10, "H"),
    38: ("Loch Modan", 10, 20, "A"), 40: ("Westfall", 10, 20, "A"), 148: ("Darkshore", 10, 20, "A"),
    17: ("The Barrens", 10, 25, "H"), 130: ("Silverpine Forest", 10, 20, "H"),
    44: ("Redridge Mountains", 15, 25, "A"), 406: ("Stonetalon Mountains", 15, 27, "C"),
    331: ("Ashenvale", 18, 30, "C"), 11: ("Wetlands", 20, 30, "A"), 10: ("Duskwood", 18, 30, "A"),
    267: ("Hillsbrad Foothills", 20, 30, "C"), 400: ("Thousand Needles", 25, 35, "C"),
    405: ("Desolace", 30, 40, "C"), 36: ("Alterac Mountains", 30, 40, "C"), 45: ("Arathi Highlands", 30, 40, "C"),
    33: ("Stranglethorn Vale", 30, 45, "C"), 15: ("Dustwallow Marsh", 35, 45, "C"), 3: ("Badlands", 35, 45, "C"),
    8: ("Swamp of Sorrows", 35, 45, "C"), 357: ("Feralas", 40, 50, "C"), 47: ("The Hinterlands", 40, 50, "C"),
    440: ("Tanaris", 40, 50, "C"), 51: ("Searing Gorge", 43, 50, "C"), 16: ("Azshara", 45, 55, "C"),
    4: ("Blasted Lands", 45, 55, "C"), 490: ("Un'Goro Crater", 48, 55, "C"), 361: ("Felwood", 48, 55, "C"),
    46: ("Burning Steppes", 50, 58, "C"), 28: ("Western Plaguelands", 51, 58, "C"),
    139: ("Eastern Plaguelands", 53, 60, "C"), 618: ("Winterspring", 53, 60, "C"), 1377: ("Silithus", 55, 60, "C"),
}
CITIES = {1519: "Stormwind", 1537: "Ironforge", 1657: "Darnassus",
          1637: "Orgrimmar", 1638: "Thunder Bluff", 1497: "the Undercity"}
CITY_SIDE = {1519: "A", 1537: "A", 1657: "A", 1637: "H", 1638: "H", 1497: "H"}
KALIMDOR = {14, 215, 141, 148, 17, 406, 331, 400, 405, 15, 357, 440, 16, 490, 361, 618, 1377, 493,
            1637, 1638, 1657}
# The capital to send each faction to on each continent, in order of preference.
HOME_CITIES = {("Alliance", "EK"): [1519, 1537, 1657], ("Alliance", "K"): [1657, 1519, 1537],
               ("Horde", "EK"): [1497, 1637, 1638], ("Horde", "K"): [1637, 1638, 1497]}


def att_name(name):
    """A name from an AllTheThings comment, as WoW: Forever shows it. ATT lists later
    expansions' names beside the classic one ("Old / New [CATA+]"): keep the classic one."""
    parts = [p.strip() for p in name.split(" / ")]
    keep = [p for p in parts if not re.search(r"\[[A-Z]+\+\]", p)]
    return " / ".join(keep) if keep else re.sub(r"\s*\[[A-Z]+\+\]", "", parts[0])


def zone_name(area):
    return ZONES.get(area, (CITIES.get(area, f"area {area}"),))[0]


def continent(area):
    return "K" if area in KALIMDOR else "EK"


def safe_for(area, faction):
    side = ZONES[area][3] if area in ZONES else CITY_SIDE.get(area)
    return side == "C" or side == ("A" if faction == "Alliance" else "H") or faction == "Both"


def d2(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def spawn_list(db, kind, eid):
    """[(area, x, y)] for every placed spawn of an NPC or object."""
    out = []
    for area, pts in db.spawns(kind, eid).items():
        for p in pts:
            out.append((area, p[0], p[1]))
    return out


def friendly(db, nid, faction):
    f = (db.npcs.get(nid) or {}).get("friendlyToFaction") or ""
    if faction == "Both":
        return "A" in f and "H" in f
    return ("A" if faction == "Alliance" else "H") in f


def clusters(points, radius, max_stops, min_group):
    """Greedy: take the busiest spot (most points within radius), then the next
    busiest among what's left, up to max_stops. points: [(x, y, tag)].
    Returns [(rep, group)] where rep is the real point nearest the group's middle."""
    left = sorted(points)
    out = []
    while left and len(out) < max_stops:
        best, best_group = None, []
        for p in left:
            g = [q for q in left if d2(p, q) <= radius]
            if len(g) > len(best_group):
                best, best_group = p, g
        if len(best_group) < min_group:
            break
        cx = sum(q[0] for q in best_group) / len(best_group)
        cy = sum(q[1] for q in best_group) / len(best_group)
        rep = min(best_group, key=lambda q: (d2(q, (cx, cy)), q))
        out.append((rep, best_group))
        taken = set(map(id, best_group))
        left = [q for q in left if id(q) not in taken]
    return out


def tour(stops, start_near=None):
    """Order stops into a short closed loop: nearest neighbour, then 2-opt.
    Starts at the stop nearest start_near (x, y) when given."""
    if len(stops) <= 2:
        return list(stops)
    pts = [s[0] for s in stops]
    first = min(range(len(pts)), key=lambda i: d2(pts[i], start_near)) if start_near else 0
    order, left = [first], set(range(len(pts))) - {first}
    while left:
        last = pts[order[-1]]
        nxt = min(left, key=lambda i: (d2(pts[i], last), i))
        order.append(nxt)
        left.remove(nxt)

    def length(o):
        return sum(d2(pts[o[i]], pts[o[(i + 1) % len(o)]]) for i in range(len(o)))
    improved = True
    while improved:
        improved = False
        for i in range(1, len(order) - 1):
            for j in range(i + 1, len(order)):
                new = order[:i] + order[i:j + 1][::-1] + order[j + 1:]
                if length(new) < length(order) - 1e-9:
                    order, improved = new, True
    return [stops[i] for i in order]


def loop_length(stops):
    pts = [s[0] for s in stops]
    return sum(d2(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))) if len(pts) > 1 else 0.0


def flight_master_spot(db, area, faction):
    """(x, y) of a friendly flight master in the zone, or None."""
    for nid, n in sorted(db.npcs.items()):
        if not (n.get("npcFlags") or 0) & qd.NPC_FLIGHTMASTER:
            continue
        f = n.get("friendlyToFaction") or ""
        if faction != "Both" and ("A" if faction == "Alliance" else "H") not in f:
            continue
        for p in db.spawns("npc", nid).get(area, []):
            return (p[0], p[1])
    return None


def name_list(names):
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def lua_val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return f"{v:.2f}".rstrip("0").rstrip(".")
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua_val(x) for x in v) + " }"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {lua_val(x)}" for k, x in v.items()) + " }"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


STEP_ORDER = ["action", "skillName", "stageTarget", "skillTarget", "skillCap", "stepId", "recipeId", "loopStart", "eventQuests",
              "questId", "objective", "objectiveType", "objectiveSlot", "itemId", "count",
              "zoneMapId", "x", "y", "radius", "profession", "minSkill", "faction", "race", "minLevel",
              "pre", "preNeed", "excl", "optional", "warn", "dungeon", "class", "choice", "note"]
GUIDE_ORDER = ["id", "title", "category", "faction", "minLevel", "maxLevel", "nextGuideId", "pack", "kind",
               "autoSelect", "repeatable", "flips", "protected", "class", "choices"]


def guide_lua(guide, steps):
    lines = ["AetherGuide:RegisterGuide({"]
    for k in GUIDE_ORDER:
        if guide.get(k) is not None:
            lines.append(f"    {k} = {lua_val(guide[k])},")
    lines.append("    steps = {")
    for s in steps:
        extra = set(s) - set(STEP_ORDER)
        assert not extra, f"unknown step fields {extra}"
        parts = [f"{k} = {lua_val(s[k])}" for k in STEP_ORDER if s.get(k) is not None]
        lines.append("        { " + ", ".join(parts) + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)


def file_lua(path_label, generator, guides):
    head = [f"-- {path_label}",
            f"-- Generated by {generator} from QuestieDB's Forever data. Edit the generator, not this file.",
            "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end", ""]
    return "\n".join(head) + "\n\n".join(guide_lua(g, s) for g, s in guides) + "\n"
