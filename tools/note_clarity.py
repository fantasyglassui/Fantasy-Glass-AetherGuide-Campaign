"""9.0 (9022): objective notes that say what to do.

Some quest objectives have no name to kill or collect, only the game's own
progress text, which reads as a state: "Kodos Tamed", "Souls Freed",
"Southern Tower Ablaze", "Lumber Mill Assaulted". The generators put that
text in the step's note as it is ("Kodo Roundup: Kodos Tamed."), which tells
you what will be true when you're done, not what to do. This turns such text
into an instruction, from the game's own words only:

- "<thing> <done-word>" becomes "<do-word> <thing>" ("Souls Freed" -> "Free
  Souls", "Southern Tower Ablaze" -> "Set Southern Tower ablaze"), for the
  done-words in DONE below;
- a state text without a done-word ("Gelkak's First Mate") becomes the quest's
  own objective text ("Find Gelkak's First Mate, the Threshwackonator 4100,
  and lead it back to Gelkak"), when it has one short enough;
- anything else stays as it is.

Text that already starts with an instruction ("Find ...", "Heal and fortify
...") is left alone. The route planner (build_route.Planner.objective_note)
calls clear_text() for new notes; run this file to fix the shipped notes:

    python3 tools/note_clarity.py --questiedb ../QuestieDB            # rewrite and write docs/NOTE_CLARITY.md
    python3 tools/note_clarity.py --questiedb ../QuestieDB --check    # fail if a note would change
    python3 tools/note_clarity.py --questiedb ../QuestieDB ../Fantasy-Glass-AetherGuide/AetherGuide_Starter/*.lua
"""
import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "packs"))

# done-word (lower case) -> the instruction's verb
DONE = {
    "destroyed": "Destroy", "freed": "Free", "captured": "Capture", "assaulted": "Assault",
    "marked": "Mark", "burned": "Burn", "cured": "Cure", "healed": "Heal", "cleansed": "Cleanse",
    "tamed": "Tame", "banished": "Banish", "awoken": "Wake", "recovered": "Recover", "planted": "Plant",
    "buried": "Bury", "fired": "Fire", "collected": "Collect", "charged": "Charge", "rescued": "Rescue",
    "slain": "Slay", "found": "Find", "activated": "Activate", "placed": "Place", "used": "Use",
    "discovered": "Discover", "created": "Create",
}
# Instructions already: the text starts with one of these.
VERBS = {
    "find", "heal", "extinguish", "capture", "shut", "visit", "check", "burn", "scare", "rescue", "destroy",
    "read", "free", "test", "view", "return", "deliver", "toss", "open", "accept", "use", "kill", "collect",
    "slay", "defend", "protect", "escort", "speak", "talk", "investigate", "search", "explore", "place",
    "plant", "light", "bring", "take", "go", "travel", "listen", "locate", "summon", "obtain", "gather",
    "help", "save", "release", "retrieve", "inspect", "examine", "set", "throw", "mark", "survey", "scout",
    "fire", "drink", "eat", "ring", "touch", "smash", "break", "dig", "pray", "offer", "cast", "activate",
}
TASK_MAX = 160


def task_text(q):
    import build_route
    return build_route.task_text(q)


def imperative(text):
    """The instruction for a state text, or None when it already is one or has no done-word."""
    words = text.strip().rstrip(".").split()
    if len(words) < 2 or words[0].lower() in VERBS:
        return None
    last = words[-1].lower()
    thing = " ".join(words[:-1])
    if last == "ablaze":
        return f"Set {thing} ablaze"
    if last in DONE:
        return f"{DONE[last]} {thing}"
    return None


def is_state(text):
    words = (text or "").strip().split()
    return bool(words) and words[0].lower() not in VERBS


def clear_text(text, q=None):
    """The objective as an instruction (see the module doc), or the text unchanged."""
    if not text or not is_state(text):
        return text
    imp = imperative(text)
    if imp:
        return imp
    said = task_text(q) if q else None
    if said and len(said) <= TASK_MAX:
        return said
    return text


def state_texts(db, qid):
    """The quest's objective texts that are states: [(text, clear)]."""
    q = db.quest(qid)
    if not q:
        return []
    import questdata as qd
    objs = q.get("objectives") or []
    objs = qd._seq(objs, 6) if objs else []
    out = []
    for grp in (objs[0] if objs else None, objs[1] if len(objs) > 1 else None):
        for e in grp or []:
            if isinstance(e, list) and len(e) > 1 and isinstance(e[1], str):
                new = clear_text(e[1], q)
                if new != e[1]:
                    out.append((e[1], new))
    return out


NOTE = re.compile(r'(note = ")((?:[^"\\]|\\.)*)(")')
QID = re.compile(r'questId = (\d+)')


def fix_line(line, db):
    """(new line, [(quest, before, after)])."""
    if 'action = "COMPLETE"' not in line:
        return line, []
    m, qm = NOTE.search(line), QID.search(line)
    if not (m and qm):
        return line, []
    qid = int(qm.group(1))
    note = m.group(2)
    changes = []
    for old, new in state_texts(db, qid):
        esc_old, esc_new = old.replace('"', '\\"'), new.replace('"', '\\"')
        # Only where the objective text is a whole part of the note: after ": " (first part,
        # capitalised) or "; " (a later part, lower case), before "." or ";".
        first = re.compile(r'(?<=: )' + re.escape(esc_old) + r'(?=[.;])')
        later = re.compile(r'(?<=; )' + re.escape(esc_old) + r'(?=[.;])')
        if first.search(note) or later.search(note):
            note = first.sub(lambda _: esc_new, note)
            note = later.sub(lambda _: esc_new[0].lower() + esc_new[1:], note)
            changes.append((qid, old, new))
    if not changes:
        return line, []
    return line[:m.start(2)] + note + line[m.end(2):], changes


def shipped_files():
    import audit_guides
    routes, alone = audit_guides.audited_files()
    return list(routes) + list(alone)


def run(db, files, write=True):
    """{file: [(quest, before, after)]}."""
    out = {}
    for path in files:
        text = path.read_text()
        lines = text.splitlines(keepends=True)
        changed = []
        for k, line in enumerate(lines):
            new, ch = fix_line(line, db)
            if ch:
                lines[k] = new
                changed += ch
        if changed:
            out[path] = changed
            if write:
                path.write_text("".join(lines))
    return out


def report(db, results):
    seen = {}
    for path, changes in results.items():
        for qid, old, new in changes:
            e = seen.setdefault((qid, old, new), set())
            e.add(str(path))
    lines = ["# Clearer objective notes", "",
             "Written by `tools/note_clarity.py`. Objective notes that gave the game's progress text (a state:",
             "\"Kodos Tamed\") now say what to do, in the game's own words. Evidence: the objective text and the",
             "quest's objective text in QuestieDB.", "",
             f"{sum(len(c) for c in results.values())} steps in {len(results)} files.", "",
             "| Quest | Before | After | QuestieDB objective text | Files |", "| --- | --- | --- | --- | ---: |"]
    for (qid, old, new), files in sorted(seen.items()):
        q = db.quest(qid) or {}
        said = (task_text(q) or "-").replace("|", "/")
        lines.append(f"| {qid} {q.get('name', '')} | {old} | {new} | {said} | {len(files)} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--report", default=str(ROOT / "docs" / "NOTE_CLARITY.md"))
    ap.add_argument("files", nargs="*", help="other route files (the engine's starter routes); default: the campaign's")
    args = ap.parse_args()
    import questdata as qd
    db = qd.load(args.questiedb)
    files = [pathlib.Path(f).resolve() for f in args.files] or shipped_files()
    results = run(db, files, write=not args.check)
    n = sum(len(c) for c in results.values())
    print(f"{n} notes {'would change' if args.check else 'changed'} in {len(results)} files")
    if args.check:
        sys.exit(1 if n else 0)
    if not args.files:
        pathlib.Path(args.report).write_text(report(db, results))


if __name__ == "__main__":
    main()
