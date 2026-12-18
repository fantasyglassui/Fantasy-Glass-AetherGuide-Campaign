#!/usr/bin/env python3
"""Which engine branch matches this campaign branch (10.0, 10-805).

The campaign CI checks the generated guides with the engine's own guide-format
check (tools/guide_format.lua), so it needs the engine as it is on the branch
these guides are for:

    dev/10.0-packs   -> dev/10.0      (a release branch: the same release's engine)
    main             -> main
    a pull request   -> the engine branch for the branch it goes into
    any other branch -> the same name in the engine if there is one, else the
                        engine branch for the dev/*-packs branch it was made
                        from (the one it left most recently), else main

    python3 tools/engine_branch.py [BRANCH]   # prints the engine branch (BRANCH: default from GitHub's env or git)
"""
import os
import re
import subprocess
import sys

ENGINE_URL = os.environ.get("ENGINE_URL", "https://github.com/fantasyglassui/fantasy-glass-aetherguide")


def mapped(branch):
    m = re.fullmatch(r"(dev/.+)-packs", branch or "")
    return m.group(1) if m else branch


def candidates(branch, base=None, nearest=None):
    """The engine branches to try, best first (pure: for the test)."""
    out = []
    for b in (mapped(branch) if branch and (branch == "main" or branch.endswith("-packs")) else None,
              mapped(base) if base else None,
              branch,
              mapped(nearest) if nearest else None,
              "main"):
        if b and b not in out:
            out.append(b)
    return out


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def nearest_packs_branch():
    """The origin/dev/*-packs branch HEAD left most recently (fewest commits since their merge base)."""
    best = None
    for ref in git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/dev/").splitlines():
        if not ref.endswith("-packs"):
            continue
        mb = git("merge-base", "HEAD", ref)
        if not mb:
            continue
        n = int(git("rev-list", "--count", f"{mb}..HEAD") or "0")
        if best is None or n < best[0]:
            best = (n, ref[len("origin/"):])
    return best[1] if best else None


def exists(branch):
    r = subprocess.run(["git", "ls-remote", "--exit-code", "--heads", ENGINE_URL, branch],
                       capture_output=True, text=True)
    return r.returncode == 0


def main(argv):
    branch = argv[0] if argv else (os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME")
                                   or git("rev-parse", "--abbrev-ref", "HEAD"))
    base = os.environ.get("GITHUB_BASE_REF") or None
    for c in candidates(branch, base, nearest_packs_branch()):
        if exists(c):
            print(c)
            return 0
    print("main")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
