"""Guide drafts (tools/draft_guides.py): choosing quests, the draft label, the
variants, the benchmark and the file it writes. Runs without QuestieDB; with
QUESTIEDB=<path> (or ../QuestieDB present) it also drafts a zone for real.

Run from the repo root: python3 tests/draft_guides_test.py   (tests/check.sh runs it)
"""
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import draft_guides as dg  # noqa: E402

fail = 0


def check(ok, msg):
    global fail
    if not ok:
        fail += 1
        print("FAIL: " + msg)


class FakeDB:
    def __init__(self, quests):
        self.quests = quests

    def quest(self, q):
        return self.quests.get(q)

    def faction_ok(self, q, faction):
        mask = self.quests[q].get("requiredRaces") or 0
        return mask == 0 or bool(mask & (1 | 4 | 8 | 64 if faction == "Alliance" else 2 | 16 | 32 | 128))


def q(level, **kw):
    d = {"name": f"Quest {level}", "questLevel": level, "requiredLevel": level - 2, "zoneOrSort": 40,
         "requiredClasses": 0, "requiredRaces": 0, "specialFlags": 0, "requiredSkill": None,
         "requiredSpecialization": None, "reputationReward": None}
    d.update(kw)
    return d


db = FakeDB({
    1: q(10), 2: q(12, requiredClasses=128), 3: q(12, requiredClasses=1), 4: q(11, requiredRaces=2),
    5: q(30), 6: q(11, specialFlags=1), 7: q(12, requiredRaces=64), 8: q(12, zoneOrSort=12),
    9: q(12, reputationReward=[[59, 250]]), 10: q(12, reputationReward=[[59, -50]]),
})

# Choosing quests.
got = dg.leveling_quests(db, "Alliance", "MAGE", "Gnome", 9, 13)
check(got == [1, 2, 7, 8, 9, 10], f"leveling: mage gnome quests, not the warrior's, Horde's, too high or repeatable: {got}")
got = dg.leveling_quests(db, "Alliance", "WARRIOR", "Human", 9, 13)
check(3 in got and 2 not in got and 7 not in got, f"leveling: the warrior's, not the mage's or the gnome's: {got}")
check(dg.zone_quests(db, "Alliance", 12) == [8], "zone: filed under the zone")
check(dg.rep_quests(db, "Alliance", 59) == [9], "rep: quests that give the reputation, not ones that take it")
check(dg.class_ok(q(1), None) and not dg.class_ok(q(1, requiredClasses=4), None), "class quests need the class")

# The label.
g = dg.label({"id": "Alliance_zone_1436", "title": "Zone", "faction": "Alliance", "nextGuideId": "x"}, "zone", ["QuestieDB"], "note")
check(g["id"] == "draft_alliance_zone_1436" and g["title"] == "Draft: Zone" and g["category"] == "Drafts", "labelled as a draft")
check(g["generated"]["reviewed"] is False and g["generated"]["tool"] == dg.TOOL, "generated, not reviewed")
check("nextGuideId" not in g, "a draft doesn't lead into a shipped route")

# Variants.
steps = [
    {"action": "ACCEPT", "questId": 1, "zoneMapId": 1436, "x": 1, "y": 1},
    {"action": "ACCEPT", "questId": 2, "zoneMapId": 1436, "x": 2, "y": 2, "pre": [1]},
    {"action": "ACCEPT", "questId": 3, "zoneMapId": 1436, "x": 3, "y": 3, "optional": True, "groupSize": 5},
    {"action": "ACCEPT", "questId": 4, "zoneMapId": 1436, "x": 4, "y": 4, "optional": True},
    {"action": "ACCEPT", "questId": 5, "zoneMapId": 1429, "x": 5, "y": 5},
]
route = {"id": "r", "title": "R", "minLevel": 16, "maxLevel": 20, "steps": steps}
hc, drop = dg.hardcore_variant(route, lambda qid: "escort" if qid == 1 else None)
ids = [s["questId"] for s in hc]
check(ids == [4, 5], f"hardcore: the escort, what needs it and the group step out: {ids}")
check(drop[2] == "needs a quest left out", "the reason for the follow-up")
sp, drop = dg.speed_variant(route, lambda qid: {1: 9, 2: 12, 5: 30}.get(qid))
ids = [s["questId"] for s in sp]
check(ids == [5], f"speed: optional steps and quests far under the level out: {ids}")
co = dg.complete_variant(route, lambda m, last, have: [{"action": "ACCEPT", "questId": 99, "zoneMapId": m, "x": 9, "y": 9}]
                         if m == 1436 else [])
check([s["questId"] for s in co] == [1, 2, 3, 4, 99, 5], "complete: the zone's quests after its last step there")
check(co[3].get("optional") is None and co[2].get("optional") is True, "complete: optional made part of it, group stays optional")
check(steps[3].get("optional") is True, "the source route isn't changed")

# Benchmark without the db.
m = dg.measure(route)
check((m["steps"], m["quests"], m["zones"], m["zone_changes"]) == (5, 5, 2, 1), f"measures: {m}")
check(m["minutes"] is None and m["xp"] is None, "no db: no estimate, nothing made up")
check(len(dg.bench_table([("f", "r", m)])) == 3, "a table row")

# The file.
with tempfile.TemporaryDirectory() as tmp:
    lua, md = dg.write("t", [(g, steps)], "draft_guides.py zone", {7: "other faction"}, set(), None, tmp)
    text = lua.read_text()
    check(text.startswith("-- DRAFT, NOT REVIEWED."), "the file says what it is")
    check("generated = { kind = \"zone\"" in text and "reviewed = false" in text, "the guide carries the label")
    check(dg.generated_ids(text) == {"draft_alliance_zone_1436"}, "the label is found again")
    check("API_VERSION ~= 1 then return end" in text, "guarded like every route file")
    check("7: other faction" in md.read_text(), "the review list says what was left out")

# For real, when QuestieDB is here.
qdb = os.environ.get("QUESTIEDB") or str(ROOT.parent / "QuestieDB")
if pathlib.Path(qdb, "data", "Forever").exists():
    with tempfile.TemporaryDirectory() as tmp:
        res = dg.main(["zone", "--questiedb", qdb, "--zone", "1436", "--out", tmp])
        guide, st = res[0]
        check(len(st) > 20 and all(s.get("zoneMapId") for s in st), "a real zone draft with places")
        check(guide["generated"]["reviewed"] is False, "labelled")

if fail:
    print(f"{fail} failed")
    sys.exit(1)
print("draft guides: all passed")
