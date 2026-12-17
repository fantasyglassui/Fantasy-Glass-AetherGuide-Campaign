"""9.0 (9117): the minimal failing guide export (tools/content_release.py minimize).

A guide that fails tools/verify.py's checks is cut down to the fewest steps
that still fail the same way, and written as a guide file that loads and
still fails.
Run from the repo root: python3 tests/minimal_guide_test.py
"""
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import content_release as CR  # noqa: E402
import verify  # noqa: E402


def big_guide():
    steps = []
    for q in range(1, 31):
        steps.append({"action": "ACCEPT", "questId": q, "zoneMapId": 1436, "x": 40 + q % 10, "y": 50})
        steps.append({"action": "TURNIN", "questId": q, "zoneMapId": 1436, "x": 41 + q % 10, "y": 51})
    # The mistake: quest 77 is handed in but never picked up.
    steps.insert(37, {"action": "TURNIN", "questId": 77, "zoneMapId": 1436, "x": 45, "y": 45})
    return {"id": "t_big", "title": "Big", "category": "Speed route (12-60)", "faction": "Alliance",
            "minLevel": 12, "maxLevel": 20, "nextGuideId": None, "protected": True, "choices": [], "steps": steps}


class Minimize(unittest.TestCase):
    def test_cut_down_to_the_step_that_fails(self):
        g = big_guide()
        steps, want = CR.minimize(g)
        self.assertEqual(want, "STEP: TURNIN 77 never accepted")
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]["questId"], 77)
        self.assertEqual(len(g["steps"]), 61, "the guide itself is untouched")

    def test_a_failure_that_needs_two_steps_keeps_both(self):
        g = big_guide()
        g["steps"] = [s for s in g["steps"] if s["questId"] != 77]
        # COMPLETE before ACCEPT of quest 5: the COMPLETE alone fails, and keeps failing.
        g["steps"].insert(3, {"action": "COMPLETE", "questId": 5, "zoneMapId": 1436, "x": 40, "y": 40})
        steps, want = CR.minimize(g)
        self.assertEqual(want, "STEP: COMPLETE 5 before it was accepted")
        self.assertEqual([s["action"] for s in steps], ["COMPLETE"])

    def test_a_guide_without_problems_is_refused(self):
        g = big_guide()
        g["steps"] = [s for s in g["steps"] if s["questId"] != 77]
        with self.assertRaises(CR.ReleaseError):
            CR.minimize(g)

    def test_the_exported_file_loads_and_still_fails(self):
        g = big_guide()
        with tempfile.TemporaryDirectory() as d:
            src = pathlib.Path(d) / "Big.lua"
            src.write_text("AetherGuide:RegisterGuide(" + CR.lua_value({k: v for k, v in g.items() if v is not None and v != []}) + ")\n")
            out = pathlib.Path(d) / "small.lua"
            self.assertEqual(CR.main(["minimize", str(src), "t_big", "--out", str(out)]), 0)
            text = out.read_text()
            self.assertIn("TURNIN 77 never accepted", text)
            small = verify.load_guides(out)
            self.assertEqual(len(small[0]["steps"]), 1)
            self.assertTrue(any("never accepted" in p for p in CR.structure_problems(small[0])))


if __name__ == "__main__":
    unittest.main()
