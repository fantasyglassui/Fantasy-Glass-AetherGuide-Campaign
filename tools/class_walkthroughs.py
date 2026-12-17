"""Class quest walkthroughs: what to do at each class quest step, in plain words.

The generators write class quest steps with short notes ("accept X from Y",
"Collect Z"). tools/data/class_walkthroughs.json adds the walkthrough: where to
go, what to do there and what to watch out for, and moves an objective's map
point to where it actually happens when the generator could only place it at
the quest giver.

    by_quest: { "<questId>": {
        "accept": "sentence added to the accept step",
        "do": "the objective steps' note (after the quest name)",
        "do:<objective>": "the note for the step of that one objective",
        "at" / "at:<objective>": {"npc"|"object": name, "map", "x", "y"},
        "turnin": "sentence added to the hand-in step" } }
    by_name: the same, by quest name, for quests every class has (the dungeon set upgrade)
    names: quest names, for the objective notes

Run this after a generator, or on its own (again after editing the JSON: it replaces what it added before):

    python3 tools/class_walkthroughs.py                       # the campaign and the Dungeons and classes pack
    python3 tools/class_walkthroughs.py ../Fantasy-Glass-AetherGuide/AetherGuide_Starter/*.lua
    python3 tools/class_walkthroughs.py --check               # fail if a file would change

It only touches steps that carry a class filter, and running it twice changes nothing.
Generators that build step dicts can call apply_step() on each one instead.
"""
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "tools" / "data" / "class_walkthroughs.json"

_data = None


def data():
    global _data
    if _data is None:
        _data = json.loads(DATA.read_text(encoding="utf-8"))
    return _data


def entry(qid):
    """The walkthrough for a quest: its own entry over the one for its name."""
    d = data()
    out = dict(d["by_name"].get(d["names"].get(str(qid), ""), {}))
    out.update(d["by_quest"].get(str(qid), {}))
    return out


def _head(note, name):
    """Everything before the quest name in an objective note ("Warrior: ", "Warrior: Dungeon (X): ")."""
    i = note.find(name + ": ") if name else -1
    if i >= 0:
        return note[:i]
    j = note.find(": ")
    return note[:j + 2] if j >= 0 else ""


def _base(note, name):
    """The generator's own sentence(s) of an accept or hand-in note, without any walkthrough
    added before: "<Class>: accept <quest> from <npc>." and "It fits in during ... (a-b)."
    """
    if not name:
        return note
    m = re.match(r"(.*?(?:accept|start|turn in) " + re.escape(name) + r"[^.]*\.)( It fits in during .*?\(\d+-\d+\)\.)?",
                 note, re.I)
    return (m.group(1) + (m.group(2) or "")) if m else note


ABILITIES = re.compile(r" New around level \d+: .*$")
REWARDS = re.compile(r" Rewards listed: .*$")


def _append(note, text, name):
    # The class guides end a quest's accept note with the abilities new at its level
    # ("New around level 10: ...") and then its rewards ("Rewards listed: ..."): keep
    # those last, after the walkthrough.
    r = REWARDS.search(note)
    rewards = r.group(0) if r else ""
    note = note[:r.start()] if r else note
    m = ABILITIES.search(note)
    tail = (m.group(0) if m else "") + rewards
    note = note[:m.start()] if m else note
    if not text:
        return _base(note, name) + tail
    return _base(note, name).rstrip() + " " + text + tail


def apply_step(step):
    """Update one step dict (action, questId, class, objective, note, zoneMapId, x, y) in place.
    Returns True if it changed."""
    qid, action = step.get("questId"), step.get("action")
    if not qid or not step.get("class") or action not in ("ACCEPT", "COMPLETE", "TURNIN"):
        return False
    e = entry(qid)
    if not e:
        return False
    before = dict(step)
    note = step.get("note") or ""
    qname = data()["names"].get(str(qid), "")
    if action == "ACCEPT":
        step["note"] = _append(note, e.get("accept"), qname)
    elif action == "TURNIN":
        step["note"] = _append(note, e.get("turnin"), qname)
    else:
        obj = step.get("objective")
        text = e.get("do:" + obj) if obj else None
        at = e.get("at:" + obj) if obj else None
        if text is None:
            text, at = e.get("do"), e.get("at") if not obj or ("at:" + obj) not in e else at
        if text:
            name = data()["names"].get(str(qid), "")
            head = _head(note, name)
            if "Dungeon (" in head and text.startswith("Dungeon: "):
                text = text[len("Dungeon: "):]
            elif "Dungeon (" in head and not text.startswith(("Dungeon", "Raid")):
                head = re.sub(r"Dungeon \([^)]*\): ", "", head)    # this objective is outside
            step["note"] = f"{head}{name}: {text}" if name else head + text
        if at:
            step["zoneMapId"], step["x"], step["y"] = at["map"], at["x"], at["y"]
    return step != before


# -- route files ---------------------------------------------------------------
STR = r'"((?:[^"\\]|\\.)*)"'
LINE = re.compile(r'^(\s*)\{ action = "(\w+)",.*\}, *(--.*)?$')


def _unlua(s):
    return re.sub(r'\\(.)', lambda m: {"n": "\n"}.get(m.group(1), m.group(1)), s)


def _lua(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


_owned = None


def overlay_notes():
    """Notes the owner wrote by hand (tools/route_overlay.py): they are final, so
    the walkthrough leaves those steps alone."""
    global _owned
    if _owned is None:
        import route_overlay
        _owned = route_overlay.owned_notes()
    return _owned


def apply_line(line):
    if "questId = " not in line or "class = " not in line or "note = " not in line:
        return line
    n = re.search(r'note = ' + STR, line)
    if n and _unlua(n.group(1)) in overlay_notes():
        return line
    m = re.search(r'action = "(\w+)"', line)
    q = re.search(r'questId = (\d+)', line)
    if not (m and q):
        return line
    step = {"action": m.group(1), "questId": int(q.group(1)), "class": True}
    o = re.search(r'objective = ' + STR, line)
    if o:
        step["objective"] = _unlua(o.group(1))
    n = re.search(r'note = ' + STR, line)
    step["note"] = _unlua(n.group(1))
    pos = re.search(r'zoneMapId = (\d+), x = ([\d.]+), y = ([\d.]+)', line)
    if pos:
        step["zoneMapId"], step["x"], step["y"] = int(pos.group(1)), float(pos.group(2)), float(pos.group(3))
    old = dict(step)
    if not apply_step(step):
        return line
    if step["note"] != old["note"]:
        line = line[:n.start()] + "note = " + _lua(step["note"]) + line[n.end():]
    if pos and (step["zoneMapId"], step["x"], step["y"]) != (old["zoneMapId"], old["x"], old["y"]):
        line = re.sub(r'zoneMapId = \d+, x = [\d.]+, y = [\d.]+',
                      f'zoneMapId = {step["zoneMapId"]}, x = {step["x"]:.1f}, y = {step["y"]:.1f}', line, count=1)
    return line


def apply_text(text):
    return "".join(apply_line(l) for l in text.splitlines(keepends=True))


def apply_file(path, check=False):
    path = pathlib.Path(path)
    text = path.read_text(encoding="utf-8")
    new = apply_text(text)
    if new != text and not check:
        path.write_text(new, encoding="utf-8")
    return new != text


def default_files():
    # The dungeon quest guides (AetherGuide_Campaign_Dungeon) write their own dungeon notes.
    files = sorted(f for f in ROOT.glob("AetherGuide_Campaign_*/*.lua") if "_Dungeon/" not in str(f))
    files += sorted((ROOT / "packs" / "AetherGuide_DungeonsAndClasses").glob("Class_*.lua"))
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--check", action="store_true", help="fail if a file would change")
    args = ap.parse_args()
    files = args.files or default_files()
    changed = [f for f in files if apply_file(f, args.check)]
    for f in changed:
        print(("would change " if args.check else "updated ") + str(f))
    if args.check and changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
