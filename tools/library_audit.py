"""9.0 (9021): audit the whole authored library by running it.

tools/library_audit.lua runs every Lua file the game loads from the campaign
(the campaign add-on, each route family, each pack, in TOC order) against a
stand-in AetherGuide and lists every guide that registers, with its steps.
This compares that with what the step-by-step audit (tools/audit_guides.py)
reads from the same files, and with each pack's guide list:

  load       a file the game loads doesn't load or stops with an error
  unaudited  a guide registers in the game but the audit never reads it
  unloaded   the audit reads a guide that doesn't register in the game
  steps      the game registers a different number of steps than the audit reads
  dupe       two files register the same guide id
  pack       a pack lists a guide that doesn't register
  engine     the engine's own guide rules (GuideFormat.lua, with --engine) find an error

Writes docs/LIBRARY_AUDIT.md (totals by add-on, then one line per guide: its
steps as registered, the engine's errors and warnings, and what the audit
found, from docs/GUIDE_REVIEW.md) and exits 1 when anything above is found.

    python3 tools/library_audit.py [--engine ../Fantasy-Glass-AetherGuide] [--out docs/LIBRARY_AUDIT.md]
"""
import argparse
import collections
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))


def run_registration(root=ROOT, engine=None):
    cmd = ["lua5.1", str(ROOT / "tools" / "library_audit.lua")]
    if engine:
        cmd += ["--engine", str(engine)]
    cmd.append(str(root))
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    return parse_registration(out)


def parse_registration(text):
    """{files: {path: (ok, message)}, guides: [(path, id, steps, faction, kind, errors, warnings)],
    packs: [(path, id, [guide ids])], findings: [(path, id, step, level, text)]}"""
    reg = {"files": {}, "guides": [], "packs": [], "findings": []}
    for line in text.splitlines():
        f = line.split("\t")
        if f[0] == "FILE":
            reg["files"][f[1]] = (f[2] == "ok", f[3] if len(f) > 3 else "")
        elif f[0] == "GUIDE":
            num = lambda v: None if v == "-" else int(v)  # noqa: E731
            reg["guides"].append((f[1], f[2], int(f[3]), f[4], f[5], num(f[6]), num(f[7])))
        elif f[0] == "PACK":
            reg["packs"].append((f[1], f[2], [g for g in f[3].split(",") if g] if len(f) > 3 else []))
        elif f[0] == "FINDING":
            reg["findings"].append(tuple(f[1:6]))
    return reg


def audited_guides(root=ROOT):
    """{guide id: (file, steps)} as tools/audit_guides.py reads them (its own file list)."""
    import audit_guides
    import verify
    import verify_packs
    out = {}
    routes, alone = audit_guides.audited_files()
    for path in routes:
        for g in verify.load_guides(path):
            out[g["id"]] = (str(path.relative_to(root)), len(g["steps"]))
    for path in alone:
        guides, _ = verify_packs.load([path])
        for g in guides:
            out[g["id"]] = (str(path.relative_to(root)), len(g["steps"]))
    return out


def compare(reg, audited):
    """Problems: [(kind, where, text)]."""
    problems = []
    for path, (ok, msg) in sorted(reg["files"].items()):
        if not ok:
            problems.append(("load", path, msg or "doesn't load"))
    seen = {}
    for path, gid, steps, *_ in reg["guides"]:
        if gid in seen:
            problems.append(("dupe", gid, f"registered by {seen[gid]} and {path}"))
            continue
        seen[gid] = path
        if gid not in audited:
            problems.append(("unaudited", gid, f"{path}: registers {steps} steps the audit never reads"))
        elif audited[gid][1] != steps:
            problems.append(("steps", gid, f"{path}: the game registers {steps} steps, the audit reads {audited[gid][1]}"))
    for gid, (path, _) in sorted(audited.items()):
        if gid not in seen:
            problems.append(("unloaded", gid, f"{path}: the audit reads it, but it doesn't register in the game"))
    for path, pid, ids in reg["packs"]:
        for gid in ids:
            if gid not in seen:
                problems.append(("pack", pid, f"{path} lists {gid}, which doesn't register"))
    for path, gid, steps, _, _, errors, _ in reg["guides"]:
        if errors:
            problems.append(("engine", gid, f"{path}: {errors} errors by the engine's guide rules"))
    return problems


def review_found(path=ROOT / "docs" / "GUIDE_REVIEW.md"):
    """{guide id: what the step-by-step audit found} from docs/GUIDE_REVIEW.md."""
    out = {}
    if not pathlib.Path(path).exists():
        return out
    for line in pathlib.Path(path).read_text().splitlines():
        m = re.match(r"\| ([a-z0-9_]+) \| [^|]+ \| \d+ \| ([^|]+) \|$", line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def addon_of(path):
    parts = pathlib.PurePath(path).parts
    if parts[0] == "packs":
        return parts[1]
    return parts[0] if len(parts) > 1 else "AetherGuide_Campaign"


def report(reg, problems, found, engine_used):
    guides = reg["guides"]
    by = collections.OrderedDict()
    for path, gid, steps, *_ in guides:
        a = by.setdefault(addon_of(path), [0, 0])
        a[0] += 1
        a[1] += steps
    lines = ["# Library audit", "",
             "Written by `tools/library_audit.py`. Every Lua file the game loads from the campaign was run against a",
             "stand-in AetherGuide (tools/library_audit.lua) and every guide that registered is listed, with its steps",
             "as registered. \"Audit\" is what the step-by-step audit found (docs/GUIDE_REVIEW.md, tools/audit_guides.py).",
             "\"Engine\" is the engine's own guide rules (GuideFormat.lua): errors / warnings" +
             ("." if engine_used else "; run with --engine to fill it in."), "",
             f"{len(reg['files'])} files loaded, {sum(1 for ok, _ in reg['files'].values() if not ok)} with an error. "
             f"{len(guides)} guides, {sum(g[2] for g in guides)} steps. {len(reg['packs'])} packs.", "",
             "| Add-on | Guides | Steps |", "| --- | ---: | ---: |"]
    for a, (n, s) in by.items():
        lines.append(f"| {a} | {n} | {s} |")
    lines += ["", f"## Problems ({len(problems)})", ""]
    lines += [f"- **{k}** {w}: {t}" for k, w, t in problems] or ["None: every guide that registers is audited, with the same steps."]
    lines += ["", "## Guides", "", "| Guide | File | Steps | Engine | Audit |", "| --- | --- | ---: | --- | --- |"]
    for path, gid, steps, _, _, errors, warnings in guides:
        eng = "-" if errors is None else f"{errors} / {warnings}"
        lines.append(f"| {gid} | {path} | {steps} | {eng} | {found.get(gid, 'not in the review')} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", help="engine repo, for its guide rules")
    ap.add_argument("--out", default=str(ROOT / "docs" / "LIBRARY_AUDIT.md"))
    ap.add_argument("--check", action="store_true", help="don't write; exit 1 on a problem")
    args = ap.parse_args()
    reg = run_registration(ROOT, args.engine)
    problems = compare(reg, audited_guides(ROOT))
    if not args.check:
        pathlib.Path(args.out).write_text(report(reg, problems, review_found(), bool(args.engine)))
    print(f"{len(reg['guides'])} guides, {sum(g[2] for g in reg['guides'])} steps; {len(problems)} problems")
    for k, w, t in problems:
        print(f"  {k} {w}: {t}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
