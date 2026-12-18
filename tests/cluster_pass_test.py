"""9.0 (9023): nearby objectives done together in the shipped route files
(tools/cluster_pass.py), with every split left explained.

Without QuestieDB: the file rewrite (only step lines move) and the reasons a
legal-looking alternative is turned down, on a made-up guide. With QuestieDB
(QUESTIEDB=path): no shipped route has a legal saving left, and the Ragefire
Chasm run in the Horde dungeon route, as it was before 9.0, is fixed by the pass.

Run from the repo root: QUESTIEDB=../QuestieDB python3 tests/cluster_pass_test.py
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import cluster_pass as cp  # noqa: E402
import objective_group as og  # noqa: E402


class FakeDB:
    def __init__(self, quests):
        self.quests = quests
        self.xp = {q: [0, 500] for q in quests}

    def quest(self, q):
        return self.quests.get(q)


def q(level=14, pre=()):
    return {"questLevel": level, "requiredLevel": level - 2, "preQuestSingle": list(pre), "preQuestGroup": []}


W = 1436


def step(action, qid, x, y, **kw):
    return dict({"action": action, "questId": qid, "zoneMapId": W, "x": float(x), "y": float(y)}, **kw)


class Rewrite(unittest.TestCase):
    TEXT = ('AetherGuide:RegisterGuide({\n    id = "g",\n    steps = {\n'
            '        { action = "ACCEPT", questId = 1 },\n'
            '        { action = "COMPLETE", questId = 1 },\n'
            '        { action = "TURNIN", questId = 1 },\n'
            '    },\n})\n')

    def test_only_step_lines_move(self):
        guides = [{"id": "g", "steps": [{"n": 0}, {"n": 1}, {"n": 2}]}]
        s = guides[0]["steps"]
        out = cp.reorder_text(self.TEXT, guides, [(guides[0], [s[1], s[0], s[2]])])
        lines = out.splitlines()
        self.assertIn("COMPLETE", lines[3])
        self.assertIn("ACCEPT", lines[4])
        self.assertEqual(sorted(out.splitlines()), sorted(self.TEXT.splitlines()))

    def test_a_count_mismatch_refuses(self):
        with self.assertRaises(ValueError):
            cp.reorder_text(self.TEXT, [{"id": "g", "steps": [{}]}], [])


class Alternatives(unittest.TestCase):
    def test_a_class_step_split_stays_and_says_why(self):
        db = FakeDB({n: q() for n in range(1, 5)})
        m = {"class": "MAGE"}
        steps = [step("ACCEPT", 1, 50, 50, **m), step("ACCEPT", 2, 50, 50, **m), step("ACCEPT", 3, 50, 50, **m),
                 step("COMPLETE", 1, 20, 20, **m), step("COMPLETE", 3, 80, 80, **m), step("COMPLETE", 2, 21, 21, **m),
                 step("TURNIN", 1, 50, 50, **m), step("TURNIN", 2, 50, 50, **m), step("TURNIN", 3, 50, 50, **m)]
        new, _, _ = og.group(db, [({"id": "g"}, steps)], start_level=14)
        rows = cp.best_alternatives(db, new)
        reasons = [r[4] for r in rows]
        self.assertTrue(reasons, "the split is listed")
        self.assertTrue(all("class, race or reputation" in r for r in reasons), reasons)

    def test_a_legal_saving_is_applied_and_nothing_is_left(self):
        db = FakeDB({n: q() for n in range(1, 5)})
        steps = [step("ACCEPT", 1, 50, 50), step("ACCEPT", 2, 50, 50), step("ACCEPT", 3, 50, 50),
                 step("COMPLETE", 1, 20, 20), step("COMPLETE", 3, 80, 80), step("COMPLETE", 2, 21, 21),
                 step("TURNIN", 1, 50, 50), step("TURNIN", 2, 50, 50), step("TURNIN", 3, 50, 50)]
        new, saved, moves = og.group(db, [({"id": "g"}, steps)], start_level=14)
        self.assertEqual(moves, 1)
        self.assertGreater(saved, 0)
        self.assertEqual(cp.best_alternatives(db, new), [])


QDB = os.environ.get("QUESTIEDB")


@unittest.skipUnless(QDB and pathlib.Path(QDB).exists(), "QUESTIEDB not set")
class Shipped(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import questdata as qd
        cls.db = qd.load(QDB)

    def test_the_old_ragefire_run_is_fixed(self):
        path = ROOT / "AetherGuide_Campaign_Runs" / "Runs_Horde.lua"
        now = path.read_text()
        lines = now.splitlines(keepends=True)
        k = next(i for i, l in enumerate(lines) if 'action = "COMPLETE", questId = 5725' in l)
        t = next(i for i, l in enumerate(lines) if 'action = "TURNIN", questId = 5725' in l)
        old = lines[:k] + lines[k + 1:t] + [lines[k]] + lines[t:]   # as shipped before 9.0
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "Runs_Horde.lua"
            p.write_text("".join(old))
            moves, saved, log, before, after, rows = cp.run_file(self.db, p)
            self.assertEqual(moves, 1)
            self.assertGreaterEqual(saved, 10)
            self.assertEqual(p.read_text(), now)

    def test_no_shipped_route_has_a_legal_saving_left(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "cluster_pass.py"), "--questiedb", QDB, "--check"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_review_explains_every_split_left(self):
        text = (ROOT / "docs" / "CLUSTER_REVIEW.md").read_text()
        # The numbers are the last run's (moves it applied); the Ragefire run has no split left.
        self.assertRegex(text, r"Runs_Horde\.lua \| \d+ \| \d+ \| \d+\.\d\d \| 0 \|")
        for line in text.splitlines():
            if line.startswith("- left in "):
                self.assertRegex(line, r"best alternative saves \d+\.\d\d min; .+")


if __name__ == "__main__":
    unittest.main(verbosity=1)
