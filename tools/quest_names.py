"""Quest names for every quest a route or pack points at, shipped with the free add-on.

The game only knows a quest's name once it has seen it (it's in your log, or
the server has sent it), so a step for a quest you haven't picked up yet, or
one of Forever's own quests, could show as "Quest #94214". The engine asks the
game first (that name is in your language), then this table (English), then
falls back to the number.

Each quest's level and the level needed to take it go in the same file
(RegisterQuestLevels), for grey quests, prerequisites and difficulty.

Names come from QuestieDB, and for Forever's own quests (new zones, new
dungeons, writs, crates, library missions) from tools/data/*.json. Every
questId in the campaign, the packs and the engine's starter routes must have
one; --check fails if any is missing or the engine's file is out of date.

    python3 tools/quest_names.py --questiedb ../Questie --engine ../Fantasy-Glass-AetherGuide
    python3 tools/quest_names.py --questiedb ../Questie --engine ../Fantasy-Glass-AetherGuide --check
"""
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import questdata as qd  # noqa: E402

DATA = ["new_zones", "forever_extras", "new_dungeons", "att_world"]
FOLDER = "AetherGuide_QuestNames"
TOC = """## Interface: 16001
## Title: AetherGuide - Quest names
## Notes: Quest names for AetherGuide's steps; loaded only when needed.
## Version: @project-version@
## Dependencies: AetherGuide
## LoadOnDemand: 1
## X-AetherGuide-Data: 1

QuestNames.lua
"""


def forever_names():
    names = {}

    def walk(o):
        if isinstance(o, dict):
            qid = o.get("id", o.get("questId"))
            if qid is not None and isinstance(o.get("name"), str):
                try:
                    names.setdefault(int(qid), o["name"])
                except (TypeError, ValueError):
                    pass
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for f in DATA:
        walk(json.loads((ROOT / "tools" / "data" / f"{f}.json").read_text(encoding="utf-8")))
    return names


def quest_ids(engine):
    roots = [p for p in ROOT.iterdir() if p.is_dir() and p.name.startswith("AetherGuide_")]
    roots += [ROOT / "packs", ROOT]
    if engine:
        roots.append(engine / "AetherGuide_Starter")
    ids = set()
    seen = set()
    for r in roots:
        files = r.glob("*.lua") if r == ROOT else r.rglob("*.lua")
        for p in files:
            if p in seen:
                continue
            seen.add(p)
            ids.update(int(m) for m in re.findall(r"questId = (\d+)", p.read_text(encoding="utf-8", errors="ignore")))
    ids.discard(0)
    return ids


def lua_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


def build(db, engine):
    extra = forever_names()
    names, missing = {}, []
    for qid in sorted(quest_ids(engine)):
        name = (db.quest(qid) or {}).get("name") or extra.get(qid)
        if name:
            names[qid] = name.strip()
        else:
            missing.append(qid)
    lines = ["-- Quest names (English) for AetherGuide's steps. Built by the campaign repo's",
             "-- tools/quest_names.py from QuestieDB and Forever's own quest data; don't edit.",
             "AetherGuide:RegisterQuestNames({"]
    lines += [f"    [{qid}] = {lua_str(name)}," for qid, name in names.items()]
    lines.append("})")
    # 5.0: each quest's level and the level needed to take it (QuestieDB), so the
    # engine knows them before you pick the quest up.
    levels = []
    for qid in names:
        q = db.quest(qid) or {}
        lvl, req = q.get("questLevel"), q.get("requiredLevel")
        lvl = int(lvl) if isinstance(lvl, (int, float)) and lvl > 0 else None
        req = int(req) if isinstance(req, (int, float)) and req > 0 else None
        if lvl or req:
            levels.append(f"    [{qid}] = {{{lvl if lvl else 'nil'}, {req if req else 'nil'}}},")
    lines.append("-- Quest level and the level needed to take it (QuestieDB).")
    lines.append("AetherGuide:RegisterQuestLevels({")
    lines += levels
    lines.append("})")
    return "\n".join(lines) + "\n", missing, len(names)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--engine", required=True, help="the engine repo (Fantasy-Glass-AetherGuide)")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    engine = pathlib.Path(args.engine)
    text, missing, count = build(qd.DB(args.questiedb), engine)
    out = engine / FOLDER
    if missing:
        print(f"no name for {len(missing)} quests: {missing[:20]}")
    if args.check:
        stale = not (out / "QuestNames.lua").exists() or (out / "QuestNames.lua").read_text(encoding="utf-8") != text
        if stale:
            print(f"STALE: run tools/quest_names.py to update {out / 'QuestNames.lua'}")
        sys.exit(1 if missing or stale else 0)
    out.mkdir(exist_ok=True)
    (out / f"{FOLDER}.toc").write_text(TOC, encoding="utf-8")
    (out / "QuestNames.lua").write_text(text, encoding="utf-8")
    print(f"{count} quest names -> {out}")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
