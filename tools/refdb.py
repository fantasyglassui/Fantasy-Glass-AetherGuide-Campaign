"""Look after the reference records the generators read, and say where each fact came from (8.0, 8148).

The generators read quests from two imports, tools/data/att_world.json and
tools/data/new_zones.json (AllTheThings), with the fixes in
tools/data/corrections.json applied (QuestieDB-confirmed giver positions and
level requirements). This tool shows one record as each of those has it, and
keeps a third layer: tools/data/reference_overrides.json, field-by-field fixes
that each say where they come from, who made them and when. Every change is
also written to tools/data/reference_log.json, which only grows, so the repo
keeps who changed what, when and why.

tools/corrections.py applies the overrides whenever a tool loads the imports,
so every route and pack built from them gets the fix. Like a correction, an
override must come from a source you can name (QuestieDB, the game, a report
you checked), never from memory.

Usage:
  python3 tools/refdb.py show quest ID [--questiedb Q]
  python3 tools/refdb.py set quest ID FIELD VALUE --source "where it comes from" [--by NAME]
  python3 tools/refdb.py unset quest ID FIELD --source "why it goes" [--by NAME]
  python3 tools/refdb.py log [quest ID]
  python3 tools/refdb.py check          (tests/check.sh runs this)
  python3 tools/refdb.py pending        corrections in force that nobody has approved yet
  python3 tools/refdb.py approve KEY --reviewer NAME --evidence "what was checked, where"

Approval log (9.0, 9118): every accepted correction (a giver position or
level requirement in corrections.json, an override here) needs an approval in
tools/data/approvals.json: who reviewed it, the evidence they checked and
when. Nothing approves itself: approve needs a named reviewer and evidence
every time, the reviewer can't be the person who made the override, and an
override whose value changes needs a new approval. check fails on any
correction without one (those accepted before the log existed are listed in
approvals.json as such).

VALUE is JSON when it reads as JSON (12, true, null, [1, 2]); otherwise text.
"""
import argparse
import datetime
import getpass
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
DATA = HERE / "data"
OVERRIDES = DATA / "reference_overrides.json"
LOG = DATA / "reference_log.json"
APPROVALS = DATA / "approvals.json"
CORRECTIONS = DATA / "corrections.json"
ABOUT_APPROVALS = ("Who approved each accepted correction (corrections.json giver positions and level requirements, "
                   "reference_overrides.json fields), on what evidence and when. Written by tools/refdb.py approve; "
                   "tools/refdb.py check fails on a correction in force without an approval. accepted_before_log: "
                   "corrections that were already in force when this log began (9.0), reviewed as tools/README.md "
                   "and corrections.json describe (positions against QuestieDB, levels against the forever-xp export).")
NOT_REVIEWERS = {"auto", "automatic", "bot", "ci", "github-actions", "system", "tool"}

ABOUT_OVERRIDES = ("Field-by-field fixes to the quest records in att_world.json and new_zones.json, each with where it "
                   "comes from, who made it and when. tools/corrections.py applies them whenever a tool loads the "
                   "imports. Change them with tools/refdb.py, which also writes reference_log.json. See tools/README.md, "
                   "'Reference records'.")
ABOUT_LOG = ("Every change tools/refdb.py made to reference_overrides.json, oldest first. Only ever added to: "
             "who changed what, when and why.")


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _ints(v):
    return isinstance(v, list) and all(_int(x) and x > 0 for x in v)


# The quest fields an override may change, and what a value must be.
FIELDS = {
    "name": (lambda v: isinstance(v, str) and v.strip() != "", "text"),
    "giverName": (lambda v: isinstance(v, str) and v.strip() != "", "text"),
    "minLevel": (lambda v: v is None or (_int(v) and 1 <= v <= 60), "a level 1-60 or null"),
    "faction": (lambda v: v in (None, "Alliance", "Horde"), "Alliance, Horde or null (both)"),
    "repeatable": (lambda v: isinstance(v, bool), "true or false"),
    "breadcrumb": (lambda v: isinstance(v, bool), "true or false"),
    "pre": (_ints, "a list of quest ids"),
    "preNeeded": (lambda v: v is None or (_int(v) and v >= 0), "a number or null"),
}
KINDS = {"quest": "quests"}


class RefError(Exception):
    pass


def today():
    return datetime.date.today().isoformat()


def load_overrides(path=None):
    path = pathlib.Path(path or OVERRIDES)
    if not path.exists():
        return {"about": ABOUT_OVERRIDES, "quests": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def load_log(path=None):
    path = pathlib.Path(path or LOG)
    if not path.exists():
        return {"about": ABOUT_LOG, "log": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path, data):
    pathlib.Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=False) + "\n", encoding="utf-8")


def apply(quest, overrides=None):
    """Put the overrides for one quest record (a dict with "id") on it, in place.
    Returns the fields that changed."""
    ov = (overrides if overrides is not None else load_overrides()).get("quests", {}).get(str(quest.get("id")), {})
    changed = []
    for field, o in ov.items():
        if field in FIELDS and quest.get(field) != o["value"]:
            quest[field] = o["value"]
            changed.append(field)
    return changed


# ---------------------------------------------------------------------------
# Reading the layers
# ---------------------------------------------------------------------------
def raw_records(qid):
    """{source file: record} for one quest in the raw imports (no fixes)."""
    out = {}
    aw = DATA / "att_world.json"
    if aw.exists():
        q = json.loads(aw.read_text())["quests"].get(str(qid))
        if q:
            out["att_world.json"] = q
    nz = DATA / "new_zones.json"
    if nz.exists():
        for zone, z in json.loads(nz.read_text())["zones"].items():
            for q in z["quests"]:
                if q.get("id") == qid:
                    out[f"new_zones.json ({zone})"] = q
    return out


def corrections_for(qid):
    """Lines about the corrections.json fixes for one quest."""
    path = DATA / "corrections.json"
    if not path.exists():
        return []
    c = json.loads(path.read_text())
    out = []
    for g in c.get("giver_positions", []):
        if g["quest"] == qid:
            out.append(f"giver position: NPC {g['npc']} at {g['x']}, {g['y']} on map {g['map']} "
                       f"(was {g.get('was')}); source: {g.get('source', '?')}")
    lvl = c.get("min_levels", {}).get("quests", {}).get(str(qid))
    if lvl is not None:
        out.append(f"level requirement {lvl} (applied to QuestieDB's record); source: {c['min_levels'].get('about', '?')}")
    return out


def show(kind, qid, questiedb=None, out=print):
    if kind not in KINDS:
        raise RefError(f"kind is one of: {', '.join(KINDS)}")
    raws = raw_records(qid)
    ov = load_overrides().get("quests", {}).get(str(qid), {})
    if not raws and not ov and not questiedb and not corrections_for(qid):
        raise RefError(f"quest {qid} isn't in the imports or the overrides")
    out(f"Quest {qid}")
    final, where = {}, {}
    for src, rec in raws.items():
        out(f"  {src}:")
        for k in sorted(rec):
            if k in ("id",):
                continue
            out(f"    {k}: {json.dumps(rec[k], ensure_ascii=False)}")
            if k not in final:
                final[k], where[k] = rec[k], src
    corr = corrections_for(qid)
    if corr:
        out("  corrections.json:")
        for line in corr:
            out(f"    {line}")
    if ov:
        out("  reference_overrides.json:")
        for field, o in sorted(ov.items()):
            out(f"    {field}: {json.dumps(o['value'], ensure_ascii=False)} (source: {o['source']}; by {o['by']}, {o['at']})")
            final[field], where[field] = o["value"], "reference_overrides.json"
    if questiedb:
        import questdata
        q = questdata.load(questiedb).quest(qid)
        out("  QuestieDB:" if q else "  QuestieDB: no such quest")
        for k in sorted(q or {}):
            v = q[k]
            if isinstance(v, (str, int, float, bool)) or v is None:
                out(f"    {k}: {json.dumps(v, ensure_ascii=False)}")
    if final:
        out("  Fields an override can change (value now, from):")
        for k in sorted(final):
            if k in FIELDS or where[k] == "reference_overrides.json":
                out(f"    {k}: {json.dumps(final[k], ensure_ascii=False)}  [{where[k]}]")
    return final, where


# ---------------------------------------------------------------------------
# Changing the overrides
# ---------------------------------------------------------------------------
def parse_value(text):
    try:
        return json.loads(text)
    except ValueError:
        return text


def change(kind, qid, field, value=None, *, source, by, unset=False, when=None, overrides_path=None, log_path=None,
           known=None):
    """Set (or unset) one field of one record, and log it. Returns the log entry."""
    if kind not in KINDS:
        raise RefError(f"kind is one of: {', '.join(KINDS)}")
    if not _int(qid) or qid <= 0:
        raise RefError("the id is a positive number")
    if field not in FIELDS:
        raise RefError(f"{field} can't be overridden; these can: {', '.join(sorted(FIELDS))}")
    if not isinstance(source, str) or len(source.strip()) < 12:
        raise RefError("say where it comes from (--source), in a few words at least")
    if not by or not str(by).strip():
        raise RefError("say who makes the change (--by)")
    ok, need = FIELDS[field]
    if not unset and not ok(value):
        raise RefError(f"{field} must be {need}")
    data = load_overrides(overrides_path)
    data.setdefault("about", ABOUT_OVERRIDES)
    quests = data.setdefault("quests", {})
    rec = quests.get(str(qid), {})
    was = rec.get(field, {}).get("value") if field in rec else None
    if unset:
        if field not in rec:
            raise RefError(f"quest {qid} has no override for {field}")
        del rec[field]
    else:
        if not (qid in known if known is not None else raw_records(qid)):
            raise RefError(f"quest {qid} isn't in the imports: an override can only change a record they have")
        if field in rec and rec[field]["value"] == value:
            raise RefError(f"quest {qid} already has {field} = {json.dumps(value)}")
        rec[field] = {"value": value, "source": source.strip(), "by": str(by).strip(), "at": when or today()}
    if rec:
        quests[str(qid)] = rec
    else:
        quests.pop(str(qid), None)
    data["quests"] = {k: quests[k] for k in sorted(quests, key=int)}
    entry = {"at": when or today(), "by": str(by).strip(), "action": "unset" if unset else "set", "kind": kind,
             "id": qid, "field": field, "value": None if unset else value, "was": was, "source": source.strip()}
    log = load_log(log_path)
    log.setdefault("about", ABOUT_LOG)
    log.setdefault("log", []).append(entry)
    _write(overrides_path or OVERRIDES, data)
    _write(log_path or LOG, log)
    return entry


# ---------------------------------------------------------------------------
# check
# ---------------------------------------------------------------------------
def check(overrides_path=None, log_path=None, known=None):
    """Problems with the overrides and the log: bad fields or values, no
    source, records the imports don't have, and overrides the log doesn't
    explain (the last log entry for each field must be the value in force)."""
    problems = []
    data = load_overrides(overrides_path)
    log = load_log(log_path).get("log", [])
    if known is None:
        known = set()
        aw = DATA / "att_world.json"
        if aw.exists():
            known |= {int(k) for k in json.loads(aw.read_text())["quests"]}
        nz = DATA / "new_zones.json"
        if nz.exists():
            known |= {q["id"] for z in json.loads(nz.read_text())["zones"].values() for q in z["quests"]}
    last = {}
    for i, e in enumerate(log, 1):
        for k in ("at", "by", "action", "kind", "id", "field", "source"):
            if not e.get(k) and e.get(k) != 0:
                problems.append(f"reference_log.json entry {i}: no {k}")
        last[(e.get("kind"), e.get("id"), e.get("field"))] = e
    for qid, rec in data.get("quests", {}).items():
        if not qid.isdigit():
            problems.append(f"quest {qid!r}: the id isn't a number")
            continue
        if int(qid) not in known:
            problems.append(f"quest {qid}: not in the imports, so the override changes nothing")
        for field, o in rec.items():
            where = f"quest {qid} {field}"
            if field not in FIELDS:
                problems.append(f"{where}: this field can't be overridden")
                continue
            if not isinstance(o, dict) or "value" not in o:
                problems.append(f"{where}: no value")
                continue
            ok, need = FIELDS[field]
            if not ok(o["value"]):
                problems.append(f"{where}: must be {need}")
            for k in ("source", "by", "at"):
                if not isinstance(o.get(k), str) or not o[k].strip():
                    problems.append(f"{where}: no {k}")
            e = last.get(("quest", int(qid), field))
            if not e or e["action"] != "set" or e.get("value") != o["value"]:
                problems.append(f"{where}: the log doesn't record this value (change it with tools/refdb.py)")
    for (kind, qid, field), e in last.items():
        if e.get("action") == "set" and field not in data.get("quests", {}).get(str(qid), {}):
            problems.append(f"quest {qid} {field}: the log sets it but reference_overrides.json doesn't have it")
    return problems


# ---------------------------------------------------------------------------
# approvals (9118)
# ---------------------------------------------------------------------------
def accepted_changes(corrections_path=None, overrides_path=None):
    """{ key: { what, by } }: every correction in force. A key names the value,
    so a changed value is a new change to approve."""
    out = {}
    cp = pathlib.Path(corrections_path or CORRECTIONS)
    if cp.exists():
        c = json.loads(cp.read_text(encoding="utf-8"))
        for g in c.get("giver_positions", []):
            out[f"giver:{g['quest']}:{g['npc']}:{g['map']}:{g['x']},{g['y']}"] = {
                "what": f"quest {g['quest']} ({g.get('questName', '?')}): giver {g.get('npcName', g['npc'])} at "
                        f"{g['x']}, {g['y']} on map {g['map']}", "by": None}
        for q, lvl in sorted(c.get("min_levels", {}).get("quests", {}).items(), key=lambda kv: int(kv[0])):
            out[f"level:{q}:{lvl}"] = {"what": f"quest {q}: needs level {lvl}", "by": None}
    for qid, rec in load_overrides(overrides_path).get("quests", {}).items():
        for field, o in rec.items():
            if isinstance(o, dict) and "value" in o:
                out[f"override:quest:{qid}:{field}:{json.dumps(o['value'], sort_keys=True)}"] = {
                    "what": f"quest {qid} {field} = {json.dumps(o['value'], ensure_ascii=False)} ({o.get('source', '')})",
                    "by": o.get("by")}
    return out


def load_approvals(path=None):
    p = pathlib.Path(path or APPROVALS)
    if not p.exists():
        return {"about": ABOUT_APPROVALS, "approvals": [], "accepted_before_log": []}
    return json.loads(p.read_text(encoding="utf-8"))


def approve(key, *, reviewer, evidence, when=None, approvals_path=None, corrections_path=None, overrides_path=None):
    """Record one reviewer's approval of one correction in force. Returns the entry."""
    changes = accepted_changes(corrections_path, overrides_path)
    if key not in changes:
        raise RefError(f"{key} isn't a correction in force (tools/refdb.py pending lists them)")
    reviewer = (reviewer or "").strip()
    if not reviewer or reviewer.lower() in NOT_REVIEWERS:
        raise RefError("an approval needs the name of the person who reviewed it (--reviewer)")
    if changes[key]["by"] and changes[key]["by"].strip().lower() == reviewer.lower():
        raise RefError(f"{reviewer} made this change; someone else reviews it")
    if not isinstance(evidence, str) or len(evidence.strip()) < 12:
        raise RefError("say what was checked and where (--evidence), in a few words at least")
    data = load_approvals(approvals_path)
    data.setdefault("about", ABOUT_APPROVALS)
    if any(a.get("key") == key for a in data.get("approvals", [])):
        raise RefError(f"{key} is already approved")
    entry = {"key": key, "what": changes[key]["what"], "reviewer": reviewer, "evidence": evidence.strip(),
             "at": when or today(), "decision": "approved"}
    data.setdefault("approvals", []).append(entry)
    _write(approvals_path or APPROVALS, data)
    return entry


def pending(approvals_path=None, corrections_path=None, overrides_path=None):
    """[(key, what)] corrections in force with no approval."""
    data = load_approvals(approvals_path)
    done = {a.get("key") for a in data.get("approvals", []) if a.get("decision") == "approved"}
    done |= set(data.get("accepted_before_log", []))
    return [(k, v["what"]) for k, v in accepted_changes(corrections_path, overrides_path).items() if k not in done]


def check_approvals(approvals_path=None, corrections_path=None, overrides_path=None):
    problems = []
    data = load_approvals(approvals_path)
    changes = accepted_changes(corrections_path, overrides_path)
    for i, a in enumerate(data.get("approvals", []), 1):
        for k in ("key", "reviewer", "evidence", "at"):
            if not isinstance(a.get(k), str) or not a[k].strip():
                problems.append(f"approvals.json entry {i}: no {k}")
        if a.get("decision") != "approved":
            problems.append(f"approvals.json entry {i}: decision must be 'approved'")
        if str(a.get("reviewer", "")).strip().lower() in NOT_REVIEWERS:
            problems.append(f"approvals.json entry {i}: approved by {a.get('reviewer')}, not a person")
        ch = changes.get(a.get("key"))
        if ch and ch["by"] and str(ch["by"]).strip().lower() == str(a.get("reviewer", "")).strip().lower():
            problems.append(f"approvals.json entry {i}: {a.get('reviewer')} approved their own change")
    for key, what in pending(approvals_path, corrections_path, overrides_path):
        problems.append(f"not approved: {what} (tools/refdb.py approve {key} --reviewer NAME --evidence ...)")
    return problems


def print_log(kind=None, qid=None):
    n = 0
    for e in load_log().get("log", []):
        if kind and (e.get("kind") != kind or e.get("id") != qid):
            continue
        n += 1
        what = f"set {e['field']} = {json.dumps(e['value'], ensure_ascii=False)}" if e["action"] == "set" else f"removed {e['field']}"
        print(f"{e['at']}  {e['by']}: {e['kind']} {e['id']} {what} (was {json.dumps(e['was'], ensure_ascii=False)}); {e['source']}")
    if not n:
        print("No changes recorded." if not kind else f"No changes recorded for {kind} {qid}.")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tools/refdb.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("show")
    p.add_argument("kind")
    p.add_argument("id", type=int)
    p.add_argument("--questiedb")
    for name in ("set", "unset"):
        p = sub.add_parser(name)
        p.add_argument("kind")
        p.add_argument("id", type=int)
        p.add_argument("field")
        if name == "set":
            p.add_argument("value")
        p.add_argument("--source", required=True)
        p.add_argument("--by")
    p = sub.add_parser("log")
    p.add_argument("kind", nargs="?")
    p.add_argument("id", nargs="?", type=int)
    sub.add_parser("check")
    sub.add_parser("pending")
    p = sub.add_parser("approve")
    p.add_argument("key")
    p.add_argument("--reviewer", required=True)
    p.add_argument("--evidence", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "show":
            show(a.kind, a.id, a.questiedb)
        elif a.cmd in ("set", "unset"):
            by = a.by or getpass.getuser()
            e = change(a.kind, a.id, a.field, parse_value(a.value) if a.cmd == "set" else None,
                       source=a.source, by=by, unset=a.cmd == "unset")
            print(f"{'Set' if e['action'] == 'set' else 'Removed'} {a.kind} {a.id} {a.field}; logged in tools/data/reference_log.json. "
                  "Regenerate the routes and packs that use it (tools/README.md, 'Regenerate everything').")
        elif a.cmd == "log":
            print_log(a.kind, a.id)
        elif a.cmd == "pending":
            left = pending()
            for k, what in left:
                print(f"{k}  {what}")
            print(f"{len(left)} corrections waiting for approval.")
        elif a.cmd == "approve":
            e = approve(a.key, reviewer=a.reviewer, evidence=a.evidence)
            print(f"Approved by {e['reviewer']}: {e['what']}; recorded in tools/data/approvals.json.")
        elif a.cmd == "check":
            problems = check() + check_approvals()
            for p in problems:
                print(f"REFERENCE: {p}")
            if problems:
                return 1
            n = sum(len(r) for r in load_overrides().get("quests", {}).values())
            print(f"Reference overrides: {n} fields, every one logged and sourced.")
    except RefError as err:
        print(f"refdb: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
