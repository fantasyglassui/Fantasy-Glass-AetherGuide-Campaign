"""The 8.0 content tools: tools/studio.py (make, check, play and compare guides)
and tools/refdb.py (reference overrides with their sources and a change log).

Run from the repo root: python3 tests/content_tools_test.py   (tests/check.sh runs it)
The engine checks (the game's import rules, the simulator) run when an engine
checkout is found (ENGINE, or ../Fantasy-Glass-AetherGuide), and are skipped
otherwise.
"""
import contextlib
import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import corrections  # noqa: E402
import refdb  # noqa: E402
import studio  # noqa: E402

GOOD = """if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end
AetherGuide:RegisterGuide({ id = "t_one", title = "One", faction = "Alliance", nextGuideId = "t_two", steps = {
  { action = "ACCEPT", questId = 5, zoneMapId = 1429, x = 10, y = 10 },
  { action = "TURNIN", questId = 5, zoneMapId = 1429, x = 12, y = 10 },
}})
AetherGuide:RegisterGuide({ id = "t_two", title = "Two", steps = {
  { action = "TRAVEL", zoneMapId = 1429, x = 50, y = 50, class = { "MAGE" } },
}})
"""
BAD = """if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end
AetherGuide:RegisterGuide({ id = "t_bad", title = "Bad", nextGuideId = "nowhere", steps = {
  { action = "TURNIN", questId = 5, zoneMapId = 1429, x = 10, y = 10 },
  { action = "ACCEPT", questId = 5, zoneMapId = 1429, x = 10, y = 10 },
  { action = "DANCE", zoneMapId = 1429, x = 10, y = 10 },
}})
AetherGuide:RegisterGuide({ id = "t_bad", title = "Twice", steps = { { action = "TRAVEL", zoneMapId = 1429, x = 1, y = 1 } } })
"""


def quiet(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = fn(*a, **k)
    return code, buf.getvalue()


class Studio(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        (self.tmp / "good.lua").write_text(GOOD)
        (self.tmp / "bad.lua").write_text(BAD)
        self.engine = studio.find_engine()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_load_guides(self):
        gs = studio.load_guides(self.tmp / "good.lua")
        self.assertEqual([g["id"] for g in gs], ["t_one", "t_two"])
        self.assertEqual(gs[0]["steps"][1]["action"], "TURNIN")
        self.assertEqual(gs[1]["steps"][0]["class"], ["MAGE"])
        (self.tmp / "broken.lua").write_text("this is not lua(")
        with self.assertRaises(studio.StudioError):
            studio.load_guides(self.tmp / "broken.lua")

    def test_guide_problems(self):
        self.assertEqual(studio.guide_problems(studio.load_guides(self.tmp / "good.lua")), [])
        text = "\n".join(studio.guide_problems(studio.load_guides(self.tmp / "bad.lua")))
        for want in ("next guide nowhere", "TURNIN 5 comes before", "unknown action DANCE", "two guides have this id"):
            self.assertIn(want, text)
        # A quest taken in an earlier guide may be handed in here.
        self.assertEqual(studio.guide_problems([{"id": "x", "title": "X", "steps": [
            {"action": "TURNIN", "questId": 9}]}]), [])
        self.assertIn("no steps", studio.guide_problems([{"id": "x", "title": "X", "steps": []}])[0])

    def test_new_then_validate(self):
        out = self.tmp / "d" / "draft.lua"
        code, _ = quiet(studio.main, ["new", "my_draft", "--title", 'A "quoted" title', "--levels", "10-12", "--out", str(out)])
        self.assertEqual(code, 0)
        g = studio.load_guides(out)[0]
        self.assertEqual((g["id"], g["title"], g["minLevel"], g["maxLevel"]), ("my_draft", 'A "quoted" title', 10, 12))
        code, _ = quiet(studio.main, ["new", "my_draft", "--title", "x", "--out", str(out)])
        self.assertEqual(code, 2, "no overwrite without --force")
        for bad in (["new", "bad id", "--title", "x"], ["new", "x", "--title", "x", "--levels", "20-10"],
                    ["new", "x", "--title", "x", "--faction", "Undead"]):
            self.assertEqual(quiet(studio.main, bad + ["--out", str(self.tmp / "n.lua")])[0], 2, bad)
        args = ["validate", str(out)] + (["--engine", str(self.engine)] if self.engine else [])
        code, text = quiet(studio.main, args)
        self.assertEqual(code, 0, text)

    def test_validate_reports_and_fails(self):
        code, text = quiet(studio.main, ["validate", str(self.tmp / "good.lua"), str(self.tmp / "bad.lua")]
                           + (["--engine", str(self.engine)] if self.engine else []))
        self.assertEqual(code, 1)
        self.assertIn("ok   " + str(self.tmp / "good.lua"), text)
        self.assertIn("FAIL " + str(self.tmp / "bad.lua"), text)
        if self.engine:
            self.assertIn("the game would refuse it: Step 3: invalid action", text)

    def test_engine_rules(self):
        if not self.engine:
            self.skipTest("no engine checkout")
        self.assertEqual(studio.engine_problems(self.engine, self.tmp / "good.lua"), [])
        (self.tmp / "coords.lua").write_text(GOOD.replace("x = 12", "x = 150"))
        self.assertIn("invalid map or coordinates", " ".join(studio.engine_problems(self.engine, self.tmp / "coords.lua")))

    def test_simulate(self):
        if not self.engine:
            self.skipTest("no engine checkout")
        steps, stuck, errors, _ = studio.simulate(self.engine, [self.tmp / "good.lua"])
        self.assertEqual((stuck, errors), (0, 0))
        self.assertGreater(steps, 0)

    def test_compare(self):
        a = {"g1": {"steps": [{"action": "ACCEPT", "questId": 1}, {"action": "TURNIN", "questId": 1}]},
             "gone": {"steps": []}}
        b = {"g1": {"steps": [{"action": "ACCEPT", "questId": 1}, {"action": "ACCEPT", "questId": 2},
                              {"action": "TURNIN", "questId": 1}]}, "new": {"steps": [{}]}}
        text = "\n".join(studio.compare(a, b))
        self.assertIn("g1: 2 -> 3 steps; quests in [2]", text)
        self.assertIn("new: new guide, 1 steps", text)
        self.assertIn("gone: gone", text)
        self.assertEqual(studio.compare(a, a), [])
        c = {"g1": {"steps": [{"action": "TURNIN", "questId": 1}, {"action": "ACCEPT", "questId": 1}]}}
        self.assertIn("same quests, 2 steps differ", studio.compare({"g1": a["g1"]}, c)[0])

    def test_build_follows_the_readme(self):
        cmds = studio.regenerate_commands("Q", "ATT", "S")
        self.assertGreater(len(cmds), 20)
        self.assertEqual(cmds[0][:2], ["python3", "tools/starter_routes.py"])
        self.assertTrue(all("$" not in w for c in cmds for w in c), "every variable filled in")
        code, text = quiet(studio.main, ["build", "--full", "--questiedb", "Q", "--att", "A", "--starter", "S", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertTrue(text.strip().endswith("$ bash tests/check.sh"), text[-200:])
        self.assertEqual(quiet(studio.main, ["build", "--full", "--dry-run"])[0], 2, "--full needs the data")

    def test_diff_against_a_tag(self):
        if not studio.subprocess.run(["git", "tag", "--list", "v*"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
            self.skipTest("no release tags in this checkout")
        f = sorted((ROOT / "AetherGuide_Campaign_Speed").glob("*.lua"))[0]
        code, text = quiet(studio.main, ["diff", str(f)])
        self.assertEqual(code, 0, text)
        self.assertTrue("compared with" in text or "No guide changed" in text, text)


class RefDB(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.ov, self.log = self.tmp / "ov.json", self.tmp / "log.json"
        self.known = {100, 200}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def change(self, *a, **k):
        k.setdefault("source", "QuestieDB questDB, checked in game")
        k.setdefault("by", "tester")
        k.setdefault("when", "2026-12-11")
        return refdb.change(*a, overrides_path=self.ov, log_path=self.log, known=self.known, **k)

    def check(self):
        return refdb.check(self.ov, self.log, known=self.known)

    def test_set_unset_and_log(self):
        e = self.change("quest", 100, "minLevel", 12)
        self.assertEqual((e["action"], e["value"], e["was"]), ("set", 12, None))
        self.change("quest", 100, "minLevel", 14)
        data = json.loads(self.ov.read_text())
        self.assertEqual(data["quests"]["100"]["minLevel"],
                         {"value": 14, "source": "QuestieDB questDB, checked in game", "by": "tester", "at": "2026-12-11"})
        self.assertEqual(self.check(), [])
        self.change("quest", 100, "minLevel", unset=True, source="The game says 12 after all")
        self.assertEqual(json.loads(self.ov.read_text())["quests"], {}, "an empty record goes")
        log = json.loads(self.log.read_text())["log"]
        self.assertEqual([(x["action"], x["value"], x["was"]) for x in log], [("set", 12, None), ("set", 14, 12), ("unset", None, 14)])
        self.assertEqual(self.check(), [])

    def test_refusals(self):
        for args, kw, why in (
                (("quest", 100, "points", [[1, 2, 3]]), {}, "can't be overridden"),
                (("quest", 100, "minLevel", 70), {}, "level 1-60"),
                (("quest", 100, "faction", "Undead"), {}, "Alliance, Horde"),
                (("quest", 100, "pre", [1, "x"]), {}, "list of quest ids"),
                (("quest", 999, "name", "X"), {}, "isn't in the imports"),
                (("npc", 100, "name", "X"), {}, "kind is one of"),
                (("quest", 100, "name", "X"), {"source": "trust me"}, "where it comes from"),
                (("quest", 100, "name", "X"), {"by": " "}, "who makes"),
                (("quest", 100, "name", None), {"unset": True}, "has no override")):
            with self.assertRaises(refdb.RefError) as cm:
                self.change(*args, **kw)
            self.assertIn(why, str(cm.exception))
        self.change("quest", 100, "name", "X")
        with self.assertRaises(refdb.RefError):
            self.change("quest", 100, "name", "X")
        self.assertFalse(any(e["field"] == "points" for e in json.loads(self.log.read_text())["log"]), "refusals aren't logged")

    def test_check_catches_hand_edits(self):
        self.change("quest", 100, "name", "Right")
        data = json.loads(self.ov.read_text())
        data["quests"]["100"]["name"]["value"] = "Edited by hand"
        data["quests"]["200"] = {"repeatable": {"value": "yes", "by": "x", "at": "2026-12-11"},
                                 "points": {"value": [], "source": "s", "by": "x", "at": "d"}}
        data["quests"]["300"] = {}
        self.ov.write_text(json.dumps(data))
        text = "\n".join(self.check())
        for want in ("quest 100 name: the log doesn't record this value", "quest 200 repeatable: must be true or false",
                     "quest 200 repeatable: no source", "quest 200 points: this field can't be overridden",
                     "quest 300: not in the imports"):
            self.assertIn(want, text)
        # A logged override that went missing.
        self.ov.write_text(json.dumps({"quests": {}}))
        self.assertIn("the log sets it but", "\n".join(self.check()))

    def test_apply(self):
        self.change("quest", 100, "name", "Fixed name")
        self.change("quest", 100, "pre", [7])
        q = {"id": 100, "name": "Old", "pre": []}
        changed = refdb.apply(q, refdb.load_overrides(self.ov))
        self.assertEqual(sorted(changed), ["name", "pre"])
        self.assertEqual((q["name"], q["pre"]), ("Fixed name", [7]))
        other = {"id": 200, "name": "Same"}
        self.assertEqual(refdb.apply(other, refdb.load_overrides(self.ov)), [])

    def test_the_imports_load_with_the_overrides(self):
        saved = refdb.OVERRIDES
        try:
            aw = json.loads((refdb.DATA / "att_world.json").read_text())["quests"]
            qid = int(next(iter(aw)))
            refdb.OVERRIDES = self.ov
            refdb.change("quest", qid, "name", "Overridden", source="A test of the loader", by="tester",
                         overrides_path=self.ov, log_path=self.log)
            self.assertEqual(corrections.load_att_world()["quests"][str(qid)]["name"], "Overridden")
        finally:
            refdb.OVERRIDES = saved
        self.assertNotEqual(corrections.load_att_world()["quests"][str(qid)]["name"], "Overridden", "the repo's file is untouched")

    def test_the_repo_files_are_sound(self):
        self.assertEqual(refdb.check(), [])

    def test_show(self):
        lines = []
        aw = json.loads((refdb.DATA / "att_world.json").read_text())["quests"]
        qid = int(next(iter(aw)))
        final, where = refdb.show("quest", qid, out=lines.append)
        self.assertTrue(lines[0].startswith(f"Quest {qid}"))
        self.assertEqual(where["name"], "att_world.json")
        with self.assertRaises(refdb.RefError):
            refdb.show("quest", 987654321, out=lines.append)
        with self.assertRaises(refdb.RefError):
            refdb.show("item", 1, out=lines.append)


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if result.wasSuccessful() else 1)
