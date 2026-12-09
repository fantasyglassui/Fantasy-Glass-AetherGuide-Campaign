"""The 4.1 dungeon leveling, no-grind and gathering routes keep their own rules,
read from the generated files (no QuestieDB needed):

- no-grind: no level-up stop anywhere;
- dungeon leveling: one chain of guides; in each dungeon guide every pickup comes
  before the run (but follow-ups and quests given inside), and the run says which dungeon;
- gathering: the profession is learned first, every loop's last stop goes back to
  a stop of the same loop, and every profession step but the first is hidden from
  characters without the profession.

Run from the repo root: python3 tests/route_variants_41a_test.py   (tests/check.sh runs it)
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import layout  # noqa: E402
import verify  # noqa: E402

fail = 0


def check(ok, msg):
    global fail
    if not ok:
        fail += 1
        print("FAIL: " + msg)


for path in layout.files(["nogrind"]):
    for g in verify.load_guides(path):
        n = sum(1 for s in g["steps"] if s["action"] == "GRIND")
        check(n == 0, f"{g['id']}: {n} level-up stops in the no-grind route")

for path in layout.files(["runs"]):
    guides = verify.load_guides(path)
    ids = [g["id"] for g in guides]
    for a, b in zip(guides, guides[1:]):
        check(a.get("nextGuideId") == b["id"], f"{a['id']} doesn't lead to {b['id']}")
    check(guides[-1].get("nextGuideId") is None, f"{path.name}: the last guide leads on")
    runs = 0
    for g in guides[1:]:
        steps = g["steps"]
        grind = [i for i, s in enumerate(steps) if s["action"] == "GRIND"]
        for i in grind:
            runs += 1
            check(bool(steps[i].get("dungeon")), f"{g['id']} #{i + 1}: a run without its dungeon")
            # After the run only follow-ups of quests done there, and quests given inside.
            late = [j + 1 for j, s in enumerate(steps) if s["action"] == "ACCEPT" and j > i
                    and not s.get("pre") and " inside " not in (s.get("note") or "")]
            check(not late, f"{g['id']}: pickups after the run that could come before it ({late[:3]})")
    check(runs >= 10, f"{path.name}: only {runs} dungeon runs")
    check(len(ids) == len(set(ids)), f"{path.name}: repeated guide ids")

for path in layout.files(["gather"]):
    prof = "Mining" if path.name.startswith("Mining") else "Herbalism"
    guides = verify.load_guides(path)
    first = guides[0]["steps"][0]
    check(first["action"] == "LEARN_PROFESSION" and first.get("skillName") == prof,
          f"{path.name}: doesn't start by learning {prof}")
    loops = ranks = 0
    for g in guides:
        steps = g["steps"]
        for i, s in enumerate(steps, 1):
            if s["action"] in ("GATHER_LOOP", "TRAIN_RANK"):
                check(s.get("profession") == prof and s.get("skillName") == prof,
                      f"{g['id']} #{i}: {s['action']} without profession {prof}")
            if s["action"] == "TRAIN_RANK":
                ranks += 1
            if s["action"] == "GATHER_LOOP" and s.get("loopStart"):
                loops += 1
                back = steps[s["loopStart"] - 1] if 0 < s["loopStart"] <= len(steps) else {}
                check(back.get("action") == "GATHER_LOOP" and back.get("skillTarget") == s.get("skillTarget")
                      and s["loopStart"] < i, f"{g['id']} #{i}: loopStart {s['loopStart']} isn't this loop's first stop")
    check(loops >= 5, f"{path.name}: only {loops} gathering loops")
    check(ranks >= 3, f"{path.name}: only {ranks} rank trainings")

print("route variants 41a:", "ok" if not fail else f"{fail} failures")
sys.exit(1 if fail else 0)
