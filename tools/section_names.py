"""Guide sections and chapter descriptions for the 12-60 leveling routes.

The engine's "Today" page lists a guide's sections by place ("Sentinel Hill",
"Westfall", "Stormwind City"), and the Guides page shows one plain sentence
under each chapter. Two fields carry them (the engine reads both; an engine
that doesn't know them ignores them):

  step field  section = "<place name>"     on the first step of each section; a
                                           section runs until the next step that
                                           has one (1-40 characters)
  guide field description = "<sentence>"   at most 200 characters

Both come from data, never from memory:

- Places: each zone's exploration areas with a point inside each, the same
  data the Explorer pack gives the engine (packs/AetherGuide_Explorer/Places.lua,
  from AllTheThings' exploration positions and the game's area names), read
  once into tools/data/section_names.json ("areas") by --refresh-places. Zone
  names are the game's ("zones" in the same file). QuestieDB has no subzone
  for a spawn, only its zone, so it can't name an area.
- A step is in an area when that area's point is the nearest of its zone's
  and no more than RADIUS map units away (areas whose point another area
  shares are left out: nothing says which of the two a step is in). A dungeon
  quest step (field `dungeon`) is at that dungeon.

How a guide is cut into sections (the route everyone follows: steps for one
class, race or profession don't move a boundary; they belong to the section
they fall in):

1. a new zone always starts a section, and so does a new route choice (each
   option's steps start with their own section, and the steps after the
   options start a new one);
2. inside one zone visit, sections follow the areas the steps are in: each
   part is named after the area most of its steps are in when at least half of
   them are, otherwise after the zone; a part has at least MIN_PART steps, and
   each extra part must be worth it (SPLIT_COST); neighbours with the same name
   are one section;
3. while the default path has more than MAX_SECTIONS sections, the cost of a
   split goes up (zone and choice boundaries stay).

Descriptions: "<Faction> <route kind>, <levels>: <zones>, then <next chapter>."
from the guide's own header and steps: the zones of the default path (no
choice, or each choice's first option) with at least ZONE_SHARE of its steps,
in the order they first come up, and the next chapter's title (nextGuideId)
without its route prefix and levels. Shortened (fewer zones) to fit 200
characters.

    python3 tools/section_names.py --refresh-places   # reread the Explorer pack's areas
    python3 tools/section_names.py                    # put sections and descriptions on every route file
    python3 tools/section_names.py --check            # fail if a route file or the review list would change

layout.write_route applies it after the overlay (tools/route_overlay.py), so
every generator run keeps it. Running it twice changes nothing: the fields it
wrote before are taken off first and worked out again.
"""
import argparse
import collections
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data" / "section_names.json"
PLACES = ROOT / "packs" / "AetherGuide_Explorer" / "Places.lua"
sys.path.insert(0, str(HERE))

# The leveling route families (tools/layout.py ROUTE_FAMILIES; not the dungeon quest guides).
FAMILIES = ("campaign", "speed", "alt", "hardcore", "group", "duo", "hardcoreduo", "healer", "pvp", "quiet",
            "runs", "nogrind", "gather")
RADIUS = 7.0          # map units (0-100) from an area's point
MIN_VISIT = 3         # steps in a zone for a visit of its own (fewer: an errand)
MIN_PART = 5          # steps in a part of a zone visit named after an area
SPLIT_COST = 2.0      # how many better-named steps a split inside a zone visit must give
MAX_SECTIONS = 8      # on the default path
ZONE_SHARE = 0.08     # of the default path's steps, for a zone to be named in the description
MAX_NAME = 40
MAX_DESCRIPTION = 200
BANNED = ("best", "fastest", "ultimate", "perfect", "amazing", "optimal", "guaranteed", "!")
RESTRICTED = ("class", "race", "profession")

# What each family's chapters are, for the description.
KIND = {
    "campaign": "leveling", "speed": "speed route", "alt": "alt route", "hardcore": "hardcore-safe route",
    "group": "group route", "duo": "duo route", "hardcoreduo": "hardcore duo route", "healer": "healer route",
    "pvp": "PvP realm route", "quiet": "quiet route", "runs": "dungeon leveling route", "nogrind": "no-grind route",
}
GATHER_KIND = {"mining": "mining route", "herbalism": "herbalism route"}

SECTION_FIELD = re.compile(r', section = "(?:[^"\\]|\\.)*"')
DESCRIPTION_LINE = re.compile(r'^    description = ".*",$')


# -- data ------------------------------------------------------------------------
def data():
    return json.loads(DATA.read_text(encoding="utf-8"))


def refresh_places(path=PLACES):
    """{uiMap: [[x, y, name], ...]} from the Explorer pack's RegisterExplorationAreas calls."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"RegisterExplorationAreas\((\d+), \{(.*)\}\)\s*$", text, re.M):
        rows = re.findall(r'\{ area = (\d+), x = ([\d.]+), y = ([\d.]+), name = "((?:[^"\\]|\\.)*)" \}', m.group(2))
        out[m.group(1)] = [[float(x), float(y), name.replace('\\"', '"'), int(a)] for a, x, y, name in rows]
    return out


def usable_areas(rows):
    """The areas of one zone a step can be placed in: not sharing a point with another area."""
    at = collections.Counter((r[0], r[1]) for r in rows)
    return [r for r in rows if at[(r[0], r[1])] == 1 and 1 <= len(r[2]) <= MAX_NAME]


# -- reading a guide ---------------------------------------------------------------
def _step_info(line):
    """The fields this pass reads from a step line (it never rewrites anything else)."""
    import route_overlay as RO
    s = RO.Step(line)
    return {
        "action": s.get("action"), "map": s.get("zoneMapId"), "x": s.get("x"), "y": s.get("y"), "choice": s.get("choice"),
        "dungeon": s.get("dungeon"), "restricted": any(s.has(k) for k in RESTRICTED),
    }


def first_options(lines):
    """Each route choice's first option (the default path)."""
    return set(re.findall(r'options = \{ \{ id = "([^"]+)"', "\n".join(lines)))


def header(lines, key):
    for l in lines:
        if l.startswith("    steps = {"):
            break
        m = re.match(rf'^    {key} = (?:"((?:[^"\\]|\\.)*)"|(\d+)),$', l)
        if m:
            return m.group(1) if m.group(1) is not None else int(m.group(2))
    return None


# -- places ------------------------------------------------------------------------
def zone_name(d, m):
    return d["zones"].get(str(m))


def area_of(d, info):
    """The area a step is in, or None."""
    dg = info.get("dungeon")
    if info.get("action") == "COMPLETE" and isinstance(dg, str) and 1 <= len(dg) <= MAX_NAME:
        return dg
    if info["x"] is None or info["y"] is None:
        return None
    best, bd = None, None
    for x, y, name, _ in d["_usable"].get(str(info["map"]), []):
        dist = math.hypot(x - info["x"], y - info["y"])
        if dist <= RADIUS and (bd is None or dist < bd):
            best, bd = name, dist
    return best


def split_visit(labels, zname, cost):
    """[(start, end, name)] for one zone visit (labels: area or None per step):
    the parts with the best score (steps whose area is the part's name, half a
    point for steps under a zone-named part) less `cost` a part."""
    n = len(labels)
    if n < 2 * MIN_PART:
        return [(0, n, best_name(labels, zname))]
    names = sorted({l for l in labels if l})
    pref = {a: [0] * (n + 1) for a in names}
    for a in names:
        c = 0
        for i, l in enumerate(labels):
            c += l == a
            pref[a][i + 1] = c

    def part(i, j):
        k = j - i
        top, tn = 0, None
        for a in names:
            c = pref[a][j] - pref[a][i]
            if c > top:
                top, tn = c, a
        if tn and top * 2 >= k:
            return top, tn
        return 0.5 * k, zname

    best = [None] * (n + 1)
    best[0] = (0.0, None)
    for j in range(MIN_PART, n + 1):
        for i in range(0, j - MIN_PART + 1):
            if best[i] is None or (i and i < MIN_PART):
                continue
            if j < n and n - j < MIN_PART:
                continue
            sc, nm = part(i, j)
            v = best[i][0] + sc - cost
            if best[j] is None or v > best[j][0] + 1e-9:
                best[j] = (v, (i, nm))
    out, j = [], n
    while j > 0:
        i, nm = best[j][1]
        out.append((i, j, nm))
        j = i
    return merge(list(reversed(out)))


def best_name(labels, zname):
    c = collections.Counter(l for l in labels if l)
    if c:
        a, k = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        if k * 2 >= len(labels):
            return a
    return zname


def merge(parts):
    out = []
    for p in parts:
        if out and out[-1][2] == p[2]:
            out[-1] = (out[-1][0], p[1], p[2])
        else:
            out.append(p)
    return out


def guide_sections(d, infos, defaults):
    """{step index: section name} for one guide's steps."""
    main = [i for i, s in enumerate(infos) if not s["restricted"]]
    if not main:
        return {}
    # Zone visits along the route, and route choices, are fixed boundaries;
    # an errand (fewer than MIN_VISIT steps in another zone, then on) belongs
    # to the section it is made from.
    raw = []
    for i in main:
        s = infos[i]
        key = (s["map"], s["choice"])
        if not raw or raw[-1][0] != key:
            raw.append((key, []))
        raw[-1][1].append(i)
    visits = []
    for n, (key, idx) in enumerate(raw):
        errand = (len(idx) < MIN_VISIT and visits and visits[-1][0][1] == key[1]
                  and (n + 1 == len(raw) or raw[n + 1][0][1] == key[1]))
        if errand:
            continue
        if visits and visits[-1][0] == key:
            visits[-1][1].extend(idx)
        else:
            visits.append((key, list(idx)))
    labels = {i: area_of(d, infos[i]) for i in main}
    cost = SPLIT_COST
    while True:
        marks = {}
        for (m, _), idx in visits:
            zname = zone_name(d, m) or best_name([labels[i] for i in idx], None) or "Unknown"
            prev = None
            for a, b, nm in split_visit([labels[i] for i in idx], zname, cost):
                if nm != prev:
                    marks[idx[a]] = nm
                prev = nm
        on_default = [i for i in marks if infos[i]["choice"] is None or infos[i]["choice"] in defaults]
        fixed = sum(1 for (m, c), idx in visits if c is None or c in defaults)
        if len(on_default) <= MAX_SECTIONS or len(on_default) <= fixed or cost > 400:
            return marks
        cost *= 1.25


# -- descriptions ------------------------------------------------------------------
def kind_of(family, gid):
    if family == "gather":
        return GATHER_KIND[gid.split("_", 1)[0]]
    return KIND[family]


def join_names(names):
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


def chapter_name(title):
    """A chapter's title without its route prefix ("Speed: ") and levels ("(20-30)")."""
    t = re.sub(r"^[^:]{1,20}: ", "", title or "")
    return re.sub(r"\s*\(\d+(?:-\d+)?\)\s*$", "", t).replace(" & ", " and ").strip()


def description(d, family, gid, lines, infos, defaults, titles):
    faction = header(lines, "faction")
    lo, hi = header(lines, "minLevel"), header(lines, "maxLevel")
    path = [s for s in infos if not s["restricted"] and (s["choice"] is None or s["choice"] in defaults)]
    count, order = collections.Counter(), []
    for s in path:
        z = zone_name(d, s["map"])
        if z:
            count[z] += 1
            if z not in order:
                order.append(z)
    zones = [z for z in order if count[z] >= ZONE_SHARE * len(path)] or order[:1]
    nxt = header(lines, "nextGuideId")
    then = chapter_name(titles.get(nxt)) if nxt and titles.get(nxt) else None
    levels = f"{lo}-{hi}" if lo != hi else f"{lo}"
    while True:
        text = f"{faction} {kind_of(family, gid)}, {levels}"
        if zones:
            text += ": " + join_names(zones)
        if then:
            text += ", then " + then
        text += "."
        if len(text) <= MAX_DESCRIPTION or (not zones and not then):
            break
        if then and len(zones) <= 1:
            then = None
        elif zones:
            zones = sorted(zones, key=lambda z: (-count[z], order.index(z)))[:-1]
            zones = sorted(zones, key=order.index)
    return text[0].upper() + text[1:]


# -- the pass ----------------------------------------------------------------------
def strip(text):
    """The text without the fields this pass writes."""
    out = []
    for l in text.split("\n"):
        if DESCRIPTION_LINE.match(l):
            continue
        out.append(SECTION_FIELD.sub("", l) if l.startswith("        { action = ") else l)
    return "\n".join(out)


def _lua(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def apply_text(text, family, d=None, titles=None, review=None):
    """Route file text with the sections and descriptions in (only for the leveling route families)."""
    import route_overlay as RO
    text = strip(text)
    if family not in FAMILIES:
        return text
    d = d or loaded()
    parts = RO.split_guides(text)
    if titles is None:
        titles = {g.id: header(g.lines, "title") for g in parts if isinstance(g, RO.Guide) and g.id}
    for g in parts:
        if not isinstance(g, RO.Guide) or not g.id:
            continue
        rows = g.step_rows()
        infos = [_step_info(g.lines[i]) for i in rows]
        defaults = first_options(g.lines)
        marks = guide_sections(d, infos, defaults)
        for k, name in marks.items():
            line = g.lines[rows[k]]
            # Before the note (where tools/route_overlay.py puts fields the generators don't write).
            at = line.find(', note = "')
            at = at if at >= 0 else line.rindex(" },")
            g.lines[rows[k]] = line[:at] + f", section = {_lua(name)}" + line[at:]
        desc = description(d, family, g.id, g.lines, infos, defaults, titles)
        ti = next(i for i, l in enumerate(g.lines) if l.startswith("    title = "))
        g.lines.insert(ti + 1, f"    description = {_lua(desc)},")
        if review is not None:
            review[g.id] = {"description": desc,
                            "sections": [[k + 1, marks[k]] + ([infos[k]["choice"]] if infos[k]["choice"] else [])
                                         for k in sorted(marks)]}
    return RO.join_guides(parts)


_LOADED = None


def loaded():
    global _LOADED
    if _LOADED is None:
        d = data()
        d["_usable"] = {m: usable_areas(rows) for m, rows in d["areas"].items()}
        _LOADED = d
    return _LOADED


def all_titles():
    import layout
    out = {}
    for p in layout.files():
        for gid, info in layout.guide_info(p).items():
            out[gid] = info.get("title")
    return out


def run(check=False):
    import layout
    d = loaded()
    titles = all_titles()
    review, changed = {}, []
    for path in layout.files():
        text = path.read_text(encoding="utf-8")
        new = apply_text(text, layout.FAMILY_OF[path.name], d, titles, review)
        if new != text:
            changed.append(path)
            if not check:
                path.write_text(new, encoding="utf-8")
    stored = data()
    if stored.get("review") != review:
        changed.append(DATA)
        if not check:
            stored["review"] = review
            write_data(stored)
    return changed


def write_data(d):
    d = {k: v for k, v in d.items() if not k.startswith("_")}
    DATA.write_text(json.dumps(d, indent=1, ensure_ascii=False, sort_keys=False) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--refresh-places", action="store_true", help="reread the Explorer pack's areas")
    ap.add_argument("--check", action="store_true", help="fail if a route file or the review list would change")
    args = ap.parse_args(argv)
    if args.refresh_places:
        d = data() if DATA.exists() else {}
        d["areas"] = refresh_places()
        write_data(d)
        global _LOADED
        _LOADED = None
        print(f"{sum(len(v) for v in d['areas'].values())} areas in {len(d['areas'])} zones")
    changed = run(check=args.check)
    for p in changed:
        print(("would change " if args.check else "wrote ") + str(p.relative_to(ROOT)))
    return 1 if (args.check and changed) else 0


if __name__ == "__main__":
    sys.exit(main())
