#!/usr/bin/env python3
"""The engine's guide-format check on the campaign's guides (10.0, 10-805).

tools/guide_format.lua (with ENGINE set) passes a good guide and a guide with
a field of its own (x_...), and fails a field the engine doesn't read and a
bad value; tools/engine_branch.py picks the engine branch that matches.

    ENGINE=../Fantasy-Glass-AetherGuide python3 tests/guide_format_test.py
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import engine_branch  # noqa: E402

passed = failed = 0


def check(cond, name, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ok   " + name)
    else:
        failed += 1
        print("  FAIL " + name + (("\n       " + str(detail)[:600]) if detail else ""))


GUIDE = '''if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end
AetherGuide:RegisterGuide({{
    id = "test_{name}", title = "Test", category = "Test", faction = "Alliance", minLevel = 1, maxLevel = 5,
    steps = {{
        {{ action = "ACCEPT", questId = 1, zoneMapId = 1429, x = 1, y = 2, {extra}note = "Accept it." }},
    }},
}})
'''


def run(engine, *files):
    lua = shutil.which("lua5.1") or "lua5.1"
    return subprocess.run([lua, str(ROOT / "tools" / "guide_format.lua"), *map(str, files)], cwd=ROOT,
                          capture_output=True, text=True, env=dict(os.environ, ENGINE=engine))


def main():
    print("the engine's guide-format check runs on the campaign's guides")
    c = engine_branch.candidates
    check(c("dev/10.0-packs")[0] == "dev/10.0", "dev/10.0-packs checks against the engine's dev/10.0")
    check(c("main")[0] == "main", "main against main")
    check(c("agent10p/x", base="dev/10.0-packs")[0] == "dev/10.0", "a pull request against the branch it goes into")
    check(c("agent10p/x", nearest="dev/10.0-packs") == ["agent10p/x", "dev/10.0", "main"],
          "another branch: its own name in the engine, then the release branch it came from, then main")

    engine = os.environ.get("ENGINE")
    if not engine:
        print("  skip tools/guide_format.lua: ENGINE isn't set")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            t = pathlib.Path(tmp)
            files = {
                "good": "",
                "own": 'x_routeGuide = "campaign_x", ',
                "typo": 'zoneMapID = 1429, ',
                "section": 'section = "' + "A very long place name that goes on and on" + '", ',
                "class": 'class = "Wizard", ',
            }
            for name, extra in files.items():
                (t / f"{name}.lua").write_text(GUIDE.format(name=name, extra=extra))
            r = run(engine, t / "good.lua", t / "own.lua")
            check(r.returncode == 0, "a good guide and a field of its own (x_) pass", r.stdout + r.stderr)
            for name, why in (("typo", "a field the engine doesn't read"), ("section", "a section name too long"),
                              ("class", "an unknown class")):
                r = run(engine, t / f"{name}.lua")
                check(r.returncode == 1 and f"test_{name}" in r.stdout, f"{why} fails", r.stdout + r.stderr)
            r = subprocess.run(["lua5.1", str(ROOT / "tools" / "guide_format.lua")], cwd=ROOT, capture_output=True,
                               text=True, env={k: v for k, v in os.environ.items() if k != "ENGINE"})
            check(r.returncode == 2 and "ENGINE" in r.stderr, "without ENGINE it says so")
        r = run(engine)
        check(r.returncode == 0, "every guide the campaign and its packs ship passes", r.stdout[-1500:])
    print(f"{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
