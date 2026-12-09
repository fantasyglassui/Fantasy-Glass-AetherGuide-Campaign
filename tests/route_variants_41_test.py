"""The 4.1 route variants' own rules, without QuestieDB: group sizes for pairs
(duo.py, hardcore_duo.py), group quest timing (healer.py), and the route-choice
swap and enemy towns (contested.py, used by pvp.py and quiet.py).

Run from the repo root: python3 tests/route_variants_41_test.py   (tests/check.sh runs it)
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import contested as ct  # noqa: E402
import duo  # noqa: E402
import hardcore_duo as hd  # noqa: E402
import healer  # noqa: E402
import style  # noqa: E402

fail = 0


def check(ok, msg):
    global fail
    if not ok:
        fail += 1
        print("FAIL: " + msg)


class FakeDB:
    """Just enough of questdata.DB for the rules under test."""

    def __init__(self, quests, npcs, items=None):
        self.quests, self.npcs, self.items, self.objects = quests, npcs, items or {}, {}
        self.map_to_area = {1434: 33}

    def quest(self, q):
        return self.quests.get(q)

    def spawns(self, kind, eid):
        return (self.npcs.get(eid) or {}).get("spawns") or {}


def quest(level, mobs, flags=0):
    return {"questLevel": level, "questFlags": flags, "objectives": [[[m] for m in mobs], None, None, None, None, None]}


def npc(level, rank, **kw):
    return dict({"name": f"npc{level}", "minLevel": level, "maxLevel": level, "rank": rank}, **kw)


# -- duo and hardcore duo -------------------------------------------------------
db = FakeDB(
    quests={1: quest(30, [10]), 2: quest(30, [11]), 3: quest(30, [12]), 4: quest(30, [13]), 5: quest(30, [10], flags=2),
            6: quest(30, [14])},
    npcs={10: npc(30, 1), 11: npc(31, 1), 12: npc(33, 1), 13: npc(36, 1), 14: npc(29, 3)})
check(duo.group_size(db, 1) == 2, "elites at the quest's level: a pair")
check(duo.group_size(db, 2) == 2, "elites one over: a pair")
check(duo.group_size(db, 3) == 3, "elites three over: three players")
check(duo.group_size(db, 4) == 5, "elites six over: five players")
check(duo.group_size(db, 6) == 3, "a boss is never for a pair")
check(hd.pair_safe(db, 1), "hardcore pair: plain elites at the quest's level")
check(not hd.pair_safe(db, 2), "hardcore pair: not one level over")
check(not hd.pair_safe(db, 5), "hardcore pair: never an escort")
check(not hd.pair_safe(db, 6), "hardcore pair: never a boss")
check(hd.pair_level(db, 1) == 30, "pair level is the elites' level")

# -- melee and caster gear --------------------------------------------------------
items = [("Big Axe", 2, 1), ("Wand", 2, 19), ("Robe", 4, 1), ("Mail Vest", 4, 3), ("Dagger", 2, 15)]
check([n for n, _, _ in style.style_gear(items, "melee")] == ["Big Axe", "Mail Vest"], "melee gear")
check([n for n, _, _ in style.style_gear(items, "caster")] == ["Wand", "Robe"], "caster gear")
check(style.gear_word(2, 1) == "two-handed axe" and style.gear_word(4, 1) == "cloth armor", "gear words")


# -- healer group quest timing ----------------------------------------------------
def step(action, q, zone=1434, size=None, **kw):
    s = {"action": action, "questId": q, "zoneMapId": zone,
         "note": f"Accept Q{q} from X." if action == "ACCEPT" else f"Q{q}"}
    if size:
        s["groupSize"] = size
    s.update(kw)
    return s


steps = [step("ACCEPT", 1, size=3), step("COMPLETE", 1, size=3), step("ACCEPT", 2, size=3), step("COMPLETE", 3),
         step("ACCEPT", 4, size=5), step("TURNIN", 1, size=3), step("COMPLETE", 2, size=3), step("TURNIN", 2, size=3),
         step("COMPLETE", 4, size=5), step("TURNIN", 4, size=5)]
healer.gather(steps)
order = [(s["action"], s["questId"]) for s in steps]
check(order.index(("COMPLETE", 1)) > order.index(("ACCEPT", 4)), "objectives move after the last group pickup")
check(order.index(("COMPLETE", 1)) < order.index(("TURNIN", 1)), "and still before their turn-in")
first = steps[order.index(("COMPLETE", 1))]["note"]
check(first.startswith("Group quest timing: 3 group quests here (Q1, Q2, Q4). Find a group of 5"), first)
other = [s for s in steps if s["note"].startswith("Group quest timing")]
check(len(other) == 1, "one window, labelled once")
# A route choice is its own visit: nothing moves across it.
steps = [step("ACCEPT", 1, size=3), step("COMPLETE", 1, size=3), step("ACCEPT", 2, size=3, choice="b"),
         step("TURNIN", 1, size=3)]
healer.gather(steps)
check([s["action"] for s in steps] == ["ACCEPT", "COMPLETE", "ACCEPT", "TURNIN"], "choices aren't mixed")

# -- route choice swap --------------------------------------------------------------
g = {"id": "x", "levels": (48, 55), "visits": [(1, 50)], "extra": [9], "carry_in": [5],
     "choices": {"group": "48-55", "text": "Where", "options": [{"id": "a", "text": "A"},
                                                               {"id": "b", "text": "B", "visits": [(2, 52)], "extra": [8]}]}}
s = ct.swap_choice(g, 1)
check(s["visits"] == [(2, 52)] and s["extra"] == [8], "option b's zones become the plan")
check([o["id"] for o in s["choices"]["options"]] == ["b", "a"], "b first, a second")
check(s["choices"]["options"][1]["visits"] == [(1, 50)] and s["choices"]["options"][1]["extra"] == [9],
      "a keeps its own zones")
check("carry_in" not in s, "carry_in goes with the old default")
check(ct.swap_choice(g, 0) is g, "no swap for the default")


class FakeZones:
    def __init__(self, counts):
        self.counts = counts

    def share(self, faction, areas, lo, hi):
        t = sum(self.counts[a][0] for a in areas)
        m = sum(self.counts[a][1] for a in areas)
        return t, m, t / max(m, 1)


k, _ = ct.pick_option(FakeZones({1: (90, 100), 2: (50, 80)}), "Alliance", g)
check(k == 1, "clearly fewer of the other faction: switch")
k, _ = ct.pick_option(FakeZones({1: (80, 100), 2: (60, 80)}), "Alliance", g)
check(k == 0, "only a little fewer: keep the default")

# -- enemy towns --------------------------------------------------------------------
tdb = FakeDB(quests={}, npcs={
    1: {"name": "Thysta", "friendlyToFaction": "H", "npcFlags": 8, "subName": "Wind Rider Master", "spawns": {33: [[32.5, 29.4]]}},
    2: {"name": "Gringer", "friendlyToFaction": "H", "npcFlags": 8, "subName": "Wind Rider Master", "spawns": {33: [[26.9, 77.1]]}},
    3: {"name": "Innkeeper Skindle", "friendlyToFaction": "AH", "npcFlags": 128, "subName": "Innkeeper", "spawns": {33: [[27.0, 77.5]]}},
})
towns = ct.enemy_towns(tdb, "Alliance")
check([t[2] for t in towns.get(33, [])] == ["Thysta"], "a Horde town, not the neutral one")
near = ct.town_near(tdb, towns, {"zoneMapId": 1434, "x": 33.0, "y": 31.0})
check(near and near[2] == "Thysta", "a step next to it")
check(ct.town_near(tdb, towns, {"zoneMapId": 1434, "x": 50.0, "y": 50.0}) is None, "a step far away")

print("route variants 4.1: " + ("all passed" if not fail else f"{fail} failed"))
sys.exit(1 if fail else 0)
