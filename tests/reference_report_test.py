"""The reference data report (tools/reference_report.py), on made-up guides and
sources: conflicts, the missing list, coverage, snapshots and their compare,
affected guides and pasted corrections. No QuestieDB or Lua needed.

Run from the repo root: python3 tests/reference_report_test.py   (tests/check.sh runs it)
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import reference_report as rr  # noqa: E402

fail = 0


def check(ok, msg):
    global fail
    if not ok:
        fail += 1
        print("FAIL: " + msg)


def step(action, q=None, m=1436, x=None, y=None, **kw):
    s = {"action": action, "zoneMapId": m, "note": "n"}
    if q:
        s["questId"] = q
    if x is not None:
        s["x"], s["y"] = x, y
    s.update(kw)
    return s


GUIDES = [
    {"id": "a", "faction": "Alliance", "steps": [
        step("ACCEPT", 1, x=50, y=50), step("COMPLETE", 1, x=45, y=45, object=777, objectName="Crate"),
        step("TURNIN", 1, x=60, y=60), step("ACCEPT", 3, x=20, y=20), step("COMPLETE", 3, x=21, y=21, item=88)]},
    {"id": "b", "faction": "Alliance", "steps": [
        step("ACCEPT", 1, x=70, y=70), step("ACCEPT", 2), step("TURNIN", 2)]},
    {"id": "c", "faction": "Alliance", "steps": [step("ACCEPT", 1, x=50.05, y=50)]},
    # A class quest: the Horde take it from somebody else. Not a conflict.
    {"id": "h", "faction": "Horde", "steps": [step("ACCEPT", 3, m=1456, x=80, y=80)]},
]
ATT = {"quests": {"1": {"id": 1, "name": "Hides", "points": [[1436, 50.4, 50.2]]},
                  "3": {"id": 3, "name": "Class call", "points": [[1436, 20.2, 20.1], [1456, 80, 80]]}}}
NZ = {"zones": {"z": {"quests": [{"id": 1, "name": "Hides", "points": [[1436, 35, 35]]}]}}}


class FakeDB:
    """questdata.DB's few methods the report uses."""

    def __init__(self):
        self.quests = {1: {"name": "Hides"}, 3: {"name": "Class call"}}
        self.area_to_map = {40: 1436}
        self.npcs = {10: [[30, 30]], 11: [[60, 60]], 12: [[5, 5], [6, 6], [70, 70], [90, 90]]}

    def starters(self, qid):
        return [("npc", 12)] if qid == 1 else []

    def enders(self, qid):
        return [("npc", 10)] if qid == 1 else []

    def spawns(self, kind, eid):
        return {40: self.npcs.get(eid, [])}


ix = rr.index_routes(GUIDES)
ref = rr.reference(ATT, NZ, FakeDB())

# Index
check(ix["quests"][1]["uses"] == 5, "quest 1 is used by five steps")
check(ix["quests"][2]["noSpot"] == {"ACCEPT", "TURNIN"}, "quest 2 has no spots")
check(ix["objects"][777]["name"] == "Crate" and 1 in ix["objects"][777]["quests"], "the object and its quest")
check(ix["items"][88]["uses"] == 1, "the item")

# Sources
check(ref[1]["names"]["att"] == "Hides" and ref[1]["names"]["questiedb"] == "Hides", "names from every source")
check(ref[1]["start"].get("questiedb") is None, "a giver with four spread spawns has no spot")
check(ref[1]["end"]["questiedb"] == [(1436, 30.0, 30.0)], "the ender stands in one spot")
check(rr.unique_spot([(1, 1, 1), (1, 1.5, 1.2)]) == (1, 1, 1), "two spawns on one spot are one spot")
check(rr.unique_spot([(1, 1, 1), (1, 9, 9)]) is None, "two spots are no spot")

# Conflicts
cs = rr.conflicts(ix, ref)
pick = [c for c in cs if c["quest"] == 1 and c["field"] == "pickup"]
check(len(pick) == 1, f"quest 1's pickup is a conflict ({cs})")
if pick:
    guides = {r.get("guide") for r in pick[0]["routes"]}
    check(guides == {"a", "b"}, f"the two Alliance guides that disagree ({guides})")
    check("new_zones" in pick[0]["sources"] and "att" not in pick[0]["sources"], "new_zones disagrees, att agrees")
hand = [c for c in cs if c["quest"] == 1 and c["field"] == "handin"]
check(len(hand) == 1 and hand[0]["sources"].get("questiedb") == [[1436, 30.0, 30.0]], "the ender's spot disagrees")
check(not [c for c in cs if c["quest"] == 3], "a class quest with a giver per side isn't a conflict")
check(rr.conflicts(rr.index_routes([GUIDES[2]]), {}) == [], "one guide, no sources: nothing to disagree")

# Missing
ms = rr.missing(ix, ref)
check([m["quest"] for m in ms] == [2], f"only quest 2 is missing ({ms})")
check(ms and ms[0]["why"] == ["noName", "noPickup", "noHandIn"], "and why")

# Coverage
cov = rr.coverage(ix, ref)
k = cov["kinds"]["quest"]
check((k["quests"], k["named"], k["placed"]) == (3, 2, 2), f"quest totals ({k})")
check(k["confirmed"] == 2, "quests 1 and 3 agree with a second source")
z = {z["map"]: z for z in cov["zones"]}
check(z[1436]["quests"] == 3, "zone 1436")
check(cov["kinds"]["object"] == {"total": 1, "named": 1}, "objects")

# Snapshot and compare
old = rr.snapshot(ix, ref, "1.0")
check(old["quests"]["1"]["pickup"] == [1436, 50.0, 50.0], "the most used pickup spot")
check(old["quests"]["2"]["pickup"] is None and old["quests"]["2"]["name"] is None, "unknown quest")
moved = [dict(g) for g in GUIDES]
moved[0] = {"id": "a", "faction": "Alliance", "steps": [dict(s) for s in GUIDES[0]["steps"]]}
moved[0]["steps"][2]["x"] = 61
new = rr.snapshot(rr.index_routes(moved), ref, "1.1")
ch = rr.compare(old, new)
check(ch == [{"quest": 1, "field": "handin", "old": [1436, 60.0, 60.0], "new": [1436, 61.0, 60.0]}], f"one change ({ch})")
check(rr.compare(old, old) == [], "no change")
check(rr.compare({"quests": {}}, new) == [], "nothing to compare with")

# Affected guides
af = rr.affected(GUIDES, "quest", 1)
check([a["guide"] for a in af] == ["a", "b", "c"] and af[0]["steps"] == [1, 2, 3], f"guides using quest 1 ({af})")
check(rr.affected(GUIDES, "object", 777) == [{"guide": "a", "steps": [2]}], "object")
check(rr.affected(GUIDES, "zone", 1456) == [{"guide": "h", "steps": [1]}], "zone")
check(rr.affected(GUIDES, "item", 5) == [], "unused item")

# Pasted corrections
paste = """AetherGuide data corrections, format 1, version 8.0.0, profile forever, interface 16001
AGFIX 1 | quest 1 | handin | data 1436 60.0, 60.0 (routes) | seen 1436 30.2, 30.1 x3 | profile forever | agrees npcdata
AGFIX 1 | step a #1 | place | step 1436 50.0, 50.0 | stood 1436 51.0, 50.0 | quest 1 ACCEPT | note look here
AGFIX 1 | npc 12 | note | note stands by the well
something else
AGFIX 2 | future | format
"""
rows = rr.parse_corrections(paste)
check(len(rows) == 3, f"three lines read ({rows})")
check(rows[0]["kind"] == "quest" and rows[0]["id"] == "1" and rows[0]["field"] == "handin", "the first line")
check(rows[0]["seenSpot"] == (1436, 30.2, 30.1) and rows[0]["dataSpot"] == (1436, 60.0, 60.0), "its spots")
check(rows[1]["kind"] == "step" and rows[1]["stoodSpot"] == (1436, 51.0, 50.0), "a step report")
check(rows[2]["note"] == "stands by the well", "a note")
check(rr.parse_spot("garbage") is None, "a broken spot")

print("reference report: " + ("ok" if fail == 0 else f"{fail} failed"))
sys.exit(1 if fail else 0)
