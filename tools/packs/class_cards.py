"""Class cards for the Dungeons and classes pack (packs/AetherGuide_DungeonsAndClasses), 4.5.

    python3 tools/packs/class_cards.py --questiedb ../QuestieDB --att ../AllTheThings

Writes, next to the class guides (dungeons_classes.py calls write() too):

  ClassCards.lua   AetherGuide:RegisterPackData("classCards", ...): per class, the
                   spells the cards name (spell ID of rank 1 and trainer level), a
                   rotation card for levels 1-19 and one per spec for 20-39 and 40-60,
                   and ready macros. The engine (ClassCards.lua) shows the card for
                   your spec and level (/ag rotation) and the macros in an edit box to
                   copy (/ag macros); it marks spells you haven't learned yet.
  ClassTrial.lua   "<Class>: the first 20 levels" per class and faction: what the
                   class does, each training level with what's new (a TRAIN step at the
                   class trainer in your race's home zone, waiting for the level), the
                   first talent, the rotation card, the macros and the class quests to 20.

The words are ours (class_cards_words.py). Checked here, so a wrong name stops the
build: every spell ID is in the client's SkillLineAbility table under that class
(AllTheThings' copy of Forever 1.60.1's tables), every talent is in the class's
talent tree at that tier, a talent on a spec's card is in that spec's leveling build
by the card's top level, and every macro is plain 1.12 syntax under 255 characters.
"""
import argparse
import csv
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(HERE))
import packlib as pl  # noqa: E402
import questdata as qd  # noqa: E402
import class_cards_words as W  # noqa: E402
from dungeons_classes_classes import CLASSES as ABILITY_NOTES  # noqa: E402
from talent_builds import BUILDS, TREES  # noqa: E402

PACK_ID = "dungeons_classes"
ADDON = "AetherGuide_DungeonsAndClasses"
OUT = pl.ROOT / "packs" / ADDON
FILES = ["ClassCards.lua", "ClassTrial.lua"]
CLASS_ORDER = ["WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID"]
CLASS_MASK = {"WARRIOR": 1, "PALADIN": 2, "HUNTER": 4, "ROGUE": 8, "PRIEST": 16, "SHAMAN": 64, "MAGE": 128,
              "WARLOCK": 256, "DRUID": 1024}
WAGO = pathlib.Path(".contrib") / ".db" / "forever" / ".config" / ".wago"
FACTIONS = ("Alliance", "Horde")
# Where each race starts (QuestieDB area IDs): Elwynn, Dun Morogh, Teldrassil, Durotar, Mulgore, Tirisfal.
HOME = {"Alliance": {"Human": 12, "Dwarf": 1, "Gnome": 1, "NightElf": 141},
        "Horde": {"Orc": 14, "Troll": 14, "Tauren": 215, "Scourge": 85}}
TRIAL_TOP = 20


def who(cls):
    return qd.CLASS_NAMES[cls]


# --------------------------------------------------------------------------- checks
def skill_line_spells(att_root):
    """{spell id: set of class masks} from the client's SkillLineAbility table."""
    path = sorted((pathlib.Path(att_root) / WAGO).glob("SkillLineAbility.[0-9]*.csv"))[-1]
    out = {}
    with path.open(encoding="utf-8", errors="replace") as fh:
        for row in csv.DictReader(fh):
            out.setdefault(int(row["Spell"]), set()).add(int(row["ClassMask"] or 0))
    return out


def spell_names_in(cls, text):
    """Spell names of the class in text (whole words, longest first, case as written)."""
    names = sorted(W.SPELLS[cls], key=len, reverse=True)
    found, taken = [], []
    for n in names:
        for m in re.finditer(r"(?<![\w'])" + re.escape(n) + r"(?![\w'])", text):
            if any(a < m.end() and m.start() < b for a, b in taken):
                continue
            taken.append((m.start(), m.end()))
            if n not in found:
                found.append(n)
    return sorted(found, key=lambda n: text.find(n))


def first_pick(build):
    """{talent: level first taken} for a leveling build."""
    out = {}
    for i, p in enumerate(build["picks"]):
        out.setdefault(p.split(": ", 1)[1], 10 + i)
    return out


def check(att_root):
    """Stops the build on a spell, talent or macro that doesn't hold up. Returns the report lines."""
    problems = []
    table = skill_line_spells(att_root) if att_root else None
    for cls in CLASS_ORDER:
        tal = {t[0]: t for tree in TREES[cls].values() for t in tree}
        for name, (sid, lv, talent) in W.SPELLS[cls].items():
            if table is not None:
                masks = table.get(sid)
                if not masks:
                    problems.append(f"{cls} {name}: spell {sid} isn't in SkillLineAbility")
                elif not any(m == 0 or m & CLASS_MASK[cls] for m in masks):
                    problems.append(f"{cls} {name}: spell {sid} isn't a {who(cls)} spell")
            if talent:
                if name not in tal:
                    problems.append(f"{cls} {name}: not in the talent trees")
                elif 10 + 5 * (tal[name][1] - 1) != lv:
                    problems.append(f"{cls} {name}: talent tier {tal[name][1]} is level {10 + 5 * (tal[name][1] - 1)}, not {lv}")
            elif name in tal:
                problems.append(f"{cls} {name}: a talent, but not marked as one")
        builds = {b["id"]: b for b in BUILDS[cls]}
        rot = W.ROTATIONS[cls]
        if set(rot) - {None} != set(builds):
            problems.append(f"{cls}: rotation specs {sorted(k for k in rot if k)} aren't the builds {sorted(builds)}")
        for spec, bands in rot.items():
            cards = [(W.EARLY, bands)] if spec is None else list(zip(W.BANDS, bands))
            for (lo, hi), lines in cards:
                picks = first_pick(builds[spec]) if spec else {}
                names = spell_names_in(cls, " ".join(lines))
                if not names:
                    problems.append(f"{cls} {spec} {lo}-{hi}: names no spell")
                for n in names:
                    sid, lv, talent = W.SPELLS[cls][n]
                    if lv > hi:
                        problems.append(f"{cls} {spec} {lo}-{hi}: {n} is learned at {lv}")
                    if talent and (not spec or picks.get(n, 99) > hi):
                        problems.append(f"{cls} {spec} {lo}-{hi}: talent {n} isn't in the build by {hi}")
        for name, body, _ in W.MACROS[cls] + W.MACROS_ALL:
            problems += [f"{cls} macro {name}: {p}" for p in macro_problems(cls, name, body)]
    if problems:
        raise SystemExit("Class cards don't hold up:\n  " + "\n  ".join(problems))
    return [f"  class cards: {sum(len(W.SPELLS[c]) for c in CLASS_ORDER)} spells checked"
            + (" against SkillLineAbility" if table is not None else " (no --att: spell IDs not checked)")]


def macro_problems(cls, name, body):
    out = []
    if len(name) > W.MACRO_MAX_NAME:
        out.append(f"name longer than {W.MACRO_MAX_NAME}")
    if len(body) > W.MACRO_MAX_CHARS:
        out.append(f"{len(body)} characters")
    for line in body.split("\n"):
        cmd, _, arg = line.partition(" ")
        if cmd not in W.MACRO_COMMANDS:
            out.append(f"{cmd!r} isn't a 1.12 command we use")
        if any(c in line for c in "[];#"):
            out.append(f"{line!r}: conditions and sequences aren't 1.12")
        if cmd == "/cast" and arg not in W.SPELLS[cls]:
            out.append(f"{arg!r} isn't a {who(cls)} spell we know")
    return out


# --------------------------------------------------------------------------- ClassCards.lua
def lua(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua(x) for x in v) + " }"
    if isinstance(v, dict):
        parts = []
        for k, x in v.items():
            if x is None:
                continue
            key = k if isinstance(k, str) and re.match(r"^[A-Za-z_]\w*$", k) else f"[{lua(k)}]"
            parts.append(f"{key} = {lua(x)}")
        return "{ " + ", ".join(parts) + " }"
    raise TypeError(v)


def cards_data():
    data = {}
    for cls in CLASS_ORDER:
        names = {b["id"]: b["name"] for b in BUILDS[cls]}
        rot = []
        for spec, bands in W.ROTATIONS[cls].items():
            cards = [(W.EARLY, bands)] if spec is None else list(zip(W.BANDS, bands))
            for (lo, hi), lines in cards:
                rot.append(dict(spec=spec, specName=names.get(spec), lo=lo, hi=hi, lines=list(lines),
                                spells=spell_names_in(cls, " ".join(lines))))
        macros = [dict(name=n, body=b, what=w, spells=spell_names_in(cls, b)) for n, b, w in W.MACROS[cls]]
        spells = {n: [sid, lv] + ([1] if talent else []) for n, (sid, lv, talent) in sorted(W.SPELLS[cls].items())}
        data[cls] = dict(spells=spells, rotations=rot, macros=macros)
    data["ALL"] = dict(macros=[dict(name=n, body=b, what=w) for n, b, w in W.MACROS_ALL])
    return data


def cards_lua():
    data = cards_data()
    lines = [f"-- {ADDON}/ClassCards.lua",
             "-- Rotation cards (per spec and level range) and ready macros, per class (4.5).",
             "-- Generated by tools/packs/class_cards.py from class_cards_words.py (our words); spell IDs",
             "-- checked against the client's SkillLineAbility table. Edit the generator, not this file.",
             "if not AetherGuide or not AetherGuide.RegisterPackData then return end",
             "-- spells[name] = { spell ID of rank 1, trainer level, 1 when it's a talent }",
             "AetherGuide:RegisterPackData(\"classCards\", {"]
    for cls, d in data.items():
        lines.append(f"    {cls} = {{")
        if "spells" in d:
            lines.append("        spells = {")
            for n, v in d["spells"].items():
                lines.append(f"            [{lua(n)}] = {lua(v)},")
            lines.append("        },")
            lines.append("        rotations = {")
            for r in d["rotations"]:
                lines.append(f"            {lua(r)},")
            lines.append("        },")
        lines.append("        macros = {")
        for m in d["macros"]:
            lines.append(f"            {lua(m)},")
        lines.append("        },")
        lines.append("    },")
    lines.append("})")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- ClassTrial.lua
def load_class_guides(out):
    """{(class, faction): guide} from the Class_<Class>.lua files already written."""
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute("guides = {}; AetherGuide = { API_VERSION = 1 }; function AetherGuide:RegisterGuide(g) table.insert(guides, g) end")
    for cls in CLASS_ORDER:
        p = out / f"Class_{who(cls)}.lua"
        if p.exists():
            rt.execute(p.read_text(encoding="utf-8"))

    def py(v):
        if hasattr(v, "items"):
            d = {k: py(x) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}  # Lua's key order varies by run
            if d and all(isinstance(k, int) for k in d):
                return [d[i] for i in sorted(d)]
            return d
        return v
    return {(g["class"], g["faction"]): g for g in py(rt.globals().guides)}


def home_trainers(db, cls, faction):
    """{race: (npc id, (area, x, y))}: the class trainer nearest the inn in the race's home zone."""
    want = who(cls) + " Trainer"
    out = {}
    for race, area in HOME[faction].items():
        inns = [pt for nid, n in db.npcs.items() if (n.get("npcFlags") or 0) & qd.NPC_INNKEEPER
                and db.friendly("npc", nid, faction) for pt in qd.area_dict(n.get("spawns")).get(area, [])]
        best = None
        for nid, n in sorted(db.npcs.items()):
            if n.get("subName") != want or not (n.get("npcFlags") or 0) & qd.NPC_TRAINER:
                continue
            if not db.friendly("npc", nid, faction):
                continue
            for x, y in qd.area_dict(n.get("spawns")).get(area, []):
                d = min(((x - a) ** 2 + (y - b) ** 2 for a, b in inns), default=0)
                if best is None or d < best[0]:
                    best = (d, nid, (area, x, y))
        if best:
            out[race] = best[1:]
    return out


def trial_guide(db, cls, faction, class_guide, report):
    trainers = home_trainers(db, cls, faction)
    if not trainers:
        report.append(f"  trial {cls} {faction}: no class trainer in a home zone, left out")
        return None
    by_spot = {}
    for race, (nid, pt) in trainers.items():
        by_spot.setdefault((nid, pt), []).append(race)

    def at(pt, **kw):
        s = {"zoneMapId": db.area_to_map[pt[0]], "x": round(pt[1], 1), "y": round(pt[2], 1), "class": cls}
        s.update({k: v for k, v in kw.items() if v is not None})
        return s

    steps = []
    first_spot = next(iter(by_spot))
    early = next(r for r in cards_data()[cls]["rotations"] if r["spec"] is None)
    steps.append(dict(action="CHECKLIST", optional=True, **at(first_spot[1]),
                      note=f"{who(cls)} trial, levels 1-{TRIAL_TOP}. {W.TRIAL_INTRO[cls]}"))
    # Forever's Skyborne start on Zephra's Isle, whose trainers aren't in QuestieDB yet.
    steps.append(dict(action="CHECKLIST", optional=True, race=["Skyborne"], **at(first_spot[1]),
                      note=W.TRIAL_SKYBORNE.format(cls=who(cls))))
    by_level = {}
    for name, (sid, lv, talent) in W.SPELLS[cls].items():
        if not talent and 2 <= lv <= TRIAL_TOP:
            by_level.setdefault(lv, []).append(name)
    for lv in sorted(by_level):
        if lv == 4:
            steps.append(dict(action="CHECKLIST", optional=True, minLevel=4, **at(first_spot[1]),
                              note=W.TRIAL_ROTATION.format(lines=" ".join(early["lines"]))))
        if lv == 10:
            b = next(b for b in BUILDS[cls] if b.get("default")) if any(b.get("default") for b in BUILDS[cls]) \
                else BUILDS[cls][0]
            pick = b["picks"][0].split(": ", 1)[1]
            steps.append(dict(action="CHECKLIST", optional=True, minLevel=10, **at(first_spot[1]),
                              note=W.TRIAL_TALENTS.format(spec=b["name"], pick=pick)))
        quest = W.QUEST_LEARNED.get(cls, set())
        new = sorted((n for n in by_level[lv] if n not in quest), key=lambda n: W.SPELLS[cls][n][0])
        from_quest = sorted(n for n in by_level[lv] if n in quest)
        why = ABILITY_NOTES[cls]["abilities"].get(lv)
        if why and why.rstrip(".") in by_level[lv]:
            why = None      # the note only names the spell again
        if why and "quest" in why:
            from_quest = []     # the ability note already says it comes from a quest
        extra = (" " + W.TRIAL_FROM_QUEST.format(names=" and ".join(from_quest)) if from_quest else "") + \
            (f" {why}" if why else "")
        for (nid, pt), races in by_spot.items():
            if not new:
                steps.append(dict(action="CHECKLIST", optional=True, minLevel=lv, race=sorted(races), **at(pt),
                                  note=f"Level {lv}:" + extra))
                continue
            steps.append(dict(action="TRAIN", minLevel=lv, race=sorted(races),
                              **at(pt), note=f"Level {lv}: train {', '.join(new)} from {db.name('npc', nid)} "
                                              f"(or any {who(cls)} trainer)." + extra))
    macros = [m for m in W.MACROS[cls] if all(W.SPELLS[cls][n][1] <= TRIAL_TOP and not W.SPELLS[cls][n][2]
                                              for n in spell_names_in(cls, m[1]))]
    if macros:
        lv = max(W.SPELLS[cls][n][1] for m in macros for n in spell_names_in(cls, m[1]))
        steps.append(dict(action="CHECKLIST", optional=True, minLevel=lv, **at(first_spot[1]),
                          note=W.TRIAL_MACROS.format(names=", ".join(m[0] for m in macros))))
    if class_guide:
        quests = []
        for s in class_guide["steps"]:
            q = db.quest(s.get("questId")) if s.get("action") == "ACCEPT" and s.get("questId") else None
            if q and (q["requiredLevel"] or 1) <= TRIAL_TOP and q["name"] not in quests:
                quests.append(q["name"])
        if quests:
            steps.append(dict(action="CHECKLIST", optional=True, minLevel=10, **at(first_spot[1]),
                              note=W.TRIAL_QUESTS.format(guide=class_guide["title"], names=", ".join(quests))))
    steps.append(dict(action="CHECKLIST", optional=True, minLevel=TRIAL_TOP, **at(first_spot[1]), note=W.TRIAL_END))
    # Waiting steps in level order; at a level, the notes before the training.
    steps = [steps[0]] + sorted(steps[1:], key=lambda s: (s.get("minLevel") or 0, s["action"] == "TRAIN"))
    gid = f"pack_dc_trial_{cls.lower()}_{faction.lower()}"
    guide = {"id": gid, "title": f"{who(cls)}: the first {TRIAL_TOP} levels", "category": "Class guides",
             "faction": faction, "minLevel": 1, "maxLevel": TRIAL_TOP, "pack": PACK_ID, "kind": "class_extra",
             "class": cls, "protected": True}
    report.append(f"  trial {cls} {faction}: {len(steps)} steps, trainers for {', '.join(sorted(trainers))}")
    return guide, steps


def trial_lua(guide, steps):
    lines = ["AetherGuide:RegisterGuide({"]
    for k in ("id", "title", "category", "faction", "minLevel", "maxLevel", "pack", "kind", "class", "protected"):
        lines.append(f"    {k} = {lua(guide[k])},")
    lines.append("    steps = {")
    order = ["action", "zoneMapId", "x", "y", "class", "race", "optional", "minLevel", "note"]
    for s in steps:
        assert not set(s) - set(order), set(s) - set(order)
        pl.check_coords([s])
        lines.append("        { " + ", ".join(f"{k} = {lua(s[k])}" for k in order if s.get(k) is not None) + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)


# --------------------------------------------------------------------------- write
def write(db, out_dir, report, att_root):
    """Writes ClassCards.lua and ClassTrial.lua; returns (guide ids, file names)."""
    out_dir = pathlib.Path(out_dir)
    report.append("Class cards and trial:")
    report += check(att_root)
    (out_dir / "ClassCards.lua").write_text(cards_lua(), encoding="utf-8")
    guides = load_class_guides(out_dir)
    chunks, ids = [], []
    for cls in CLASS_ORDER:
        for faction in FACTIONS:
            r = trial_guide(db, cls, faction, guides.get((cls, faction)), report)
            if r:
                ids.append(r[0]["id"])
                chunks.append(trial_lua(*r))
    (out_dir / "ClassTrial.lua").write_text(
        f"-- {ADDON}/ClassTrial.lua\n-- Class trial: each class's first {TRIAL_TOP} levels (4.5).\n"
        "-- Generated by tools/packs/class_cards.py: trainers from QuestieDB, words in class_cards_words.py.\n"
        "-- Edit the generator, not this file.\n"
        "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n" + "\n\n".join(chunks) + "\n",
        encoding="utf-8")
    report.append(f"  {len(ids)} trial guides")
    return ids, list(FILES)


def sync_pack(out_dir, ids, files):
    """Standalone run: put the trial guides and both files into Pack.lua and the TOC."""
    pack = out_dir / "Pack.lua"
    text = pack.read_text()
    text = "".join(l for l in text.splitlines(True) if not re.search(r'"pack_dc_trial_[a-z_]+"', l))
    at = text.index("        },\n    })")
    text = text[:at] + "".join(f'            "{i}",\n' for i in ids) + text[at:]
    pack.write_text(text)
    toc = out_dir / f"{ADDON}.toc"
    t = [l for l in toc.read_text().splitlines() if l.strip() not in files]
    i = t.index("Pack.lua")
    toc.write_text("\n".join(t[:i] + files + t[i:]) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att", required=True, help="AllTheThings checkout (read as text), for the spell check")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    report = []
    ids, files = write(db, args.out, report, args.att)
    sync_pack(pathlib.Path(args.out), ids, files)
    print("\n".join(report))


if __name__ == "__main__":
    main()
