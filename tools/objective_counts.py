"""How many: objective notes that say how many to kill or collect.

A route step for one objective reads "The People's Militia: Kill Defias
Trapper." The game wants 15 of them, and QuestieDB's objective text says so
("... kill 15 Defias Trappers and 15 Defias Smugglers ..."). This pass makes
the note "The People's Militia: Kill 15 × Defias Trapper." (the owner's
DEV14.132 form).

The counts come from QuestieDB only, read once into
tools/data/objective_counts.json ({questId: {"name": quest name, "counts":
{objective name: count}}}), so the pass itself needs no QuestieDB and runs
whenever a generator writes a route file (layout.write_route). A count is
taken from the objective text when exactly one number goes with the
objective's name (plural or singular, in full or by its last words, "7
Oracles" for Murloc Oracle, but only if no other objective of the quest could
be meant), written in figures or words ("five helpings of Crisp Spider Meat").
Anything else gets no count.

Where the owner counted in game and QuestieDB's text says otherwise, his count
is used (tools/data/owner_confirmed.json, tools/owner_confirmed.py: Army of the
Black Dragon's Firemane Scouts and Stalking the Stalkers' Silvermane Howlers,
15 each).

Only plain notes get one: "<Quest>: Kill <objective>." or "<Quest>: Collect
<objective> from <monsters>." (with no other colon: "JOB OPPORTUNITY: ..."
quests keep theirs as they are), on a step that isn't optional, and only where
the count is more than one. A note with more in it (a drop hint, a pull plan,
a walkthrough) is left alone, and so are the dungeon leveling routes and the
dungeon quest guides (the families in SKIP), as in DEV14.132.

    python3 tools/objective_counts.py --questiedb ../QuestieDB --refresh   # reread the counts
    python3 tools/objective_counts.py                                      # rewrite the route files
    python3 tools/objective_counts.py --check                              # fail if a file would change
"""
import argparse
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data" / "objective_counts.json"
sys.path.insert(0, str(HERE))

# Families whose files keep their notes as generated (DEV14.132 left them alone).
SKIP = {"runs", "dungeon"}

NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
       "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
       "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50}
NUMRE = r"(\d+|" + "|".join(sorted(NUM, key=len, reverse=True)) + r")"
# "five pieces of Tough Condor Meat", "four globes of Golem Oil"
MEASURE = (r"(?:(?:pieces?|helpings?|globes?|vials?|samples?|bundles?|portions?|handfuls?|chunks?|loads?|sets?|"
           r"bunches?|clumps?|piles?|bottles?|flasks?|sprigs?|strands?|units?|bolts?|bars?|stacks?|batches?|lumps?|"
           r"bags?|pinches?|scoops?|measures?|shards?|scraps?)\s+of\s+(?:the\s+)?)?")
IRREGULAR = {"mage": ["magi", "mages"], "man": ["men"], "woman": ["women"], "tooth": ["teeth"], "foot": ["feet"],
             "mouse": ["mice"], "goose": ["geese"]}


def _plurals(word):
    low = word.lower()
    for end, forms in IRREGULAR.items():
        if low.endswith(end):
            return [word[:len(word) - len(end)] + (f if word[-len(end)].islower() else f.capitalize()) for f in forms]
    if re.search(r"[^aeiou]y$", low):
        return [word[:-1] + "ies", word + "s"]
    if low.endswith("fe"):
        return [word[:-2] + "ves", word + "s"]
    if low.endswith("f"):
        return [word[:-1] + "ves", word + "s"]
    if re.search(r"(s|x|z|ch|sh)$", low):
        return [word + "es", word]
    return [word + "s", word + "es"]


def forms(name):
    """(how many words were dropped from the front, text) for each way the
    objective text may write `name`."""
    words = name.replace("-", " ").split(" ")
    out = []
    for start in range(len(words)):
        ws = words[start:]
        if start and (ws[0].lower() in ("of", "the") or words[start - 1].lower() == "of"):
            continue
        if "of" in ws[1:]:
            i = ws.index("of")
            out += [(start, " ".join(ws[:i - 1] + [p] + ws[i:])) for p in _plurals(ws[i - 1])]
        out += [(start, " ".join(ws[:-1] + [p])) for p in _plurals(ws[-1])]
        out.append((start, " ".join(ws)))
    return out


def _number(s):
    s = s.lower()
    return int(s) if s.isdigit() else NUM.get(s)


def matches(text, name):
    """{(span start, count)} for the best (fullest) way the text names `name`."""
    text = text.replace("-", " ")
    best, found = None, set()
    for start, form in forms(name):
        if best is not None and start > best:
            break
        pat = (r"(?<![\w])" + NUMRE + r"\s+" + MEASURE + r"(?:of\s+(?:the\s+)?)?" + re.escape(form)
               + r"(?![\w'])(?!\s+(?-i:[A-Z])[a-z])")
        hits = {(m.start(), _number(m.group(1))) for m in re.finditer(pat, text, re.I)}
        hits = {h for h in hits if h[1] is not None}
        if hits:
            best = start
            found |= hits
    return found


def quest_counts(objectives_text, names):
    """{objective name: count} for the objectives whose count the text gives without doubt."""
    text = " ".join(t for t in (objectives_text or []) if t)
    hits = {n: matches(text, n) for n in names}
    out = {}
    for n, h in hits.items():
        counts = {c for _, c in h}
        if len(counts) != 1:
            continue
        spans = {s for s, _ in h}
        if any(o != n and spans & {s for s, _ in hits[o]} for o in hits):
            continue    # the same words could mean another objective
        out[n] = counts.pop()
    return out


def objective_names(db, q):
    """Names of the quest's kill, object and item objectives, as the route notes write them."""
    obj = q.get("objectives") or []
    if isinstance(obj, dict):
        obj = [obj.get(i) for i in range(1, 6)]
    obj = list(obj) + [None] * 5
    names = []
    for idx, table in ((0, db.npcs), (1, db.objects), (2, db.items)):
        for e in obj[idx] or []:
            eid = e[0] if isinstance(e, list) else e
            rec = table.get(eid) if isinstance(eid, int) else None
            if rec and rec.get("name"):
                names.append(rec["name"])
    return names


def refresh(questiedb):
    import questdata as qd
    db = qd.DB(questiedb)
    out = {}
    for qid in sorted(db.quests):
        q = db.quests[qid]
        names = objective_names(db, q)
        if not names:
            continue
        counts = {n: c for n, c in quest_counts(q.get("objectivesText"), names).items() if c > 1}
        if counts:
            out[str(qid)] = {"name": q["name"], "counts": dict(sorted(counts.items()))}
    DATA.write_text(json.dumps({"source": "QuestieDB data/Forever quest objective text (objectivesText); "
                                          "tools/objective_counts.py --refresh",
                                "quests": out}, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                    encoding="utf-8")
    return out


_data = None


def data():
    """QuestieDB's counts, with the owner's confirmed counts over them."""
    global _data
    if _data is None:
        import owner_confirmed
        d = json.loads(DATA.read_text(encoding="utf-8"))["quests"] if DATA.exists() else {}
        for qid, objs in owner_confirmed.counts().items():
            if qid in d:
                d[qid] = dict(d[qid], counts=dict(d[qid]["counts"], **objs))
        _data = d
    return _data


STR = r'"((?:[^"\\]|\\.)*)"'
STEP = re.compile(r'^\s*\{ action = "COMPLETE", questId = (\d+), objective = ' + STR + r'.*?, note = ' + STR + r' \},\s*$')


def _unlua(s):
    return re.sub(r'\\(.)', lambda m: {"n": "\n"}.get(m.group(1), m.group(1)), s)


def _lua(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def counted(note, quest_name, objective, count):
    """The note with the count in, or None if it isn't a plain objective note."""
    m = re.fullmatch(r"([^:]*): (Kill|Collect) " + re.escape(objective) + r"( from [^;:]+)?\.", note)
    if not m or m.group(1) != quest_name:
        return None
    return f"{m.group(1)}: {m.group(2)} {count} × {objective}{m.group(3) or ''}."


def apply_text(text, family=None):
    """Route file text with the counts in. Running it twice changes nothing."""
    if family in SKIP:
        return text
    d = data()
    out = []
    for line in text.split("\n"):
        m = STEP.match(line)
        if m and "optional = true" not in line:
            e = d.get(m.group(1))
            obj = _unlua(m.group(2))
            if e and obj in e["counts"]:
                new = counted(_unlua(m.group(3)), e["name"], obj, e["counts"][obj])
                if new is not None:
                    line = line[:m.start(3)] + _lua(new) + line[m.end(3):]
        out.append(line)
    return "\n".join(out)


def main(argv=None):
    import layout
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--questiedb")
    ap.add_argument("--refresh", action="store_true", help="reread the counts from QuestieDB")
    ap.add_argument("--check", action="store_true", help="fail if a route file would change")
    args = ap.parse_args(argv)
    if args.refresh:
        if not args.questiedb:
            ap.error("--refresh needs --questiedb")
        print(f"{len(refresh(args.questiedb))} quests with counts in {DATA.relative_to(ROOT)}")
    changed = []
    for path in layout.files():
        text = path.read_text(encoding="utf-8")
        new = apply_text(text, layout.FAMILY_OF[path.name])
        if new != text:
            changed.append(path)
            if not args.check:
                path.write_text(new, encoding="utf-8")
    for p in changed:
        print(("would change " if args.check else "wrote ") + str(p.relative_to(ROOT)))
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
