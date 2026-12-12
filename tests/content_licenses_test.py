"""9.0 (9114): the content licence manifest (tools/data/content_licenses.json).

Each module's datasets with their redistribution terms and attribution; the
build refuses a module that isn't listed, a dataset that isn't described or
whose licence is unknown, and a missing credit, and writes the record.
Run from the repo root: python3 tests/content_licenses_test.py
"""
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_content as B  # noqa: E402

REAL = json.loads(B.LICENSES.read_text())


def mods():
    return [(n, f) for n, f, _, _ in B.sources()]


class Licenses(unittest.TestCase):
    def test_every_packaged_module_is_listed_and_clear(self):
        record, warnings = B.check_licenses(mods())
        self.assertEqual(sorted(record), sorted(n for n, _ in mods()))
        for name, uses in record.items():
            self.assertIn("aetherguide", [u["dataset"] for u in uses], name)
        for d in REAL["datasets"].values():
            self.assertTrue(d.get("license"), d["name"])
            self.assertIn("redistribution", d)
        # Datasets shipped before the list without known terms are warned about, every build.
        self.assertTrue(any(w.startswith("wowhead-forever-guides") for w in warnings), warnings)

    def test_an_unlisted_module_is_blocked(self):
        lic = json.loads(json.dumps(REAL))
        del lic["modules"]["AetherGuide_Gold"]
        with self.assertRaises(B.LicenseBlocked) as cm:
            B.check_licenses(mods(), lic)
        self.assertIn("AetherGuide_Gold: not in tools/data/content_licenses.json", str(cm.exception))

    def test_an_unknown_licence_is_blocked(self):
        lic = json.loads(json.dumps(REAL))
        lic["datasets"]["newsite"] = {"name": "A new site", "license": "unknown", "redistribution": "unknown"}
        lic["modules"]["AetherGuide_Gold"].append("newsite")
        with self.assertRaises(B.LicenseBlocked) as cm:
            B.check_licenses(mods(), lic)
        self.assertIn("AetherGuide_Gold: dataset newsite has an unknown licence", str(cm.exception))
        lic["modules"]["AetherGuide_Gold"][-1] = "nowhere"
        with self.assertRaises(B.LicenseBlocked):
            B.check_licenses(mods(), lic)

    def test_a_missing_credit_is_blocked(self):
        lic = json.loads(json.dumps(REAL))
        lic["datasets"]["allthethings"]["mention"] = "Nobody Credits This"
        with self.assertRaises(B.LicenseBlocked) as cm:
            B.check_licenses(mods(), lic)
        self.assertIn("its notices don't credit", str(cm.exception))

    def test_the_build_stops_and_ships_nothing(self):
        lic = json.loads(json.dumps(REAL))
        lic["modules"].pop("AetherGuide_Treasure")
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(B.LicenseBlocked):
                B.build("0.0.0-lic", d, licenses=lic)
            self.assertEqual(list(pathlib.Path(d).iterdir()), [], "nothing written")


if __name__ == "__main__":
    unittest.main()
