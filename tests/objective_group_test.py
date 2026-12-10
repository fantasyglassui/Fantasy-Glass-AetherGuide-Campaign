"""The pass that does nearby objectives together (tools/objective_group.py), without QuestieDB.

Run from the repo root: python3 tests/objective_group_test.py   (tests/check.sh runs it)
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import objective_group as og  # noqa: E402

fail = 0


def check(ok, msg):
    global fail
    if not ok:
        fail += 1
        print("FAIL: " + msg)


class FakeDB:
    """Just enough of questdata.DB for the pass: quest levels, prerequisites and XP."""

    def __init__(self, quests):
        self.quests = quests
        self.xp = {q: [0, 500] for q in quests}

    def quest(self, q):
        return self.quests.get(q)


def q(level=14, pre=()):
    return {"questLevel": level, "requiredLevel": level - 2, "preQuestSingle": list(pre), "preQuestGroup": []}


W = 1436
db = FakeDB({n: q() for n in range(1, 8)})


def step(action, qid, x, y, **kw):
    return dict({"action": action, "questId": qid, "zoneMapId": W, "x": float(x), "y": float(y)}, **kw)


def order(parts):
    return [(s["action"], s["questId"]) for s in parts[0][1]]


def run(steps, meta=None):
    return og.group(db, [(meta or {"id": "g"}, steps)], start_level=14)


# -- finding split pairs --------------------------------------------------------------
camp = [step("ACCEPT", 1, 50, 50), step("ACCEPT", 2, 50, 50), step("ACCEPT", 3, 50, 50),
        step("COMPLETE", 1, 20, 20), step("COMPLETE", 3, 80, 80), step("COMPLETE", 2, 21, 21),
        step("TURNIN", 1, 50, 50), step("TURNIN", 2, 50, 50), step("TURNIN", 3, 50, 50)]
check(og.splits(camp) == [(3, 5)], "two objectives side by side with a walk away between")
check(og.splits([s for s in camp if s["questId"] != 3]) == [], "no walk away: no split")
check(og.count([({"id": "g"}, camp)]) == 1, "the audit's count")

# -- the later objective comes back to the earlier one ----------------------------------
parts, saved, moves = run([dict(s) for s in camp])
got = order(parts)
check(moves == 1 and saved > 0, "a move that shortens the walk")
check(got.index(("COMPLETE", 2)) == got.index(("COMPLETE", 1)) + 1, "the two objectives are done together")
check(og.count(parts) == 0, "no split left")
check(len(parts[0][1]) == len(camp), "no step lost")

# -- not before the pickup: the earlier one waits instead -------------------------------
late = [step("ACCEPT", 1, 50, 50), step("ACCEPT", 3, 50, 50), step("COMPLETE", 1, 20, 20),
        step("COMPLETE", 3, 80, 80), step("ACCEPT", 2, 80, 80), step("COMPLETE", 2, 21, 21),
        step("TURNIN", 1, 50, 50), step("TURNIN", 2, 50, 50), step("TURNIN", 3, 50, 50)]
parts, saved, moves = run(late)
got = order(parts)
check(got.index(("ACCEPT", 2)) < got.index(("COMPLETE", 2)), "an objective never comes before its pickup")
check(moves == 1 and abs(got.index(("COMPLETE", 1)) - got.index(("COMPLETE", 2))) == 1,
      "the earlier objective moves to the later one")

# -- the earlier one takes its hand-in along when it would pass it ----------------------
handin = [step("ACCEPT", 1, 50, 50), step("ACCEPT", 3, 50, 50), step("COMPLETE", 1, 20, 20),
          step("TURNIN", 1, 22, 22), step("COMPLETE", 3, 80, 80), step("ACCEPT", 2, 80, 80),
          step("COMPLETE", 2, 21, 21), step("TURNIN", 2, 50, 50), step("TURNIN", 3, 50, 50)]
parts, saved, moves = run(handin)
got = order(parts)
check(moves == 1, "the move with its hand-in")
check(got.index(("COMPLETE", 2)) < got.index(("COMPLETE", 1)) < got.index(("TURNIN", 1)),
      "objective, then its hand-in, after the other objective")

# -- class steps stay ------------------------------------------------------------------
cls = [dict(s, **({"class": "MAGE"} if s["action"] == "COMPLETE" and s["questId"] in (1, 2) else {}))
       for s in camp]
parts, saved, moves = run(cls)
check(moves == 0 and order(parts) == order([({}, cls)]), "class steps don't move")

# -- no shorter, no move ---------------------------------------------------------------
onway = [step("TRAVEL", None, 40, 60), step("ACCEPT", 1, 40, 60), step("ACCEPT", 2, 40, 60), step("COMPLETE", 1, 40, 60),
         step("ACCEPT", 4, 45, 90), step("COMPLETE", 4, 45, 90), step("COMPLETE", 2, 42, 63),
         step("TURNIN", 1, 40, 60), step("TURNIN", 2, 40, 60), step("TURNIN", 4, 40, 60)]
parts, saved, moves = run(onway)
check(moves == 0, "on the way back anyway: no move")

# -- a pickup from an item never moves earlier -----------------------------------------
p = og.Pass(db, [({"id": "g"}, [dict(s) for s in camp] + [step("ACCEPT", 5, 21, 21, item=1234),
                                                         step("TURNIN", 5, 21, 21)])], [0], 14)
steps = p.guide_path(p.flat, 0, p.paths[0][0])
item = steps[9]
check(p.try_move(0, [item], steps[3], False, 14) is None, "an item pickup stays where it was found")

# -- route choices: each option is a path of its own -------------------------------------
meta = {"id": "g", "choices": [{"options": [{"id": "a"}, {"id": "b"}]}]}
check(og.options(meta) == [frozenset({"a"}), frozenset({"b"})], "the default path, then the other option")
parts, saved, moves = run([dict(s, choice="b") for s in camp], meta)
check(moves == 1 and og.count(parts) == 0, "a split on another route choice")

print("objective group: " + ("all passed" if not fail else f"{fail} failed"))
sys.exit(1 if fail else 0)
