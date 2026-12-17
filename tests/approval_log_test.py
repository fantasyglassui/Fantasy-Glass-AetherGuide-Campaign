"""9.0 (9118): the content change approval log (tools/refdb.py approve, check).

Every accepted correction needs a named reviewer, the evidence they checked
and a date; nothing approves itself; check fails on a correction in force
without an approval, and a changed value needs a new one.
Run from the repo root: python3 tests/approval_log_test.py
"""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import refdb  # noqa: E402


class Approvals(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(self.tmp.name)
        self.cor, self.ov, self.log, self.ap = d / "corrections.json", d / "ov.json", d / "log.json", d / "ap.json"
        self.cor.write_text(json.dumps({"giver_positions": [
            {"quest": 10, "questName": "Ten", "npc": 5, "npcName": "Giver", "map": 1453, "x": 1.5, "y": 2.5}],
            "min_levels": {"quests": {"17": 38}}}))
        self.ov.write_text(json.dumps({"quests": {"12": {"minLevel": {"value": 20, "source": "QuestieDB says 20",
                                                                      "by": "alice", "at": "2026-12-01"}}}}))
        self.paths = dict(approvals_path=self.ap, corrections_path=self.cor, overrides_path=self.ov)

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_correction_in_force_needs_an_approval(self):
        keys = [k for k, _ in refdb.pending(**self.paths)]
        self.assertEqual(keys, ["giver:10:5:1453:1.5,2.5", "level:17:38", "override:quest:12:minLevel:20"])
        problems = refdb.check_approvals(**self.paths)
        self.assertEqual(len(problems), 3)
        self.assertIn("not approved: quest 10 (Ten): giver Giver at 1.5, 2.5 on map 1453", problems[0])

    def test_an_approval_records_reviewer_evidence_and_date(self):
        e = refdb.approve("level:17:38", reviewer="bob", evidence="forever-xp quests.json has reqLevel 38",
                          when="2026-12-12", **self.paths)
        self.assertEqual((e["reviewer"], e["at"], e["decision"]), ("bob", "2026-12-12", "approved"))
        self.assertEqual(len(refdb.check_approvals(**self.paths)), 2)

    def test_nothing_approves_itself(self):
        with self.assertRaises(refdb.RefError):
            refdb.approve("level:17:38", reviewer="", evidence="checked in game today", **self.paths)
        with self.assertRaises(refdb.RefError):
            refdb.approve("level:17:38", reviewer="automatic", evidence="checked in game today", **self.paths)
        with self.assertRaises(refdb.RefError):
            refdb.approve("level:17:38", reviewer="bob", evidence="ok", **self.paths)
        with self.assertRaises(refdb.RefError) as cm:
            refdb.approve("override:quest:12:minLevel:20", reviewer="Alice", evidence="QuestieDB questDB row 12", **self.paths)
        self.assertIn("someone else reviews it", str(cm.exception))
        with self.assertRaises(refdb.RefError):
            refdb.approve("level:99:1", reviewer="bob", evidence="checked in game today", **self.paths)
        # The command line asks for both every time.
        with self.assertRaises(SystemExit):
            refdb.main(["approve", "level:17:38", "--evidence", "checked in game today"])

    def test_a_changed_value_needs_a_new_approval(self):
        refdb.approve("override:quest:12:minLevel:20", reviewer="bob", evidence="QuestieDB questDB row 12", **self.paths)
        data = json.loads(self.ov.read_text())
        data["quests"]["12"]["minLevel"]["value"] = 22
        self.ov.write_text(json.dumps(data))
        self.assertIn("override:quest:12:minLevel:22", [k for k, _ in refdb.pending(**self.paths)])

    def test_a_hand_edited_self_approval_fails_check(self):
        ap = {"approvals": [{"key": "override:quest:12:minLevel:20", "reviewer": "alice", "evidence": "trust me, I checked",
                             "at": "2026-12-12", "decision": "approved"}], "accepted_before_log": []}
        self.ap.write_text(json.dumps(ap))
        self.assertTrue(any("approved their own change" in p for p in refdb.check_approvals(**self.paths)))

    def test_the_repo_log_is_complete(self):
        self.assertEqual(refdb.check_approvals(), [])


if __name__ == "__main__":
    unittest.main()
