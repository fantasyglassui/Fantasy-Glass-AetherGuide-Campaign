"""9.0 (9022): objective notes say what to do (tools/note_clarity.py). The game's
progress text ("Kodos Tamed") became the note as it was; it now becomes an
instruction from the game's own words, and the audit (vague) flags it.

Run from the repo root: QUESTIEDB=../QuestieDB python3 tests/note_clarity_test.py
(the checks on the shipped files are skipped without QUESTIEDB).
"""
import os
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import note_clarity as NC  # noqa: E402


class FakeDB:
    def __init__(self, quests):
        self.quests = quests

    def quest(self, q):
        return self.quests.get(q)


DB = FakeDB({
    5561: {"name": "Kodo Roundup", "objectives": [[[11627, "Kodos Tamed"]]],
           "objectivesText": ["Bring five Tamed Kodos and the Kodo Kombobulator back to Smeed."]},
    2078: {"name": "Gelkak's First Mate", "objectives": [[[6669, "Gelkak's First Mate"]]],
           "objectivesText": ["Find Gelkak's First Mate, the Threshwackonator 4100, and lead it back to Gelkak."]},
    5621: {"name": "Garments of the Moon", "objectives": [[[12429, "Heal and fortify Sentinel Shaya"]]],
           "objectivesText": ["Heal and fortify Sentinel Shaya."]},
})


class Words(unittest.TestCase):
    def test_a_done_word_becomes_the_instruction(self):
        self.assertEqual(NC.imperative("Kodos Tamed"), "Tame Kodos")
        self.assertEqual(NC.imperative("Souls Freed"), "Free Souls")
        self.assertEqual(NC.imperative("Southern Tower Ablaze"), "Set Southern Tower ablaze")
        self.assertEqual(NC.imperative("Attack Plan: Orgrimmar destroyed"), "Destroy Attack Plan: Orgrimmar")

    def test_instructions_stay(self):
        self.assertIsNone(NC.imperative("Heal and fortify Sentinel Shaya"))
        self.assertEqual(NC.clear_text("Find the hottest area of Fire Plume Ridge"), "Find the hottest area of Fire Plume Ridge")

    def test_no_done_word_uses_the_quest_text(self):
        self.assertEqual(NC.clear_text("Gelkak's First Mate", DB.quest(2078)),
                         "Find Gelkak's First Mate, the Threshwackonator 4100, and lead it back to Gelkak")
        self.assertEqual(NC.clear_text("Rite of Cunning", {}), "Rite of Cunning")

    def test_only_the_note_changes(self):
        line = ('        { action = "COMPLETE", questId = 5561, objective = "Kodos Tamed", objectiveType = "monster", '
                'zoneMapId = 1443, x = 60.0, y = 60.0, note = "Kodo Roundup: Kodos Tamed." },\n')
        new, changes = NC.fix_line(line, DB)
        self.assertIn('objective = "Kodos Tamed"', new)
        self.assertIn('note = "Kodo Roundup: Tame Kodos."', new)
        self.assertEqual(changes, [(5561, "Kodos Tamed", "Tame Kodos")])
        self.assertEqual(NC.fix_line(new, DB)[1], [], "a second run changes nothing")
        later = line.replace("note = \"Kodo Roundup: Kodos Tamed.\"", "note = \"Kodo Roundup: kill Kodo; Kodos Tamed.\"")
        self.assertIn("kill Kodo; tame Kodos.", NC.fix_line(later, DB)[0])
        accept = line.replace('"COMPLETE"', '"ACCEPT"')
        self.assertEqual(NC.fix_line(accept, DB), (accept, []))

    def test_the_route_planner_writes_the_instruction(self):
        import build_route
        p = build_route.Planner.__new__(build_route.Planner)
        p.db = DB
        self.assertEqual(p.objective_note(5561, [(("do", "Kodos Tamed"), None, False)]), "Kodo Roundup: Tame Kodos.")


QDB = os.environ.get("QUESTIEDB")


@unittest.skipUnless(QDB and pathlib.Path(QDB).exists(), "QUESTIEDB not set")
class Shipped(unittest.TestCase):
    def test_no_shipped_note_is_progress_text(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "note_clarity.py"), "--questiedb", QDB, "--check"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_before_and_after_list_has_the_evidence(self):
        text = (ROOT / "docs" / "NOTE_CLARITY.md").read_text()
        self.assertIn("| 5561 Kodo Roundup | Kodos Tamed | Tame Kodos |", text)
        self.assertIn("Kodo Kombobulator", text)


if __name__ == "__main__":
    unittest.main(verbosity=1)
