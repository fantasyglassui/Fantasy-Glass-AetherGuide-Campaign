"""Boss spots and ways (tools/packs/dungeon_routes.py), the walkthrough boss steps and the
class advice (tools/packs/dungeons_classes.py): 5.0 #71, #72, #91, #92.

Run: python3 tests/dungeon_routes_test.py
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))
import dungeon_routes as dr  # noqa: E402


def two_floor_route(join=True):
    """Floor A: a path from (100, 100) to (500, 100); floor B starts where A ends (when
    join) and goes on to (500, 500). A side path on A branches off at (300, 100)."""
    a = dr.Floor(301, "Upper", [("main", [(100, 100), (300, 100), (500, 100)]),
                                ("side", [(300, 105), (300, 400)])],
                 [("First Boss", "boss", 110, 100), ("Side Rare", "rare", 300, 395)])
    b_start = (500, 100) if join else (900, 900)
    b = dr.Floor(302, "Lower", [("main", [b_start, (500, 300), (500, 500)])],
                 [("Last Boss & Friend", "boss", 500, 490)])
    return dr.Route("Test", False, [a, b])


def test_find_by_name_and_shared_stop():
    routes = [two_floor_route()]
    assert dr.find(routes, "First Boss")[0][1] == 0
    assert dr.find(routes, "Friend")[0][1] == 1          # "Last Boss & Friend" names both
    assert dr.find(routes, "Nobody") == []


def test_floor_change_with_its_spot():
    routes = [two_floor_route()]
    spots, graphs = dr.plan(routes, ["First Boss", "Last Boss"])
    lg = dr.leg(routes, graphs, spots[0], spots[1])
    assert lg["kind"] == "floors"
    assert lg["changes"] == [(0, (500, 100), 1)]


def test_floor_change_without_a_join_names_the_floors_only():
    routes = [two_floor_route(join=False)]
    spots, graphs = dr.plan(routes, ["First Boss", "Last Boss"])
    lg = dr.leg(routes, graphs, spots[0], spots[1])
    assert lg["kind"] == "floors" and lg["changes"] == [(0, None, 1)]


def test_side_path_joins_and_bend():
    routes = [two_floor_route()]
    spots, graphs = dr.plan(routes, ["First Boss", "Side Rare"])
    lg = dr.leg(routes, graphs, spots[0], spots[1])
    assert lg["kind"] == "same floor"
    # 200 along, 300 down: longer than BEND but not 1.5 times the straight line, so no bend step
    assert lg["bend"] is None
    assert spots[1].kind == "rare"


def test_bend_on_a_winding_way():
    f = dr.Floor(10, "Loop", [("main", [(100, 100), (100, 400), (400, 400), (400, 100)])],
                 [("A", "boss", 100, 100), ("B", "boss", 400, 100)])
    routes = [dr.Route("Loop", False, [f])]
    spots, graphs = dr.plan(routes, ["A", "B"])
    lg = dr.leg(routes, graphs, spots[0], spots[1])
    assert lg["kind"] == "same floor" and lg["bend"] in ((100, 400), (400, 400))


def test_wing_and_unknown():
    r1 = dr.Route("Dungeon: West", False, [dr.Floor(1, "W", [("main", [(0, 0), (10, 10)])], [("A", "boss", 0, 0)])])
    r2 = dr.Route("Dungeon: East", False, [dr.Floor(2, "E", [("main", [(0, 0), (10, 10)])], [("B", "boss", 0, 0)])])
    spots, graphs = dr.plan([r1, r2], ["A", "B", "C"])
    assert dr.leg([r1, r2], graphs, spots[0], spots[1]) == dict(kind="wing", changes=[], bend=None,
                                                                to_route="Dungeon: East")
    assert spots[2] is None
    assert dr.leg([r1, r2], graphs, spots[1], spots[2])["kind"] == "unknown"


def test_real_map_only_for_real_floor_ids():
    assert dr.real_map(dr.Route("x", False), dr.Floor(310, "f", [], []))
    assert not dr.real_map(dr.Route("x", True), dr.Floor(310, "f", [], []))
    assert not dr.real_map(dr.Route("x", False), dr.Floor(1002295, "f", [], []))
    assert not dr.real_map(dr.Route("x", False), dr.Floor(311, "f", [], []), maps={310})


def test_boss_steps():
    import dungeons_classes as dc
    routes = [two_floor_route()]
    walk = dc.boss_walk(routes, [("First Boss", "at the start"), ("Side Rare", ""), ("Last Boss", "at the end"),
                                 ("Ghost", "somewhere")], "Test Dungeon", maps=(301, 302))
    steps = [(p, b) for p, b in walk]
    assert [b["bossIndex"] for _, b in steps] == [1, 2, 3, 4]
    first = steps[0][1]
    assert first["zoneMapId"] == 301 and first["x"] == 11.0 and first["y"] == 10.0
    assert steps[1][1].get("optional") is True                  # a rare on the floor data
    path, last = steps[2]
    assert path and path[0]["action"] == "TRAVEL" and path[0]["zoneMapId"] == 301 and path[0]["x"] == 50.0
    assert "Upper, then Lower" in last["note"]
    ghost = steps[3][1]
    assert "zoneMapId" not in ghost and "x" not in ghost        # no spot: no position, no invented way


def test_no_positions_on_floors_the_data_does_not_know():
    import dungeons_classes as dc
    walk = dc.boss_walk([two_floor_route()], [("First Boss", ""), ("Last Boss", "")], "Test Dungeon", maps=(301,))
    assert walk[0][1]["zoneMapId"] == 301
    assert "zoneMapId" not in walk[1][1] and "Upper, then Lower" in walk[1][1]["note"]


def test_boss_steps_name_their_wing():
    import dungeons_classes as dc
    r1 = dr.Route("Keep: West", False, [dr.Floor(1, "W", [("main", [(0, 0), (10, 10)])], [("A", "boss", 0, 0)])])
    r2 = dr.Route("Keep: East", False, [dr.Floor(2, "E", [("main", [(0, 0), (10, 10)])], [("B", "boss", 0, 0)])])
    walk = dc.boss_walk([r1, r2], [("A", ""), ("B", "past the gate")], "Keep", maps=(1, 2))
    assert [b["wing"] for _, b in walk] == ["West", "East"]
    assert "another part of Keep: East" in walk[1][1]["note"]
    walk = dc.boss_walk([r1, r2], [("A", ""), ("B", "East: past the gate")], "Keep", maps=(1, 2))
    assert "another part" not in walk[1][1]["note"]       # the where text already says so
    walk = dc.boss_walk([two_floor_route()], [("First Boss", ""), ("Last Boss", "")], "Test", maps=(301, 302))
    assert all("wing" not in b for _, b in walk)


def test_wing_name():
    import dungeons_classes as dc
    assert dc.wing_name("Dire Maul: North - Full clear", "Dire Maul") == "North"
    assert dc.wing_name("Stratholme - Undead side", "Stratholme") == "Undead side"
    assert dc.wing_name("Upper Blackrock Spire", "Blackrock Spire") == "Upper Blackrock Spire"


def test_class_advice_covers_every_spec_and_checks_talents():
    import dungeons_classes as dc
    for cls in dc.CLASSES:
        adv = dc.class_advice(cls)
        assert "all" in adv
        assert all(b["id"] in adv for b in dc.BUILDS[cls]), cls
        assert all(ln["kind"] in dc.ADVICE_KINDS and ln["text"] for v in adv.values() for ln in v)
    saved = dc.CLASS_ADVICE["WARRIOR"]
    try:
        dc.CLASS_ADVICE["WARRIOR"] = dict(saved, fury=saved["fury"] + [{"kind": "play", "text": "Use Mortal Strike."}])
        try:
            dc.class_advice("WARRIOR")
            assert False, "a talent the build doesn't take got through"
        except SystemExit as e:
            assert "Mortal Strike" in str(e)
    finally:
        dc.CLASS_ADVICE["WARRIOR"] = saved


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
