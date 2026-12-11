"""5.0 #51: every crafting profession's leveling stages, from the checked
ledger (tools/offline_checks/CraftingSources.csv), run from 1 to 300 with no
gap, and each stage's recipe still gives points over its whole stage: you can
use it at the stage's start and it hasn't turned grey before the stage's end.
Run from the repo root: python3 tests/profession_ledger_test.py"""
import collections
import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER = ROOT / "tools" / "offline_checks" / "CraftingSources.csv"


def main():
    rows = list(csv.DictReader(LEDGER.open(encoding="utf-8")))
    by = collections.defaultdict(list)
    for r in rows:
        by[r["profession"]].append(r)
    problems = []
    for prof, stages in sorted(by.items()):
        stages.sort(key=lambda r: (int(r["from_skill"]), int(r["target_skill"])))
        reach = 1
        for r in stages:
            lo, hi = int(r["from_skill"]), int(r["target_skill"])
            usable, grey = int(r["usable_from_for_route"] or lo), int(r["grey_at_or_last_documented_target"] or hi)
            if lo > reach:
                problems.append(f"{prof}: nothing from {reach} to {lo}")
            if usable > lo:
                problems.append(f"{prof} {lo}-{hi} {r['recipe']}: can't be made until {usable}")
            if grey < hi:
                problems.append(f"{prof} {lo}-{hi} {r['recipe']}: grey at {grey}, before the stage ends")
            reach = max(reach, hi)
        if reach < 300:
            problems.append(f"{prof}: stops at {reach}, not 300")
        print(f"  {'ok  ' if not any(p.startswith(prof) for p in problems) else 'FAIL'} {prof}: {len(stages)} stages to {reach}")
    for p in problems:
        print("   ", p)
    print(f"{len(by)} professions, {len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
