"""Guide drafts from verified data: one entry point for every kind (8.0 phase 02).

Every draft is planned by the same code the packs use (packs/packlib.py's
Router on QuestieDB's Forever data, the dungeon quest planner, the hardcore
rules, the estimate model) and written as a DRAFT: the file and every guide in
it say they were generated and not reviewed, the guides carry
`generated = { ..., reviewed = false }`, and the files go to tools/drafts/
(not in git, not in any TOC; tests/check.sh fails if a generated guide ever
reaches a shipped file). Next to each draft a .md review list says what was
left out and why, and which places are guesses (`gameWaypoint`) or came from
AllTheThings instead of QuestieDB. To ship something, review it and move it
into a generator.

    python3 tools/draft_guides.py KIND --questiedb ../QuestieDB [--faction Alliance] [options]

Kinds:
  quests    --quests 123,456          those quests and what they need first (8011)
  leveling  --class C --race R --from L --to L
                                      a class, race and level route (8012)
  zone      --zone <uiMapId or name>  every quest of a zone (8013)
  rep       --rep-faction <id>        quests that give a faction's reputation (8015)
  dungeon   --dungeon <name>          a dungeon's quests: pick up, run, hand in (8017)
  variant   --style hardcore|speed|complete --route FILE --guide ID
                                      a variant of an existing route (8019)
  bench     FILE [FILE ...]           the same measures for routes and drafts (8020)

Professions and collections are drafted in the game (/ag studio gen), where the
player's skill, recipes and goals are known.
"""
import argparse
import json
import pathlib
import re
import sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(TOOLS / "packs"))

DRAFTS = TOOLS / "drafts"
TOOL = "tools/draft_guides.py"
MAX_QUESTS = 150
COMPLETE_SPAN = 3     # completionist: quests this many levels either side of the route
GREY_UNDER = 6        # speed: quests this many levels under the route's lowest level
CLASSES = {"WARRIOR": 1, "PALADIN": 2, "HUNTER": 4, "ROGUE": 8, "PRIEST": 16, "SHAMAN": 64, "MAGE": 128,
           "WARLOCK": 256, "DRUID": 1024}
RACES = {"Human": 1, "Orc": 2, "Dwarf": 4, "NightElf": 8, "Scourge": 16, "Tauren": 32, "Gnome": 64, "Troll": 128,
         "Skyborne": (1 << 32) | (1 << 33)}


# -- choosing quests (pure on the db) -------------------------------------------
def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")


def plain(q):
    """A quest worth routing: not repeatable, not a profession or holiday quest."""
    import build_route as br
    return not ((q.get("specialFlags") or 0) & 1 or q.get("requiredSkill") or q.get("requiredSpecialization")
                or (q.get("zoneOrSort") or 0) in br.HOLIDAY_SORTS | br.EVENT_SORTS
                or q.get("name") in br.NOT_LEVELING or str(q.get("name") or "").startswith("DND "))


def class_ok(q, cls):
    mask = q.get("requiredClasses") or 0
    return mask == 0 or (cls is not None and bool(mask & CLASSES.get(cls, 0)))


def race_ok(q, race):
    mask = q.get("requiredRaces") or 0
    return mask == 0 or race is None or bool(mask & RACES.get(race, 0))


def leveling_quests(db, faction, cls, race, lo, hi):
    """Quests of levels lo..hi for this faction, class and race (8012)."""
    out = []
    for qid, q in sorted(db.quests.items()):
        if not db.faction_ok(qid, faction) or not plain(q) or not class_ok(q, cls) or not race_ok(q, race):
            continue
        ql, rl = q.get("questLevel") or 0, q.get("requiredLevel") or 0
        if lo <= ql <= hi and rl <= hi:
            out.append(qid)
    return out


def zone_quests(db, faction, area):
    """Every quest filed under a zone (8013)."""
    return [qid for qid, q in sorted(db.quests.items())
            if (q.get("zoneOrSort") or 0) == area and db.faction_ok(qid, faction) and plain(q)]


def rep_quests(db, faction, fid):
    """Quests that give a faction's reputation (8015)."""
    out = []
    for qid, q in sorted(db.quests.items()):
        rewards = q.get("reputationReward") or []
        if any(isinstance(r, list) and r and r[0] == fid and (len(r) < 2 or (r[1] or 0) > 0) for r in rewards):
            if db.faction_ok(qid, faction) and plain(q):
                out.append(qid)
    return out


def find_zone(db, text):
    """(uiMapId, area) for a map id or a zone name."""
    if str(text).isdigit():
        m = int(text)
        return m, db.map_to_area.get(m)
    import common
    want = str(text).lower()
    for m, area in sorted(db.map_to_area.items()):
        name = common.zone_name(area)
        if name and name.lower() == want:
            return m, area
    return None, None


# -- labels and output ---------------------------------------------------------
def label(guide, kind, sources, note=None):
    """Mark a guide as a generated, unreviewed draft."""
    guide = dict(guide)
    guide["id"] = "draft_" + slug(guide["id"])
    if not str(guide.get("title", "")).startswith("Draft: "):
        guide["title"] = "Draft: " + str(guide.get("title") or guide["id"])
    guide["category"] = "Drafts"
    guide.pop("nextGuideId", None)
    guide["generated"] = {"kind": kind, "tool": TOOL, "reviewed": False, "sources": list(sources)[:20]}
    if note:
        guide["generated"]["note"] = note
    return guide


def guide_text(guide, steps):
    """packlib's guide writer, with the generated label, and keeping step fields a
    route variant carries that packlib doesn't write (vendor tags and the like)."""
    import packlib as pl
    lines = ["AetherGuide:RegisterGuide({"]
    for k in pl.GUIDE_ORDER + ["generated"]:
        if guide.get(k) is not None:
            lines.append(f"    {k} = {pl.val(guide[k])},")
    lines.append("    steps = {")
    for s in steps:
        keys = [k for k in pl.STEP_ORDER if s.get(k) is not None]
        keys += sorted(k for k in s if k not in pl.STEP_ORDER and not k.startswith("_") and s[k] is not None)
        lines.append("        { " + ", ".join(f"{k} = {pl.val(s[k])}" for k in keys) + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)


def draft_lua(entries, command):
    """The draft file: a header that says what it is, then each guide."""
    head = ("-- DRAFT, NOT REVIEWED. Generated by " + TOOL + " (" + command + ") from QuestieDB's Forever data.\n"
            "-- It is not part of any pack and must never be listed in a TOC. Review it, then move\n"
            "-- what's good into a generator.\n"
            "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n")
    parts = [guide_text(guide, steps) for guide, steps in entries]
    return head + "\n\n".join(parts) + "\n"


def review_md(title, entries, skipped, att_placed, db=None):
    lines = [f"# {title}", "", "Generated draft, not reviewed. Check every point below before using it.", ""]
    for guide, steps in entries:
        quests = {s["questId"] for s in steps if s.get("questId")}
        guessed = [i + 1 for i, s in enumerate(steps) if s.get("gameWaypoint")]
        lines.append(f"## {guide['title']}")
        lines.append(f"- {len(steps)} steps, {len(quests)} quests, levels {guide.get('minLevel')}-{guide.get('maxLevel')}")
        if guessed:
            lines.append(f"- Places that are guesses (the quest giver's spot; the game's marker is asked first): steps {guessed[:40]}")
        if guide["generated"].get("note"):
            lines.append(f"- {guide['generated']['note']}")
        lines.append("")
    if att_placed:
        lines.append(f"- Objective places from AllTheThings, not QuestieDB: {sorted({q for q, _ in att_placed})[:60]}")
    if skipped:
        lines.append("")
        lines.append("## Left out")
        for qid, why in sorted(skipped.items())[:200]:
            name = (db.quest(qid) or {}).get("name") if db else None
            lines.append(f"- {qid}{' ' + name if name else ''}: {why}")
    return "\n".join(lines) + "\n"


def write(name, entries, command, skipped=None, att_placed=None, db=None, out=DRAFTS):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lua = out / f"{name}.lua"
    lua.write_text(draft_lua(entries, command))
    md = out / f"{name}.md"
    md.write_text(review_md(name, entries, skipped or {}, att_placed or set(), db))
    return lua, md


# -- planning with the packs' router ------------------------------------------
def router(db, faction, att_world):
    import packlib as pl
    return pl.Router(db, faction, att_world=att_world)


def assumed_done(db, faction, below):
    """Quests under a level a character starting there has done (or skipped): they
    aren't routed again; a pickup that needs one keeps it as `pre`."""
    return {q for q, v in db.quests.items() if (v.get("questLevel") or 0) < below and db.faction_ok(q, faction)}


def plan(db, faction, quests, att_world, kind, title, gid, note=None, done=()):
    """A draft for a set of quests: their prerequisites come along (Router.closure),
    except the ones in done."""
    import packlib as pl
    r = router(db, faction, att_world)
    quests = quests[:MAX_QUESTS]
    order = r.closure(quests, done=set(done))
    steps = r.route(order, done=set(done))
    if not steps:
        return None, r
    pl.add_requirements(db, faction, steps)
    pl.check_coords(steps)
    levels = [db.quest(q)["requiredLevel"] or 1 for q in order] or [1]
    top = [db.quest(q)["questLevel"] or 60 for q in order] or [60]
    guide = {"id": gid, "title": title, "faction": faction, "minLevel": max(1, min(levels)),
             "maxLevel": min(60, max(max(top), max(levels)))}
    return (label(guide, kind, ["QuestieDB"] + (["AllTheThings"] if r.att_placed else []), note), steps), r


# -- variants (pure on the guide, given the rules) ------------------------------
def _closure(steps, drop):
    for _ in range(10):
        more = False
        for s in steps:
            q = s.get("questId")
            if q and q not in drop and s.get("action") == "ACCEPT" and s.get("pre"):
                need = s.get("preNeed") or len(s["pre"])
                if sum(1 for p in s["pre"] if p not in drop) < need:
                    drop[q] = "needs a quest left out"
                    more = True
        if not more:
            break
    return drop


def hardcore_variant(guide, risky):
    """Quests risky(qid) names a reason for are left out, with what needs them, and
    optional dungeon and group steps."""
    drop = {}
    for s in guide["steps"]:
        q = s.get("questId")
        if q and q not in drop:
            why = risky(q)
            if why:
                drop[q] = why
    _closure(guide["steps"], drop)
    steps = [dict(s) for s in guide["steps"] if not (s.get("questId") in drop
             or (s.get("optional") and (s.get("dungeon") or (s.get("groupSize") or 1) > 1)))]
    return steps, drop


def speed_variant(guide, quest_level):
    """Optional steps and quests far under the route's level left out."""
    low = (guide.get("minLevel") or 1) - GREY_UNDER
    drop = {}
    for s in guide["steps"]:
        q = s.get("questId")
        if q and s.get("action") == "ACCEPT":
            lvl = quest_level(q)
            if lvl and lvl <= low:
                drop[q] = "far under the route's level"
    _closure(guide["steps"], drop)
    steps = [dict(s) for s in guide["steps"] if not (s.get("optional") or s.get("questId") in drop)]
    return steps, drop


def complete_variant(guide, extra_for_zone):
    """Optional steps become part of the route (dungeon and group ones stay optional);
    extra_for_zone(map, last_step, have) returns steps to add after the route's last
    step in that zone."""
    last_on, have = {}, set()
    for i, s in enumerate(guide["steps"]):
        if s.get("zoneMapId"):
            last_on[s["zoneMapId"]] = i
        if s.get("questId"):
            have.add(s["questId"])
    insert = {i: extra_for_zone(m, guide["steps"][i], have) for m, i in last_on.items()}
    steps = []
    for i, s in enumerate(guide["steps"]):
        s = dict(s)
        if s.get("optional") and not s.get("dungeon") and (s.get("groupSize") or 1) <= 1:
            s.pop("optional")
        steps.append(s)
        steps += insert.get(i) or []
    return steps


# -- benchmark -----------------------------------------------------------------
def measure(guide, db=None):
    """Steps, quests, zones, zone changes, walking (map units in a zone), and with the
    db the estimate model's minutes and XP (QuestieDB's XP table). The minutes are an
    estimate from tools/packs/estimate.py, the same model for every route."""
    steps = guide["steps"]
    quests = {s["questId"] for s in steps if s.get("questId")}
    zones, changes, units, prev = set(), 0, 0.0, None
    for s in steps:
        if s.get("zoneMapId"):
            zones.add(s["zoneMapId"])
            if prev and prev.get("zoneMapId") != s["zoneMapId"]:
                changes += 1
            elif prev and prev.get("x") is not None and s.get("x") is not None:
                units += ((prev["x"] - s["x"]) ** 2 + (prev["y"] - s["y"]) ** 2) ** 0.5
            prev = s
    m = {"steps": len(steps), "quests": len(quests), "zones": len(zones), "zone_changes": changes,
         "walk_units": round(units, 1), "minutes": None, "xp": None,
         "generated": bool(guide.get("generated"))}
    if db is not None:
        import estimate
        clock = estimate.Clock(db, level=int(guide.get("minLevel") or 1))
        xp0, lvl0 = 0.0, clock.level
        gained = 0.0
        for s in steps:
            if s.get("action") == "TURNIN" and s.get("questId"):
                gained += estimate.quest_xp(db, s["questId"], clock.level)
            clock.step(s)
        m["minutes"] = round(clock.minutes, 1)
        m["xp"] = int(gained)
        m["level_after"] = clock.level
    return m


def bench_table(rows):
    lines = ["| Route | Guide | Draft | Steps | Quests | Zones | Zone changes | Walk (map units) | XP (estimate) | Minutes (estimate) |",
             "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name, gid, m in rows:
        lines.append(f"| {name} | {gid} | {'yes' if m['generated'] else 'no'} | {m['steps']} | {m['quests']} | "
                     f"{m['zones']} | {m['zone_changes']} | {m['walk_units']} | "
                     f"{m['xp'] if m['xp'] is not None else '?'} | {m['minutes'] if m['minutes'] is not None else '?'} |")
    return lines


def generated_ids(text):
    """Ids of the guides in a route file that carry the generated label."""
    out = set()
    for block in text.split("AetherGuide:RegisterGuide({")[1:]:
        head = block.split("    steps = {", 1)[0]
        m = re.search(r'\bid = "([^"]+)"', head)
        if m and re.search(r"^\s*generated = ", head, re.M):
            out.add(m.group(1))
    return out


def load_guides(path):
    import verify
    guides = verify.load_guides(pathlib.Path(path))
    gen = generated_ids(pathlib.Path(path).read_text())
    for g in guides:
        if g["id"] in gen:
            g["generated"] = True
    return guides


# -- the command ---------------------------------------------------------------
def load_db(args):
    import questdata as qd
    import att_dungeons
    import forever_class_quests
    db = qd.DB(args.questiedb)
    att_dungeons.inject(db)
    forever_class_quests.inject(db)
    return db


def att(args):
    if not args.att_world:
        return {}
    import corrections
    return corrections.load_att_world(args.att_world)["quests"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("kind", choices=["quests", "leveling", "zone", "rep", "dungeon", "variant", "bench"])
    ap.add_argument("files", nargs="*", help="bench: route or draft files")
    ap.add_argument("--questiedb")
    ap.add_argument("--att-world")
    ap.add_argument("--faction", default="Alliance", choices=["Alliance", "Horde"])
    ap.add_argument("--quests")
    ap.add_argument("--class", dest="cls")
    ap.add_argument("--race")
    ap.add_argument("--from", dest="lo", type=int)
    ap.add_argument("--to", dest="hi", type=int)
    ap.add_argument("--zone")
    ap.add_argument("--rep-faction", type=int)
    ap.add_argument("--dungeon")
    ap.add_argument("--style", choices=["hardcore", "speed", "complete"])
    ap.add_argument("--route")
    ap.add_argument("--guide")
    ap.add_argument("--out", default=str(DRAFTS))
    args = ap.parse_args(argv)
    command = " ".join(["draft_guides.py"] + (argv if argv is not None else sys.argv[1:]))
    command = re.sub(r"--questiedb \S+", "--questiedb ...", command)

    if args.kind == "bench":
        db = load_db(args) if args.questiedb else None
        rows = []
        for f in args.files:
            for g in load_guides(f):
                if args.guide and args.guide not in g["id"]:
                    continue
                rows.append((pathlib.Path(f).name, g["id"], measure(g, db)))
        print("\n".join(bench_table(rows)))
        print("\nMinutes are the estimate model's (tools/packs/estimate.py), the same for every route: for comparing, "
              "not a promise." if db else "\nWith --questiedb the table adds XP and the estimate model's minutes.")
        return rows

    if not args.questiedb:
        ap.error("--questiedb is needed for " + args.kind)
    db = load_db(args)
    aw = att(args)
    f = args.faction
    entries, r, name = [], None, None

    if args.kind == "quests":
        ids = [int(x) for x in re.findall(r"\d+", args.quests or "")]
        if not ids:
            ap.error("--quests 123,456")
        res, r = plan(db, f, ids, aw, "quests", f"{len(ids)} chosen quests", f"{f}_quests_{ids[0]}")
        name = f"{f}_quests_{ids[0]}"
    elif args.kind == "leveling":
        if args.lo is None or args.hi is None:
            ap.error("--from and --to")
        cls = (args.cls or "").upper() or None
        if cls and cls not in CLASSES:
            ap.error("--class is one of " + ", ".join(CLASSES))
        qs = leveling_quests(db, f, cls, args.race, args.lo, args.hi)
        title = f"{args.race or f} {(cls or '').title()} {args.lo}-{args.hi}".replace("  ", " ")
        name = slug(f"{f}_{args.race or 'any'}_{cls or 'any'}_{args.lo}_{args.hi}")
        res, r = plan(db, f, qs, aw, "leveling", title, name,
                      note=f"{len(qs)} quests of levels {args.lo}-{args.hi} for this class and race; "
                           f"routed nearest first, zone by zone. Quests under level {args.lo - 2} count as done "
                           f"(a pickup that needs one keeps it as pre).",
                      done=assumed_done(db, f, args.lo - 2))
    elif args.kind == "zone":
        m, area = find_zone(db, args.zone or "")
        if not area:
            ap.error("--zone: a uiMapId or a zone name QuestieDB knows")
        qs = zone_quests(db, f, area)
        name = f"{f}_zone_{m}"
        res, r = plan(db, f, qs, aw, "zone", f"Zone {m}", name, note=f"Every quest QuestieDB files under area {area}.")
    elif args.kind == "rep":
        if not args.rep_faction:
            ap.error("--rep-faction <factionId>")
        qs = rep_quests(db, f, args.rep_faction)
        name = f"{f}_rep_{args.rep_faction}"
        res, r = plan(db, f, qs, aw, "rep", f"Reputation {args.rep_faction}", name,
                      note=f"Quests that give faction {args.rep_faction}'s reputation in QuestieDB.")
    elif args.kind == "dungeon":
        import dungeon_quests as dq
        want = slug(args.dungeon or "")
        area = next((a for a, d in db.dungeons.items() if slug(d[0]) == want or want in slug(d[0])), None)
        if area is None:
            ap.error("--dungeon: a dungeon name QuestieDB knows")
        r = router(db, f, aw)
        r.hold_dungeon = True
        g, r = dq.dungeon_guide(db, f, area, r)
        res = None
        if g:
            guide, steps = g
            guide = {k: v for k, v in guide.items() if k != "category"}
            res = (label(guide, "dungeon", ["QuestieDB"], note="Bosses aren't in this draft: the walkthrough comes "
                         "from the Dungeons and classes pack in game."), steps)
        name = f"{f}_dungeon_{slug(db.dungeons[area][0])}"
    elif args.kind == "variant":
        if not (args.style and args.route and args.guide):
            ap.error("--style, --route and --guide")
        src = next((g for g in load_guides(args.route) if g["id"] == args.guide), None)
        if not src:
            ap.error("no guide " + args.guide + " in " + args.route)
        note = None
        if args.style == "hardcore":
            import hardcore as hc
            steps, drop = hardcore_variant(src, lambda q: ("needs you to die" if q in hc.DEATH_QUESTS else
                                                           (hc.risky(db, q) if db.quest(q) else None)))
            note = f"{len(drop)} quests left out by the hardcore rules (tools/packs/hardcore.py)."
        elif args.style == "speed":
            steps, drop = speed_variant(src, lambda q: (db.quest(q) or {}).get("questLevel"))
            note = f"Optional steps and {len(drop)} quests far under the route's level left out."
        else:
            r = router(db, f, aw)
            lo, hi = (src.get("minLevel") or 1) - COMPLETE_SPAN, (src.get("maxLevel") or 60) + COMPLETE_SPAN

            def extra(m, last, have):
                area = db.map_to_area.get(m)
                qs = [q for q in zone_quests(db, f, area) if q not in have
                      and lo <= (db.quest(q).get("questLevel") or 0) <= hi] if area else []
                order = r.closure(qs, done=have)
                start = (area, last.get("x") or 50, last.get("y") or 50) if area else None
                return r.route(order, done=have, start=start) if order else []
            steps = complete_variant(src, extra)
            note = "Optional steps are part of the route; the zones' other quests at its levels are added."
        guide = {k: src.get(k) for k in ("id", "title", "faction", "minLevel", "maxLevel")}
        guide["id"] = f"{src['id']}_{args.style}"
        guide["title"] = f"{src['title']} ({args.style})"
        for s in steps:
            s.pop("choice", None)
        res = (label(guide, "variant:" + args.style, [args.route + ":" + args.guide], note), steps)
        name = slug(f"{args.guide}_{args.style}")
    if not res:
        print("Nothing to draft: no quests could be routed.")
        return None
    entries = [res]
    lua, md = write(name, entries, command, getattr(r, "skipped", {}) if r else {}, getattr(r, "att_placed", set()) if r else set(),
                    db, args.out)
    guide, steps = res
    print(f"wrote {lua} ({len(steps)} steps) and {md}: a DRAFT, review it before using it")
    return entries


if __name__ == "__main__":
    main()
