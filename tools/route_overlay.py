"""Hand edits to the generated route files, kept as reviewed data.

The owner's DEV14.132 build edited the generated content modules directly:
travel directions in the notes, route choice prompts that explain the choice,
small position fixes, a few prerequisites and level gates for Forever's new
zones, the order of some steps there, and step fields his engine reads
(arrivalMapId, bindNearStep, manualEntrance). A generator run would lose all
of that, so it lives here as data and is put back on top of whatever the
generators write:

    tools/data/dev14_overlay.json   the edits, by guide and step
    docs/DEV14-CONTENT-REVIEW.md    what was checked against QuestieDB, and
                                    what was left out and why

Every route file goes through finish() when a generator writes it
(layout.write_route), in this order:

0. the class quest walkthroughs (tools/class_walkthroughs.py), which used to
   be run by hand after a generator; they leave the steps whose notes the
   overlay writes alone;
1. objective counts (tools/objective_counts.py, from QuestieDB);
2. the level goal: the last part of each 12-60 route (no nextGuideId, maxLevel
   60) gets campaignLevelGoal = 60, so the engine knows where the route ends;
3. the overlay.

The overlay names guides without their family prefix ("alliance_westfall_12_20"
covers campaign_alliance_westfall_12_20, speed_alliance_westfall_12_20, ...)
and lists, per edit, the families it applies to ("in"). A step is named by
what it is, not its line: action, quest and objective slot (or, for a step
with no quest, its map, whether it sets your home, and its class), its route
choice, and which time that comes up in the guide ("TURNIN:q64#1",
"HEARTH:m1436:set/westfall#1"). Each edit says what the field held before
("was"); if the generated step no longer holds that, the edit is not made and
is reported as stale, so a changed route never gets a stale edit. Edits that
are already in place are left alone, so running it twice changes nothing.

    python3 tools/route_overlay.py              # rewrite the route files
    python3 tools/route_overlay.py --check      # fail if a file would change or an edit is stale
    python3 tools/route_overlay.py derive OLD NEW --out overlay.json
        # the edits that turn one built AetherGuide_Content folder into another
    python3 tools/route_overlay.py add overlay.json
        # 10.0: put derived edits into tools/data/dev14_overlay.json and the route files

derive leaves out edits to section names, chapter descriptions and short titles
(tools/section_names.py makes those again on every build, so an edit there
would be lost) and says so. add merges the edits into the overlay (an edit to
a step the overlay already edits updates that edit, keeping what the generator
wrote as "was"; a new move of a step replaces its old move), writes them into
the route files, makes the sections again, and checks that every file is what
the generators plus the overlay give. docs/OWNER-ROUTE-EDITS.md walks through it.
"""
import argparse
import collections
import difflib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data" / "dev14_overlay.json"
sys.path.insert(0, str(HERE))

# Where a field the generators don't write goes in a step: after a field, or before the note.
PLACE = {"arrivalMapId": ("after", "zoneMapId"), "bindNearStep": ("after", "hearth")}
# Families whose last guide has no level goal (they aren't 12-60 routes).
NO_GOAL = {"runs", "dungeon"}
GOAL_LINE = "    campaignLevelGoal = 60,"


# -- Lua values ------------------------------------------------------------------
def lua_value(v):
    """The generators' own format (tools/build_route.py lua_value)."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, list):
        return "{ " + ", ".join(lua_value(x) for x in v) + " }"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {lua_value(x)}" for k, x in v.items()) + " }"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


class _Reader:
    def __init__(self, s):
        self.s, self.i = s, 0

    def ws(self):
        while self.i < len(self.s) and self.s[self.i] in " \t\r\n":
            self.i += 1

    def value(self):
        self.ws()
        c = self.s[self.i]
        if c == '"':
            j, out = self.i + 1, []
            while self.s[j] != '"':
                if self.s[j] == "\\":
                    j += 1
                    out.append({"n": "\n", "t": "\t"}.get(self.s[j], self.s[j]))
                else:
                    out.append(self.s[j])
                j += 1
            self.i = j + 1
            return "".join(out)
        if c == "{":
            self.i += 1
            arr, rec = [], collections.OrderedDict()
            while True:
                self.ws()
                if self.s[self.i] == "}":
                    self.i += 1
                    break
                m = re.match(r"([A-Za-z_]\w*)\s*=", self.s[self.i:])
                if m:
                    self.i += m.end()
                    rec[m.group(1)] = self.value()
                else:
                    arr.append(self.value())
                self.ws()
                if self.s[self.i] == ",":
                    self.i += 1
            return dict(rec) if rec else arr
        m = re.match(r"true|false|nil|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", self.s[self.i:])
        if not m:
            raise ValueError(f"can't read a Lua value at: {self.s[self.i:self.i + 30]!r}")
        self.i += m.end()
        t = m.group(0)
        if t in ("true", "false"):
            return t == "true"
        if t == "nil":
            return None
        return float(t) if ("." in t or "e" in t.lower()) else int(t)


def lua_parse(s):
    return _Reader(s).value()


# -- step lines --------------------------------------------------------------------
STEP_LINE = re.compile(r"^(\s*)\{ (action = .*) \},$")


def split_fields(body):
    """'action = "ACCEPT", questId = 22, ...' -> [(key, raw value text)] at the top level."""
    out, depth, start, instr, esc = [], 0, 0, False, False
    for j, c in enumerate(body):
        if instr:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                instr = False
            continue
        if c == '"':
            instr = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == "," and depth == 0:
            out.append(body[start:j])
            start = j + 1
    out.append(body[start:])
    fields = []
    for f in out:
        k, _, v = f.strip().partition("=")
        fields.append((k.strip(), v.strip()))
    return fields


class Step:
    def __init__(self, line):
        m = STEP_LINE.match(line)
        self.indent = m.group(1)
        self.fields = split_fields(m.group(2))

    def get(self, key, default=None):
        for k, raw in self.fields:
            if k == key:
                return lua_parse(raw)
        return default

    def has(self, key):
        return any(k == key for k, _ in self.fields)

    def set(self, key, value):
        raw = lua_value(value)
        for i, (k, _) in enumerate(self.fields):
            if k == key:
                self.fields[i] = (k, raw)
                return
        how, anchor = PLACE.get(key, ("before", "note"))
        keys = [k for k, _ in self.fields]
        if anchor in keys:
            i = keys.index(anchor) + (1 if how == "after" else 0)
        else:
            i = len(self.fields) - (1 if "note" in keys else 0)
        self.fields.insert(i, (key, raw))

    def unset(self, key):
        self.fields = [(k, v) for k, v in self.fields if k != key]

    def line(self):
        return self.indent + "{ " + ", ".join(f"{k} = {v}" for k, v in self.fields) + " },"


def step_base(s):
    a = s.get("action")
    if s.get("questId") is not None:
        k = f"{a}:q{s.get('questId')}"
        if a == "COMPLETE":
            if s.get("objectiveSlot") is not None:
                k += f":o{s.get('objectiveSlot')}"
            elif s.get("objective") is not None:
                k += f":{s.get('objective')}"
    else:
        k = f"{a}:m{s.get('zoneMapId')}"
        if s.get("hearth") == "SET":
            k += ":set"
        cls = s.get("class")
        if cls:
            k += "@" + ",".join(cls if isinstance(cls, list) else [cls])
        if s.get("skillName"):
            k += ":" + str(s.get("skillName"))
    if s.get("choice"):
        k += "/" + str(s.get("choice"))
    return k


def step_keys(steps):
    seen, out = collections.Counter(), []
    for s in steps:
        b = step_base(s)
        seen[b] += 1
        out.append(f"{b}#{seen[b]}")
    return out


# -- route files -------------------------------------------------------------------
class Guide:
    """One RegisterGuide block: its lines, with the step lines as Step objects."""

    def __init__(self, lines):
        self.lines = lines
        m = re.match(r'    id = "([^"]+)",', lines[1]) if len(lines) > 1 else None
        self.id = m.group(1) if m else None

    def step_rows(self):
        return [i for i, l in enumerate(self.lines) if STEP_LINE.match(l)]


def split_guides(text):
    """[str | Guide]: the text between guides and each guide block."""
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        if lines[i] == "AetherGuide:RegisterGuide({":
            j = i
            while lines[j] != "})":
                j += 1
            out.append(Guide(lines[i:j + 1]))
            i = j + 1
        else:
            out.append(lines[i])
            i += 1
    return out


def join_guides(parts):
    out = []
    for p in parts:
        out += p.lines if isinstance(p, Guide) else [p]
    return "\n".join(out)


def prefix_split(gid):
    pre, _, rest = gid.partition("_")
    return pre, rest


# -- the passes --------------------------------------------------------------------
_data = None


def data():
    global _data
    if _data is None:
        _data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"guides": {}}
    return _data


def owned_notes():
    """Every note the overlay writes."""
    out = set()
    for entry in data()["guides"].values():
        for e in entry.get("steps", []):
            if "note" in e.get("set", {}):
                out.add(e["set"]["note"])
    return out


def level_goal(g, family):
    if family in NO_GOAL or not g.id or any(l.startswith("    nextGuideId = ") for l in g.lines):
        return
    if "    maxLevel = 60," not in g.lines or GOAL_LINE in g.lines:
        return
    g.lines.insert(2, GOAL_LINE)


def overlay_guide(g, entry, problems, where):
    pre, _ = prefix_split(g.id)
    mine = lambda e: pre in e["in"]  # noqa: E731
    for e in entry.get("lines", []):
        if not mine(e):
            continue
        if e["now"] in g.lines:
            continue
        if e["was"] in g.lines:
            g.lines[g.lines.index(e["was"])] = e["now"]
        else:
            problems.append(f"{where} {g.id}: stale line edit ({e['was'][:60]}...)")
    rows = g.step_rows()
    steps = [Step(g.lines[i]) for i in rows]
    keys = step_keys(steps)
    # An edit that changes what a step is (a FLY that becomes a TRAVEL) names
    # what it becomes too, so a file that already has it is found again.
    for e in entry.get("steps", []):
        if mine(e) and e.get("becomes") and e["step"] not in keys and e["becomes"] in keys:
            keys[keys.index(e["becomes"])] = e["step"]
    by_key = dict(zip(keys, steps))
    for e in entry.get("steps", []):
        if not mine(e):
            continue
        s = by_key.get(e["step"])
        if s is None:
            problems.append(f"{where} {g.id}: no step {e['step']}")
            continue
        done = all(s.get(k) == v for k, v in e.get("set", {}).items()) and not any(s.has(k) for k in e.get("unset", []))
        if done:
            continue
        stale = [k for k, v in e.get("was", {}).items() if s.get(k) != v]
        if stale:
            problems.append(f"{where} {g.id}: {e['step']} changed since the edit ({', '.join(stale)})")
            continue
        for k in e.get("unset", []):
            s.unset(k)
        for k, v in e.get("set", {}).items():
            s.set(k, v)
    order = list(keys)
    moves = []
    for e in entry.get("moves", []):
        if not mine(e):
            continue
        if e["step"] not in order or (e["after"] is not None and e["after"] not in order):
            problems.append(f"{where} {g.id}: can't move {e['step']} after {e['after']}")
            continue
        moves.append(e)
    # A move can name a step that moves too ("after" a moved step): repeat until
    # every step sits after the one it names.
    for _ in range(len(moves) + 1):
        before = list(order)
        for e in moves:
            order.remove(e["step"])
            order.insert(0 if e["after"] is None else order.index(e["after"]) + 1, e["step"])
        if order == before:
            break
    new = [by_key[k].line() for k in order]
    for i, row in enumerate(rows):
        g.lines[row] = new[i]


def apply_overlay(text, family, overlay=None, where=""):
    overlay = data() if overlay is None else overlay
    problems = []
    parts = split_guides(text)
    for g in parts:
        if isinstance(g, Guide) and g.id:
            entry = overlay["guides"].get(prefix_split(g.id)[1])
            if entry:
                overlay_guide(g, entry, problems, where)
    return join_guides(parts), problems


def apply_goal(text, family):
    parts = split_guides(text)
    for g in parts:
        if isinstance(g, Guide):
            level_goal(g, family)
    return join_guides(parts)


def finish(name, text, overlay=None, problems=None):
    """Every pass that goes on top of a generator's output, for route file `name`."""
    import class_walkthroughs
    import layout
    import objective_counts
    family = layout.FAMILY_OF.get(name)
    if family != "dungeon":     # the dungeon quest guides write their own notes
        text = class_walkthroughs.apply_text(text)
    text = objective_counts.apply_text(text, family)
    text = apply_goal(text, family)
    text, found = apply_overlay(text, family, overlay, name)
    # Moves name a step by its place among the same quest's steps ("#2"), and
    # moving can change those places: apply again until nothing changes, so
    # the result is the same whether it starts from a generator's output or
    # from a route file the overlay already went over.
    for _ in range(5):
        again, _ = apply_overlay(text, family, overlay, name)
        if again == text:
            break
        text = again
    if problems is not None:
        problems += found
    else:
        for p in found:
            print("route_overlay: " + p, file=sys.stderr)
    return text


# -- derive: the edits between two builds -------------------------------------------
CHUNK = re.compile(r'E:AddModuleChunk\("([^"]+)", "([^"]+)", \[(=*)\[\n(.*?)\]\3\]\)', re.S)


def module_files(folder):
    """{route file name: text} from a built AetherGuide_Content folder."""
    import layout
    out = {}
    for p in sorted((pathlib.Path(folder) / "Modules").glob("AetherGuide_Campaign_*.lua")):
        for m in CHUNK.finditer(p.read_text(encoding="utf-8")):
            if m.group(2) in layout.FAMILY_OF:
                out[m.group(2)] = m.group(4)
    return out


def derive_guide(a, b):
    """The edit entry (lines, steps, moves) turning Guide a into Guide b, or None."""
    entry = {"lines": [], "steps": [], "moves": []}
    ra, rb = a.step_rows(), b.step_rows()
    sa, sb = [Step(a.lines[i]) for i in ra], [Step(b.lines[i]) for i in rb]
    other_a = [l for i, l in enumerate(a.lines) if i not in set(ra)]
    other_b = [l for i, l in enumerate(b.lines) if i not in set(rb)]
    if len(other_a) != len(other_b):
        raise ValueError(f"{a.id}: lines outside the steps added or removed")
    for x, y in zip(other_a, other_b):
        if x != y:
            entry["lines"].append({"was": x, "now": y})
    if len(sa) != len(sb):
        raise ValueError(f"{a.id}: steps added or removed ({len(sa)} -> {len(sb)})")
    ka, kb = step_keys(sa), step_keys(sb)
    # A step whose own identity changed (a FLY that became a TRAVEL) pairs with
    # the left-over step nearest its place.
    only_a = [i for i, k in enumerate(ka) if k not in set(kb)]
    only_b = [j for j, k in enumerate(kb) if k not in set(ka)]
    if len(only_a) != len(only_b):
        raise ValueError(f"{a.id}: steps that don't pair up")
    kb = list(kb)
    becomes = {}
    for i, j in zip(only_a, only_b):
        becomes[ka[i]] = kb[j]
        kb[j] = ka[i]
    pos_a = {k: i for i, k in enumerate(ka)}
    for j, k in enumerate(kb):
        x, y = sa[pos_a[k]], sb[j]
        fx, fy = dict(x.fields), dict(y.fields)
        was, now, unset = {}, {}, []
        for f in fx:
            if f not in fy:
                unset.append(f)
                was[f] = x.get(f)
            elif fx[f] != fy[f]:
                was[f], now[f] = x.get(f), y.get(f)
        for f in fy:
            if f not in fx:
                now[f] = y.get(f)
        if was or now or unset:
            e = {"step": k, "was": was, "set": now}
            if k in becomes:
                e["becomes"] = becomes[k]
            if unset:
                e["unset"] = unset
            entry["steps"].append(e)
    sm = difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    kept = set()
    for blk in sm.get_matching_blocks():
        kept.update(ka[blk.a:blk.a + blk.size])
    for j, k in enumerate(kb):
        if k not in kept:
            entry["moves"].append({"step": k, "after": kb[j - 1] if j else None})
    return entry if any(entry.values()) else None


# Fields and lines tools/section_names.py writes again on every build: an edit to them can't be kept.
SECTION_MADE = ("section",)
SECTION_LINES = ("    description = ", "    shortTitle = ")


def drop_section_edits(entry, gid, dropped):
    """Takes the section, description and short title edits out of a derived entry (listed in dropped)."""
    for e in list(entry["lines"]):
        if e["now"].startswith(SECTION_LINES) or e["was"].startswith(SECTION_LINES):
            entry["lines"].remove(e)
            dropped.append(f"{gid}: {e['now'].strip()[:70]}")
    for e in list(entry["steps"]):
        for f in SECTION_MADE:
            if f in e["set"] or f in e.get("unset", []):
                dropped.append(f"{gid}: {e['step']} {f} = {e['set'].get(f)}")
                e["set"].pop(f, None)
                e["was"].pop(f, None)
                if f in e.get("unset", []):
                    e["unset"].remove(f)
                    if not e["unset"]:
                        e.pop("unset")
        if not e["set"] and not e.get("unset"):
            entry["steps"].remove(e)
    return entry if any(entry.values()) else None


def derive(old_files, new_files, dropped=None):
    """{guide suffix: entry} with an "in" list of family prefixes on every edit."""
    import layout
    grouped = collections.OrderedDict()   # (suffix, kind, canonical edit) -> [prefixes]
    for name in old_files:
        if old_files[name] == new_files.get(name):
            continue
        family = layout.FAMILY_OF[name]
        a_parts = split_guides(apply_goal(__import__("objective_counts").apply_text(old_files[name], family), family))
        b_parts = split_guides(new_files[name])
        b_by_id = {g.id: g for g in b_parts if isinstance(g, Guide)}
        for g in a_parts:
            if not isinstance(g, Guide) or not g.id:
                continue
            h = b_by_id.get(g.id)
            if h is None:
                raise ValueError(f"{name}: guide {g.id} missing in the new build")
            entry = derive_guide(g, h)
            if entry:
                entry = drop_section_edits(entry, g.id, dropped if dropped is not None else [])
            if not entry:
                continue
            pre, suffix = prefix_split(g.id)
            for kind in ("lines", "steps", "moves"):
                for e in entry[kind]:
                    key = (suffix, kind, json.dumps(e, sort_keys=True, ensure_ascii=False))
                    grouped.setdefault(key, []).append(pre)
    out = collections.OrderedDict()
    for (suffix, kind, canon), pres in grouped.items():
        e = json.loads(canon)
        ordered = {"in": sorted(set(pres))}
        for f in ("step", "becomes", "after", "was", "now", "set", "unset"):
            if f in e:
                ordered[f] = e[f]
        out.setdefault(suffix, {}).setdefault(kind, []).append(ordered)
    return out


# -- add: derived edits into the overlay ------------------------------------------------
def _atoms(overlay):
    """[(suffix, kind, family, edit without "in")] in the overlay's order."""
    out = []
    for suffix, entry in overlay["guides"].items():
        for kind, edits in entry.items():
            for e in edits:
                body = {k: v for k, v in e.items() if k != "in"}
                for fam in e["in"]:
                    out.append((suffix, kind, fam, body))
    return out


def _regroup(atoms):
    """The overlay's "guides" from atoms: one edit per distinct body, with every family it's in."""
    grouped = collections.OrderedDict()
    for suffix, kind, fam, body in atoms:
        key = (suffix, kind, json.dumps(body, sort_keys=True, ensure_ascii=False))
        grouped.setdefault(key, []).append(fam)
    out = collections.OrderedDict()
    for (suffix, kind, canon), fams in grouped.items():
        e = json.loads(canon)
        ordered = {"in": sorted(set(fams))}
        for f in ("step", "becomes", "after", "was", "now", "set", "unset"):
            if f in e:
                ordered[f] = e[f]
        for f in e:                       # notes kept with an edit ("confirmed", "by")
            ordered.setdefault(f, e[f])
        out.setdefault(suffix, {}).setdefault(kind, []).append(ordered)
    return out


def dump_overlay(d):
    """The overlay file's own layout: one edit a line."""
    out = ["{"]
    keys = list(d)
    for i, k in enumerate(keys):
        end = "," if i < len(keys) - 1 else ""
        if k != "guides":
            out.append(f" {json.dumps(k)}: {json.dumps(d[k], ensure_ascii=False)}{end}")
            continue
        out.append(' "guides": {')
        gs = list(d["guides"].items())
        for gi, (suffix, entry) in enumerate(gs):
            out.append(f"  {json.dumps(suffix)}: {{")
            kinds = list(entry.items())
            for ki, (kind, edits) in enumerate(kinds):
                out.append(f"   {json.dumps(kind)}: [")
                for ei, e in enumerate(edits):
                    out.append("    " + json.dumps(e, ensure_ascii=False) + ("," if ei < len(edits) - 1 else ""))
                out.append("   ]" + ("," if ki < len(kinds) - 1 else ""))
            out.append("  }" + ("," if gi < len(gs) - 1 else ""))
        out.append(" }" + end)
    out.append("}")
    return "\n".join(out) + "\n"


def merge_step(old, new):
    """One step edit with a later one on top: the result goes from the generator's value to the newest."""
    m = {"step": old["step"], "was": dict(old.get("was", {})), "set": dict(old.get("set", {}))}
    if old.get("becomes"):
        m["becomes"] = old["becomes"]
    unset = list(old.get("unset", []))
    for f, v in new.get("set", {}).items():
        if f not in m["set"] and f not in unset and f in new.get("was", {}):
            m["was"][f] = new["was"][f]
        m["set"][f] = v
        if f in unset:
            unset.remove(f)
    for f in new.get("unset", []):
        m["set"].pop(f, None)
        if f in m["was"]:
            unset.append(f)
        elif f in new.get("was", {}):
            m["was"][f] = new["was"][f]
            unset.append(f)
    for f in list(m["set"]):
        if f in m["was"] and m["was"][f] == m["set"][f]:
            del m["set"][f], m["was"][f]            # back to what the generator writes
    if unset:
        m["unset"] = sorted(set(unset))
    return m if (m["set"] or unset) else None


def merge_overlay(overlay, edits):
    """The overlay with derived edits merged in (pure: for the tests)."""
    atoms = _atoms(overlay)
    for suffix, kind, fam, new in _atoms(edits):
        same = None
        for i, (s2, k2, f2, old) in enumerate(atoms):
            if (s2, k2, f2) != (suffix, kind, fam):
                continue
            if kind == "steps" and new["step"] in (old["step"], old.get("becomes")):
                same = i
            elif kind == "moves" and new["step"] == old["step"]:
                same = i
            elif kind == "lines" and new["was"] == old["now"]:
                same = i
        if same is None:
            atoms.append((suffix, kind, fam, new))
            continue
        old = atoms[same][3]
        if kind == "steps":
            body = merge_step(old, new)
        elif kind == "moves":
            body = new
        else:
            body = None if new["now"] == old["was"] else {"was": old["was"], "now": new["now"]}
        if body is None:
            atoms.pop(same)
        else:
            atoms[same] = (suffix, kind, fam, body)
    out = dict(overlay)
    out["guides"] = _regroup(atoms)
    return out


def add(path):
    """Merges derived edits (route_overlay.py derive --out) into the overlay and the route files."""
    import layout
    import section_names
    edits = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    merged = merge_overlay(data(), edits)
    problems = []
    for p in layout.files():
        text = p.read_text(encoding="utf-8")
        new, found = apply_overlay(text, layout.FAMILY_OF[p.name], edits, p.name)
        problems += found
        if new != text:
            p.write_text(new, encoding="utf-8")
            print("wrote " + str(p.relative_to(ROOT)))
    if problems:
        for pr in problems:
            print("problem: " + pr)
        print("Not added to the overlay: the edits don't fit the route files (were they derived from this build?).")
        return 1
    DATA.write_text(dump_overlay(merged), encoding="utf-8")
    global _data
    _data = None
    print(f"added to {DATA.relative_to(ROOT)}")
    for p in section_names.run():
        print("sections made again: " + str(pathlib.Path(p).name))
    bad = []
    for p in layout.files():
        text = p.read_text(encoding="utf-8")
        again = section_names.apply_text(finish(p.name, text, None, bad), layout.FAMILY_OF[p.name])
        if again != text:
            bad.append(f"{p.name} isn't what the generators plus the overlay give")
    for b in bad:
        print("CHECK: " + b)
    return 1 if bad else 0


# -- command line ----------------------------------------------------------------------
def main(argv=None):
    import layout
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    d = sub.add_parser("derive", help="the edits between two built AetherGuide_Content folders")
    d.add_argument("old")
    d.add_argument("new")
    d.add_argument("--out", required=True)
    a = sub.add_parser("add", help="put derived edits into the overlay and the route files")
    a.add_argument("edits")
    ap.add_argument("--check", action="store_true", help="fail if a route file would change or an edit is stale")
    args = ap.parse_args(argv)
    if args.cmd == "add":
        return add(args.edits)
    if args.cmd == "derive":
        old, new = module_files(args.old), module_files(args.new)
        dropped = []
        guides = derive(old, new, dropped)
        for d in dropped:
            print("left out (tools/section_names.py makes these): " + d)
        pathlib.Path(args.out).write_text(json.dumps({"guides": guides}, indent=1, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
        bad = []
        for name in old:
            problems = []
            got = finish(name, old[name], {"guides": guides}, problems)
            if got != new.get(name):
                import section_names
                # The left-out section edits are the only difference allowed.
                if not (dropped and section_names.strip(got) == section_names.strip(new.get(name) or "")):
                    bad.append(name)
            for p in problems:
                print("problem: " + p)
        print(f"{sum(len(v) for g in guides.values() for v in g.values())} edits in {len(guides)} guides; "
              + ("every file reproduced" + (" (but the left-out section edits)" if dropped else "")
                 if not bad else f"NOT reproduced: {bad}"))
        return 1 if bad else 0
    changed, problems = [], []
    for path in layout.files():
        text = path.read_text(encoding="utf-8")
        new = finish(path.name, text, None, problems)
        if new != text:
            changed.append(path)
            if not args.check:
                path.write_text(new, encoding="utf-8")
    for p in problems:
        print("stale: " + p)
    for p in changed:
        print(("would change " if args.check else "wrote ") + str(p.relative_to(ROOT)))
    return 1 if (args.check and (changed or problems)) else 0


if __name__ == "__main__":
    sys.exit(main())
