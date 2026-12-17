"""Which quests a route file hands in, whatever order a step's fields are in
(tools/starter_dir.py quest_ids).

The engine's starter routes put `section` right after `action`; the readers
that wanted `action = "TURNIN", questId = N` side by side missed those turn-ins,
and verify.py reported the Barrens' Ak'Zeloth (809) as taken before Neeru
Fireblade (829), which the Durotar starter route hands in.

Run from the repo root: python3 tests/starter_dir_test.py
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import starter_dir  # noqa: E402

TEXT = "\n".join([
    '        { action = "ACCEPT", questId = 829, zoneMapId = 1411, x = 56.4, y = 20.0, pre = { 827 }, note = "Accept." },',
    '        { action = "TURNIN", section = "Orgrimmar", questId = 829, zoneMapId = 1454, x = 49.5, y = 50.6, note = "Turn in." },',
    '        { action = "TURNIN", questId = 827, zoneMapId = 1411, x = 1, y = 2 },',
    '        { action = "COMPLETE", questId = 828, zoneMapId = 1411, x = 1, y = 2, note = "questId = 5" },',
])


class QuestIds(unittest.TestCase):
    def test_any_field_order(self):
        self.assertEqual(starter_dir.quest_ids(TEXT), {827, 829})

    def test_actions(self):
        self.assertEqual(starter_dir.quest_ids(TEXT, ("TURNIN", "ACCEPT")), {827, 829})
        self.assertEqual(starter_dir.quest_ids(TEXT, ("COMPLETE",)), {828})


if __name__ == "__main__":
    unittest.main()
