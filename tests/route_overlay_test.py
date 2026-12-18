"""DEV14.132: the owner's edits to the generated route files kept as data
(tools/route_overlay.py, tools/data/dev14_overlay.json) and the objective counts
(tools/objective_counts.py). Without them a generator run loses his directions,
counts, position fixes, prerequisites, step order and new step fields.

Run from the repo root: python3 tests/route_overlay_test.py
"""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import layout  # noqa: E402
import objective_counts as OC  # noqa: E402
import owner_confirmed as OWN  # noqa: E402
import route_overlay as RO  # noqa: E402

HEAD = ("-- AetherGuide_Campaign_Speed/Speed_Alliance.lua\n"
        "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n")


def guide(gid, steps, last=False):
    lines = ["AetherGuide:RegisterGuide({", f'    id = "{gid}",', '    title = "T",', '    faction = "Alliance",',
             "    minLevel = 12,", f"    maxLevel = {60 if last else 20},"]
    if not last:
        lines.append('    nextGuideId = "speed_alliance_next",')
    lines += ["    steps = {"] + ["        " + s + "," for s in steps] + ["    },", "})"]
    return "\n".join(lines)


A = '{ action = "ACCEPT", questId = 22, zoneMapId = 1436, x = 56.4, y = 30.5, minLevel = 9, note = "Accept Goretusk Liver Pie from Salma Saldean." }'
B = '{ action = "ACCEPT", questId = 64, zoneMapId = 1436, x = 60.0, y = 19.4, minLevel = 9, note = "Accept The Forgotten Heirloom from Farmer Furlbrow." }'
C = '{ action = "HEARTH", zoneMapId = 1436, x = 52.9, y = 53.7, hearth = "SET", note = "Make Innkeeper Heather your home." }'
K = ('{ action = "COMPLETE", questId = 12, objective = "Defias Trapper", objectiveType = "monster", objectiveSlot = 1, '
     'zoneMapId = 1436, x = 47.9, y = 42.7, note = "The People\'s Militia: Kill Defias Trapper." }')


class Overlay(unittest.TestCase):
    def setUp(self):
        self.base = HEAD + guide("speed_alliance_westfall_12_20", [A, B, C]) + "\n"
        self.edit = {"guides": {"alliance_westfall_12_20": {
            "steps": [
                {"in": ["speed"], "step": "ACCEPT:q22#1", "was": {"x": 56.4, "y": 30.5}, "set": {"x": 56.3, "y": 30.6}},
                {"in": ["speed"], "step": "HEARTH:m1436:set#1", "was": {"note": "Make Innkeeper Heather your home."},
                 "set": {"bindNearStep": True, "note": "Walk to Heather's inn. Make Innkeeper Heather your home."}},
                {"in": ["campaign"], "step": "ACCEPT:q64#1", "was": {"x": 60.0}, "set": {"x": 59.8}},
            ],
            "moves": [{"in": ["speed"], "step": "HEARTH:m1436:set#1", "after": None}]}}}

    def test_edits_moves_and_new_fields(self):
        text, problems = RO.apply_overlay(self.base, "speed", self.edit)
        self.assertEqual(problems, [])
        steps = [l.strip() for l in text.split("\n") if l.strip().startswith("{ action")]
        self.assertTrue(steps[0].startswith('{ action = "HEARTH", zoneMapId = 1436, x = 52.9, y = 53.7, hearth = "SET", '
                                            'bindNearStep = true, note = "Walk to Heather'), steps[0])
        self.assertIn("x = 56.3, y = 30.6", steps[1])
        self.assertIn("x = 60.0", steps[2], "an edit for another family is not made")

    def test_twice_changes_nothing(self):
        once, _ = RO.apply_overlay(self.base, "speed", self.edit)
        twice, problems = RO.apply_overlay(once, "speed", self.edit)
        self.assertEqual(problems, [])
        self.assertEqual(once, twice)

    def test_a_changed_step_is_not_edited(self):
        changed = self.base.replace("x = 56.4, y = 30.5", "x = 50.0, y = 30.5")
        text, problems = RO.apply_overlay(changed, "speed", self.edit)
        self.assertIn("x = 50.0, y = 30.5", text)
        self.assertTrue(any("ACCEPT:q22#1 changed since the edit" in p for p in problems), problems)

    def test_derive_round_trip(self):
        target, _ = RO.apply_overlay(self.base, "speed", self.edit)
        a = RO.split_guides(self.base)[3]
        b = RO.split_guides(target)[3]
        entry = RO.derive_guide(a, b)
        got, problems = RO.apply_overlay(self.base, "speed", {"guides": {"alliance_westfall_12_20": {
            k: [dict(e, **{"in": ["speed"]}) for e in v] for k, v in entry.items()}}})
        self.assertEqual(problems, [])
        self.assertEqual(got, target)

    def test_level_goal_on_the_last_part_only(self):
        text = HEAD + guide("speed_alliance_westfall_12_20", [A]) + "\n\n" + guide("speed_alliance_finish_60", [B], last=True)
        out = RO.apply_goal(text, "speed")
        self.assertEqual(out.count(RO.GOAL_LINE), 1)
        self.assertIn('id = "speed_alliance_finish_60",\n' + RO.GOAL_LINE, out)
        self.assertEqual(RO.apply_goal(text, "runs").count(RO.GOAL_LINE), 0)


class Counts(unittest.TestCase):
    TEXT = ["Gryan Stoutmantle wants you to kill 15 Defias Trappers and 15 Defias Smugglers then return to him."]

    def test_count_from_the_objective_text(self):
        self.assertEqual(OC.quest_counts(self.TEXT, ["Defias Trapper", "Defias Smuggler"]),
                         {"Defias Trapper": 15, "Defias Smuggler": 15})
        self.assertEqual(OC.quest_counts(["Chef Breanna wants five pieces of Tough Condor Meat and five helpings "
                                          "of Crisp Spider Meat."], ["Tough Condor Meat", "Crisp Spider Meat"]),
                         {"Tough Condor Meat": 5, "Crisp Spider Meat": 5})
        self.assertEqual(OC.quest_counts(["Kill 7 Tidehunters, 7 Warriors and 7 Oracles."], ["Murloc Oracle"]),
                         {"Murloc Oracle": 7})
        # "Ogre" must not take the Ogre-Mages' number.
        self.assertEqual(OC.quest_counts(["Slay 15 Firegut Ogre-Mages, 7 Firegut Ogres, and 7 Firegut Ogre Brutes."],
                                         ["Firegut Ogre", "Firegut Ogre Mage"]),
                         {"Firegut Ogre": 7, "Firegut Ogre Mage": 15})
        # Pieces of one key: no count for each piece.
        self.assertEqual(OC.quest_counts(["Find and return the three pieces of Gelkak's Key to Gelkak."],
                                         ["Middle of Gelkak's Key", "Bottom of Gelkak's Key"]), {})

    def test_only_plain_notes(self):
        self.assertEqual(OC.counted("The People's Militia: Kill Defias Trapper.", "The People's Militia",
                                    "Defias Trapper", 15), "The People's Militia: Kill 15 × Defias Trapper.")
        self.assertIsNone(OC.counted("The People's Militia: Kill Defias Trapper. If a map drops, take it.",
                                     "The People's Militia", "Defias Trapper", 15))

    def test_pass_on_a_route_file(self):
        OC._data = {"12": {"name": "The People's Militia", "counts": {"Defias Trapper": 15}}}
        try:
            text = HEAD + guide("speed_alliance_westfall_12_20", [K]) + "\n"
            out = OC.apply_text(text, "speed")
            self.assertIn("Kill 15 × Defias Trapper.", out)
            self.assertEqual(OC.apply_text(out, "speed"), out)
            self.assertEqual(OC.apply_text(text, "runs"), text, "the dungeon leveling routes keep their notes")
        finally:
            OC._data = None


class Shipped(unittest.TestCase):
    def test_route_files_are_finished(self):
        problems = []
        for path in layout.files():
            text = path.read_text(encoding="utf-8")
            self.assertEqual(RO.finish(path.name, text, None, problems), text, path.name)
        self.assertEqual(problems, [])

    def test_rejected_edits_say_why(self):
        d = json.loads(RO.DATA.read_text(encoding="utf-8"))
        for r in d["rejected"]:
            self.assertGreater(len(r["reason"]), 40)

    def test_dev14_fields_in_place(self):
        text = layout.route_path("Alliance_Campaign_12_60.lua").read_text(encoding="utf-8")
        for field in ("bindNearStep = true", "arrivalMapId = ", "manualEntrance = true", RO.GOAL_LINE.strip(),
                      "Kill 15 × Defias Trapper", "Choose a 12-20 route."):
            self.assertIn(field, text)


class OwnerConfirmed(unittest.TestCase):
    """Values the owner confirmed in game (Dec 2026) over QuestieDB's and
    AllTheThings' (tools/data/owner_confirmed.json)."""

    def test_entries_say_what_they_override(self):
        self.assertEqual(OWN.problems(), [])
        self.assertEqual(len(OWN.data()["counts"]), 2)
        self.assertEqual(len(OWN.data()["positions"]), 8)

    def test_his_counts_over_questiedb(self):
        OC._data = None
        try:
            d = OC.data()
            self.assertEqual(d["1168"]["counts"]["Firemane Scout"], 15)
            self.assertEqual(d["1168"]["counts"]["Firemane Ash Tail"], 10, "only the confirmed objective")
            self.assertEqual(d["7828"]["counts"]["Silvermane Howler"], 15)
            self.assertEqual(d["7828"]["counts"]["Silvermane Stalker"], 10)
            line = ('{ action = "COMPLETE", questId = 1168, objective = "Firemane Scout", objectiveType = "monster", '
                    'objectiveSlot = 1, zoneMapId = 1427, x = 40.0, y = 40.0, '
                    'note = "Army of the Black Dragon: Kill Firemane Scout." }')
            out = OC.apply_text(HEAD + guide("speed_horde_scarlet_42_48", [line]) + "\n", "speed")
            self.assertIn("Army of the Black Dragon: Kill 15 × Firemane Scout.", out)
        finally:
            OC._data = None

    def test_positions_exact_only(self):
        self.assertTrue(OWN.position_ok(91698, "ACCEPT", 2482, 31.4, 58.7))
        self.assertTrue(OWN.position_ok(5644, "TURNIN", 1458, 49.1, 18.3))
        self.assertFalse(OWN.position_ok(91698, "ACCEPT", 2482, 31.6, 58.7), "no wider tolerance")
        self.assertFalse(OWN.position_ok(91698, "TURNIN", 2482, 29.0, 58.4))
        self.assertFalse(OWN.position_ok(5644, "ACCEPT", 1458, 49.1, 18.3), "only the listed action")
        self.assertFalse(OWN.position_ok(5645, "TURNIN", 1458, 49.1, 18.3), "only the listed quest")

    def test_applied_in_the_route_files(self):
        d = json.loads(RO.DATA.read_text(encoding="utf-8"))
        self.assertEqual(d["rejected"], [], "the owner's edits are all applied")
        horde = layout.route_path("Horde_Campaign_12_60.lua").read_text(encoding="utf-8")
        alliance = layout.route_path("Alliance_Campaign_12_60.lua").read_text(encoding="utf-8")
        self.assertIn("Army of the Black Dragon: Kill 15 × Firemane Scout.", horde)
        self.assertIn("Stalking the Stalkers: Kill 15 × Silvermane Howler.", horde)
        self.assertNotIn("Kill 10 × Silvermane Howler", horde)
        for e in OWN.data()["positions"]:
            text = alliance + horde
            want = f'action = "{e["action"]}", questId = {e["questId"]}, zoneMapId = {e["zoneMapId"]}, x = {e["x"]}, y = {e["y"]}'
            self.assertIn(want, text, e)


class AddEdits(unittest.TestCase):
    """10.0 (10-806): route_overlay.py add merges derived edits into the overlay."""

    def overlay(self):
        return {"about": "x", "guides": {"alliance_westfall_12_20": {"steps": [
            {"in": ["campaign", "speed"], "step": "ACCEPT:q64#1", "was": {"x": 60.0}, "set": {"x": 59.8}}]}}}

    def test_a_later_edit_of_the_same_step_keeps_the_generators_value_as_was(self):
        edits = {"guides": {"alliance_westfall_12_20": {"steps": [
            {"in": ["campaign"], "step": "ACCEPT:q64#1", "was": {"x": 59.8, "note": "Old."},
             "set": {"x": 59.7, "note": "New."}}]}}}
        got = RO.merge_overlay(self.overlay(), edits)["guides"]["alliance_westfall_12_20"]["steps"]
        self.assertIn({"in": ["speed"], "step": "ACCEPT:q64#1", "was": {"x": 60.0}, "set": {"x": 59.8}}, got)
        self.assertIn({"in": ["campaign"], "step": "ACCEPT:q64#1", "was": {"x": 60.0, "note": "Old."},
                       "set": {"x": 59.7, "note": "New."}}, got)
        # Applied to what the generator writes, the merged overlay gives the new value.
        base = HEAD + guide("campaign_alliance_westfall_12_20", [B])
        text, problems = RO.apply_overlay(base.replace("Accept The Forgotten Heirloom from Farmer Furlbrow.", "Old."),
                                          "campaign", RO.merge_overlay(self.overlay(), edits))
        self.assertEqual(problems, [])
        self.assertIn('x = 59.7, y = 19.4, minLevel = 9, note = "New."', text)

    def test_an_edit_back_to_the_generators_value_goes(self):
        edits = {"guides": {"alliance_westfall_12_20": {"steps": [
            {"in": ["campaign", "speed"], "step": "ACCEPT:q64#1", "was": {"x": 59.8}, "set": {"x": 60.0}}]}}}
        self.assertEqual(RO.merge_overlay(self.overlay(), edits)["guides"], {})

    def test_a_new_move_replaces_the_old_one(self):
        ov = {"guides": {"g": {"moves": [{"in": ["campaign"], "step": "TURNIN:q1#1", "after": "ACCEPT:q2#1"}]}}}
        edits = {"guides": {"g": {"moves": [{"in": ["campaign"], "step": "TURNIN:q1#1", "after": "ACCEPT:q3#1"}]}}}
        self.assertEqual(RO.merge_overlay(ov, edits)["guides"]["g"]["moves"],
                         [{"in": ["campaign"], "step": "TURNIN:q1#1", "after": "ACCEPT:q3#1"}])

    def test_section_edits_are_left_out_of_derive(self):
        entry = {"lines": [{"was": '    shortTitle = "Westfall campaign",', "now": '    shortTitle = "Westfall",'}],
                 "steps": [{"step": "TRAVEL:m1433#1", "was": {"section": "Redridge Mountains", "x": 1.0},
                            "set": {"section": "Off to Redridge", "x": 2.0}}], "moves": []}
        dropped = []
        got = RO.drop_section_edits(entry, "campaign_x", dropped)
        self.assertEqual(got["lines"], [])
        self.assertEqual(got["steps"], [{"step": "TRAVEL:m1433#1", "was": {"x": 1.0}, "set": {"x": 2.0}}])
        self.assertEqual(len(dropped), 2)

    def test_the_overlay_file_is_written_as_it_was(self):
        d = RO.data()
        again = RO.dump_overlay(dict(d, guides=RO._regroup(RO._atoms(d))))
        self.assertEqual(again, RO.DATA.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
