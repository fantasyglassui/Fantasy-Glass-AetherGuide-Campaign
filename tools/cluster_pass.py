"""9.0 (9023): nearby objectives done together in the shipped route files, and
why the rest stay apart.

The generators run objective_group.py (through route_polish.polish) while they
plan, but some passes come after it (flights and hearthstones between zones,
the hardcore level margin, the dungeon route's runs), so a route can end up
with a legal move left: an objective step that could go next to another a few
map units away, saving a walk, without breaking an order rule. This runs the
same pass on the files as shipped:

- it compares the route as it is (the baseline) with every legal alternative
  objective_group.candidates offers for each "split" (audit_guides.py), with
  the walk timed along every path through the guide (zone_regroup.leg) and the
  whole chain of guides checked by zone_regroup.Checker: pickups before
  objectives, every objective before the hand-in, prerequisites handed in
  first, minLevel reached by the time model, the quest log limit;
- a move that saves walking and keeps every rule is applied to the file (the
  step lines are moved; nothing else in the file changes);
- every split left is listed in docs/CLUSTER_REVIEW.md with the best
  alternative's saving and the rule it would break, or "every alternative walks
  as far or farther".

    python3 tools/cluster_pass.py --questiedb ../QuestieDB            # apply and write the review
    python3 tools/cluster_pass.py --questiedb ../QuestieDB --check    # fail if a legal saving is left

Run it after a route generator, like tools/class_walkthroughs.py.
"""
import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "packs"))
import layout  # noqa: E402
import objective_group as og  # noqa: E402
import zone_regroup as zr  # noqa: E402

STEP_LINE = re.compile(r"^\s+\{ action = ")
WHY = {
    "accept": "an objective would come before its quest's pickup",
    "after": "an objective would come after its quest's hand-in",
    "pre": "a pickup would come before its prerequisite's hand-in",
    "level": "a pickup would come before the level it needs",
    "log": "the quest log would go over its limit",
}


def step_slots(text):
    """For each RegisterGuide block in order: the line numbers of its step lines."""
    out = []
    for n, line in enumerate(text.splitlines(keepends=True)):
        if "AetherGuide:RegisterGuide(" in line:
            out.append([])
        elif out and STEP_LINE.match(line):
            out[-1].append(n)
    return out


def reorder_text(text, guides, new_parts):
    """The file text with each guide's step lines in the order of new_parts (the
    same step dicts as guides[k]["steps"], moved)."""
    lines = text.splitlines(keepends=True)
    slots = step_slots(text)
    if len(slots) != len(guides):
        raise ValueError(f"{len(slots)} guide blocks, {len(guides)} guides")
    for g, rows in zip(guides, slots):
        if len(rows) != len(g["steps"]):
            raise ValueError(f"{g['id']}: {len(rows)} step lines, {len(g['steps'])} steps")
    line_of = {}
    for g, rows in zip(guides, slots):
        for s, r in zip(g["steps"], rows):
            line_of[id(s)] = lines[r]
    out = list(lines)
    for (_, steps), rows in zip(new_parts, slots):
        if sorted(line_of[id(s)] for s in steps) != sorted(lines[r] for r in rows):
            raise ValueError("a step moved between guides")
        for s, r in zip(steps, rows):
            out[r] = line_of[id(s)]
    return "".join(out)


def best_alternatives(db, parts):
    """For each split left: (guide id, (action, quest) at i, (action, quest) at j,
    best saving in minutes among the alternatives, why it isn't taken)."""
    rows = []
    for n, chain in enumerate(zr.chains(parts)):
        level0 = 12 if n == 0 else int(parts[chain[0]][0].get("minLevel") or 12)
        p = og.Pass(db, parts, chain, level0)
        for gi in chain:
            dflt = p.seq(p.flat, gi, p.paths[gi][0])
            mine = {id(s) for g, s in p.flat if g == gi}
            _, _, levels = p.checker.run(dflt)
            level = next((levels[k] for k, s in enumerate(dflt) if id(s) in mine), 12)
            listed = [s for g, s in p.flat if g == gi]
            for i, j in og.splits(listed):
                a, b = listed[i], listed[j]
                row = (parts[gi][0]["id"], (a["action"], a.get("questId")), (b["action"], b.get("questId")))
                if a.get("_ownerPlaced") or b.get("_ownerPlaced"):
                    rows.append(row + (0.0, "your own route edit places this step: it stays where you put it"))
                    continue
                if not (zr.movable(a) and zr.movable(b)):
                    rows.append(row + (0.0, "a class, race or reputation step: it stays where it was fitted in"))
                    continue
                act = next((x for x in p.paths[gi] if og.on_path(a, x) and og.on_path(b, x)), None)
                if act is None:
                    rows.append(row + (0.0, "the two steps are on different route choices"))
                    continue
                steps = p.guide_path(p.flat, gi, act)
                ii = next(k for k, t in enumerate(steps) if t is a)
                jj = next(k for k, t in enumerate(steps) if t is b)
                best, why = None, None
                for block, anchor, before in og.candidates(steps, ii, jj):
                    gain, reason = judge(p, gi, block, anchor, before, level)
                    if gain is not None and (best is None or gain > best):
                        best, why = gain, reason
                if best is None or best < og.MIN_SAVING:
                    why = "every alternative walks as far or farther"
                rows.append(row + (max(best or 0.0, 0.0), why))
    return rows


def judge(p, gi, block, anchor, before, level):
    """(minutes saved over the baseline, None when legal or the broken rule)."""
    if any(s["zoneMapId"] != anchor.get("zoneMapId") for s in block):
        return None, None
    old_pos = {id(e[1]): k for k, e in enumerate(p.flat)}
    new = p.moved(p.flat, block, anchor, before)
    new_pos = {id(e[1]): k for k, e in enumerate(new)}
    if any(s.get("action") == "ACCEPT" and s.get("item") and new_pos[id(s)] < old_pos[id(s)] for s in block):
        return None, None
    ids = {id(s) for s in block}
    gain, longer = 0.0, False
    for act in p.paths[gi]:
        if not any(id(s) in ids for s in p.guide_path(p.flat, gi, act)):
            continue
        delta = og.walk(p.walked(p.flat, gi, act), level) - og.walk(p.walked(new, gi, act), level)
        if delta < -1e-9:
            longer = True
        gain += delta
    if longer:
        return gain, "another path through the guide would walk farther"
    for act in p.paths[gi]:
        if not any(id(s) in ids for s in p.guide_path(p.flat, gi, act)):
            continue
        bad, _, _ = p.checker.run(p.seq(new, gi, act))
        extra = bad - p.base[(gi, act)]
        if extra:
            kind = sorted(extra)[0]
            return gain, WHY.get(kind[0], str(kind[0])) + (f" (quest {kind[1]})" if len(kind) > 1 else "")
    return gain, None


def owner_placed(text, family):
    """For each guide block in the file: the step positions that the overlay
    (tools/data/dev14_overlay.json, the owner's own route edits) moves or
    places another step after. The pass leaves those where the owner put them."""
    import route_overlay as ro
    data = ro.data()
    out = []
    for g in ro.split_guides(text):
        if not isinstance(g, ro.Guide):
            continue
        if not g.id:
            out.append(set())
            continue
        pre, gid = ro.prefix_split(g.id)
        entry = data["guides"].get(gid) or {}
        named = set()
        for e in entry.get("moves", []):
            if pre in e["in"]:
                named.add(e["step"])
                if e.get("after"):
                    named.add(e["after"])
        keys = ro.step_keys([ro.Step(g.lines[i]) for i in g.step_rows()])
        out.append({k for k, key in enumerate(keys) if key in named})
    return out


def run_file(db, path, write=True):
    """(moves, minutes saved, log, splits before, splits after, review rows)."""
    import layout
    import verify
    text = path.read_text()
    guides = verify.load_guides(path)
    # Steps the owner's own route edits place stay where they are (10.0).
    placed = owner_placed(text, layout.FAMILY_OF.get(path.name))
    if len(placed) == len(guides):
        for g, keep in zip(guides, placed):
            for k in keep:
                if k < len(g["steps"]):
                    g["steps"][k]["_ownerPlaced"] = True
    parts = [(g, g["steps"]) for g in guides]
    before = og.count(parts)
    log = []
    new, saved, moves = og.group(db, parts, log=log)
    if moves and write:
        path.write_text(reorder_text(text, guides, new))
    rows = best_alternatives(db, [(m, list(s)) for m, s in new])
    return moves, saved, log, before, og.count(new), rows


def review_md(results):
    lines = ["# Objective clusters: baseline against legal alternatives", "",
             "Written by `tools/cluster_pass.py`. For each route file: the \"split\" hints the audit finds (two",
             "objective steps a few map units apart with a walk away between), the moves applied because they save",
             "walking and keep every order rule, and for every split left, the best alternative's saving (minutes,",
             "the time model) and the rule it would break.", "",
             "| Route file | Splits before | Moves applied | Minutes saved | Splits left |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for name, (moves, saved, _, before, after, _) in results:
        lines.append(f"| {name} | {before} | {moves} | {saved:.2f} | {after} |")
    lines.append("")
    for name, (moves, saved, log, _, _, rows) in results:
        if not log and not rows:
            continue
        lines += [f"## {name}", ""]
        for gid, steps, gain in log:
            lines.append(f"- applied in {gid}: moved {', '.join(steps)}, saving {gain:.2f} min")
        for gid, a, b, gain, why in rows:
            lines.append(f"- left in {gid}: {a[0]} {a[1]} and {b[0]} {b[1]}: best alternative saves {gain:.2f} min; {why}")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--check", action="store_true", help="change nothing; exit 1 if a legal saving is left")
    ap.add_argument("--review", default=str(ROOT / "docs" / "CLUSTER_REVIEW.md"))
    ap.add_argument("families", nargs="*", help="route families (default: every one the audit reads)")
    args = ap.parse_args()
    import questdata as qd
    db = qd.load(args.questiedb)
    fams = args.families or list(layout.ROUTE_FAMILIES)
    results, left = [], 0
    for path in layout.files(fams):
        r = run_file(db, path, write=not args.check)
        results.append((str(path.relative_to(ROOT)), r))
        left += r[0]
        print(f"{path.name}: {r[3]} splits, {r[0]} moves ({r[1]:.2f} min), {r[4]} left")
    if args.check:
        sys.exit(1 if left else 0)
    pathlib.Path(args.review).write_text(review_md(results) + "\n")


if __name__ == "__main__":
    main()
