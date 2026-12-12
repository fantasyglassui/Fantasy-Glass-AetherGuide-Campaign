"""9.0 (9024): every mount route taken out of the Mounts and pets pack has a
verdict (unavailable, incorrect or restore) that the pack and the data agree with
(tools/packs/removed_mounts.py, tools/data/removed_mounts.json).

Run from the repo root: python3 tests/removed_mounts_test.py
"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import mounts_pets  # noqa: E402
import removed_mounts as RM  # noqa: E402


class Review(unittest.TestCase):
    def setUp(self):
        self.review = RM.load()
        self.guides = RM.pack_guides()

    def test_every_removed_guide_has_a_verdict(self):
        r = subprocess.run(["git", "show", "f66e571^:packs/AetherGuide_MountsPets/Pack.lua"], cwd=ROOT,
                           capture_output=True, text=True)
        if r.returncode != 0:
            self.skipTest("no git history here")
        with tempfile.NamedTemporaryFile("w", suffix=".lua", delete=False) as f:
            f.write(r.stdout)
        before = RM.pack_guides(pathlib.Path(f.name))
        removed = before - self.guides
        reviewed = {g for m in self.review["mounts"] for g in m["guides"]}
        self.assertTrue(removed, "something was removed")
        self.assertEqual(removed - reviewed, set())

    def test_the_pack_agrees_with_the_review(self):
        self.assertEqual(RM.check(self.review, self.guides), [])
        for m in self.review["mounts"]:
            self.assertIn(m["verdict"], RM.VERDICTS)

    def test_a_guide_back_in_the_pack_against_its_verdict_is_a_problem(self):
        g = self.review["mounts"][0]["guides"][0]
        self.assertTrue(any("back in the pack" in p for p in RM.check(self.review, self.guides | {g})))

    def test_a_raid_now_confirmed_on_forever_asks_for_a_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp) / mounts_pets.ATT_RAIDS_DIR
            d.mkdir(parents=True)
            (d / "zul'gurub.lua").write_text("root(ROOTS.Instances, {})\n")                 # confirmed
            (d / "temple of ahn'qiraj.lua").write_text("--[=[\nroot(ROOTS.Instances, {})\n]=]\n")  # still not
            problems = RM.check(self.review, self.guides, att_root=tmp)
            self.assertTrue(any("Zul'Gurub" in p and "restore" in p for p in problems))
            self.assertFalse(any("Ahn'Qiraj" in p for p in problems))

    def test_dropper_lists_say_how_many_more(self):
        self.assertEqual(mounts_pets.dropper_words(["Baron Rivendare"]), "Baron Rivendare")
        self.assertEqual(mounts_pets.dropper_words(["A", "B"]), "A and B")
        self.assertEqual(mounts_pets.dropper_words(list("ABCDEFGHIJ")), "A, B, C and 7 others")

    def test_the_committed_review_matches(self):
        self.assertEqual((ROOT / "docs" / "REMOVED_MOUNTS.md").read_text(), RM.report(self.review))


if __name__ == "__main__":
    unittest.main(verbosity=1)
