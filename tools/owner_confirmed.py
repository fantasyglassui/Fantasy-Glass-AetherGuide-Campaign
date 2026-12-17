"""Values the owner confirmed in game where the reference data says otherwise.

tools/data/owner_confirmed.json lists them one by one: objective counts
(tools/objective_counts.py writes these in place of QuestieDB's) and step
positions (tools/verify.py accepts these for these steps only, where the step
holds the listed position; every other step keeps the 1-unit rule). Each entry
names what QuestieDB or AllTheThings says and "confirmed in game by the
owner, Dec 2026". There is no wider tolerance: a step that moves off the
listed position is checked as usual again.

    python3 tools/owner_confirmed.py      # list them
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "data" / "owner_confirmed.json"
# How close a step must be to the listed position (rounding only).
SAME = 0.05

_data = None


def data():
    global _data
    if _data is None:
        _data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"counts": [], "positions": []}
    return _data


def counts():
    """{questId (str): {objective name: count}}"""
    out = {}
    for e in data().get("counts", []):
        out.setdefault(str(e["questId"]), {})[e["objective"]] = e["count"]
    return out


def position_ok(quest_id, action, zone_map_id, x, y):
    """True when this step is at a position the owner confirmed for it."""
    for e in data().get("positions", []):
        if (e["questId"] == quest_id and e["action"] == action and e["zoneMapId"] == zone_map_id
                and abs(e["x"] - x) <= SAME and abs(e["y"] - y) <= SAME):
            return True
    return False


def problems():
    """Entries missing what they must say."""
    out = []
    for kind in ("counts", "positions"):
        for e in data().get(kind, []):
            if "confirmed in game by the owner" not in e.get("confirmed", "") or not e.get("reference"):
                out.append(f"{kind} {e.get('questId')}: needs 'confirmed' and 'reference'")
    return out


if __name__ == "__main__":
    for e in data()["counts"]:
        print(f"count  {e['questId']} {e['objective']}: {e['count']} ({e['reference']})")
    for e in data()["positions"]:
        print(f"place  {e['action']} {e['questId']} map {e['zoneMapId']} {e['x']}, {e['y']} ({e['reference']})")
