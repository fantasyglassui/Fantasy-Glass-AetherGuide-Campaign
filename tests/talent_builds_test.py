"""Talent builds (tools/packs/talent_builds.py) fit WoW: Forever's talent trees.

Run: PYTHONPATH=tools/packs python3 -m pytest tests/talent_builds_test.py -q
 or: python3 tests/talent_builds_test.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools" / "packs"))
import talent_builds as TB  # noqa: E402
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


# 9.0 (9025) ---------------------------------------------------------------------------
def test_the_tree_data_is_consistent():
    for cls in CLASSES:
        assert TB.check_trees(cls) == [], (cls, TB.check_trees(cls))


def test_check_trees_catches_bad_data():
    real = TB.TREES["MAGE"]
    try:
        tree = list(real)[0]
        bad = dict(real)
        bad[tree] = real[tree] + [("Made Up", 9, 7, "Not There"), (real[tree][0][0], 1, 2, None)]
        TB.TREES["MAGE"] = bad
        problems = " | ".join(TB.check_trees("MAGE"))
        for part in ("listed twice", "max rank 7", "gap", "isn't in the tree"):
            assert part in problems, (part, problems)
    finally:
        TB.TREES["MAGE"] = real


def test_a_requirement_missing_from_the_tree_is_reported_not_a_crash():
    real = TB.TREES["MAGE"]
    try:
        tree = list(real)[0]
        first = real[tree][0]
        bad = dict(real)
        bad[tree] = [(first[0], first[1], first[2], "Not There")] + real[tree][1:]
        TB.TREES["MAGE"] = bad
        problems = validate("MAGE", {"picks": [f"{tree}: {first[0]}"] * 30})
        assert any("isn't in the" in p for p in problems), problems
    finally:
        TB.TREES["MAGE"] = real


def test_the_shipped_builds_are_the_checked_ones():
    shipped = TB.shipped_builds()
    assert sum(len(v) for v in shipped.values()) == sum(len(v) for v in BUILDS.values())
    assert TB.check_shipped(shipped) == []
    cls = "MAGE"
    bid = next(iter(shipped[cls]))
    default, picks = shipped[cls][bid]
    changed = {k: dict(v) for k, v in shipped.items()}
    changed[cls][bid] = (default, picks[:-1] + ["Frost: Ice Barrier"])
    assert any(bid in p for p in TB.check_shipped(changed))


def test_the_data_is_for_the_client_build_the_addons_target():
    assert TB.INTERFACE == 16001
    tocs = TB.toc_interfaces()
    assert len(tocs) > 10
    assert set(tocs.values()) == {TB.INTERFACE}, tocs


def test_points_start_at_10_and_stop_at_60():
    assert TB.FIRST_LEVEL == 10 and TB.FIRST_LEVEL + TB.POINTS - 1 == 60
    for cls, builds in BUILDS.items():
        for b in builds:
            assert len(b["picks"]) <= TB.POINTS, (cls, b["id"])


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
