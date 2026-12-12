"""Talent builds (tools/packs/talent_builds.py) fit the Classic talent trees.

Run: PYTHONPATH=tools/packs python3 -m pytest tests/talent_builds_test.py -q
 or: python3 tests/talent_builds_test.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools" / "packs"))
from talent_builds import BUILDS, TREES, validate  # noqa: E402

CLASSES = ("WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID")


def test_every_class_has_builds_and_one_default():
    for cls in CLASSES:
        assert 2 <= len(BUILDS[cls]) <= 3, cls
        assert sum(b["default"] for b in BUILDS[cls]) == 1, cls
        ids = [b["id"] for b in BUILDS[cls]]
        assert len(set(ids)) == len(ids), cls


def test_every_class_has_three_trees():
    for cls in CLASSES:
        assert len(TREES[cls]) == 3, cls


def test_every_build_is_valid():
    for cls, builds in BUILDS.items():
        for b in builds:
            assert validate(cls, b) == [], (cls, b["id"], validate(cls, b))


def test_validate_catches_tier_rank_and_count():
    good = BUILDS["MAGE"][0]
    assert any("51" in p for p in validate("MAGE", dict(good, picks=good["picks"] + ["Frost: Frostbite"])))
    assert any("51" in p for p in validate("MAGE", dict(good, picks=good["picks"][:20])))
    assert not validate("MAGE", dict(good, picks=good["picks"][:44])), "a guide can leave the last points free"
    over = dict(good, picks=["Frost: Improved Frostbolt"] * 6 + good["picks"][6:])
    assert any("rank" in p for p in validate("MAGE", over))
    early = dict(good, picks=["Frost: Ice Barrier"] + good["picks"][1:])
    assert any("tier" in p for p in validate("MAGE", early))


def test_validate_catches_required_talents_and_unknown_names():
    good = BUILDS["WARRIOR"][0]
    # Deep Wounds before Improved Rend is maxed.
    picks = list(good["picks"])
    i = picks.index("Arms: Deep Wounds")
    j = len(picks) - 1 - picks[::-1].index("Arms: Improved Rend")
    picks[i], picks[j] = picks[j], picks[i]
    assert any("needs Improved Rend" in p for p in validate("WARRIOR", dict(good, picks=picks)))
    typo = dict(good, picks=["Arms: Improved Heroic Strikes"] + good["picks"][1:])
    assert any("isn't a WARRIOR talent" in p for p in validate("WARRIOR", typo))


if __name__ == "__main__":
    fail = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("  ok   " + name)
            except AssertionError as e:
                print(f"  FAIL {name}: {e}")
                fail = 1
    sys.exit(fail)
