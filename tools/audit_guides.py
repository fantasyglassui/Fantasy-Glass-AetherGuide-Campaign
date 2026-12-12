"""Audit every guide: the campaign's route families, every pack, and the engine's starter routes.

The verifiers (verify.py, packs/verify_packs.py) check structure, order,
prerequisites and quest givers. This looks for what they don't, step by step,
against QuestieDB and Forever's own quest data:

  name       the note talks about a different quest than the step's questId
  objective  a COMPLETE step isn't near anything the quest needs (more than
             OBJECTIVE_FAR map units from the nearest creature or object for
             it in that zone), or the zone has none (and no gameWaypoint);
             a step at AllTheThings' spot for one of the quest's objectives is
             fine (QuestieDB has no spawn for some: Dagun the Ravenous)
  orphan     a quest is picked up and never handed in (in a route file, along
             the default path; in a pack, within its guide)
  stray      a quest is handed in without being picked up first (and isn't a
             quest from an item or the starter routes)
  class      a class-only quest without a class on the step (other classes
             would be sent to it), or a class on the step the quest isn't for
  race       a race-only quest without a race on the step
  level      a quest picked up well above the guide's top level
  zone       a map ID the game doesn't have
  dupe       the same step twice in a row
  text       a note with a placeholder left in it ({...}, nil, TODO)
  after      an objective step after the quest's own turn-in, on the same path
             (the turn-in step can't be done yet, or the objective is wasted)
  excl       two quests the game only lets you take one of (exclusiveTo), both
             picked up on the same path
  reqlevel   a pickup whose minLevel is below the level the game asks for, so
             the tracker would send you to it too early
  vague      a note that doesn't say what to do: "do the task in your quest
             log", or "from the <object> here", or the game's progress text
             ("Kodos Tamed") where tools/note_clarity.py has an instruction
  split      (report only) two objective steps a few map units apart, for
             quests you hold at both, with a long walk away in between

Also writes docs/GUIDE_REVIEW.md: every guide, one line each, with what the
checks found in it and the QuestieDB commit it was checked against.

    python3 tools/audit_guides.py --questiedb ../Questie --engine ../Fantasy-Glass-AetherGuide
    python3 tools/audit_guides.py ... --report tools/audit/REPORT.md
    python3 tools/audit_guides.py ... --fail-on name,objective,class,race,zone,dupe,text,stray

Writes a report (Markdown) and exits non-zero when a --fail-on kind is found.
"""
import argparse
import collections
import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))
import questdata as qd  # noqa: E402
import layout  # noqa: E402
import verify_packs  # noqa: E402
import note_clarity  # noqa: E402

OBJECTIVE_FAR = 18.0
SPLIT_NEAR, SPLIT_AWAY, SPLIT_WINDOW = 4.0, 25.0, 25
KINDS = ("name", "objective", "class", "race", "stray", "orphan", "level", "zone", "dupe", "text",
         "after", "excl", "reqlevel", "vague", "split")
HINTS = {"split"}           # reported, but not something to fix
SAME_PATH = ("choice", "class", "race", "rep")
VAGUE = re.compile(r"do the task in your quest log|\bfrom the [^.]+ here\.$", re.I)
LEVEL_OVER = 3
QUEST_ACTIONS = {"ACCEPT", "COMPLETE", "TURNIN"}
CLASS_OF_BIT = {v: k for k, v in qd.CLASS_BITS.items()}


def audited_files():
    """(route files read as one route, stand-alone guide files read guide by guide).
    9.0 (9021): the dungeon quest guides (AetherGuide_Campaign_Dungeon) are
    stand-alone guides like a pack's; they register in the game, so they're
    audited too (tools/library_audit.py found them missing from this list)."""
    routes = list(layout.files(layout.ROUTE_FAMILIES))
    alone = sorted(layout.files(["dungeon"]))
    alone += sorted(p for p in (ROOT / "packs").glob("*/*.lua") if p.name != "Pack.lua")
    return routes, alone


def norm(s):
    s = (s or "").lower().replace("’", "'")
    return re.sub(r"[^a-z0-9']+", " ", s).strip()


class Audit:
    def __init__(self, db, engine):
        self.db, self.engine = db, engine
        self.names = self.forever_names()
        self.known_maps = set(db.area_to_map.values()) | self.new_zone_maps()
        self.findings = collections.defaultdict(list)       # file -> [(kind, where, text)]
        self.counts = collections.Counter()
        self.files = collections.OrderedDict()               # file -> (guides, steps)
        self.guides = []                                     # (file, guide), every guide checked
        self.known = json.loads((ROOT / "tools" / "audit" / "known.json").read_text(encoding="utf-8"))["known"]
        self.known_seen = collections.Counter()
        # Where AllTheThings says each objective is done (tools/att_world.py), for
        # objectives QuestieDB has no spawn for (the generators use these too).
        self.att_points = collections.defaultdict(list)     # qid -> [(map, x, y)]
        att = ROOT / "tools" / "data" / "att_world.json"
        if att.exists():
            for qid, q in json.loads(att.read_text(encoding="utf-8"))["quests"].items():
                for o in q.get("objectives") or []:
                    self.att_points[int(qid)] += [tuple(p) for p in o.get("points") or []]

    # -- data ---------------------------------------------------------------
    def forever_names(self):
        names = {}

        def walk(o):
            if isinstance(o, dict):
                qid = o.get("id", o.get("questId"))
                if qid is not None and isinstance(o.get("name"), str):
                    try:
                        names.setdefault(int(qid), o["name"])
                    except (TypeError, ValueError):
                        pass
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        for f in ("new_zones", "forever_extras", "new_dungeons", "att_world"):
            walk(json.loads((ROOT / "tools" / "data" / f"{f}.json").read_text(encoding="utf-8")))
        return names

    def new_zone_maps(self):
        nz = json.loads((ROOT / "tools" / "data" / "new_zones.json").read_text(encoding="utf-8"))
        maps = {z.get("uiMapId") for z in nz.get("zones", {}).values()}
        nd = json.loads((ROOT / "tools" / "data" / "new_dungeons.json").read_text(encoding="utf-8"))
        for d in nd.get("dungeons", {}).values():
            for q in d.get("quests", []):
                for k in ("uiMapId", "mapId"):
                    if q.get(k):
                        maps.add(q[k])
        return {m for m in maps if m}

    def quest_name(self, qid):
        q = self.db.quests.get(qid)
        return (q and q.get("name")) or self.names.get(qid)

    OBJECTIVE_LIST = {"monster": 0, "object": 1, "item": 2}

    def objective_points(self, qid, area, step=None):
        """Positions in `area` of every creature and object the quest's objectives
        need (and creatures/objects that drop its items). None: the quest has
        objectives we can't place anywhere (scripted); [] : none in this area.
        A step that names one objective (objectiveType and objectiveSlot) is
        checked against that objective only: a step for an item nothing drops
        or sells (made with a profession) has no fixed place."""
        q = self.db.quests.get(qid)
        if not q or not q.get("objectives"):
            return None
        objs = qd._seq(q["objectives"], 6)
        which = self.OBJECTIVE_LIST.get((step or {}).get("objectiveType"))
        slot = (step or {}).get("objectiveSlot")
        if which is not None and isinstance(slot, int) and 1 <= slot <= len(objs[which] or []):
            objs = [None] * 6
            objs[which] = [qd._seq(q["objectives"], 6)[which][slot - 1]]
            if which == 2:
                e = objs[2][0]
                it = self.db.items.get(e[0] if isinstance(e, list) else e) or {}
                if not it.get("npcDrops") and not it.get("objectDrops"):
                    return None                                 # crafted: no fixed place
        sources = []
        for e in objs[0] or []:
            sources.append(("npc", e[0] if isinstance(e, list) else e))
        for e in objs[1] or []:
            sources.append(("object", e[0] if isinstance(e, list) else e))
        for e in objs[2] or []:
            iid = e[0] if isinstance(e, list) else e
            it = self.db.items.get(iid) or {}
            if it.get("vendors"):
                return None                                     # can be bought: no fixed place
            sources += [("npc", n) for n in (it.get("npcDrops") or [])]
            sources += [("object", o) for o in (it.get("objectDrops") or [])]
        for e in objs[4] or []:                                 # kill credit
            if isinstance(e, list) and e and isinstance(e[0], list):
                sources += [("npc", n) for n in e[0]]
        anywhere, here = False, []
        for kind, eid in sources:
            if self.db.spawn_areas(kind, eid):
                anywhere = True
            for x, y in (self.db.spawns(kind, eid) or {}).get(area, []):
                if x is not None and x >= 0:
                    here.append((x, y))
        return here if anywhere else None

    # -- recording ----------------------------------------------------------
    def add(self, file, kind, where, text):
        qid = re.search(r"(?:ACCEPT|COMPLETE|TURNIN) (\d+)", text)
        key = f"{kind} {qid.group(1)}" if qid else None
        if key and key in self.known:
            self.known_seen[key] += 1
            return
        self.findings[file].append((kind, where, text))
        self.counts[kind] += 1

    # -- checks ---------------------------------------------------------------
    def check_steps(self, file, guide, steps, faction):
        prev = None
        for i, s in enumerate(steps, 1):
            where = f"{guide['id']} #{i}"
            a, qid, note = s.get("action"), s.get("questId"), s.get("note") or ""
            if s.get("zoneMapId") and s["zoneMapId"] not in self.known_maps:
                self.add(file, "zone", where, f"map {s['zoneMapId']} isn't a map the game has")
            key = (a, qid, s.get("zoneMapId"), s.get("x"), s.get("y"), note, str(s.get("class")), str(s.get("race")), s.get("choice"),
                   s.get("objective"), s.get("objectiveSlot"), s.get("objectiveType"), s.get("itemId"), s.get("count"))
            if prev == key and a in QUEST_ACTIONS:
                self.add(file, "dupe", where, f"{a} {qid} repeats the step before")
            prev = key
            if re.search(r"\{[a-z_]+\}|\bnil\b|TODO|FIXME", note):
                self.add(file, "text", where, f"placeholder in note: {note[:90]}")
            if VAGUE.search(note):
                self.add(file, "vague", where, f"{a} {qid}: note doesn't say what to do: {note[:90]}")
            # 9.0 (9022): the game's progress text ("Kodos Tamed") as the instruction.
            if a == "COMPLETE" and qid and qid > 0:
                for old, new in note_clarity.state_texts(self.db, qid):
                    if re.search(r"(?<=: |; )" + re.escape(old) + r"(?=[.;])", note):
                        self.add(file, "vague", where, f"COMPLETE {qid}: \"{old}\" is the game's progress text; "
                                                         f"say \"{new}\" (tools/note_clarity.py)")
            if a not in QUEST_ACTIONS or not qid or qid <= 0:
                continue
            name = self.quest_name(qid)
            q = self.db.quests.get(qid)
            # The note names a different quest.
            if name and note:
                lead = re.match(r"^(Accept|Turn in|Hand in|Complete|Pick up)\s+(.+?)(?:\s+(?:from|to|at|in|for)\s|[.:;(]|$)", note)
                if lead and norm(name) not in norm(note):
                    said = lead.group(2)
                    other = norm(said)
                    if other and other != norm(name) and not norm(name).startswith(other):
                        self.add(file, "name", where, f"{a} {qid} is \"{name}\" but the note says \"{said}\"")
            if not q:
                continue
            # Class and race.
            mask = q.get("requiredClasses") or 0
            classes = {qd.CLASS_BITS[b] for b in qd.CLASS_BITS if mask & b}
            step_classes = s.get("class")
            step_classes = {step_classes} if isinstance(step_classes, str) else set(step_classes or [])
            step_classes = {c.upper() for c in step_classes}
            if classes and not step_classes and not guide.get("class"):
                self.add(file, "class", where, f"{a} {qid} \"{name}\" is for {', '.join(sorted(classes))} only, but the step has no class")
            elif classes and step_classes and not (step_classes & classes):
                self.add(file, "class", where, f"{a} {qid} \"{name}\" is for {', '.join(sorted(classes))}, step says {', '.join(sorted(step_classes))}")
            races = q.get("requiredRaces") or 0
            full = qd.ALLIANCE_MASK | qd.HORDE_MASK
            if races and races & full not in (qd.ALLIANCE_MASK, qd.HORDE_MASK, full) and (races & full) \
                    and not s.get("race") and a == "ACCEPT":
                self.add(file, "race", where, f"ACCEPT {qid} \"{name}\" is race-only (mask {races}), the step has no race")
            if a == "ACCEPT" and s.get("minLevel") and (q.get("requiredLevel") or 0) > s["minLevel"]:
                self.add(file, "reqlevel", where, f"ACCEPT {qid} \"{name}\" needs level {q['requiredLevel']}, step says {s['minLevel']}")
            if a == "ACCEPT" and guide.get("maxLevel") and (q.get("requiredLevel") or 0) > guide["maxLevel"] + LEVEL_OVER:
                self.add(file, "level", where, f"ACCEPT {qid} \"{name}\" needs level {q['requiredLevel']}, guide tops out at {guide['maxLevel']}")
            # Objectives.
            at_entrance = re.search(r"\bDungeon \(|\bRaid\b|inside |entrance", note)
            if a == "COMPLETE" and s.get("x") is not None and not s.get("gameWaypoint") and not s.get("dungeon") \
                    and not at_entrance:
                area = self.db.map_to_area.get(s.get("zoneMapId"))
                pts = self.objective_points(qid, area, s) if area else None
                near_att = any(m == s["zoneMapId"] and math.hypot(x - s["x"], y - s["y"]) <= OBJECTIVE_FAR
                               for m, x, y in self.att_points.get(qid, ()))
                if pts is not None and not near_att:
                    if not pts:
                        self.add(file, "objective", where, f"COMPLETE {qid} \"{name}\": nothing for it in this zone (map {s['zoneMapId']})")
                    else:
                        d = min(math.hypot(x - s["x"], y - s["y"]) for x, y in pts)
                        if d > OBJECTIVE_FAR:
                            self.add(file, "objective", where, f"COMPLETE {qid} \"{name}\": {d:.0f} map units from the nearest thing it needs")

    @staticmethod
    def overlap(a, b):
        full = qd.ALLIANCE_MASK | qd.HORDE_MASK
        ra, rb = (a.get("requiredRaces") or full) & full, (b.get("requiredRaces") or full) & full
        ca, cb = a.get("requiredClasses") or 0, b.get("requiredClasses") or 0
        return bool(ra & rb) and (not ca or not cb or bool(ca & cb))

    def check_order(self, file, guide, steps):
        """Objective steps after the turn-in, exclusive quests taken together, and
        objectives split by a long walk (report only)."""
        def path(s):
            return tuple(str(s.get(k)) for k in SAME_PATH)

        def same(a, b):
            return all(a.get(k) is None or b.get(k) is None or a.get(k) == b.get(k) for k in ("choice", "rep")) \
                and str(a.get("class")) == str(b.get("class")) and str(a.get("race")) == str(b.get("race"))

        def pt(s):
            return (s.get("zoneMapId"), s.get("x"), s.get("y"))

        def dist(a, b):
            if a[0] != b[0] or a[1] is None or b[1] is None:
                return 1e9
            return math.hypot(a[1] - b[1], a[2] - b[2])
        turned, taken = {}, {}
        for i, s in enumerate(steps, 1):
            a, q = s.get("action"), s.get("questId")
            if not q:
                continue
            if a == "TURNIN":
                turned.setdefault(q, []).append(s)
            elif a == "COMPLETE" and any(same(t, s) for t in turned.get(q, ())):
                self.add(file, "after", f"{guide['id']} #{i}", f"COMPLETE {q} \"{self.quest_name(q)}\" comes after its turn-in")
            elif a == "ACCEPT":
                taken.setdefault(q, []).append(s)
                mine = self.db.quests.get(q) or {}
                for other in mine.get("exclusiveTo") or []:
                    theirs = self.db.quests.get(other) or {}
                    # Race or class versions of one quest (The Tome of Valor for
                    # humans and for dwarves): no character can see both.
                    if not self.overlap(mine, theirs):
                        continue
                    # The step says so itself (excl): the tracker skips the
                    # one you didn't take.
                    if other in (s.get("excl") or ()):
                        continue
                    if any(same(t, s) for t in taken.get(other, ())):
                        self.add(file, "excl", f"{guide['id']} #{i}",
                                 f"ACCEPT {q} \"{self.quest_name(q)}\": the game only lets you take one of it and {other}")
        held = set()
        for i, s in enumerate(steps):
            if s.get("action") == "ACCEPT":
                held.add(s.get("questId"))
            if s.get("action") != "COMPLETE" or s.get("x") is None:
                continue
            away = False
            for j in range(i + 1, min(len(steps), i + SPLIT_WINDOW)):
                t = steps[j]
                if path(t) != path(s):
                    continue
                if dist(pt(t), pt(s)) > SPLIT_AWAY:
                    away = True
                elif away and t.get("action") == "COMPLETE" and t.get("questId") in held \
                        and t.get("questId") != s.get("questId") and dist(pt(t), pt(s)) < SPLIT_NEAR:
                    self.add(file, "split", f"{guide['id']} #{i + 1}",
                             f"COMPLETE {s.get('questId')} and COMPLETE {t.get('questId')} (#{j + 1}) are side by side, with a walk away between")
                    break

    def check_flow(self, file, guide_steps, starter_done, walkthrough=False):
        """Picked up and never handed in, handed in and never picked up, along the default path."""
        open_q, done = {}, set(starter_done)
        for gid, steps, defaults in guide_steps:
            for i, s in enumerate(steps, 1):
                if s.get("choice") not in (None, *defaults):
                    continue
                q, a = s.get("questId"), s.get("action")
                if not q or q <= 0:
                    continue
                if a == "ACCEPT":
                    open_q.setdefault(q, f"{gid} #{i}")
                elif a == "TURNIN":
                    if q not in open_q and q not in done and not s.get("item") and not s.get("optional") \
                            and not walkthrough:
                        qq = self.db.quests.get(q) or {}
                        starts = [k for k, _ in self.db.starters(q)] if qq else []
                        if "item" not in starts:
                            self.add(file, "stray", f"{gid} #{i}", f"TURNIN {q} \"{self.quest_name(q)}\" without picking it up first")
                    open_q.pop(q, None)
                    done.add(q)
        last_gid, last_steps = (guide_steps[-1][0], guide_steps[-1][1]) if guide_steps else (None, [])
        for q, where in open_q.items():
            # The last pickups of a route hand you on to the next one.
            gid, _, num = where.rpartition(" #")
            if gid == last_gid and int(num) > len(last_steps) - 3:
                continue
            self.add(file, "orphan", where, f"ACCEPT {q} \"{self.quest_name(q)}\" is never handed in")

    # -- files ----------------------------------------------------------------
    def run(self, starter_done):
        import verify
        for path in audited_files()[0]:
            guides = verify.load_guides(path)
            name = str(path.relative_to(ROOT))
            seq = []
            for g in guides:
                defaults = {c["options"][0]["id"] for c in g.get("choices") or [] if c.get("options")}
                self.check_steps(name, g, g["steps"], g["faction"])
                self.check_order(name, g, g["steps"])
                self.guides.append((name, g))
                seq.append((g["id"], g["steps"], defaults))
            self.check_flow(name, seq, starter_done)
            self.files[name] = (len(guides), sum(len(g["steps"]) for g in guides))
        for path in audited_files()[1]:
            guides, _ = verify_packs.load([path])
            if not guides:
                continue
            name = str(path.relative_to(ROOT))
            for g in guides:
                self.check_steps(name, g, g["steps"], g.get("faction"))
                self.check_order(name, g, g["steps"])
                self.guides.append((name, g))
                if not g.get("repeatable"):
                    self.check_flow(name, [(g["id"], g["steps"], set())], starter_done | self.campaign_done,
                                    walkthrough=g.get("kind") == "walkthrough")
            self.files[name] = (len(guides), sum(len(g["steps"]) for g in guides))
        if self.engine:
            for path in sorted((self.engine / "AetherGuide_Starter").glob("*.lua")):
                guides = verify.load_guides(path)
                name = "engine:" + path.name
                for g in guides:
                    self.check_steps(name, g, g["steps"], g.get("faction"))
                    self.check_order(name, g, g["steps"])
                    self.guides.append((name, g))
                self.check_flow(name, [(g["id"], g["steps"], set()) for g in guides], set())
                self.files[name] = (len(guides), sum(len(g["steps"]) for g in guides))

    def report(self):
        lines = ["# Guide audit", "",
                 f"{sum(g for g, _ in self.files.values())} guides, {sum(s for _, s in self.files.values())} steps in {len(self.files)} files.", "",
                 "| Kind | Found |", "| --- | --- |"]
        for kind in KINDS:
            lines.append(f"| {kind} | {self.counts.get(kind, 0)} |")
        lines.append("")
        if self.known_seen:
            lines.append("Known, looked at by hand (tools/audit/known.json):")
            lines += [f"- {k} ({n} steps): {self.known[k]}" for k, n in sorted(self.known_seen.items())]
            lines.append("")
        for file, (ng, ns) in self.files.items():
            f = self.findings.get(file, [])
            lines.append(f"## {file}")
            lines.append(f"{ng} guides, {ns} steps, {len(f)} findings.")
            by = collections.defaultdict(list)
            for kind, where, text in f:
                by[kind].append(f"{where}: {text}")
            for kind, items in by.items():
                lines.append(f"- **{kind}** ({len(items)})")
                for t in items[:40]:
                    lines.append(f"  - {t}")
                if len(items) > 40:
                    lines.append(f"  - ... and {len(items) - 40} more")
            lines.append("")
        return "\n".join(lines) + "\n"


def _review(self, commit):
    """docs/GUIDE_REVIEW.md: every guide on one line, with what the checks found."""
    per = collections.defaultdict(collections.Counter)
    for file, items in self.findings.items():
        for kind, where, _ in items:
            per[where.rpartition(" #")[0]][kind] += 1
    lines = ["# Guide review", "",
             f"Every guide, checked step by step by tools/audit_guides.py against QuestieDB {commit} "
             f"(and Forever's own data in tools/data). {len(self.guides)} guides.", "",
             "Found: what the checks found in the guide (see tools/audit/REPORT.md for each step). "
             "\"split\" is a hint about the walk, not a mistake.", "",
             "| Guide | File | Steps | Found |", "| --- | --- | ---: | --- |"]
    clean = 0
    for file, g in self.guides:
        found = per.get(g["id"])
        hard = {k: n for k, n in (found or {}).items() if k not in HINTS}
        clean += not hard
        text = ", ".join(f"{k} {n}" for k, n in sorted(found.items())) if found else "nothing"
        lines.append(f"| {g['id']} | {file} | {len(g['steps'])} | {text} |")
    lines[2] += f" {clean} with nothing to fix."
    return "\n".join(lines) + "\n"


Audit.review = _review


def qdb_commit(root):
    """The QuestieDB checkout's commit, short, or "unknown"."""
    import subprocess
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True)
        return out.stdout.strip() or "unknown"
    except OSError:
        return "unknown"


def campaign_turnins():
    out = set()
    for path in layout.files(["Campaign"]) if hasattr(layout, "files") else []:
        out |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', path.read_text())}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--engine", help="engine repo, for the starter routes")
    ap.add_argument("--report", default=str(ROOT / "tools" / "audit" / "REPORT.md"))
    ap.add_argument("--review", default=str(ROOT / "docs" / "GUIDE_REVIEW.md"))
    ap.add_argument("--fail-on", default="")
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    engine = pathlib.Path(args.engine) if args.engine else None
    starter_done = set()
    if engine:
        for p in (engine / "AetherGuide_Starter").glob("*.lua"):
            starter_done |= {int(m) for m in re.findall(r'action = "(?:TURNIN|ACCEPT)", questId = (\d+)', p.read_text())}
    a = Audit(db, engine)
    a.campaign_done = set()
    for p in (ROOT / "AetherGuide_Campaign_Campaign").glob("*.lua"):
        a.campaign_done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', p.read_text())}
    a.run(starter_done)
    out = pathlib.Path(args.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(a.report(), encoding="utf-8")
    review = pathlib.Path(args.review)
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text(a.review(qdb_commit(args.questiedb)), encoding="utf-8")
    print(" ".join(f"{k}={a.counts.get(k, 0)}" for k in KINDS))
    fail = [k for k in args.fail_on.split(",") if k and a.counts.get(k)]
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
