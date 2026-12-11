"""Zone travel (tools/zone_travel.py) and the pass that moves short zone visits
(tools/zone_regroup.py), without QuestieDB.

Run from the repo root: python3 tests/zone_regroup_test.py   (tests/check.sh runs it)
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import zone_regroup as zr  # noqa: E402
import zone_travel as zt  # noqa: E402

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


WESTFALL, ELWYNN, STORMWIND = 1436, 1429, 1453


def step(action, qid, zone, x=50.0, y=50.0, **kw):
    return dict({"action": action, "questId": qid, "zoneMapId": zone, "x": x, "y": y}, **kw)


# -- hops and the travel tally ----------------------------------------------------
check(zt.hops(WESTFALL, WESTFALL) == 0, "same zone: no hops")
check(zt.hops(WESTFALL, ELWYNN) == 1, "next door: one hop")
check(zt.hops(WESTFALL, STORMWIND) == 2, "through Elwynn to Stormwind: two hops")
check(zt.hops(1437, 1439) == 1, "the Menethil boat to Darkshore: one hop")
t = zt.travel([step("ACCEPT", 1, WESTFALL), step("TURNIN", 1, ELWYNN), step("ACCEPT", 2, WESTFALL)])
check((t.changes, t.hops) == (2, 2), "there and back: two changes, two hops")
t = zt.travel([step("FLY", None, WESTFALL, note="Fly to Stormwind (Dungar Longdrink)."),
               step("TURNIN", 1, STORMWIND)])
check((t.changes, t.hops, t.flights) == (1, 0, 1), "a flight covers the trip")


# -- the order checker ----------------------------------------------------------------
db = FakeDB({1: q(), 2: q(), 3: q(pre=[2]), 4: q()})
ck = zr.Checker(db, start_level=14)
bad, _, _ = ck.run([step("ACCEPT", 1, WESTFALL), step("TURNIN", 1, WESTFALL), step("COMPLETE", 1, WESTFALL)])
check(("after", 1) in bad, "an objective after the turn-in")
bad, _, _ = ck.run([step("ACCEPT", 3, WESTFALL), step("ACCEPT", 2, WESTFALL), step("TURNIN", 2, WESTFALL)])
check(("pre", 3, 2) in bad, "a pickup before its prerequisite is handed in")
bad, _, _ = ck.run([step("ACCEPT", 4, WESTFALL, minLevel=20)])
check(("level", 4) in bad, "a pickup above the level the route has reached")
bad, _, _ = ck.run([step("TURNIN", 1, WESTFALL), step("ACCEPT", 1, WESTFALL)])
check(("accept", 1) in bad, "a turn-in before the pickup")
bad, _, _ = zr.Checker(db, start_level=14, log_limit=1).run([step("ACCEPT", 1, WESTFALL), step("ACCEPT", 2, WESTFALL)])
check(("log",) in bad, "more quests held than the log takes")


# -- moving a short visit -------------------------------------------------------------
def route(extra=()):
    """Westfall, one hand-in in Elwynn, more Westfall, then Elwynn anyway."""
    steps = [step("ACCEPT", 1, WESTFALL, 50, 50), step("ACCEPT", 2, WESTFALL, 52, 50),
             step("COMPLETE", 2, WESTFALL, 55, 55), step("TURNIN", 2, ELWYNN, 30, 60),
             step("COMPLETE", 1, WESTFALL, 56, 52), *extra, step("TURNIN", 1, WESTFALL, 50, 50),
             step("TRAVEL", None, ELWYNN, 40, 60, note="Head to Elwynn Forest."),
             step("ACCEPT", 4, ELWYNN, 32, 60), step("COMPLETE", 4, ELWYNN, 35, 70),
             step("TURNIN", 4, ELWYNN, 32, 60)]
    return [({"id": "g1", "minLevel": 12, "maxLevel": 20}, steps)]


log = []
parts, saved, moves = zr.regroup(db, route(), start_level=14, log=log)
order = [(s["action"], s.get("questId"), s["zoneMapId"]) for s in parts[0][1]]
check(moves == 1 and saved > 0, "the Elwynn hand-in moves")
check(order.index(("TURNIN", 2, ELWYNN)) > order.index(("TRAVEL", None, ELWYNN)),
      "it waits until the route is in Elwynn anyway")
t_before = zt.travel(route()[0][1])
t_after = zt.travel(parts[0][1])
check(t_after.changes < t_before.changes, "fewer zone changes")
check(len(parts[0][1]) == len(route()[0][1]), "no step lost")

# A pickup that needs it handed in first keeps it where it is.
parts, saved, moves = zr.regroup(db, route([step("ACCEPT", 3, WESTFALL, 56, 52)]), start_level=14)
check(moves == 0, "a prerequisite stays before the quest that needs it")

# Class steps don't move.
parts, saved, moves = zr.regroup(db, [({"id": "g1"}, [
    step("ACCEPT", 1, WESTFALL), step("TURNIN", 2, ELWYNN, **{"class": "MAGE"}), step("TURNIN", 1, WESTFALL),
    step("ACCEPT", 4, ELWYNN, 30, 60)])], start_level=14)
check(moves == 0, "a class step stays")

# Only guides without route choices trade visits.
two = [({"id": "a", "nextGuideId": "b"}, [step("ACCEPT", 1, WESTFALL), step("ACCEPT", 2, WESTFALL),
                                          step("TURNIN", 2, ELWYNN, 30, 60), step("TURNIN", 1, WESTFALL)]),
       ({"id": "b", "choices": [{"options": [{"id": "x"}]}]},
        [step("ACCEPT", 4, ELWYNN, 30, 60, choice="x"), step("TURNIN", 4, ELWYNN, 30, 60, choice="x")])]
parts, saved, moves = zr.regroup(db, two, start_level=14)
check(len(parts[0][1]) == 4 and len(parts[1][1]) == 2, "no move into a guide with route choices")
check(zr.chains(two) == [[0, 1]], "the main chain follows nextGuideId")

print("zone regroup: " + ("all passed" if not fail else f"{fail} failed"))
sys.exit(1 if fail else 0)
