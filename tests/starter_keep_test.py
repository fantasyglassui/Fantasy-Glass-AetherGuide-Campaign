#!/usr/bin/env python3
"""The starter routes have one copy, the engine's (10.0, 10-804 and 10-102).

tools/starter_keep.py: planning again keeps every step line the engine's file
has (the owner's notes, the Elwynn and Durotar section names, moved spots),
adds only the plan's new steps and keeps steps only the file has.

With ENGINE set (the engine repo), the Elwynn and Durotar starter guides are
"planned again" from a copy with their section names and notes stripped (what
the generator writes), and must come back exactly as the engine has them.
With QUESTIEDB set too, tools/starter_routes.py --check runs for real against
the engine's files.

    python3 tests/starter_keep_test.py
    ENGINE=../Fantasy-Glass-AetherGuide QUESTIEDB=../QuestieDB python3 tests/starter_keep_test.py
"""
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import starter_keep  # noqa: E402

passed = failed = 0


def check(cond, name, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ok   " + name)
    else:
        failed += 1
        print("  FAIL " + name + (("\n       " + str(detail)[:600]) if detail else ""))


def step(action, q=None, note="", **kw):
    fields = [f'action = "{action}"']
    if "section" in kw:
        fields.append(f'section = "{kw.pop("section")}"')
    if q:
        fields.append(f"questId = {q}")
    fields += [f"{k} = {v}" for k, v in kw.items()]
    fields.append(f'note = "{note}"')
    return "        { " + ", ".join(fields) + " },\n"


def guide(*steps, head="-- planned\n"):
    return (head + 'AetherGuide:RegisterGuide({\n    id = "starter_x",\n    steps = {\n'
            + "".join(steps) + "    },\n})\n")


def plain(line):
    """What the generator writes for a step: no section, its own note."""
    line = re.sub(r' section = "[^"]*",', "", line)
    return re.sub(r'note = ".*" \},', 'note = "planned" },', line)


def main():
    print("starter routes: the engine's file is the one copy, planning again keeps it")
    owner = guide(
        step("ACCEPT", 1, "Owner note.", section="Northshire Valley"),
        step("TRAIN", None, "Train here.", **{"class": '"MAGE"'}),
        step("COMPLETE", 1, "Owner's first objective."),
        step("COMPLETE", 1, "Owner's second objective.", x="50.1"),
        step("ACCEPT", 99, "A step the owner added."),
        step("TURNIN", 1, "Hand it in.", section="Goldshire"),
        head="-- the owner's header\n")
    planned = guide(
        step("ACCEPT", 1, "planned"),
        step("TRAIN", None, "planned", **{"class": '"MAGE"'}),
        step("COMPLETE", 1, "planned"),
        step("COMPLETE", 1, "planned", x="49.0"),
        step("TURNIN", 1, "planned"))
    text, report = starter_keep.keep(planned, owner)
    check(text == owner, "the same plan gives back the engine's file byte for byte", text)
    check(report["kept"] == 5 and report["extra"] and not report["new"], "and says what it kept", report)
    check('section = "Northshire Valley"' in text and 'section = "Goldshire"' in text, "section names survive")
    check("x = 50.1" in text, "a moved spot survives")

    grown = planned.replace(step("TURNIN", 1, "planned"), step("ACCEPT", 2, "new quest") + step("TURNIN", 1, "planned"))
    text, report = starter_keep.keep(grown, owner)
    check(report["new"] == [step("ACCEPT", 2, "new quest").strip()], "a step the plan adds is written from the plan",
          report)
    lines = text.splitlines()
    check(lines.index(step("ACCEPT", 2, "new quest").rstrip("\n")) <
          lines.index(step("TURNIN", 1, "Hand it in.", section="Goldshire").rstrip("\n")),
          "where the plan puts it", text)
    check(text.count("A step the owner added.") == 1, "the owner's own step stays once")
    text, _ = starter_keep.keep(planned, "")
    check(text == planned, "a file that doesn't exist yet is the plan")

    engine = os.environ.get("ENGINE")
    if not engine:
        print("  skip the engine's Elwynn and Durotar guides: ENGINE isn't set")
    else:
        folder = pathlib.Path(engine) / "AetherGuide_Starter"
        for name, first in (("Alliance_Elwynn.lua", "Northshire Valley"), ("Horde_Durotar.lua", "Valley of Trials")):
            have = (folder / name).read_text()
            sections = re.findall(r'section = "([^"]*)"', have)
            check(len(sections) >= 5 and sections[0] == first, f"10-102: {name} has its section names", sections)
            regen = "".join(plain(line) if line.lstrip().startswith("{ action") else line
                            for line in have.splitlines(keepends=True))
            check("section =" not in regen, f"(the plan for {name} has no sections)")
            text, report = starter_keep.keep(regen, have)
            check(text == have, f"10-102: planning {name} again keeps every section name and note",
                  report)
        q = os.environ.get("QUESTIEDB")
        if not q:
            print("  skip tools/starter_routes.py --check: QUESTIEDB isn't set")
        else:
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "starter_routes.py"), "--questiedb", q,
                                "--out", engine, "--check"], capture_output=True, text=True)
            check(r.returncode == 0, "tools/starter_routes.py --check: the engine's files are what the plan keeps",
                  r.stdout + r.stderr)
            check("Alliance_Elwynn.lua: " in r.stdout and "Horde_Durotar.lua: " in r.stdout, "both were planned")
    print(f"{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
