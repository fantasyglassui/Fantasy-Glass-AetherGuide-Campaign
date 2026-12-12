"""9.0 (9021): the whole authored library, run as the game runs it.

tools/library_audit.lua runs every Lua file the campaign's TOCs load against a
stand-in AetherGuide; tools/library_audit.py compares what registers with what
the step-by-step audit (tools/audit_guides.py) reads. Before 9.0 the audit never
read the 34 dungeon quest guides of AetherGuide_Campaign_Dungeon, though they
register in the game.

Run from the repo root: python3 tests/library_audit_test.py
The engine's guide rules are used when an engine checkout is found (ENGINE, or
../Fantasy-Glass-AetherGuide).
"""
import os
import pathlib
import re
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import audit_guides  # noqa: E402
import library_audit as LA  # noqa: E402


def engine_dir():
    for c in (os.environ.get("ENGINE"), ROOT.parent / "Fantasy-Glass-AetherGuide"):
        if c and (pathlib.Path(c) / "GuideFormat.lua").exists():
            return pathlib.Path(c)
    return None


class Library(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = LA.run_registration(ROOT, engine_dir())
        cls.audited = LA.audited_guides(ROOT)

    def test_every_file_loads_and_registers_guides(self):
        bad = {p: m for p, (ok, m) in self.reg["files"].items() if not ok}
        self.assertEqual(bad, {})
        self.assertGreater(len(self.reg["guides"]), 800)
        self.assertGreater(sum(g[2] for g in self.reg["guides"]), 100000)

    def test_the_audit_reads_every_registered_guide_with_the_same_steps(self):
        self.assertEqual(LA.compare(self.reg, self.audited), [])

    def test_the_dungeon_quest_guides_are_audited(self):
        dungeon = [g for g in self.reg["guides"] if g[0].startswith("AetherGuide_Campaign_Dungeon/")]
        self.assertGreaterEqual(len(dungeon), 34)
        alone = [str(p.relative_to(ROOT)) for p in audit_guides.audited_files()[1]]
        self.assertIn("AetherGuide_Campaign_Dungeon/Alliance_Dungeon_Quests.lua", alone)
        for g in dungeon:
            self.assertIn(g[1], self.audited)

    def test_compare_names_each_kind_of_problem(self):
        reg = {"files": {"a.lua": (True, ""), "b.lua": (False, "b.lua:3: oops")},
               "guides": [("a.lua", "one", 5, "-", "-", None, None), ("a.lua", "two", 3, "-", "-", 1, 0),
                          ("c.lua", "one", 5, "-", "-", None, None)],
               "packs": [("Pack.lua", "p", ["one", "gone"])], "findings": []}
        audited = {"one": ("a.lua", 5), "two": ("a.lua", 4), "three": ("x.lua", 2)}
        kinds = sorted(k for k, _, _ in LA.compare(reg, audited))
        self.assertEqual(kinds, ["dupe", "engine", "load", "pack", "steps", "unloaded"])
        del audited["one"]
        self.assertIn("unaudited", [k for k, _, _ in LA.compare(reg, audited)])

    def test_the_report_lists_totals_and_every_guide(self):
        text = LA.report(self.reg, [], {"campaign_alliance_westfall_12_20": "split 4"}, False)
        self.assertIn("## Problems (0)", text)
        rows = [l for l in text.splitlines() if re.match(r"\| [a-z0-9_]+ \| [^|]+\.lua \|", l)]
        self.assertEqual(len(rows), len(self.reg["guides"]))
        self.assertIn("| split 4 |", text)

    def test_the_committed_report_matches_the_library(self):
        doc = (ROOT / "docs" / "LIBRARY_AUDIT.md").read_text()
        m = re.search(r"(\d+) guides, (\d+) steps\.", doc)
        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(1)), len(self.reg["guides"]))
        self.assertEqual(int(m.group(2)), sum(g[2] for g in self.reg["guides"]))
        self.assertIn("## Problems (0)", doc)
        self.assertNotIn("not in the review", doc)


if __name__ == "__main__":
    unittest.main(verbosity=1)
