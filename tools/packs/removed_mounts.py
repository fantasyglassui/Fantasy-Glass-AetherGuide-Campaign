"""9.0 (9024): the mount routes taken out of the Mounts and pets pack, reviewed.

tools/data/removed_mounts.json lists every removed mount route (its guides and
rare-drop steps) with a verdict: unavailable, incorrect or restore, and why.
This checks the list against the pack and the data, and writes
docs/REMOVED_MOUNTS.md:

- a removed guide is not in the pack unless its verdict is restore, and a
  restore guide is back in it;
- with --att: an "unavailable" mount whose raid AllTheThings now confirms for
  WoW: Forever (its Forever file no longer commented out) is a problem: it
  should come back;
- with --questiedb: the droppers listed are the ones QuestieDB has for the item.

    python3 tools/packs/removed_mounts.py [--att ../AllTheThings] [--questiedb ../QuestieDB]
"""
import argparse
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
DATA = ROOT / "tools" / "data" / "removed_mounts.json"
PACK = ROOT / "packs" / "AetherGuide_MountsPets" / "Pack.lua"
VERDICTS = {"unavailable", "incorrect", "restore"}


def load():
    return json.loads(DATA.read_text())


def pack_guides(path=PACK):
    return set(re.findall(r'"([a-z0-9_]+)"', path.read_text().split("guides =", 1)[1]))


def check(review, guides, att_root=None, db=None):
    problems = []
    for m in review["mounts"]:
        what = f"{m['item']} {m['name']}"
        if m.get("verdict") not in VERDICTS:
            problems.append(f"{what}: verdict {m.get('verdict')!r} isn't one of {sorted(VERDICTS)}")
        if not m.get("why"):
            problems.append(f"{what}: no reason given")
        for g in m.get("guides") or []:
            if m.get("verdict") == "restore" and g not in guides:
                problems.append(f"{what}: {g} is to be restored but isn't in the pack")
            if m.get("verdict") != "restore" and g in guides:
                problems.append(f"{what}: {g} is back in the pack; the review says {m.get('verdict')}")
        if att_root and m.get("verdict") == "unavailable":
            import mounts_pets
            if mounts_pets.att_confirmed(att_root, m["dungeon"]) is True:
                problems.append(f"{what}: AllTheThings now confirms {m['dungeon']} for WoW: Forever; restore it")
        if db is not None:
            have = sorted((db.items.get(m["item"]) or {}).get("npcDrops") or [])
            if have != sorted(m.get("droppers") or []):
                problems.append(f"{what}: QuestieDB droppers {have}, the review lists {sorted(m.get('droppers') or [])}")
    return problems


def report(review):
    lines = ["# Removed mount routes", "",
             "Written by `tools/packs/removed_mounts.py` from tools/data/removed_mounts.json. Every mount route taken",
             f"out of the Mounts and pets pack (removed in {review['removed_in'].split()[0]}), and whether it is",
             "unavailable on WoW: Forever, was incorrect, or should be restored.", "",
             "| Mount | Item | Raid | Verdict | Why | Also wrong in the removed content | Comes back when |",
             "| --- | ---: | --- | --- | --- | --- | --- |"]
    for m in review["mounts"]:
        lines.append(f"| {m['name']} | {m['item']} | {m['dungeon']} | {m['verdict']} | {m['why']} | "
                     f"{m.get('incorrect', '-')} | {m.get('restore_when', '-')} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--att")
    ap.add_argument("--questiedb")
    ap.add_argument("--out", default=str(ROOT / "docs" / "REMOVED_MOUNTS.md"))
    args = ap.parse_args()
    review = load()
    db = None
    if args.questiedb:
        import questdata as qd
        db = qd.load(args.questiedb)
    problems = check(review, pack_guides(), args.att, db)
    pathlib.Path(args.out).write_text(report(review))
    for p in problems:
        print("  " + p)
    print(f"{len(review['mounts'])} removed mount routes, {len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
