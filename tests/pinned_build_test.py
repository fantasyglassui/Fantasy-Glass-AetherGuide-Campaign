"""9.0 (9113): reproducible content builds from pinned inputs.

tools/build_content.py writes content-lock-<version>.json: every input it read
and every output it wrote, each with its SHA-256. --verify LOCK builds again:
the same inputs must give the same bytes (exit 0), outputs that differ from
the same inputs fail (exit 1), and changed inputs are named (exit 2).
Run from the repo root: python3 tests/pinned_build_test.py
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_content  # noqa: E402

V = "0.0.0-pin"


def run(out, *extra):
    return subprocess.run([sys.executable, str(ROOT / "tools" / "build_content.py"), "--version", V, "--out", str(out),
                           *extra], capture_output=True, text=True, cwd=ROOT)


class Pinned(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        first = pathlib.Path(cls.tmp.name) / "first"
        r = run(first)
        assert r.returncode == 0, r.stdout + r.stderr
        cls.lock_path = first / f"content-lock-{V}.json"
        cls.lock = json.loads(cls.lock_path.read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_lock_names_every_input_and_output(self):
        ins, outs = self.lock["inputs"], self.lock["outputs"]
        self.assertIn("tools/build_content.py", ins)
        self.assertIn("AetherGuide_Campaign.toc", ins)
        self.assertIn("THIRD_PARTY_NOTICES.txt", ins)
        self.assertTrue(any(k.startswith("packs/") and k.endswith(".lua") for k in ins))
        for name in (f"content-parts-{V}.bin", f"content-parts-{V}.json", f"guide-manifest-{V}.json",
                     f"content-licenses-{V}.json", f"AetherGuide_Content/AetherGuide_Content.toc"):
            self.assertIn(name, outs)
        self.assertEqual(set(self.lock["toolchain"]), {"python", "zlib"})

    def test_the_same_inputs_give_the_same_bytes(self):
        r = run(pathlib.Path(self.tmp.name) / "again", "--verify", str(self.lock_path))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Reproduced:", r.stdout)

    def test_outputs_that_differ_from_the_same_inputs_fail(self):
        lock = json.loads(json.dumps(self.lock))
        lock["outputs"][f"content-parts-{V}.bin"] = "0" * 64
        bad = pathlib.Path(self.tmp.name) / "bad-out.json"
        bad.write_text(json.dumps(lock))
        r = run(pathlib.Path(self.tmp.name) / "out2", "--verify", str(bad))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(f"NOT REPRODUCIBLE", r.stdout)
        self.assertIn(f"content-parts-{V}.bin", r.stdout)

    def test_changed_inputs_are_named(self):
        lock = json.loads(json.dumps(self.lock))
        lock["inputs"]["AetherGuide_Campaign.toc"] = "0" * 64
        bad = pathlib.Path(self.tmp.name) / "bad-in.json"
        bad.write_text(json.dumps(lock))
        r = run(pathlib.Path(self.tmp.name) / "out3", "--verify", str(bad))
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("AetherGuide_Campaign.toc", r.stdout)

    def test_compare_locks(self):
        a = {"inputs": {"x": "1"}, "outputs": {"o": "1"}, "toolchain": {"zlib": "1"}}
        self.assertEqual(build_content.compare_locks(a, a), ([], [], []))
        b = {"inputs": {"x": "1"}, "outputs": {"o": "2"}, "toolchain": {"zlib": "2"}}
        self.assertEqual(build_content.compare_locks(a, b), ([], ["o"], ["zlib"]))


if __name__ == "__main__":
    unittest.main()
