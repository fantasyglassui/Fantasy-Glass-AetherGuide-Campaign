"""Content release engineering (9.0): what a release of the guides is, what
changed since the last one, and what that means for players.

    python3 tools/content_release.py manifest --out guide-manifest.json [--version 9.0.0]
    python3 tools/content_release.py compare OLD.json NEW.json
    python3 tools/content_release.py migrate check OLD.json NEW.json
    python3 tools/content_release.py migrate set GUIDE OLD_STEP NEW_STEP
    python3 tools/content_release.py migrate retire GUIDE OLD_STEP
    python3 tools/content_release.py digest OLD.json NEW.json [--names QuestNames.lua]
    python3 tools/content_release.py scenarios --characters chars.json [--covered covered.json]
    python3 tools/content_release.py minimize FILE.lua GUIDE_ID --out small.lua

manifest (9111)   every packaged guide (the campaign's route families and every
                  pack, as tools/build_content.py packages them): a stable id
                  for each step, a hash of the guide and of each step, and what
                  the guide depends on (its module and that module's
                  dependencies, the next guide, quests it needs from elsewhere).
                  The same content always gives the same manifest.
compare           guides and steps added, removed or changed between two manifests.
migrate (9112)    tools/data/step_migrations.json maps a step id that went away to
                  the step that replaces it (or retires it on purpose). check lists
                  steps that went away with no mapping (with the likely
                  replacement when there is exactly one), ambiguous ones (more
                  than one likely replacement) and mappings whose target doesn't
                  exist; it fails on any of them, so nothing ships unmapped.
digest (9120)     the changes as a short list a player can read: which guides
                  changed, the quests that came in or went out, and where
                  progress on a removed step moves to.
scenarios (9116)  from candidate test characters, the fewest that exercise every
                  guide condition (faction, race, class, route choice) no test
                  covers yet; conditions no candidate can reach are listed.
minimize (9117)   cuts a guide that fails tools/verify.py's checks down to the
                  fewest steps that still fail the same way, and writes them as
                  a guide file to attach to a report.
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build_content  # noqa: E402

MIGRATIONS = HERE / "data" / "step_migrations.json"
CONDITIONS = ("faction", "race", "class", "choice")

# A permissive stand-in for the engine: guide files run as they do in the
# game, RegisterGuide and RegisterPack are recorded, everything else does nothing.
STUB = r'''
guides, packs, errors = {}, {}, {}
print = function() end
local sink
local function mk() return setmetatable({}, sink) end
sink = { __index = function(t, k) local v = mk(); rawset(t, k, v); return v end,
         __call = function() return nil end,
         __concat = function(a, b) return tostring(a) .. tostring(b) end,
         __tostring = function() return "" end }
AetherGuide = setmetatable({ API_VERSION = 1, contentCoreCompatible = true, ENGINE_VERSION = 99999 }, sink)
AetherGuide.L = setmetatable({}, { __index = function(_, k) return k end })
function AetherGuide:RegisterGuide(g) guides[#guides + 1] = g; return true end
function AetherGuide:RegisterPack(p) packs[#packs + 1] = p; return true end
function run(name, src)
  local fn, err = (loadstring or load)(src, "@" .. name)
  if not fn then errors[#errors + 1] = name .. ": " .. tostring(err); return end
  local ok, e = pcall(fn, "AetherGuide", {})
  if not ok then errors[#errors + 1] = name .. ": " .. tostring(e) end
end
'''


class ReleaseError(Exception):
    pass


def to_py(v):
    """A Lua value as plain Python: a table with keys 1..n is a list."""
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if callable(v) and not hasattr(v, "items"):
        return "<function>"
    try:
        items = list(v.items())
    except Exception:  # noqa: BLE001 - a Lua function or userdata
        return "<function>"
    keys = [k for k, _ in items]
    if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
        return [to_py(x) for _, x in sorted(items)]
    return {str(k): to_py(x) for k, x in items}


def load_modules(root=ROOT):
    """[(module, folder, toc path, toc meta, [guide dicts], [errors])] in load order."""
    from lupa import LuaRuntime
    if root != ROOT:
        build_content.ROOT = pathlib.Path(root)
    try:
        sources = build_content.sources()
    finally:
        build_content.ROOT = ROOT
    out = []
    for name, folder, toc, _ in sources:
        meta, files = build_content.read_toc(toc)
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute(STUB)
        run = lua.globals().run
        for f in files:
            run(f"{name}/{f}", (folder / f).read_text(encoding="utf-8"))
        g = lua.globals()
        guides = []
        for gd in g.guides.values():
            guides.append(to_py(gd))
        out.append((name, folder, toc, meta, guides, list(g.errors.values())))
    return out


def canon(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(v):
    return hashlib.sha256(canon(v).encode("utf-8")).hexdigest()


def step_base(s):
    """A step's identity without its place in the guide."""
    if isinstance(s.get("stepId"), str) and s["stepId"]:
        return "id:" + s["stepId"]
    action = s.get("action") or "?"
    if s.get("questId"):
        base = f"{action}:q{s['questId']}"
    elif s.get("itemId"):
        base = f"{action}:i{s['itemId']}"
    else:
        x, y = s.get("x"), s.get("y")
        where = f"{round(x)},{round(y)}" if isinstance(x, (int, float)) and isinstance(y, (int, float)) else "-"
        base = f"{action}:m{s.get('zoneMapId') or 0}@{where}"
    if s.get("choice"):
        base += f"/{s['choice']}"
    return base


def step_ids(steps):
    """A stable id for each step: what it is (action and quest, item or rounded
    place, its route choice) and which time that comes up in the guide. Moving
    other steps around doesn't change it."""
    seen, out = {}, []
    for s in steps:
        b = step_base(s)
        seen[b] = seen.get(b, 0) + 1
        out.append(b if b.startswith("id:") else f"{b}#{seen[b]}")
    return out


def external_quests(steps):
    """Quests a guide needs that it doesn't hand in itself (its `pre` lists)."""
    own = {s.get("questId") for s in steps if s.get("action") == "TURNIN"}
    need = set()
    for s in steps:
        for q in s.get("pre") or []:
            if isinstance(q, int) and q not in own:
                need.add(q)
    return sorted(need)


def conditions(g, s):
    out = {}
    for k in CONDITIONS:
        v = s.get(k)
        if v is not None:
            out[k] = sorted(v) if isinstance(v, list) else v
    return out


def manifest(root=ROOT, version=None):
    mods = load_modules(root)
    deps_of = {}
    modules, guides, problems = {}, {}, []
    for name, folder, toc, meta, gl, errors in mods:
        deps = [d.strip() for d in meta.get("Dependencies", "").split(",") if d.strip() and d.strip() != "AetherGuide"]
        deps_of[name] = deps
        files = [folder / f for f in build_content.read_toc(toc)[1]]
        h = hashlib.sha256()
        for f in files:
            h.update(f.name.encode() + b"\0" + f.read_bytes())
        modules[name] = {"version": meta.get("Version", ""), "deps": deps, "hash": h.hexdigest(),
                         "guides": sorted(g["id"] for g in gl)}
        problems += [f"{name}: {e}" for e in errors]
        for g in gl:
            if g["id"] in guides:
                problems.append(f"{name}: guide {g['id']} is also in {guides[g['id']]['module']}")
                continue
            steps = g.get("steps") or []
            ids = step_ids(steps)
            guides[g["id"]] = {
                "module": name, "title": g.get("title"), "category": g.get("category"), "faction": g.get("faction"),
                "minLevel": g.get("minLevel"), "maxLevel": g.get("maxLevel"), "hash": digest(g),
                "choices": [{"group": c.get("group"), "options": [o.get("id") for o in c.get("options") or []]}
                            for c in g.get("choices") or []],
                "steps": [{"id": i, "hash": digest(s), "action": s.get("action"), "questId": s.get("questId"),
                           **({"when": conditions(g, s)} if conditions(g, s) else {})} for i, s in zip(ids, steps)],
                "deps": {"next": g.get("nextGuideId"), "quests": external_quests(steps)},
            }
    # Every module a guide's module needs, in order (its own first).
    for gid, g in guides.items():
        chain, todo = [], [g["module"]]
        while todo:
            m = todo.pop(0)
            if m not in chain:
                chain.append(m)
                todo += deps_of.get(m, [])
        g["deps"]["modules"] = chain
    for gid, g in guides.items():
        nxt = g["deps"]["next"]
        if nxt and nxt not in guides:
            problems.append(f"{gid}: next guide {nxt} isn't packaged")
    out = {"version": version or "", "guides": dict(sorted(guides.items())), "modules": modules, "problems": problems}
    out["hash"] = digest({"guides": {k: v["hash"] for k, v in out["guides"].items()}})
    return out


def compare(old, new):
    """{ added, removed, changed: { gid: { steps_added, steps_removed, steps_changed, quests_added, quests_dropped, title } } }"""
    a, b = old["guides"], new["guides"]
    out = {"added": sorted(set(b) - set(a)), "removed": sorted(set(a) - set(b)), "changed": {}}
    for gid in sorted(set(a) & set(b)):
        if a[gid]["hash"] == b[gid]["hash"]:
            continue
        sa = {s["id"]: s for s in a[gid]["steps"]}
        sb = {s["id"]: s for s in b[gid]["steps"]}
        qa = {s["questId"] for s in a[gid]["steps"] if s.get("questId")}
        qb = {s["questId"] for s in b[gid]["steps"] if s.get("questId")}
        out["changed"][gid] = {
            "steps_added": [i for i in sb if i not in sa],
            "steps_removed": [i for i in sa if i not in sb],
            "steps_changed": [i for i in sb if i in sa and sa[i]["hash"] != sb[i]["hash"]],
            "quests_added": sorted(qb - qa), "quests_dropped": sorted(qa - qb),
            "title": (a[gid]["title"], b[gid]["title"]) if a[gid]["title"] != b[gid]["title"] else None,
        }
    return out


# ---------------------------------------------------------------------------
# 9112: step migrations
# ---------------------------------------------------------------------------
def load_migrations(path=None):
    p = pathlib.Path(path or MIGRATIONS)
    if not p.exists():
        return {"about": "", "guides": {}}
    return json.loads(p.read_text(encoding="utf-8"))


def save_migrations(data, path=None):
    p = pathlib.Path(path or MIGRATIONS)
    data.setdefault("about", "Old step id -> the step that replaces it (null: retired on purpose), per guide. "
                             "Edit with tools/content_release.py migrate; checked before shipping.")
    data["guides"] = {g: dict(sorted(m.items())) for g, m in sorted(data.get("guides", {}).items())}
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def candidates(old_step, new_steps):
    """New steps that could replace a removed one: same action and quest (or item), any occurrence."""
    def key(sid):
        return re.sub(r"#\d+$", "", sid).split("@")[0]
    k = key(old_step)
    return [s["id"] for s in new_steps if key(s["id"]) == k]


def check_migrations(old, new, mapping):
    """{ unmapped: [(gid, step, suggestion)], ambiguous: [(gid, step, [candidates])], bad: [(gid, step, why)] }"""
    out = {"unmapped": [], "ambiguous": [], "bad": []}
    maps = mapping.get("guides", {})
    for gid, og in old["guides"].items():
        ng = new["guides"].get(gid)
        m = maps.get(gid, {})
        if ng is None:
            continue                     # a whole guide went: compare says so
        new_ids = {s["id"] for s in ng["steps"]}
        for s in og["steps"]:
            sid = s["id"]
            if sid in new_ids:
                continue
            if sid in m:
                target = m[sid]
                if isinstance(target, list):
                    if len(target) != 1:
                        out["ambiguous"].append((gid, sid, target))
                        continue
                    target = target[0]
                if target is not None and target not in new_ids:
                    out["bad"].append((gid, sid, f"its target {target} isn't in the new guide"))
                continue
            c = candidates(sid, ng["steps"])
            if len(c) > 1:
                out["ambiguous"].append((gid, sid, c))
            else:
                out["unmapped"].append((gid, sid, c[0] if c else None))
    for gid, m in maps.items():
        if gid not in new["guides"] and gid in old["guides"]:
            continue
        if gid not in old["guides"] and gid not in new["guides"]:
            out["bad"].append((gid, "*", "no such guide"))
    return out


def set_migration(guide, old_step, new_step, path=None):
    if new_step is not None and not isinstance(new_step, str):
        raise ReleaseError("map to one step id, or retire the step")
    data = load_migrations(path)
    data.setdefault("guides", {}).setdefault(guide, {})[old_step] = new_step
    save_migrations(data, path)


# ---------------------------------------------------------------------------
# 9120: the release digest
# ---------------------------------------------------------------------------
def quest_names(path):
    names = {}
    if path and pathlib.Path(path).exists():
        for m in re.finditer(r'\[(\d+)\]\s*=\s*"((?:[^"\\]|\\.)*)"', pathlib.Path(path).read_text(encoding="utf-8")):
            names[int(m.group(1))] = m.group(2).replace('\\"', '"')
    return names


def digest_lines(old, new, mapping=None, names=None):
    names = names or {}
    mapping = mapping or {"guides": {}}
    diff = compare(old, new)

    def q(qid):
        return names.get(qid) or f"quest {qid}"

    def title(gid, m):
        return m["guides"][gid].get("title") or gid

    lines = []
    for gid in diff["added"]:
        lines.append(f"New guide: {title(gid, new)}.")
    for gid in diff["removed"]:
        lines.append(f"Removed guide: {title(gid, old)}. If you were following it, pick another guide.")
    for gid, c in diff["changed"].items():
        parts = []
        n_add, n_del, n_chg = len(c["steps_added"]), len(c["steps_removed"]), len(c["steps_changed"])
        counts = [f"{n} {w}" for n, w in ((n_add, "new steps" if n_add != 1 else "new step"),
                                          (n_del, "steps removed" if n_del != 1 else "step removed"),
                                          (n_chg, "steps updated" if n_chg != 1 else "step updated")) if n]
        if c["title"]:
            parts.append(f"now called {c['title'][1]}")
        if counts:
            parts.append(", ".join(counts))
        if c["quests_added"]:
            parts.append("new quests: " + ", ".join(q(x) for x in c["quests_added"][:8]) +
                         (" and more" if len(c["quests_added"]) > 8 else ""))
        if c["quests_dropped"]:
            parts.append("no longer in it: " + ", ".join(q(x) for x in c["quests_dropped"][:8]) +
                         (" and more" if len(c["quests_dropped"]) > 8 else ""))
        if not parts:
            parts.append("small fixes to notes and places")
        lines.append(f"{title(gid, new)}: " + "; ".join(parts) + ".")
        m = mapping.get("guides", {}).get(gid, {})
        moved = [(s, m[s]) for s in c["steps_removed"] if s in m]
        for old_step, target in moved[:5]:
            what = describe_step(old_step, names)
            if target:
                lines.append(f"  If you were at {what}, you continue at {describe_step(target, names)}.")
            else:
                lines.append(f"  {what[0].upper() + what[1:]} was taken out; you continue with the next step.")
    return lines


ACTIONS = {"ACCEPT": "picking up", "TURNIN": "handing in", "COMPLETE": "doing", "TRAVEL": "travelling",
           "FLY": "flying", "HEARTH": "using your Hearthstone", "TRAIN": "training", "GRIND": "levelling",
           "BUY": "buying"}


def describe_step(sid, names):
    m = re.match(r"^([A-Z_]+):q(\d+)", sid)
    if m:
        qid = int(m.group(2))
        return f"{ACTIONS.get(m.group(1), m.group(1).lower())} {names.get(qid) or f'quest {qid}'}"
    a = sid.split(":")[0]
    return f"the {ACTIONS.get(a, a.lower())} step"


# ---------------------------------------------------------------------------
# 9116: coverage-driven scenario selection
# ---------------------------------------------------------------------------
def condition_atoms(m):
    """Every condition a guide or step puts on the player: { atom: [where] }.
    Atoms: ("faction", F), ("race", R), ("class", C), ("choice", guide, option)."""
    atoms = {}

    def add(a, where):
        atoms.setdefault(a, []).append(where)
    for gid, g in m["guides"].items():
        if g.get("faction") in ("Alliance", "Horde"):
            add(("faction", g["faction"]), gid)
        for c in g.get("choices") or []:
            for o in c["options"]:
                add(("choice", gid, o), gid)
        for s in g["steps"]:
            for k, v in (s.get("when") or {}).items():
                if k == "choice":
                    continue
                for x in (v if isinstance(v, list) else [v]):
                    add((k, x), f"{gid} {s['id']}")
    return atoms


def guide_side(m, gid):
    f = m["guides"][gid].get("faction")
    return f if f in ("Alliance", "Horde") else None


def select_scenarios(m, characters, covered=()):
    """The fewest scenarios (a candidate character, plus at most one option per
    route choice) that reach every condition atom not in covered.
    Returns { scenarios: [{ character, choices }], unreachable: [atom] }."""
    atoms = condition_atoms(m)
    todo = {a for a in atoms if atom_key(a) not in set(covered)}
    choice_atoms = sorted(a for a in todo if a[0] == "choice")
    plain = {a for a in todo if a[0] != "choice"}

    def reaches(ch, a):
        k = a[0]
        if k == "faction":
            return ch.get("faction") == a[1]
        if k == "race":
            return ch.get("race") == a[1]
        if k == "class":
            return ch.get("class") == a[1]
        return False
    picked = []
    while plain:
        best = max(characters, key=lambda ch: (sum(1 for a in plain if reaches(ch, a)), -characters.index(ch)), default=None)
        gain = {a for a in plain if best and reaches(best, a)}
        if not gain:
            break
        picked.append({"character": best, "choices": {}})
        plain -= gain
    unreachable = sorted(plain)
    # Each route choice option on some scenario of its guide's faction.
    for a in choice_atoms:
        _, gid, opt = a
        side = guide_side(m, gid)
        group = next((c["group"] for c in m["guides"][gid]["choices"] if opt in c["options"]), None)
        key = f"{gid}/{group}"
        home = next((s for s in picked if (side is None or s["character"].get("faction") == side) and key not in s["choices"]), None)
        if home is None:
            # Another run of a character already picked, before a new one.
            ch = next((x["character"] for x in picked if side is None or x["character"].get("faction") == side), None) \
                or next((c for c in characters if side is None or c.get("faction") == side), None)
            if ch is None:
                unreachable.append(a)
                continue
            home = {"character": ch, "choices": {}}
            picked.append(home)
        home["choices"][key] = opt
    return {"scenarios": picked, "unreachable": sorted(unreachable)}


def atom_key(a):
    return ":".join(str(x) for x in a)


# ---------------------------------------------------------------------------
# 9117: minimal failing guide
# ---------------------------------------------------------------------------
def signature(problem):
    """A problem without the guide id, step numbers and route option, so the same failure matches when steps move."""
    p, n = re.subn(r"^\S+ #\d+( \([^)]*\))?:", "STEP:", problem)
    if not n:
        p = re.sub(r"^\S+:", "GUIDE:", p)
    return re.sub(r"#\d+", "#", p)


def structure_problems(g):
    import verify
    h = dict(g)
    h.setdefault("choices", [])
    h["nextGuideId"] = None
    probs = []
    verify.check_structure("minimize", [h], probs)
    return probs


def minimize(g, check=structure_problems, target=None):
    """(steps, problem): the fewest steps of g that still give a problem with
    the same signature as target (default: g's first problem). Delta debugging
    (ddmin): drop halves, then quarters... while the failure stays."""
    probs = check(g)
    if not probs:
        raise ReleaseError(f"{g.get('id')} has no problem to keep")
    want = signature(target or probs[0])

    def fails(steps):
        h = dict(g, steps=steps)
        return any(signature(p) == want for p in check(h))
    steps = list(g["steps"])
    n = 2
    while len(steps) >= 2:
        size = max(1, len(steps) // n)
        chunks = [steps[i:i + size] for i in range(0, len(steps), size)]
        reduced = False
        for i in range(len(chunks)):
            rest = [s for j, c in enumerate(chunks) if j != i for s in c]
            if rest and fails(rest):
                steps, n, reduced = rest, max(n - 1, 2), True
                break
        if not reduced:
            if n >= len(steps):
                break
            n = min(len(steps), n * 2)
    return steps, want


def lua_value(v, indent=""):
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return build_content.lua_str(v)
    if isinstance(v, list):
        return "{ " + ", ".join(lua_value(x) for x in v) + " }"
    parts = []
    for k in sorted(v):
        key = k if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k) else f"[{build_content.lua_str(k)}]"
        parts.append(f"{key} = {lua_value(v[k])}")
    return "{ " + ", ".join(parts) + " }"


def guide_file(g, steps, problem, source):
    head = {k: g[k] for k in ("id", "title", "category", "faction", "minLevel", "maxLevel") if g.get(k) is not None}
    head["id"] = g["id"] + "_minimal"
    lines = [f"-- The smallest part of {g['id']} ({source}) that still fails tools/verify.py the same way:",
             f"--   {problem}",
             f"-- {len(steps)} of {len(g['steps'])} steps. Made by tools/content_release.py minimize.",
             "AetherGuide:RegisterGuide({"]
    for k in ("id", "title", "category", "faction", "minLevel", "maxLevel"):
        if k in head:
            lines.append(f"    {k} = {lua_value(head[k])},")
    if g.get("choices"):
        lines.append(f"    choices = {lua_value(g['choices'])},")
    lines.append("    steps = {")
    for s in steps:
        lines.append(f"        {lua_value(s)},")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
def _read(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--version")
    p = sub.add_parser("compare")
    p.add_argument("old")
    p.add_argument("new")
    p = sub.add_parser("migrate")
    p.add_argument("what", choices=["check", "set", "retire"])
    p.add_argument("args", nargs="+")
    p.add_argument("--file")
    p = sub.add_parser("digest")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--names")
    p.add_argument("--file")
    p = sub.add_parser("scenarios")
    p.add_argument("--characters", required=True)
    p.add_argument("--covered")
    p.add_argument("--manifest")
    p = sub.add_parser("minimize")
    p.add_argument("file")
    p.add_argument("guide")
    p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "manifest":
            m = manifest(version=a.version)
            pathlib.Path(a.out).write_text(json.dumps(m, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"{len(m['guides'])} guides in {len(m['modules'])} modules; {len(m['problems'])} problems")
            for x in m["problems"]:
                print("  " + x)
            return 1 if m["problems"] else 0
        if a.cmd == "compare":
            d = compare(_read(a.old), _read(a.new))
            print(json.dumps(d, indent=1))
            return 0
        if a.cmd == "migrate":
            if a.what == "check":
                old, new = map(_read, a.args[:2])
                r = check_migrations(old, new, load_migrations(a.file))
                for gid, sid, sug in r["unmapped"]:
                    print(f"UNMAPPED {gid} {sid}" + (f" (likely {sug})" if sug else " (no likely replacement: retire it?)"))
                for gid, sid, c in r["ambiguous"]:
                    print(f"AMBIGUOUS {gid} {sid}: one of {', '.join(c)}")
                for gid, sid, why in r["bad"]:
                    print(f"BAD {gid} {sid}: {why}")
                n = sum(len(v) for v in r.values())
                print(f"{n} migration problems")
                return 1 if n else 0
            if a.what == "set":
                set_migration(a.args[0], a.args[1], a.args[2], a.file)
            else:
                set_migration(a.args[0], a.args[1], None, a.file)
            return 0
        if a.cmd == "digest":
            for line in digest_lines(_read(a.old), _read(a.new), load_migrations(a.file), quest_names(a.names)):
                print(line)
            return 0
        if a.cmd == "scenarios":
            m = _read(a.manifest) if a.manifest else manifest()
            covered = _read(a.covered) if a.covered else []
            r = select_scenarios(m, _read(a.characters), covered)
            print(json.dumps({"scenarios": r["scenarios"], "unreachable": [atom_key(x) for x in r["unreachable"]]},
                             indent=1, ensure_ascii=False))
            return 0
        if a.cmd == "minimize":
            import verify
            guides = verify.load_guides(pathlib.Path(a.file))
            g = next((x for x in guides if x["id"] == a.guide), None)
            if g is None:
                raise ReleaseError(f"no guide {a.guide} in {a.file}")
            steps, want = minimize(g)
            pathlib.Path(a.out).write_text(guide_file(g, steps, want, a.file), encoding="utf-8")
            print(f"{len(steps)} of {len(g['steps'])} steps still fail: {want}")
            return 0
    except ReleaseError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
