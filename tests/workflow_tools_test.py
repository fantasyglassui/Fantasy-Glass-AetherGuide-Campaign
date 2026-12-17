#!/usr/bin/env python3
"""The release dry run (10.0, 10-801): .github/workflows/release-dry-run.yml runs
the release job's steps on dev/ branches and pull requests to main, uploads
nothing, and sets up the same tools as release.yml (tools/workflow_tools.py);
a dry run without lupa is caught.

    python3 tests/workflow_tools_test.py
"""
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import workflow_tools as wt  # noqa: E402

WF = ROOT / ".github" / "workflows"
passed = failed = 0


def check(cond, name, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ok   " + name)
    else:
        failed += 1
        print("  FAIL " + name + (("\n       " + detail) if detail else ""))


def main():
    print("release dry run: the release's steps and tools, no upload")
    release, dry = (WF / "release.yml").read_text(), (WF / "release-dry-run.yml").read_text()
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "workflow_tools.py")], capture_output=True, text=True)
    check(r.returncode == 0, "the dry run sets up the same tools as the release", r.stdout)
    check("pip lupa" in wt.tools(release), "the reader finds the release's lupa install", str(wt.tools(release)))
    check('- "dev/**"' in dry and "pull_request:" in dry and "- main" in dry,
          "it runs on pushes to dev/ branches and pull requests to main")
    for step in ("args: -d", "tools/check_campaign_zip.sh", "tools/package_packs.sh", "pip install lupa",
                 "tools/build_content.py --version"):
        check(step in dry and step in release, f"it runs the release's step: {step}")
    check("secrets." not in dry and "gh release" not in dry and "contents: read" in dry,
          "it has no secrets and can't write a release")
    check(dry.index("pip install lupa") < dry.index("tools/build_content.py"), "lupa is installed before the build")
    with tempfile.TemporaryDirectory() as tmp:
        broken = pathlib.Path(tmp) / "dry.yml"
        broken.write_text(dry.replace("run: pip install lupa", "run: true"))
        _, problems = wt.compare(WF / "release.yml", broken)
        check(any("pip lupa" in p for p in problems), "a dry run without lupa is caught", str(problems))
    print(f"{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
