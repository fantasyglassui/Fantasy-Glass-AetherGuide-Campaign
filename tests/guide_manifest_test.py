"""9.0 (9111): the canonical guide manifest (tools/content_release.py manifest).

Every packaged guide gets stable step ids, a hash of the guide and of each
step, and its dependencies; the same content gives the same manifest, ids
don't move when other steps do, and two manifests compare.
Run from the repo root: python3 tests/guide_manifest_test.py
"""
import copy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_content  # noqa: E402
import content_release as CR  # noqa: E402

MANIFEST = CR.manifest(ROOT, "test")


class Manifest(unittest.TestCase):
    def test_every_packaged_guide_is_in_it_once(self):
        loaded = sum(len(gl) for *_, gl, _errors in CR.load_modules(ROOT))
        self.assertEqual(len(MANIFEST["guides"]), loaded)
        self.assertGreater(loaded, 500)
        self.assertEqual(MANIFEST["problems"], [])
        modules = [name for name, *_ in build_content.sources()]
        self.assertEqual(sorted(MANIFEST["modules"]), sorted(modules), "every module build_content packages")

    def test_the_same_content_gives_the_same_manifest(self):
        again = CR.manifest(ROOT, "test")
        self.assertEqual(CR.canon(again), CR.canon(MANIFEST))

    def test_step_ids_are_unique_and_dependencies_listed(self):
        for gid, g in MANIFEST["guides"].items():
            ids = [s["id"] for s in g["steps"]]
            self.assertEqual(len(ids), len(set(ids)), gid)
            self.assertEqual(g["deps"]["modules"][0], g["module"], gid)
        speed = [g for g in MANIFEST["guides"].values() if g["module"] == "AetherGuide_Campaign_Speed"][0]
        self.assertIn("AetherGuide_Campaign", speed["deps"]["modules"], "a family needs the catalog module")

    def test_ids_stay_when_other_steps_move(self):
        steps = [{"action": "ACCEPT", "questId": 5}, {"action": "TRAVEL", "zoneMapId": 1429, "x": 40.2, "y": 60.7},
                 {"action": "TURNIN", "questId": 5}]
        before = CR.step_ids(steps)
        after = CR.step_ids([{"action": "FLY", "zoneMapId": 1429, "x": 1, "y": 1}] + steps)
        self.assertEqual(after[1:], before)
        self.assertEqual(CR.step_ids([{"stepId": "mine", "action": "ACCEPT", "questId": 5}]), ["id:mine"])
        twice = CR.step_ids([{"action": "ACCEPT", "questId": 5}, {"action": "ACCEPT", "questId": 5}])
        self.assertEqual(twice, ["ACCEPT:q5#1", "ACCEPT:q5#2"])

    def test_two_releases_compare(self):
        new = copy.deepcopy(MANIFEST)
        gid = sorted(new["guides"])[0]
        g = new["guides"][gid]
        removed = g["steps"].pop(0)
        g["steps"].append({"id": "ACCEPT:q999999#1", "hash": "x", "action": "ACCEPT", "questId": 999999})
        g["hash"] = "changed"
        del new["guides"][sorted(new["guides"])[1]]
        d = CR.compare(MANIFEST, new)
        self.assertEqual(d["removed"], [sorted(MANIFEST["guides"])[1]])
        self.assertIn(removed["id"], d["changed"][gid]["steps_removed"])
        self.assertEqual(d["changed"][gid]["steps_added"], ["ACCEPT:q999999#1"])
        self.assertIn(999999, d["changed"][gid]["quests_added"])


if __name__ == "__main__":
    unittest.main()
