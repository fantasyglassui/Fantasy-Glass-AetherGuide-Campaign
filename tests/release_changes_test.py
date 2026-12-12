"""9.0 content release: step migrations (9112), the release digest (9120) and
coverage-driven scenario selection (9116), on small made-up manifests
(tools/content_release.py).
Run from the repo root: python3 tests/release_changes_test.py
"""
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import content_release as CR  # noqa: E402


def guide(gid, steps, title="Westfall", faction="Alliance", choices=None):
    ids = CR.step_ids(steps)
    return {"title": title, "faction": faction, "module": "M", "hash": CR.digest([title, steps]),
            "choices": choices or [],
            "steps": [{"id": i, "hash": CR.digest(s), "action": s["action"], "questId": s.get("questId"),
                       **({"when": {k: s[k] for k in CR.CONDITIONS if k in s}} if any(k in s for k in CR.CONDITIONS) else {})}
                      for i, s in zip(ids, steps)],
            "deps": {"next": None, "quests": [], "modules": ["M"]}}


def man(*guides):
    return {"guides": {g[0]: g[1] for g in guides}}


OLD = man(("west", guide("west", [{"action": "ACCEPT", "questId": 1}, {"action": "TURNIN", "questId": 1},
                                  {"action": "ACCEPT", "questId": 2}, {"action": "TURNIN", "questId": 2},
                                  {"action": "GRIND", "zoneMapId": 1436, "x": 50, "y": 50}])),
          ("gone", guide("gone", [{"action": "ACCEPT", "questId": 7}], title="Old route")))
NEW = man(("west", guide("west", [{"action": "ACCEPT", "questId": 2}, {"action": "TURNIN", "questId": 2},
                                  {"action": "ACCEPT", "questId": 3}, {"action": "TURNIN", "questId": 3},
                                  {"action": "TURNIN", "questId": 3}])),
          ("fresh", guide("fresh", [{"action": "ACCEPT", "questId": 8}], title="New route")))


class Migrations(unittest.TestCase):
    def test_removed_steps_need_a_mapping_and_ambiguity_is_flagged(self):
        r = CR.check_migrations(OLD, NEW, {"guides": {}})
        unmapped = {sid: sug for _, sid, sug in r["unmapped"]}
        self.assertIn("ACCEPT:q1#1", unmapped, "a removed step with no mapping")
        self.assertIsNone(unmapped["ACCEPT:q1#1"], "no likely replacement")
        self.assertIn("GRIND:m1436@50,50#1", unmapped)
        # Same quest, but the new guide has it twice: ambiguous.
        old = man(("west", guide("west", [{"action": "TURNIN", "questId": 3, "x": 1}])))
        old["guides"]["west"]["steps"][0]["id"] = "TURNIN:q3#9"
        r2 = CR.check_migrations(old, NEW, {"guides": {}})
        self.assertEqual(r2["ambiguous"][0][2], ["TURNIN:q3#1", "TURNIN:q3#2"])

    def test_the_editor_maps_and_retires_and_check_passes(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "m.json"
            CR.set_migration("west", "ACCEPT:q1#1", "ACCEPT:q3#1", path)
            CR.set_migration("west", "TURNIN:q1#1", "TURNIN:q3#1", path)
            CR.set_migration("west", "GRIND:m1436@50,50#1", None, path)
            data = CR.load_migrations(path)
            self.assertEqual(data["guides"]["west"]["GRIND:m1436@50,50#1"], None)
            r = CR.check_migrations(OLD, NEW, data)
            self.assertEqual(sum(len(v) for v in r.values()), 0, r)
            CR.set_migration("west", "TURNIN:q1#1", "TURNIN:q99#1", path)
            r = CR.check_migrations(OLD, NEW, CR.load_migrations(path))
            self.assertEqual(r["bad"][0][1], "TURNIN:q1#1", "a target that doesn't exist")

    def test_the_cli_fails_before_shipping_with_unmapped_steps(self):
        with tempfile.TemporaryDirectory() as d:
            o, n = pathlib.Path(d) / "o.json", pathlib.Path(d) / "n.json"
            o.write_text(json.dumps(OLD))
            n.write_text(json.dumps(NEW))
            self.assertEqual(CR.main(["migrate", "check", str(o), str(n), "--file", str(pathlib.Path(d) / "none.json")]), 1)


class Digest(unittest.TestCase):
    def test_a_player_readable_list(self):
        mapping = {"guides": {"west": {"ACCEPT:q1#1": "ACCEPT:q3#1", "GRIND:m1436@50,50#1": None}}}
        lines = CR.digest_lines(OLD, NEW, mapping, {1: "The Killing Fields", 3: "Riverpaw Gnoll Bounty"})
        text = "\n".join(lines)
        self.assertIn("New guide: New route.", text)
        self.assertIn("Removed guide: Old route.", text)
        self.assertIn("Westfall: 3 new steps, 3 steps removed; new quests: Riverpaw Gnoll Bounty; "
                      "no longer in it: The Killing Fields.", text)
        self.assertIn("If you were at picking up The Killing Fields, you continue at picking up Riverpaw Gnoll Bounty.", text)
        self.assertIn("The levelling step was taken out; you continue with the next step.", text)

    def test_quest_names_from_the_engine_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "QuestNames.lua"
            p.write_text('AetherGuide:RegisterQuestNames({\n    [2] = "Sharptalon\'s Claw",\n    [5] = "A \\"quoted\\" one",\n})\n')
            self.assertEqual(CR.quest_names(p), {2: "Sharptalon's Claw", 5: 'A "quoted" one'})


class Scenarios(unittest.TestCase):
    M = man(("a", guide("a", [{"action": "ACCEPT", "questId": 1, "class": "PALADIN"},
                              {"action": "ACCEPT", "questId": 2, "race": "Dwarf"},
                              {"action": "ACCEPT", "questId": 3, "choice": "east"},
                              {"action": "ACCEPT", "questId": 4, "choice": "west"}],
                        choices=[{"group": "g", "options": ["east", "west"]}])),
            ("h", guide("h", [{"action": "ACCEPT", "questId": 5, "class": "SHAMAN"}], faction="Horde")))
    CHARS = [{"faction": "Alliance", "race": "Human", "class": "WARRIOR"},
             {"faction": "Alliance", "race": "Dwarf", "class": "PALADIN"},
             {"faction": "Horde", "race": "Orc", "class": "SHAMAN"}]

    def test_the_fewest_scenarios_that_reach_every_untested_condition(self):
        r = CR.select_scenarios(self.M, self.CHARS, covered=["faction:Alliance"])
        chars = [s["character"]["class"] for s in r["scenarios"]]
        self.assertIn("PALADIN", chars, "the dwarf paladin reaches two conditions at once")
        self.assertIn("SHAMAN", chars)
        self.assertNotIn("WARRIOR", chars, "the human warrior adds nothing")
        picks = sorted(o for s in r["scenarios"] for o in s["choices"].values())
        self.assertEqual(picks, ["east", "west"], "each route option on some scenario")
        self.assertEqual(r["unreachable"], [])

    def test_conditions_no_candidate_reaches_are_listed(self):
        r = CR.select_scenarios(self.M, self.CHARS[:1], covered=[])
        self.assertIn(("class", "SHAMAN"), r["unreachable"])

    def test_covered_conditions_are_left_out(self):
        covered = [CR.atom_key(a) for a in CR.condition_atoms(self.M)]
        self.assertEqual(CR.select_scenarios(self.M, self.CHARS, covered)["scenarios"], [])


if __name__ == "__main__":
    unittest.main()
