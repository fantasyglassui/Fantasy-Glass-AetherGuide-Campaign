"""Quest experience for the engine's leveling lab (tools/route_data.py quest_xp),
without QuestieDB: only route quests the XP table has, never a made-up value.

Run from the repo root: python3 tests/route_data_xp_test.py   (tests/check.sh runs it)
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import route_data as rd  # noqa: E402

fail = 0


def check(ok, msg):
    global fail
    if not ok:
        fail += 1
        print("FAIL: " + msg)


route_quests = set()
for _, line in ((None, l) for d in ROOT.glob("AetherGuide_Campaign_*") for f in d.glob("*.lua")
                for l in f.read_text().splitlines() if l.strip().startswith("{ action =")):
    q = rd.field(line, "questId")
    if isinstance(q, int):
        route_quests.add(q)
check(len(route_quests) > 100, "the routes have quests")
some = sorted(route_quests)[:4]


class FakeDB:
    def __init__(self, xp):
        self.xp = xp


xp = {some[0]: [12, 910], some[1]: [20, 0], some[2]: [0, 500], 999999: [30, 2000]}
out = rd.quest_xp(FakeDB(xp))
check(out == {some[0]: [12, 910]}, "only route quests with a level and XP: %r" % out)
check(rd.quest_xp(FakeDB({})) == {}, "nothing known, nothing written")

# The written file: every entry is a route quest with a positive level and XP.
text = (ROOT / "RouteData.lua").read_text()
block = text.split("questXP = {", 1)
check(len(block) == 2, "RouteData.lua has questXP")
if len(block) == 2:
    entries = re.findall(r"\[(\d+)\] = \{ (\d+), (\d+) \}", block[1].split("\n    },", 1)[0])
    check(len(entries) > 100, "many quests have XP")
    for q, lvl, amount in entries:
        if int(q) not in route_quests or int(lvl) <= 0 or int(amount) <= 0:
            check(False, "bad entry %s" % q)
            break

print("route data xp: %s" % ("ok" if fail == 0 else "%d failed" % fail))
sys.exit(1 if fail else 0)
