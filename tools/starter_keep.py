"""The engine's starter routes are the one copy; the generators keep what's written there (10.0, 10-804).

The free starter routes live in the engine repo (AetherGuide_Starter/*.lua).
tools/starter_routes.py and tools/starter_zephras.py plan them (which steps, in
which order), but the steps' text is the owner's: the notes written in the
engine (DEV14 and since), the section names ("Northshire Valley", 10-102),
moved spots and anything else on a step line. Writing a fresh plan over those
files used to throw all of that away.

So a generator never writes its own copy any more. It plans, then reads the
engine's file and keeps it, line by line:

- a planned step the engine's file has (same guide, action, quest and class;
  the n-th such step matches the n-th) is written exactly as the engine's line;
- a planned step the file doesn't have is new: the plan's line is used;
- a step in the file the plan doesn't have (one the owner added, or one the
  plan has dropped) stays, right after the step it followed;
- the file's opening comment lines stay.

Planned again on the same data, the result is the engine's file byte for
byte; `--check` in the generators says so, or lists what differs.
"""
import re

STEP = re.compile(r'^\s*\{ action = "([A-Z_]+)"')
QUEST = re.compile(r'\bquestId = (\d+)')
CLASS = re.compile(r'\bclass = ("[A-Z]+"|\{[^}]*\})')
GUIDE_ID = re.compile(r'^\s*id = "([^"]+)"')


def _keys(lines):
    """(key, line) for every step line; other lines as (None, line). A key is
    (guide, action, quest, class, anchor, n): steps without a quest (trainer
    visits, hearths) are placed by the quest step before them."""
    out, guide, seen, anchor = [], None, {}, None
    for line in lines:
        m = GUIDE_ID.match(line)
        if m:
            guide, anchor = m.group(1), None
        m = STEP.match(line)
        if not m:
            out.append((None, line))
            continue
        q = QUEST.search(line)
        c = CLASS.search(line)
        base = (guide, m.group(1), int(q.group(1)) if q else None, c.group(1) if c else None,
                None if q else anchor)
        n = seen.get(base, 0)
        seen[base] = n + 1
        key = base + (n,)
        if q:
            anchor = key
        out.append((key, line))
    return out


def keep(planned, existing):
    """The planned file's text with the engine file's step lines and opening comments kept.
    Returns (text, report) where report = {"kept": n, "new": [lines], "extra": [lines]}."""
    plan = _keys(planned.splitlines(keepends=True))
    have = _keys(existing.splitlines(keepends=True)) if existing else []
    by_key = {k: line for k, line in have if k}
    report = {"kept": 0, "new": [], "extra": []}
    out = []                      # (key, line)
    for k, line in plan:
        if k and k in by_key:
            out.append((k, by_key[k]))
            report["kept"] += 1
        else:
            if k:
                report["new"].append(line.strip())
            out.append((k, line))
    # Steps only the engine's file has stay after the step they followed there.
    placed = {k for k, _ in out if k}
    prev = None
    for k, line in have:
        if not k:
            continue
        if k not in placed:
            at = None
            if prev is not None:
                at = next((i for i, (k2, _) in enumerate(out) if k2 == prev), None)
            if at is None:     # first step of its guide: before the plan's first step of that guide
                at = next((i - 1 for i, (k2, _) in enumerate(out) if k2 and k2[0] == k[0]), len(out) - 1)
            out.insert(at + 1, (k, line))
            placed.add(k)
            report["extra"].append(line.strip())
        prev = k
    lines = [line for _, line in out]
    # The file's opening comments.
    head_old = []
    for _, line in have:
        if not line.startswith("--"):
            break
        head_old.append(line)
    if head_old:
        i = 0
        while i < len(lines) and lines[i].startswith("--"):
            i += 1
        lines = head_old + lines[i:]
    return "".join(lines), report


def describe(name, report):
    parts = [f"{report['kept']} steps as written in the engine"]
    if report["new"]:
        parts.append(f"{len(report['new'])} new from the plan")
    if report["extra"]:
        parts.append(f"{len(report['extra'])} kept that the plan doesn't have")
    return f"{name}: " + ", ".join(parts)
