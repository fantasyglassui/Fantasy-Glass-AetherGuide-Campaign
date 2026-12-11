"""Make, check and play guides outside the game (8.0, 8147).

One command for the whole content workflow. It reuses the repo's own tools and
the engine's simulator; it adds no rules of its own that the game doesn't have.

  python3 tools/studio.py new ID --title TITLE [--faction Both] [--levels 10-20] [--out PATH]
        A guide skeleton to fill in (default tools/drafts/ID.lua: tools/ isn't
        shipped, so a draft never ends up in a release by accident).
  python3 tools/studio.py validate FILE... [--engine PATH]
        Load each file and check every guide: the engine's own import rules
        (RouteCodec.lua, the same check the game runs on an imported route),
        unique ids, a next guide that exists, quests finished and handed in
        only after they are taken. Campaign route files also get
        tools/verify.py's structure checks.
  python3 tools/studio.py simulate FILE... --engine PATH
        Play every guide in the files with the engine's tests/simulate.lua:
        fails on a stuck step or a Lua error.
  python3 tools/studio.py build [--check] [--full --questiedb Q --att ATT --starter S] [--dry-run]
        Rewrite the catalog and family TOCs (tools/layout.py) and run
        tests/check.sh. --full first regenerates every file, in the order
        tools/README.md ("Regenerate everything") gives.
  python3 tools/studio.py diff [--since TAG] [FILE...]
        What changed in every guide since the last release tag (default: the
        newest v* tag): guides added or gone, steps, quests in and out.

--engine (or the ENGINE variable) is an engine checkout; by default
../Fantasy-Glass-AetherGuide when it exists.
"""
import argparse
import difflib
import glob
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

ACTIONS = {"LEARN_PROFESSION", "TRAIN_RANK", "SKILL_TARGET", "GATHER_LOOP", "GATHER", "CRAFT", "LEARN_RECIPE",
           "EVENT_WAIT", "HANDIN", "CHECKLIST", "ACQUIRE", "EQUIP", "REPUTATION", "ATTUNE", "INSTANCE", "BOSS",
           "ENCHANT", "ACCEPT", "COMPLETE", "TURNIN", "TRAVEL", "HEARTH", "GRIND", "BUY", "TRAIN", "FLY"}


class StudioError(Exception):
    pass


# ---------------------------------------------------------------------------
# Reading guide files
# ---------------------------------------------------------------------------
LOADER = r"""
guides = {}
local function anything()
    local t
    t = setmetatable({}, { __index = function() return t end, __call = function() return t end })
    return t
end
local stub = anything()
AetherGuide = setmetatable({ API_VERSION = 1, L = setmetatable({}, { __index = function(_, k) return k end }) },
    { __index = function() return stub end })
function AetherGuide:RegisterGuide(g) guides[#guides + 1] = g; return true end
"""


def _py(v, depth=0):
    """A Lua value (lupa) as plain Python: tables with keys 1..n become lists."""
    from lupa import lua_type
    if lua_type(v) != "table":
        return v
    if depth > 30:
        raise StudioError("guide data nested too deep")
    items = list(v.items())
    keys = [k for k, _ in items]
    if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
        return [_py(x, depth + 1) for _, x in sorted(items, key=lambda kv: kv[0])]
    return {k: _py(x, depth + 1) for k, x in items}


def load_guides(path):
    """Every guide a Lua file registers, as dicts (steps and choices as lists)."""
    from lupa import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(LOADER)
    path = pathlib.Path(path)
    try:
        chunk = lua.eval("function(src, name) return assert((loadstring or load)(src, name)) end")(path.read_text(), "@" + path.name)
        chunk("AetherGuide_Studio", lua.table())
    except Exception as err:  # lupa raises LuaError / LuaSyntaxError
        first = str(err).strip().splitlines()[0] if str(err).strip() else repr(err)
        raise StudioError(f"{path}: doesn't load: {first}") from None
    out = []
    for g in lua.globals().guides.values():
        g = _py(g)
        if isinstance(g.get("steps"), dict) and not g["steps"]:
            g["steps"] = []
        out.append(g)
    return out


def guide_files(root=ROOT):
    """Every Lua file in the campaign families and the packs that registers a guide."""
    out = []
    for p in sorted(pathlib.Path(root).glob("AetherGuide_Campaign_*/*.lua")) + sorted(pathlib.Path(root).glob("packs/*/*.lua")):
        try:
            text = p.read_text(errors="replace")
        except OSError:
            continue
        if "RegisterGuide(" in text:
            out.append(p)
    return out


def find_engine(given=None):
    for cand in (given, os.environ.get("ENGINE"), ROOT.parent / "Fantasy-Glass-AetherGuide"):
        if cand and (pathlib.Path(cand) / "RouteCodec.lua").exists():
            return pathlib.Path(cand).resolve()
    return None


# ---------------------------------------------------------------------------
# new
# ---------------------------------------------------------------------------
SKELETON = '''-- {name}
-- A guide draft made by tools/studio.py new. Fill in the steps, then:
--   python3 tools/studio.py validate {rel}
--   python3 tools/studio.py simulate {rel} --engine ../Fantasy-Glass-AetherGuide
-- Every quest id, map and position must come from the data (QuestieDB,
-- AllTheThings or what was seen in game), never from memory.
if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end

AetherGuide:RegisterGuide({{
    id = {id},
    title = {title},
    category = {category},
    faction = {faction},
    minLevel = {lo},
    maxLevel = {hi},
    steps = {{
        -- {{ action = "ACCEPT", questId = 0, zoneMapId = 0, x = 0, y = 0, note = "Who gives it and where." }},
        -- {{ action = "COMPLETE", questId = 0, zoneMapId = 0, x = 0, y = 0 }},
        -- {{ action = "TURNIN", questId = 0, zoneMapId = 0, x = 0, y = 0 }},
        {{ action = "TRAVEL", zoneMapId = {map}, x = 50, y = 50, note = "Replace this step with the first real one." }},
    }},
}})
'''


def lua_str(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def cmd_new(args):
    if not re.match(r"^[A-Za-z0-9_.-]{1,200}$", args.id):
        raise StudioError("the id can have letters, digits, _ . and - only")
    lo, hi = 1, 60
    if args.levels:
        m = re.match(r"^(\d+)-(\d+)$", args.levels)
        if not m or not 1 <= int(m.group(1)) <= int(m.group(2)) <= 255:
            raise StudioError("levels are like 10-20")
        lo, hi = int(m.group(1)), int(m.group(2))
    if args.faction not in ("Alliance", "Horde", "Both"):
        raise StudioError("faction is Alliance, Horde or Both")
    out = pathlib.Path(args.out) if args.out else HERE / "drafts" / f"{args.id}.lua"
    if out.exists() and not args.force:
        raise StudioError(f"{out} exists already (--force to replace it)")
    try:
        rel = out.resolve().relative_to(ROOT)
    except ValueError:
        rel = out
    text = SKELETON.format(name=out.name, rel=rel, id=lua_str(args.id), title=lua_str(args.title),
                           category=lua_str(args.category), faction=lua_str(args.faction), lo=lo, hi=hi, map=args.map)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print(f"Wrote {rel}")
    return 0


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------
ENGINE_CHECK = r"""
local engine, file = ...
AetherGuide = {}
assert(loadfile(engine .. "/RouteCodec.lua"))("AetherGuide", {})
local E = AetherGuide
local guides = {}
local env = setmetatable({}, { __index = _G })
local function anything()
    local t
    t = setmetatable({}, { __index = function() return t end, __call = function() return t end })
    return t
end
local stub = anything()
env.AetherGuide = setmetatable({ API_VERSION = 1, L = setmetatable({}, { __index = function(_, k) return k end }) },
    { __index = function() return stub end })
function env.AetherGuide:RegisterGuide(g) guides[#guides + 1] = g; return true end
local chunk, err = loadfile(file)
if not chunk then print("LOAD\t" .. tostring(err)); os.exit(0) end
setfenv(chunk, env)
local ok, lerr = pcall(chunk, "AetherGuide_Studio", {})
if not ok then print("LOAD\t" .. tostring(lerr)); os.exit(0) end
for _, g in ipairs(guides) do
    local good, why = E:ValidateRouteData(g)
    if not good then print("BAD\t" .. tostring(g.id) .. "\t" .. tostring(why):gsub("\n", " ")) end
end
print("COUNT\t" .. #guides)
"""


def engine_problems(engine, path):
    """The engine's import rules (RouteCodec.lua's ValidateRouteData) for each guide."""
    with tempfile.NamedTemporaryFile("w", suffix=".lua", delete=False) as f:
        f.write(ENGINE_CHECK)
        script = f.name
    try:
        res = subprocess.run(["lua5.1", script, str(engine), str(pathlib.Path(path).resolve())],
                             capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(script)
    problems = []
    for line in res.stdout.splitlines():
        parts = line.split("\t")
        if parts[0] == "LOAD":
            problems.append(f"doesn't load in Lua 5.1: {parts[1]}")
        elif parts[0] == "BAD":
            why = re.sub(r"^.*?RouteCodec\.lua:\d+: ", "", parts[2])
            problems.append(f"{parts[1]}: the game would refuse it: {why}")
    if res.returncode != 0:
        problems.append(f"the engine check failed: {res.stderr.strip()[-300:]}")
    return problems


def guide_problems(guides, known_ids=()):
    """Checks that need no data: ids, next guides, actions and quest order."""
    problems = []
    ids = [g.get("id") for g in guides]
    every = set(ids) | set(known_ids)
    seen = set()
    for g in guides:
        gid = g.get("id")
        if not isinstance(gid, str) or not gid:
            problems.append("a guide has no id")
            continue
        if gid in seen:
            problems.append(f"{gid}: two guides have this id")
        seen.add(gid)
        if not isinstance(g.get("title"), str) or not g["title"].strip():
            problems.append(f"{gid}: no title")
        nxt = g.get("nextGuideId")
        if nxt and nxt not in every:
            problems.append(f"{gid}: its next guide {nxt} isn't in these files")
        steps = g.get("steps")
        if not isinstance(steps, list) or not steps:
            problems.append(f"{gid}: no steps")
            continue
        taken = set()
        for i, s in enumerate(steps, 1):
            if not isinstance(s, dict):
                problems.append(f"{gid} #{i}: not a step")
                continue
            a, q = s.get("action"), s.get("questId")
            if a not in ACTIONS:
                problems.append(f"{gid} #{i}: unknown action {a}")
            # A quest handed in that a later step takes: the order is wrong. (One
            # taken before this guide, or never taken here, is fine: it can
            # come from an earlier guide.)
            if a == "ACCEPT" and q:
                taken.add(q)
            if a in ("COMPLETE", "TURNIN") and q and q not in taken:
                if any(isinstance(s2, dict) and s2.get("action") == "ACCEPT" and s2.get("questId") == q for s2 in steps[i:]):
                    problems.append(f"{gid} #{i}: {a} {q} comes before the step that takes it")
    return problems


def cmd_validate(args):
    engine = find_engine(args.engine)
    if not engine:
        print("(no engine checkout: the game's import rules are skipped; give --engine)")
    import verify
    route_files = {p.resolve() for p in verify.route_files()}
    loaded, bad = {}, 0
    for f in args.files:
        try:
            loaded[f] = load_guides(f)
        except StudioError as err:
            print(f"FAIL {err}")
            bad += 1
    every = {g.get("id") for gs in loaded.values() for g in gs}
    for f, guides in loaded.items():
        problems = guide_problems(guides, every)
        if engine:
            problems += engine_problems(engine, f)
        if pathlib.Path(f).resolve() in route_files:
            vp = []
            verify.check_structure(pathlib.Path(f).name, verify.load_guides(pathlib.Path(f)), vp)
            problems += vp
        if problems:
            bad += 1
            print(f"FAIL {f}: {len(guides)} guides, {len(problems)} problems")
            for p in problems[:40]:
                print(f"  {p}")
            if len(problems) > 40:
                print(f"  ...and {len(problems) - 40} more")
        else:
            print(f"ok   {f}: {len(guides)} guides")
    return 1 if bad else 0


# ---------------------------------------------------------------------------
# simulate
# ---------------------------------------------------------------------------
SUMMARY = re.compile(r"(\d+) steps played, (\d+) stuck, (\d+) Lua errors")


def simulate(engine, files, env=None):
    """(steps, stuck, errors, output) from the engine's simulator."""
    res = subprocess.run(["lua5.1", "tests/simulate.lua"] + [str(pathlib.Path(f).resolve()) for f in files],
                         cwd=engine, capture_output=True, text=True, env=dict(os.environ, **(env or {})), timeout=3600)
    m = None
    for m in SUMMARY.finditer(res.stdout):
        pass
    if not m:
        raise StudioError("the simulator gave no summary:\n" + (res.stdout + res.stderr)[-1500:])
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), res.stdout


def cmd_simulate(args):
    engine = find_engine(args.engine)
    if not engine:
        raise StudioError("simulate needs an engine checkout: --engine PATH")
    steps, stuck, errors, out = simulate(engine, args.files, {"SIM_STRICT": "1"} if args.strict else None)
    if args.verbose or stuck or errors:
        sys.stdout.write(out)
    print(f"{steps} steps played, {stuck} stuck, {errors} Lua errors")
    return 1 if stuck or errors else 0


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------
def regenerate_commands(q, att, starter, readme=HERE / "README.md"):
    """The generator commands from tools/README.md, "Regenerate everything", in order."""
    text = readme.read_text()
    m = re.search(r"^## Regenerate everything\s*$.*?^```\s*$(.*?)^```", text, re.S | re.M)
    if not m:
        raise StudioError("tools/README.md has no \"Regenerate everything\" block")
    subs = {"$Q": q, "$S": starter, "$ATT": att, "$AW": "tools/data/att_world.json"}
    out = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line.startswith("python3 "):
            continue
        for k in sorted(subs, key=len, reverse=True):
            line = line.replace(k, str(subs[k]))
        if "../Fantasy-Glass-AetherGuide/AetherGuide_Starter" in line:
            line = line.replace("../Fantasy-Glass-AetherGuide/AetherGuide_Starter", str(starter))
        words = []
        for w in line.split():
            hits = sorted(glob.glob(w)) if any(c in w for c in "*?[") else []
            words += hits or [w]
        out.append(words)
    return out


def run(cmd, dry):
    print("$ " + " ".join(cmd))
    if dry:
        return 0
    return subprocess.run(cmd, cwd=ROOT).returncode


def cmd_build(args):
    steps = []
    if args.full:
        if not (args.questiedb and args.att and args.starter):
            raise StudioError("--full needs --questiedb, --att and --starter")
        steps += regenerate_commands(args.questiedb, args.att, args.starter)
    steps.append(["python3", "tools/layout.py"] + (["--check"] if args.check else []))
    steps.append(["bash", "tests/check.sh"])
    for cmd in steps:
        code = run(cmd, args.dry_run)
        if code:
            print(f"Stopped: {' '.join(cmd)} failed")
            return code
    return 0


# ---------------------------------------------------------------------------
# diff
# ---------------------------------------------------------------------------
def last_release(root=ROOT):
    res = subprocess.run(["git", "tag", "--list", "v*", "--sort=-v:refname"], cwd=root, capture_output=True, text=True)
    tags = [t for t in res.stdout.split() if t]
    if not tags:
        raise StudioError("no release tag (v*) to compare with: give --since")
    return tags[0]


def quests(g):
    return {s.get("questId") for s in g.get("steps") or [] if isinstance(s, dict) and s.get("questId")}


def compare(old, new):
    """Lines saying what changed between two {id: guide} maps."""
    lines = []
    for gid in list(new) + [g for g in old if g not in new]:
        a, b = old.get(gid), new.get(gid)
        if a is None:
            lines.append(f"  {gid}: new guide, {len(b.get('steps') or [])} steps")
            continue
        if b is None:
            lines.append(f"  {gid}: gone")
            continue
        if a == b:
            continue
        sa, sb = a.get("steps") or [], b.get("steps") or []
        line = f"  {gid}: {len(sa)} -> {len(sb)} steps"
        qa, qb = quests(a), quests(b)
        if qb - qa:
            line += f"; quests in {sorted(qb - qa)}"
        if qa - qb:
            line += f"; quests out {sorted(qa - qb)}"
        if qa == qb:
            ops = difflib.SequenceMatcher(None, [repr(x) for x in sa], [repr(x) for x in sb], autojunk=False).get_opcodes()
            changed = sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in ops if tag != "equal")
            line += f"; same quests, {changed} steps differ" if sa != sb else "; same steps, guide details changed"
        lines.append(line)
    return lines


def cmd_diff(args):
    tag = args.since or last_release()
    files = [pathlib.Path(f).resolve() for f in args.files] if args.files else guide_files()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="studio_diff_"))
    try:
        arc = subprocess.run(["git", "archive", tag], cwd=ROOT, capture_output=True)
        if arc.returncode:
            raise StudioError(f"git archive {tag}: {arc.stderr.decode().strip()}")
        subprocess.run(["tar", "-x", "-C", str(tmp)], input=arc.stdout, check=True)
        old_files = {p.relative_to(tmp) for p in guide_files(tmp)}
        new_rel = {f.relative_to(ROOT) for f in files}
        any_change = False
        for rel in sorted(new_rel | (old_files if not args.files else set())):
            old = {g["id"]: g for g in load_guides(tmp / rel)} if (tmp / rel).exists() else {}
            new = {g["id"]: g for g in load_guides(ROOT / rel)} if (ROOT / rel).exists() else {}
            lines = compare(old, new)
            if lines:
                any_change = True
                print(f"{rel}:" + ("" if (tmp / rel).exists() else " (new file)") + ("" if (ROOT / rel).exists() else " (gone)"))
                print("\n".join(lines))
        if not any_change:
            print(f"No guide changed since {tag}.")
        else:
            print(f"(compared with {tag})")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(prog="tools/studio.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new", help="a guide skeleton to fill in")
    p.add_argument("id")
    p.add_argument("--title", required=True)
    p.add_argument("--faction", default="Both")
    p.add_argument("--levels")
    p.add_argument("--category", default="Drafts")
    p.add_argument("--map", type=int, default=1429, help="the map of the placeholder step (default 1429)")
    p.add_argument("--out")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("validate", help="check guide files")
    p.add_argument("files", nargs="+")
    p.add_argument("--engine")
    p = sub.add_parser("simulate", help="play guide files in the engine's simulator")
    p.add_argument("files", nargs="+")
    p.add_argument("--engine")
    p.add_argument("--strict", action="store_true", help="strict route order (SIM_STRICT=1)")
    p.add_argument("-v", "--verbose", action="store_true")
    p = sub.add_parser("build", help="catalog, TOCs and the repo checks (with --full, every generator first)")
    p.add_argument("--check", action="store_true")
    p.add_argument("--full", action="store_true")
    p.add_argument("--questiedb")
    p.add_argument("--att")
    p.add_argument("--starter")
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("diff", help="what changed since the last release")
    p.add_argument("files", nargs="*")
    p.add_argument("--since")
    args = ap.parse_args(argv)
    try:
        return {"new": cmd_new, "validate": cmd_validate, "simulate": cmd_simulate, "build": cmd_build,
                "diff": cmd_diff}[args.cmd](args)
    except StudioError as err:
        print(f"studio: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
