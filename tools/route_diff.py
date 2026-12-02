"""Say what changed between two copies of the campaign route files.

Usage: python3 tools/route_diff.py OLD_DIR NEW_DIR

For each guide: steps before and after, and the quests that came in or went out
(on any route choice). Used by refresh.sh after a QuestieDB update.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import layout  # noqa: E402
import verify  # noqa: E402


def find(folder, name):
    """A route file in a flat copy (refresh.sh's) or in a repo layout (its family folder)."""
    flat = folder / name
    return flat if flat.exists() else layout.route_path(name, folder)


def quests(guide):
    return {s["questId"] for s in guide["steps"] if s.get("questId")}


def main():
    old_dir, new_dir = map(pathlib.Path, sys.argv[1:3])
    for faction in ("Alliance", "Horde"):
        changed = False
        name = f"{faction}_Campaign_12_60.lua"
        old = {g["id"]: g for g in verify.load_guides(find(old_dir, name))} if find(old_dir, name).exists() else {}
        new = {g["id"]: g for g in verify.load_guides(find(new_dir, name))}
        print(f"{name}:")
        for gid in list(new) + [g for g in old if g not in new]:
            a, b = old.get(gid), new.get(gid)
            if a is None or b is None:
                print(f"  {gid}: {'new guide' if a is None else 'guide removed'}")
                changed = True
                continue
            qa, qb = quests(a), quests(b)
            same_steps = a["steps"] == b["steps"]
            if same_steps:
                continue
            changed = True
            line = f"  {gid}: {len(a['steps'])} -> {len(b['steps'])} steps"
            if qb - qa:
                line += f"; quests added {sorted(qb - qa)}"
            if qa - qb:
                line += f"; quests dropped {sorted(qa - qb)}"
            if qa == qb:
                line += "; same quests (order, places, notes or tags changed)"
            print(line)
        if not changed:
            print("  no changes")


if __name__ == "__main__":
    main()
