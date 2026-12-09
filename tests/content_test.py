"""AetherGuide_Content: build the parts, stitch a few buyers' zips, and check them.

Run from the repo root: python3 tests/content_test.py
"""
import io
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_content  # noqa: E402
import stitch_content  # noqa: E402

fail = 0


def check(ok, what):
    global fail
    print(("  ok   " if ok else "  FAIL ") + what)
    if not ok:
        fail = 1


tmp = pathlib.Path(tempfile.mkdtemp())
try:
    m = build_content.build("0.0.0-test", tmp)
    prefix = str(tmp / "content-parts-0.0.0-test")
    items = sorted({x["item"] for x in m["modules"]})
    check("campaign" in items and len(items) > 1, f"modules for the campaign and {len(items) - 1} packs")
    lua = shutil.which("luac5.1") or shutil.which("luac")
    if lua:
        bad = [p.name for p in (tmp / "AetherGuide_Content" / "Modules").glob("*.lua")
               if subprocess.run([lua, "-p", str(p)], capture_output=True).returncode]
        check(not bad, "every module file is valid Lua" + (": " + ", ".join(bad) if bad else ""))
    for want in (["campaign"], [items[0]], items, []):
        z = zipfile.ZipFile(io.BytesIO(stitch_content.stitch(prefix, set(want))))
        names = z.namelist()
        toc = z.read("AetherGuide_Content/AetherGuide_Content.toc").decode()
        listed = [l for l in toc.splitlines() if l.startswith("Modules/")]
        expect = [x["toc"] for x in m["modules"] if x["item"] in want]
        check(z.testzip() is None and listed == expect and all(f"AetherGuide_Content/{f}" in names for f in expect),
              f"a zip for {want or 'nothing'}: {len(names)} files, TOC lists {len(listed)} modules")
        check(all(n.startswith("AetherGuide_Content/") for n in names), "  everything is inside AetherGuide_Content/")
    j = json.loads(pathlib.Path(prefix + ".json").read_text())
    check(all(e["length"] > 0 for x in j["modules"] for e in x["entries"]), "every part has bytes")
finally:
    shutil.rmtree(tmp)


def all_quest_names(folder):
    """Names of the quests a folder's guides pick up, read from their pickup notes."""
    import os
    import re
    names = set()
    for f in pathlib.Path(folder).rglob("*.lua"):
        for line in f.read_text().splitlines():
            if 'action = "ACCEPT"' in line:
                names.update(re.findall(r'accept (.+?) from ', line))
                names.update(re.findall(r'to start (.+?)\.', line))
    return names


def test_missing_class_quests_now_routed():
    """The level 10-12 class chains that leave the starting zone are in the free
    starter routes; Call of Water is in the Horde campaign."""
    import os
    engine = pathlib.Path(os.environ.get("ENGINE") or ROOT.parent / "Fantasy-Glass-AetherGuide")
    starter = pathlib.Path(os.environ.get("STARTER") or engine / "AetherGuide_Starter")
    if starter.is_dir():
        have = all_quest_names(starter)
        for name in ("Call of Fire", "The Shade of Elura", "Smith Mathiel", "Path of Defense", "Veteran Uzzek",
                     "The Tome of Divinity", "The Hunter's Path", "The Slaughtered Lamb", "Desperate Prayer",
                     "Touch of Weakness", "Hex of Weakness", "Returning Home"):
            check(name in have, f"starter routes pick up {name}")
    else:
        print(f"  skip starter class quests: no {starter} (set ENGINE or STARTER)")
    check("Call of Water" in all_quest_names(ROOT / "AetherGuide_Campaign_Campaign"), "the campaign picks up Call of Water")
    campaign = (ROOT / "AetherGuide_Campaign_Campaign" / "Horde_Campaign_12_60.lua").read_text()
    for qid in (100, 96):
        check(f"questId = {qid}, " in campaign, f"the Horde campaign has Call of Water {qid}")


test_missing_class_quests_now_routed()


def test_class_guides_have_no_training_and_carry_builds():
    files = sorted((ROOT / "packs" / "AetherGuide_DungeonsAndClasses").glob("Class_*.lua"))
    check(len(files) == 9, f"nine class guide files ({len(files)})")
    for f in files:
        s = f.read_text()
        check("train with" not in s and 'action = "GRIND"' not in s, f"{f.name}: no trainer visits or level waits")
        check("talents and class quests" in s and "talentBuilds = {" in s, f"{f.name}: new title and talent builds")
        check("training, talents" not in s, f"{f.name}: no old title")


test_class_guides_have_no_training_and_carry_builds()
sys.exit(fail)
