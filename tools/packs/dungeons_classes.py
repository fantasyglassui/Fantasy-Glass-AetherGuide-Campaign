"""Generate the dungeons and classes pack (packs/AetherGuide_DungeonsAndClasses).

Usage:
    python3 tools/packs/dungeons_classes.py --questiedb PATH/TO/QuestieDB \
        --starter PATH/TO/AetherGuide_Starter [--att-world tools/data/att_world.json]

Writes:
  Dungeons.lua          one walkthrough guide (guide.kind = "walkthrough") per classic dungeon
  Dungeons_Forever.lua  short walkthroughs for Forever's new dungeons (from AllTheThings' data,
                        only when --att-world points at the import from tools/att_world.py)
  Class_<Class>.lua     one class guide per class and faction: every class quest chain (with the
                        abilities that matter on the first quest of their level) and the leveling
                        talent builds (talent_builds.py) the talent window marks
  Pack.lua              AetherGuide:RegisterPack for the guides above

Facts (quest IDs, NPC IDs, coordinates, instance and map IDs) come from QuestieDB's
Forever data (and AllTheThings' for the new dungeons). Positions inside dungeons
aren't in the data, so steps inside a dungeon carry only its instance map ID.
The words (boss order, tips, ability notes, talent builds) are our own, in
dungeons_classes_dungeons.py, dungeons_classes_classes.py and talent_builds.py.
"""
import argparse
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(HERE))
import build_route as br  # noqa: E402
import corrections  # noqa: E402
import layout  # noqa: E402
import questdata as qd  # noqa: E402
import verify as campaign_verify  # noqa: E402
from dungeons_classes_classes import CLASSES  # noqa: E402
from dungeons_classes_dungeons import DUNGEONS  # noqa: E402
import dungeons_classes_dungeon_extras as dungeon_extras  # noqa: E402
import dungeon_routes  # noqa: E402
from talent_builds import BUILDS, validate  # noqa: E402

SPEC_LINE = ("Pick your spec on your talent window (N) or with /ag spec. "
             "The next talent to take is marked there.")

NO_QUESTS_LINE = "No class quests for your race in this guide yet."
REWARDS = None   # class_quest_rewards.Rewards, set in main() when --att is given

PACK_ID = "dungeons_classes"
PACK_TITLE = "Dungeons and classes pack"
PACK_VERSION = "1.3.0"
ADDON = "AetherGuide_DungeonsAndClasses"
OUT = ROOT / "packs" / ADDON

CITIES = {"Alliance": [1519, 1537, 1657], "Horde": [1637, 1497, 1638]}
# Raids and the level-60 raid and set-upgrade quests aren't part of a leveling pack.
RAID_AREAS = {2717, 2677, 2159, 1977, 3429, 3428, 3456, 19, 1377}
FACTIONS = ("Alliance", "Horde")
RACES = {"Alliance": ["Human", "Dwarf", "NightElf", "Gnome"], "Horde": ["Orc", "Scourge", "Tauren", "Troll"]}
ATT_RACES = {"HUMAN": "Human", "DWARF": "Dwarf", "NIGHTELF": "NightElf", "GNOME": "Gnome", "ORC": "Orc",
             "UNDEAD": "Scourge", "TAUREN": "Tauren", "TROLL": "Troll"}
CAMPAIGN_FILES = {f: layout.route_path(f"{f}_Campaign_12_60.lua") for f in ("Alliance", "Horde")}


def ordinal(n):
    return {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh",
            8: "eighth", 9: "ninth", 10: "tenth"}.get(n, f"number {n}")


# --------------------------------------------------------------------------- Lua output
def lua_key(k):
    """A table key: bare when it's a Lua name, else ["..."]."""
    if isinstance(k, str) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k):
        return k
    return "[" + lua_val(k) + "]"


def lua_val(v, indent="    "):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua_val(x, indent) for x in v) + " }"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{lua_key(k)} = {lua_val(x, indent)}" for k, x in v.items() if x is not None) + " }"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


STEP_ORDER = ["action", "questId", "objective", "objectiveType", "objectiveSlot", "zoneMapId", "x", "y", "level",
              "radius", "class", "race", "faction", "optional", "gameWaypoint", "item", "dungeon", "minLevel", "pre",
              "preNeed", "excl", "routeGuide", "bossIndex", "stepId", "wing", "warn", "note"]
GUIDE_ORDER = ["id", "title", "category", "faction", "minLevel", "maxLevel", "pack", "kind", "class", "dungeon",
               "instanceId", "encounterRoster", "mapIds", "entrance", "protected", "advice"]


TALENT_WHY = json.loads((pathlib.Path(__file__).resolve().parent.parent / "data" / "talent_why.json").read_text(encoding="utf-8"))


CLASS_ADVICE = json.loads((pathlib.Path(__file__).resolve().parent.parent / "data" / "class_advice.json")
                          .read_text(encoding="utf-8"))
ADVICE_KINDS = ("skip", "group", "play")


def class_advice(cls):
    """guide.advice (5.0 #91, #92): { all = { {kind, text}, ... }, <build id> = {...} } from
    tools/data/class_advice.json. Stops when a line names a talent its spec's build doesn't
    take (or, for every spec, any talent), or a kind or spec isn't known."""
    from talent_builds import TREES
    raw = CLASS_ADVICE.get(cls) or {}
    builds = {b["id"]: b for b in BUILDS[cls]}
    talents = {t for tree in TREES[cls].values() for t in _talent_names(tree)}
    out, problems = {}, []
    for spec, lines in raw.items():
        if spec != "all" and spec not in builds:
            problems.append(f"{cls}: no build {spec!r}")
            continue
        taken = set() if spec == "all" else {p.split(": ", 1)[1] for p in builds[spec]["picks"]}
        for ln in lines:
            if ln.get("kind") not in ADVICE_KINDS or not ln.get("text"):
                problems.append(f"{cls} {spec}: bad line {ln}")
            for t in talents:
                if re.search(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z])", ln.get("text", "")) and t not in taken:
                    problems.append(f"{cls} {spec}: names {t}, which {'not every spec takes' if spec == 'all' else 'the build doesn' + chr(39) + 't take'}")
        out[spec] = [dict(kind=ln["kind"], text=ln["text"]) for ln in lines]
    missing = [b for b in builds if b not in out]
    if missing or "all" not in out:
        problems.append(f"{cls}: no advice for {', '.join((['all'] if 'all' not in out else []) + missing)}")
    if problems:
        raise SystemExit("class_advice.json:\n  " + "\n  ".join(problems))
    return out


def _talent_names(tree):
    """Talent names in one of talent_builds.TREES' trees (a dict or list of talents)."""
    items = tree.items() if isinstance(tree, dict) else enumerate(tree)
    out = []
    for k, v in items:
        if isinstance(v, dict) and v.get("name"):
            out.append(v["name"])
        elif isinstance(k, str):
            out.append(k)
        elif isinstance(v, (list, tuple)) and v and isinstance(v[0], str):
            out.append(v[0])
    return out


def builds_with_why(cls):
    """The class's builds, each with why = { [pick] = "why it's taken" } for its talents (5.0 #95)."""
    why = TALENT_WHY.get(cls, {})
    out = []
    for b in BUILDS[cls]:
        b = dict(b)
        lines = {p: why[p] for p in dict.fromkeys(b.get("picks") or []) if p in why}
        if lines:
            b["why"] = lines
        out.append(b)
    return out


def guide_lua(guide, steps, extra=()):
    lines = ["AetherGuide:RegisterGuide({"]
    for k in GUIDE_ORDER:
        if guide.get(k) is not None:
            lines.append(f"    {k} = {lua_val(guide[k])},")
    for k in extra:                       # lists of records, one per line
        if guide.get(k):
            lines.append(f"    {k} = {{")
            for rec in guide[k]:
                lines.append(f"        {lua_val(rec)},")
            lines.append("    },")
    lines.append("    steps = {")
    for s in steps:
        unknown = set(s) - set(STEP_ORDER)
        assert not unknown, unknown
        parts = [f"{k} = {lua_val(s[k])}" for k in STEP_ORDER if s.get(k) is not None]
        lines.append("        { " + ", ".join(parts) + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)


def file_header(name, what):
    return (f"-- {ADDON}/{name}\n"
            f"-- {what}\n"
            "-- Generated by tools/packs/dungeons_classes.py. Edit the generator, not this file.\n"
            "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n")


PACK_TEXT_LOCALES = ("deDE", "frFR", "esES", "esMX", "ptBR", "ruRU", "koKR", "zhCN", "zhTW")


def write_pack_text(out, report):
    """Translations.lua: class tips and talent reasons in the nine other
    languages, from tools/data/pack_text_i18n.json ([[english, {locale: text}]])."""
    src = pathlib.Path(__file__).resolve().parent.parent / "data" / "pack_text_i18n.json"
    if not src.exists():
        return []
    rows = json.loads(src.read_text(encoding="utf-8"))
    by = {code: {} for code in PACK_TEXT_LOCALES}
    for english, tr in rows:
        for code in PACK_TEXT_LOCALES:
            if tr.get(code):
                by[code][english] = tr[code]
    lines = ["if not AetherGuide.RegisterPackText then return end",
             "local code = AetherGuide.LOCALE or (GetLocale and GetLocale()) or \"enUS\"",
             "local T = {}"]
    for code in PACK_TEXT_LOCALES:
        lines.append(f"if code == {lua_val(code)} or AetherGuide.keepAllLocales then T[{lua_val(code)}] = {{")
        for english in sorted(by[code]):
            lines.append(f"    [{lua_val(english)}] = {lua_val(by[code][english])},")
        lines.append("} end")
    lines.append("AetherGuide:RegisterPackText(T)")
    (out / "Translations.lua").write_text(
        file_header("Translations.lua", "Class tips and talent reasons in the other languages.")
        + "\n".join(lines) + "\n", encoding="utf-8")
    report.append(f"pack text translations: {len(rows)} lines x {len(PACK_TEXT_LOCALES)} languages")
    return ["Translations.lua"]


# --------------------------------------------------------------------------- shared helpers
def excluded_chains(db):
    """Quests in the level-60 set upgrade chain (and everything after it)."""
    out = {qid for qid, q in db.quests.items() if q["name"] in br.NOT_LEVELING}
    follow = {}
    for qid, q in db.quests.items():
        for p in (q["preQuestSingle"] or []) + (q["preQuestGroup"] or []):
            follow.setdefault(p, []).append(qid)
    stack = list(out)
    while stack:
        for n in follow.get(stack.pop(), []):
            if n not in out:
                out.add(n)
                stack.append(n)
    return out


_PRE_OF_SOMETHING = {}


def leveling_quest(db, qid, skip):
    q = db.quest(qid)
    if qid in skip or q["requiredSkill"] or q["requiredSpecialization"] or q["requiredRanks"]:
        return False
    if id(db) not in _PRE_OF_SOMETHING:
        _PRE_OF_SOMETHING[id(db)] = {p for x in db.quests.values()
                                     for p in (x["preQuestSingle"] or []) + (x["preQuestGroup"] or [])}
    # Repeatable quests are left out, except ones a chain needs (the data marks a few
    # chain openings, such as the paladin's Tome of Divinity, as repeatable).
    if (q["specialFlags"] or 0) & 1 and qid not in _PRE_OF_SOMETHING[id(db)]:
        return False
    if (q["zoneOrSort"] or 0) in br.HOLIDAY_SORTS | br.EVENT_SORTS | RAID_AREAS:
        return False
    return True


def other_side_giver(db, qid, faction):
    """True when every NPC that offers the quest is friendly to the other side only (and
    nothing else offers it), in QuestieDB: Horns of Nez'ra (Arantir, Alliance) has no race
    limit, so faction_ok alone let it into the Horde rogue guide (9.0 line 04)."""
    if db.quest(qid)["requiredRaces"]:
        return False      # the races it allows already say who can take it
    starts = db.starters(qid)
    other = "H" if faction == "Alliance" else "A"
    return bool(starts) and all(k == "npc" and ((db.npcs.get(e) or {}).get("friendlyToFaction") or "") == other
                                for k, e in starts)


def class_names(mask):
    return [n for b, n in qd.CLASS_BITS.items() if (mask or 0) & b]


def add_requirements(db, faction, steps):
    """pre/preNeed/excl/minLevel on pickups, as the campaign routes do."""
    for s in steps:
        if s.get("action") != "ACCEPT" or not s.get("questId") or not db.quest(s["questId"]):
            continue
        q = db.quest(s["questId"])
        ok = (lambda p: db.quest(p) and (faction is None or db.faction_ok(p, faction)))
        group = [p for p in (q["preQuestGroup"] or []) if ok(p)]
        single = [p for p in (q["preQuestSingle"] or []) if ok(p)]
        if group:
            s["pre"], s["preNeed"] = group, len(group)
        elif single:
            s["pre"], s["preNeed"] = single, 1
        excl = [e for e in (q["exclusiveTo"] or []) if ok(e)]
        if excl:
            s["excl"] = excl
        if (q["requiredLevel"] or 0) > 1:
            s["minLevel"] = q["requiredLevel"]


# --------------------------------------------------------------------------- dungeons
# QuestieDB's zone constants that aren't the dungeon's name (its table has [531] = AHN_QIRAJ).
INSTANCE_CONSTS = {"Temple of Ahn'Qiraj": "AHN_QIRAJ"}


def order_after_prerequisites(db, entries):
    """Walkthrough entries [(position, order, step)] with each pickup placed after the
    hand-ins inside of the quests it needs (QuestieDB: every preQuestGroup quest; the
    preQuestSingle quests only when all of them are handed in inside, since one done
    before the dungeon is enough), and that quest's later steps no earlier than it.
    Chains (3981 > 3982 > 4001) settle in a few rounds. Pure on the data."""
    entries = list(entries)
    for _ in range(len(entries)):
        turnin = {e[2]["questId"]: (e[0], e[1]) for e in entries if e[2].get("action") == "TURNIN"}
        moved = False
        for k, (pos, order, step) in enumerate(entries):
            if step.get("action") != "ACCEPT":
                continue
            q = db.quest(step["questId"]) or {}
            need = [p for p in (q.get("preQuestGroup") or []) if p in turnin]
            single = q.get("preQuestSingle") or []
            if single and all(p in turnin for p in single):
                need.append(min(single, key=lambda p: turnin[p]))
            if not need:
                continue
            at = max(turnin[p] for p in need)
            want = (at[0], at[1] + 0.1)
            if (pos, order) >= want:
                continue
            moved = True
            qid = step["questId"]
            for j, (p2, o2, s2) in enumerate(entries):
                if s2.get("questId") != qid or j == k:
                    continue
                if (p2, o2) < want:
                    rank = {"COMPLETE": 0.2, "TURNIN": 0.3}.get(s2.get("action"), 0.15)
                    entries[j] = (want[0], at[1] + rank, s2)
            entries[k] = (want[0], want[1], step)
        if not moved:
            break
    return entries


def instance_ids(db, qdb_root):
    """{dungeon area: instance ID} from QuestieDB's instanceIdToAreaId table (matched by name)."""
    text = (pathlib.Path(qdb_root) / "support/Forever/Zones/instanceIdToAreaId.lua").read_text()
    pairs = re.findall(r"\[(\d+)\]\s*=\s*ZoneDB\.zoneIDs\.(\w+)", text)
    out = {}
    for area, (name, _, _, _) in db.dungeons.items():
        keys = {re.sub(r"[^A-Z0-9]+", "_", name.upper().replace("'", "")).strip("_"),
                re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")}
        keys |= {INSTANCE_CONSTS[name]} if name in INSTANCE_CONSTS else set()
        for iid, const in pairs:
            if const in keys:
                out[area] = int(iid)
                break
    return out


def norm_name(s):
    s = re.sub(r"^\d+(\.\d+)* - ", "", s.lower())
    return re.sub(r"[^a-z0-9]+", "", re.sub(r"^the ", "", s))


def att_encounters(att_root):
    """{dungeon (normalised name): {boss (normalised name): encounter ID}} from
    AllTheThings' Forever dungeon files (read as text: `e(1519, {	-- Lucifron`).
    The encounter ID lets the engine match a boss on non-English clients."""
    out = {}
    if not att_root:
        return out
    folder = pathlib.Path(att_root) / ".contrib" / ".db" / "forever" / "dungeons & raids"
    for f in sorted(folder.glob("*.lua")):
        found = {}
        for m in re.finditer(r"\be\((\d+),\s*\{\s*--\s*([^\n]+)", f.read_text(errors="replace")):
            found.setdefault(norm_name(m.group(2).strip()), int(m.group(1)))
        if found:
            out[norm_name(f.stem)] = found
    return out


class Dungeons:
    def __init__(self, db, qdb_root, report, encounters=None, fixes=None, floors=None):
        self.db, self.report = db, report
        self.encounters = encounters or {}
        self.fixes = fixes or {}
        self.floors = floors or {}
        self.skip = excluded_chains(db)
        self.iids = instance_ids(db, qdb_root)
        self.world_maps = {m for a, m in db.area_to_map.items() if a not in db.dungeon_area}
        self.planners = {f: br.Planner(db, f, areas=[], visits=[(0, 99)], level_range=(1, 60),
                                       extra_areas=set(db.area_to_map)) for f in FACTIONS}

    def areas(self, area):
        return {a for a, d in self.db.dungeon_area.items() if d == area}

    def inside(self, kind, eid, areas):
        return bool(self.db.spawn_areas(kind, eid) & areas)

    def mostly_inside(self, sources, areas):
        """An objective is done inside when at least half of what gives it is found inside.
        Things that drop all over the world (cloth, ore veins) don't count."""
        anywhere = [(k, e) for k, e in sources if self.db.spawn_areas(k, e)]
        inside = [(k, e) for k, e in anywhere if self.inside(k, e, areas)]
        return bool(inside) and len(inside) * 2 >= len(anywhere)

    def only_inside(self, kind, eid, areas):
        sa = self.db.spawn_areas(kind, eid)
        return bool(sa) and sa <= areas

    def bosses(self, area, areas, names):
        """[(name, where, npcId or None)] in our order; IDs from the NPCs spawned in the dungeon."""
        by_name = {}
        for nid, n in self.db.npcs.items():
            if self.db.spawn_areas("npc", nid) & areas:
                by_name.setdefault(n["name"], nid)
        anywhere = {}
        for nid, n in self.db.npcs.items():
            anywhere.setdefault(n["name"], []).append(nid)
        out = []
        for name, where in names:
            nid = by_name.get(name)
            if nid is None and len(anywhere.get(name, [])) == 1:
                nid = anywhere[name][0]      # summoned or event bosses have no spawn in the data
            if nid is None:
                self.report.append(f"  {self.db.dungeons[area][0]}: no NPC ID for {name} in the data (name only)")
            out.append((name, where, nid))
        return out

    def level_range(self, areas):
        lo, hi = [], []
        for nid, n in self.db.npcs.items():
            if not (self.db.spawn_areas("npc", nid) & areas) or n.get("friendlyToFaction"):
                continue
            if (n.get("maxLevel") or 0) <= 1:
                continue
            lo.append(n.get("minLevel") or n["maxLevel"])
            hi.append(n["maxLevel"])
        return (min(lo), max(hi)) if lo else (None, None)

    def objective_sources(self, qid):
        """[(label kind, label text, objective type, slot, [(kind, id)])] for each objective."""
        q = self.db.quest(qid)
        objs = q["objectives"] or []
        objs = qd._seq(objs, 6) if objs else [None] * 6
        out = []

        def own(entry):
            return entry[1] if isinstance(entry, list) and len(entry) > 1 and isinstance(entry[1], str) else None
        for slot, e in enumerate(objs[0] or [], 1):
            cid = e[0] if isinstance(e, list) else e
            t = own(e)
            out.append(("do" if t else "kill", t or self.db.name("npc", cid), "monster", slot, [("npc", cid)]))
        for slot, e in enumerate(objs[1] or [], 1):
            oid = e[0] if isinstance(e, list) else e
            t = own(e)
            out.append(("do" if t else "use", t or self.db.name("object", oid), "object", slot, [("object", oid)]))
        for slot, e in enumerate(objs[2] or [], 1):
            iid = e[0] if isinstance(e, list) else e
            item = self.db.items.get(iid) or {}
            src = [("npc", n) for n in (item.get("npcDrops") or [])] + \
                  [("object", o) for o in (item.get("objectDrops") or [])]
            out.append(("collect", item.get("name") or f"item {iid}", "item", slot, src))
        for e in objs[4] or []:
            ids = e[0] if isinstance(e, list) and isinstance(e[0], list) else []
            base = e[1] if isinstance(e, list) and len(e) > 1 else None
            out.append(("kill", self.db.name("npc", base) if base else "the targets", None, None,
                        [("npc", i) for i in ids]))
        return out

    def quest_filters(self, qid):
        """Step fields (faction, race, class) for this quest, or None if no faction can take it."""
        q = self.db.quest(qid)
        facs = [f for f in FACTIONS if self.db.faction_ok(qid, f)]
        if not facs:
            return None
        races = []
        for f in facs:
            r = self.planners[f].race_filter(qid)
            if r == []:
                return None
            races += r if r is not None else RACES[f]
        out = {}
        if len(facs) == 1:
            out["faction"] = facs[0]
        everyone = sum((RACES[f] for f in facs), [])
        if set(races) != set(everyone):
            out["race"] = sorted(set(races), key=races.index)
        cls = class_names(q["requiredClasses"])
        if cls:
            out["class"] = cls[0] if len(cls) == 1 else cls
        return out

    def build(self, area):
        db = self.db
        name, alts, parent, locs = db.dungeons[area]
        notes = DUNGEONS[area]
        areas = self.areas(area)
        map_ids = sorted({db.area_to_map[a] for a in areas if db.area_to_map.get(a)} - self.world_maps,
                         key=lambda m: (m != db.area_to_map.get(area), m))
        inst_map = map_ids[0] if map_ids else None
        if not inst_map:
            self.report.append(f"  {name}: no instance map ID in the data, skipped")
            return None
        boss_list = self.bosses(area, areas, notes["bosses"])
        gid = "pack_dc_dungeon_" + re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        fix = self.fixes.get(gid)
        if fix:
            # The checked roster (encounters.json) is what the guide ends up with, so the
            # quest steps and the boss steps are placed against it.
            boss_list = [(b["name"], b.get("where") or "", b.get("npcId")) for b in fix["bosses"]]
        enc = self.encounters.get(norm_name(name), {})
        boss_idx = {nid: i for i, (_, _, nid) in enumerate(boss_list, 1) if nid}
        entr = [(z, x, y) for z, x, y in locs if db.area_to_map.get(z)]
        if not entr:
            self.report.append(f"  {name}: no entrance on a world map in the data, skipped")
            return None
        lo, hi = self.level_range(areas)

        def where(src):
            """(boss position or 0, text) for a list of sources: the first boss among them, or the
            creatures and objects inside that have it."""
            idx = sorted(boss_idx[e] for k, e in src if k == "npc" and e in boss_idx)
            if idx:
                b = boss_list[idx[0] - 1]
                return idx[0], f"{b[0]}, the {ordinal(idx[0])} boss, {b[1]}"
            inside = [(k, e) for k, e in src if self.inside(k, e, areas)]
            names = list(dict.fromkeys(db.name(k, e) for k, e in inside))[:3]
            return 0, " and ".join(names)

        entries = []      # (position, order, step)
        for qid in sorted(db.quests):
            q = db.quest(qid)
            if not leveling_quest(db, qid, self.skip):
                continue
            starts = [s for s in db.starters(qid) if s[0] != "item"]
            ends = db.enders(qid)
            objs = self.objective_sources(qid)
            inside_objs = [o for o in objs if self.mostly_inside(o[4], areas)]
            start_in = [s for s in starts if self.only_inside(*s, areas)]
            end_in = [e for e in ends if self.only_inside(*e, areas)]
            if not (inside_objs or start_in or end_in):
                continue
            if not db.starters(qid):
                continue      # nothing in the game offers it (an unused copy, such as 1318 beside 7703)
            filt = self.quest_filters(qid)
            if filt is None:
                continue
            base = dict(zoneMapId=inst_map, gameWaypoint=True, dungeon=name, **filt)
            qn = q["name"]
            last_pos = accept_pos = 0
            if start_in and len(start_in) == len(starts):
                pos, _ = where(start_in)
                giver = db.name(*start_in[0])
                entries.append((pos, 0, dict(action="ACCEPT", questId=qid, **base,
                                             note=f"Accept {qn} from {giver} inside {name}.")))
                last_pos = accept_pos = pos
            for kind, text, otype, slot, src in inside_objs:
                pos, txt = where(src)
                # A quest given inside is done after its pickup, even when the objective
                # itself has no boss to place it by (Unfinished Gordok Business).
                pos = max(pos, accept_pos)
                if kind == "kill":
                    what = f"kill {txt}" if pos else f"kill {text} inside"
                elif kind == "collect":
                    what = f"collect {text} from {txt}" if txt else f"collect {text} inside"
                elif kind == "use":
                    what = f"find {text} near {txt}" if pos else f"find {text} inside"
                else:
                    what = text[0].lower() + text[1:] + (f" (at {txt})" if pos else "")
                step = dict(action="COMPLETE", questId=qid, **base, note=f"{qn}: {what}.")
                # The step covers only what's done inside: a quest with other objectives
                # (found outside, or crafted) isn't ready for turn-in here.
                if len(objs) > 1 and otype:
                    step["objective"], step["objectiveType"], step["objectiveSlot"] = text, otype, slot
                tip = next((t for t in notes.get("boss_tips", {}).get(text, [])), None)
                if tip:
                    step["warn"] = tip
                entries.append((pos, 1, step))
                last_pos = max(last_pos, pos)
            if end_in and len(end_in) == len(ends):
                pos, _ = where(end_in)
                entries.append((max(pos, last_pos), 2, dict(action="TURNIN", questId=qid, **base,
                                                          note=f"Turn in {qn} to {db.name(*end_in[0])} inside {name}.")))
        # One step per boss in order, with the way there from the boss before it (5.0 #71, #72):
        # the path steps come before that boss's quest steps, the boss step after its
        # objectives and before anything handed in there.
        walk = boss_walk(self.floors.get(self.iids.get(area)) or [], [(b[0], b[1]) for b in boss_list], name, map_ids)
        for k, (path_steps, boss_step) in enumerate(walk, 1):
            for j, ps in enumerate(path_steps):
                entries.append((k, -1 + j / 100, ps))
            entries.append((k, 1.5, boss_step))
        # A pickup inside waits for the quests it needs (QuestieDB's preQuestGroup, all of
        # them; preQuestSingle, when every one of them is handed in inside) that are handed
        # in inside: it moves to just after that hand-in, and its objectives and hand-in
        # with it if they came earlier (9.0 line 04: Blackfathom Villainy was offered
        # before In Search of Thaelrid was handed in to the same NPC).
        entries = order_after_prerequisites(db, entries)
        # Steps of a quest stay in order: pickups before objectives before turn-ins.
        entries.sort(key=lambda e: (e[0], e[1]))
        steps = [e[2] for e in entries]
        # Quests picked up inside and handed in outside: say where, after the dungeon.
        handed = {s["questId"] for s in steps if s["action"] == "TURNIN"}
        for s in [s for s in steps if s["action"] == "ACCEPT" and s["questId"] not in handed]:
            qid = s["questId"]
            for kind, eid in db.enders(qid):
                pt = next(((a, x, y) for a, pts in (db.spawns(kind, eid) or {}).items()
                           if a not in areas and db.area_to_map.get(a) for x, y in pts if x is not None and x >= 0), None)
                if pt:
                    filt = {k: s[k] for k in ("class", "race", "faction", "minLevel", "pre", "preNeed", "excl") if k in s}
                    steps.append(dict(action="TURNIN", questId=qid, zoneMapId=db.area_to_map[pt[0]],
                                      x=round(pt[1], 1), y=round(pt[2], 1), **filt,
                                      note=f"After {name}: turn in {db.quest(qid)['name']} to {db.name(kind, eid)}."))
                    break
        order = " > ".join(b[0] for b in boss_list)
        z, x, y = entr[0]
        head = dict(action="TRAVEL", zoneMapId=db.area_to_map[z], x=round(x, 1), y=round(y, 1), radius=40,
                    dungeon=name, optional=True,
                    note=f"{name}: the entrance is here. Bosses in the usual order: {order}.",
                    warn=" ".join(notes["tips"]))
        add_requirements(db, None, steps)
        guide = dict(id=gid, title=f"{name} walkthrough", category="Dungeon walkthroughs", faction="Both",
                     minLevel=lo, maxLevel=hi, pack=PACK_ID, kind="walkthrough", dungeon=name,
                     instanceId=self.iids.get(area), mapIds=map_ids,
                     entrance=dict(zoneMapId=db.area_to_map[z], x=round(x, 1), y=round(y, 1)), protected=True,
                     bosses=[dict(name=n, npcId=i, encounterId=enc.get(norm_name(n)), where=w)
                             for n, w, i in boss_list],
                     tips=[dict(text=t) for t in notes["tips"]])
        self.report.append(f"  {name}: {len(boss_list)} bosses ({sum(1 for n, _, _ in boss_list if norm_name(n) in enc)} "
                           f"with an encounter ID), {len(steps)} quest steps, map {inst_map}, "
                           f"instance {self.iids.get(area)}")
        # The engine suggests a guide when you enter the zone of its first step, so the first
        # step is inside (on the instance map), not the entrance outside: entering the dungeon
        # suggests the walkthrough, and questing in the zone outside doesn't. A boss step with
        # no spot has no map, so the first step with one inside goes first.
        if steps and not steps[0].get("zoneMapId"):
            self.report.append(f"  {name}: first step has no map; boss spots missing at the start")
        return guide, (steps[:1] + [head] + steps[1:]) if steps else [head]


def wing_name(route, dungeon):
    """A floor data route's name without the dungeon's: "Dire Maul: North - Full clear" -> "North"."""
    short = re.sub(r"\s*-\s*(Full clear|Tribute run)$", "", route)
    for sep in (": ", " - "):
        if short.startswith(dungeon + sep):
            return short[len(dungeon + sep):]
    return short


def boss_walk(routes, bosses, dungeon, maps=()):
    """[(path steps, BOSS step)] per boss (name, where) in the walkthrough's order, from the
    floor data (dungeon_routes): the boss's spot as the step's position on its floor (only on
    real map floors), the floor it's on, and the way from the boss before it: a step where
    you leave each floor when the drawn paths show where (Blackrock Spire), else the floors
    named; a step at the bend of a long winding way on one floor; or the wing it's in.
    Optional bosses and rares on the floor data's list get optional steps. A boss the floor
    data doesn't name gets a plain step (no spot, no way): dungeon_coverage.py reports it.
    maps: the dungeon's map IDs in QuestieDB; a floor that isn't one of them gets no positions
    (its floor ID can't be checked as a map the game has)."""
    spots, graphs = dungeon_routes.plan(routes, [n for n, _ in bosses])
    # In a dungeon whose bosses are in several parts (Scarlet Monastery's wings), each step
    # names its part (wing), so the engine can pass the steps of parts you aren't in.
    wings = len({sp.route for sp in spots if sp is not None}) > 1

    def on_map(route, floor):
        return dungeon_routes.real_map(route, floor, maps)
    out = []
    for k, ((name, where), sp) in enumerate(zip(bosses, spots), 1):
        prev = spots[k - 2] if k > 1 else None
        text = f"Kill {name}" + (f", {where}" if where else "") + "."
        path, told = [], False
        if sp is not None:
            route = routes[sp.route]
            floor = route.floors[sp.floor]
            many = len(route.floors) > 1
            if k > 1 and prev is not None:
                lg = dungeon_routes.leg(routes, graphs, prev, sp)
                proute = routes[prev.route]
                if lg["kind"] == "wing" and wing_name(route.name, dungeon).lower() not in (where or "").lower():
                    text += f" {name} is in another part of {dungeon}: {wing_name(route.name, dungeon)}."
                elif lg["kind"] == "floors":
                    for fi, at, ti in lg["changes"]:
                        f_from, f_to = proute.floors[fi], proute.floors[ti]
                        if at and on_map(proute, f_from):
                            path.append(dict(action="TRAVEL", zoneMapId=f_from.id, x=round(at[0] / 10, 1),
                                             y=round(at[1] / 10, 1), optional=True, dungeon=dungeon,
                                             note=f"Go on from {f_from.name} to {f_to.name} here, "
                                                  f"on the way to {name}."))
                    names = [proute.floors[lg["changes"][0][0]].name] + [proute.floors[c[2]].name for c in lg["changes"]]
                    text += " The way there: " + ", then ".join(names) + "."
                    told = True
                elif lg["kind"] == "same floor" and lg["bend"] and on_map(route, floor):
                    bx, by = lg["bend"]
                    path.append(dict(action="TRAVEL", zoneMapId=floor.id, x=round(bx / 10, 1), y=round(by / 10, 1),
                                     optional=True, dungeon=dungeon,
                                     note=f"Walk through here on the way from {bosses[k - 2][0]} to {name}."))
            if many and not told:
                text += f" Floor: {floor.name}."
            step = dict(action="BOSS", bossIndex=k, stepId=f"boss:{k}", dungeon=dungeon, note=text)
            if wings:
                step["wing"] = wing_name(route.name, dungeon)
                for ps in path:
                    ps["wing"] = step["wing"]
            if on_map(route, floor):
                step.update(zoneMapId=floor.id, x=round(sp.x / 10, 1), y=round(sp.y / 10, 1))
            if sp.kind in ("optional", "rare"):
                step["optional"] = True
        else:
            step = dict(action="BOSS", bossIndex=k, stepId=f"boss:{k}", dungeon=dungeon, note=text)
        out.append((path, step))
    return out


def forever_dungeons(db, att, report):
    """Walkthroughs for Forever's new dungeons from AllTheThings' quest data."""
    def norm(s):
        return re.sub(r"[^a-z0-9]+", "", s.lower())
    files = {}
    for q in att["quests"].values():
        f = q.get("file") or ""
        if f.startswith("dungeons & raids/"):
            files.setdefault(norm(f.split("/", 1)[1].rsplit(".", 1)[0]), []).append(q)
    out = []
    for area, (name, _, parent, locs) in sorted(db.dungeons.items(), key=lambda x: x[1][0]):
        if area < 15000 or norm(name) not in files:
            continue
        entr = [(z, x, y) for z, x, y in locs if db.area_to_map.get(z)]
        if not entr:
            report.append(f"  {name}: entrance zone has no map ID in the data, skipped")
            continue
        z, x, y = entr[0]
        zmap = db.area_to_map[z]
        steps, levels = [], []
        for q in sorted(files[norm(name)], key=lambda q: (q.get("minLevel") or 0, q["id"])):
            if q.get("repeatable") or not any(o["npcs"] or o["items"] or o["objects"] for o in q["objectives"]):
                continue
            s = dict(action="COMPLETE", questId=q["id"], zoneMapId=zmap, gameWaypoint=True, dungeon=name,
                     note=f"{q['name']}: finish it inside {name} (your quest log lists what's needed).")
            if q.get("faction"):
                s["faction"] = q["faction"]
            if q.get("classes"):
                s["class"] = q["classes"][0] if len(q["classes"]) == 1 else q["classes"]
            if q.get("races"):
                r = [ATT_RACES[x] for x in q["races"] if x in ATT_RACES]
                if not r:
                    continue
                s["race"] = r
            steps.append(s)
            if q.get("minLevel"):
                levels.append(q["minLevel"])
        if not steps:
            continue
        head = dict(action="TRAVEL", zoneMapId=zmap, x=round(x, 1), y=round(y, 1), radius=40, dungeon=name,
                    optional=True, note=f"{name}: the entrance is here. This is one of Forever's new dungeons; "
                                        "our data doesn't have its boss order yet, so the steps below only list its quests.")
        gid = "pack_dc_dungeon_" + re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        guide = dict(id=gid, title=f"{name} walkthrough", category="Dungeon walkthroughs", faction="Both",
                     minLevel=min(levels) if levels else None, maxLevel=(max(levels) + 5) if levels else None,
                     pack=PACK_ID, kind="walkthrough", dungeon=name,
                     entrance=dict(zoneMapId=zmap, x=round(x, 1), y=round(y, 1)), protected=True)
        report.append(f"  {name} (Forever): {len(steps)} quest steps, entrance map {zmap}, no instance map in the data")
        out.append((guide, [head] + steps))
    return out


ENCOUNTERS = TOOLS / "data" / "dungeons" / "encounters.json"


def load_encounters():
    """Checked boss rosters: encounter IDs from the client's encounter records, with
    alternate IDs and the client's name where it differs from the creature's.
    Keyed by guide ID; extraGuides are walkthroughs written by hand."""
    if not ENCOUNTERS.exists():
        return {}, []
    data = json.loads(ENCOUNTERS.read_text(encoding="utf-8"))
    return data.get("guides", {}), data.get("extraGuides", [])


def apply_encounters(guide, steps, fixes):
    fix = fixes.get(guide["id"])
    if not fix:
        return
    guide["bosses"] = fix["bosses"]
    for k in ("instanceId", "encounterRoster"):
        if fix.get(k):
            guide[k] = fix[k]
    if fix.get("entranceNote") and steps and steps[0]["action"] == "TRAVEL":
        steps[0]["note"] = fix["entranceNote"]


# Floor diagrams and listed loot, bundled with the walkthroughs (see THIRD_PARTY_NOTICES.txt).
DUNGEON_DATA = ["DungeonFloorData.lua", "DungeonLootData.lua"]


# --------------------------------------------------------------------------- classes
def default_steps(g):
    """A campaign guide's steps on its default path: not the other route choices
    or the clan reputation sections, which not every player follows."""
    defaults = {c["options"][0]["id"] for c in g.get("choices") or [] if c["options"]}
    return [s for s in g["steps"] if not s.get("rep") and s.get("choice") in (None, *defaults)]


def route_steps(faction):
    """The campaign route (default path) as [(guide id, guide title, step, estimated level)]."""
    out = []
    for g in campaign_verify.load_guides(CAMPAIGN_FILES[faction]):
        steps = default_steps(g)
        n = len(steps)
        for i, s in enumerate(steps):
            lvl = g["minLevel"] + (g["maxLevel"] - g["minLevel"]) * i / max(1, n - 1)
            out.append((g["id"], g["title"], s, lvl))
    return out


def known_turnins(faction, starter):
    done = {s["questId"] for g in campaign_verify.load_guides(CAMPAIGN_FILES[faction])
            for s in default_steps(g) if s.get("action") == "TURNIN"}
    texts = []
    if starter:
        for f in list(pathlib.Path(starter).glob(f"{faction}_*.lua")) + list(pathlib.Path(starter).glob("Skyborne_*.lua")):
            texts.append(f.read_text())
    for t in texts:
        done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', t)}
    return done


def trainers(db, cls, faction):
    """[(name, (area, x, y))] for this class's trainers in the faction's capitals, capital order."""
    want = qd.CLASS_NAMES[cls] + " Trainer"
    out = []
    for city in CITIES[faction]:
        for nid, n in sorted(db.npcs.items()):
            if n.get("subName") != want or not (n.get("npcFlags") or 0) & qd.NPC_TRAINER:
                continue
            if not db.friendly("npc", nid, faction):
                continue
            pts = qd.area_dict(n.get("spawns")).get(city)
            if pts:
                out.append((n["name"], (city, pts[0][0], pts[0][1])))
    return out


STARTER_ZONES = {"Alliance": [12, 1, 141, 148, 38], "Horde": [14, 215, 85, 17, 130]}


def route_zones(faction):
    """Zones (area IDs) in the order this faction's free and campaign routes visit them."""
    import generate
    out = STARTER_ZONES[faction] + CITIES[faction]
    for g in generate.GUIDES[faction]:
        out += (g.get("areas") or [a for a, _ in g.get("visits") or []]) + list(g.get("extra") or [])
    return list(dict.fromkeys(out))


CITY_NAMES = {1519: "Stormwind", 1537: "Ironforge", 1657: "Darnassus", 1637: "Orgrimmar", 1497: "Undercity",
              1638: "Thunder Bluff"}


class ClassGuide:
    def __init__(self, db, cls, faction, starter, report):
        self.db, self.cls, self.faction, self.report = db, cls, faction, report
        # Objectives found in several zones go to the first one on this faction's route.
        self.p = br.Planner(db, faction, areas=[], visits=[(a, 99) for a in route_zones(faction)],
                            level_range=(1, 60), extra_areas=set(db.area_to_map))
        self.known = known_turnins(faction, starter)
        self.route = route_steps(faction)
        self.skip = excluded_chains(db)
        self.who = qd.CLASS_NAMES[cls]

    def candidates(self):
        db, bit = self.db, [b for b, n in qd.CLASS_BITS.items() if n == self.cls][0]
        chosen, skipped = {}, []
        for qid, q in db.quests.items():
            if not (q["requiredClasses"] or 0) & bit:
                continue
            if not db.faction_ok(qid, self.faction) or not leveling_quest(db, qid, self.skip):
                continue
            if other_side_giver(db, qid, self.faction):
                skipped.append(f"{qid} {q['name']}: only the other side's NPCs offer it")
                continue
            c = self.place(qid)
            if isinstance(c, str):
                skipped.append(f"{qid} {q['name']}: {c}")
            else:
                chosen[qid] = c
        # Prerequisites that aren't class quests and aren't on the free or campaign routes
        # come along (only this class sees them).
        failed = {}
        changed = True
        while changed:
            changed = False
            for qid in list(chosen):
                if qid not in chosen:
                    continue
                q = db.quest(qid)
                needs = list(q["preQuestGroup"] or [])
                single = q["preQuestSingle"] or []
                if single and not any(x in self.known or x in chosen for x in single):
                    needs.append(next((x for x in single if db.quest(x) and db.faction_ok(x, self.faction)), single[0]))
                for x in needs:
                    if x in self.known or x in chosen:
                        continue
                    if x in failed:
                        c = failed[x]
                    else:
                        c = self.place(x) if db.quest(x) and db.faction_ok(x, self.faction) and \
                            leveling_quest(db, x, self.skip) else "not available"
                    if isinstance(c, str):
                        skipped.append(f"{qid} {q['name']}: needs {x}, which can't be placed ({c})")
                        failed[qid] = f"needs {x}"
                        failed.setdefault(x, c)
                        del chosen[qid]
                    else:
                        chosen[x] = c
                    changed = True
                    break
        return chosen, skipped

    def point(self, kind, eid):
        """Where an NPC or object stands, or the entrance of the dungeon it's only met in."""
        pt = self.p.npc_point(kind, eid)
        if pt:
            return pt, None
        for area in sorted(self.db.spawn_areas(kind, eid)):
            d = self.db.dungeon_area.get(area)
            if d:
                name, _, _, locs = self.db.dungeons[d]
                for z, x, y in locs:
                    if self.db.area_to_map.get(z):
                        return (z, x, y), name
        return None, None

    def place(self, qid):
        db, p, q = self.db, self.p, self.db.quest(qid)
        # Friendly NPCs first; neutral ones (Lord Banehollow, Menara Voidrender) have no faction
        # mark in the data, and the quest's own faction check already passed.
        starts = [s for s in db.starters(qid) if db.friendly(*s, self.faction) or s[0] == "item"] or db.starters(qid)
        ends = [e for e in db.enders(qid) if db.friendly(*e, self.faction)] or db.enders(qid)
        npc_starts = [s for s in starts if s[0] != "item"]
        spi = [(s, *self.point(*s)) for s in npc_starts]
        spi = [x for x in spi if x[1]]
        sp = [x[1] for x in spi]
        item_start = None
        if not sp:
            items = [e for k, e in starts if k == "item"]
            if not items:
                return "no quest giver"
            item_start = items[0]
        epi = [(e, *self.point(*e)) for e in ends]
        epi = [x for x in epi if x[1]]
        if not epi:
            return "turn-in NPC has no position in the data"
        targets = p.objective_targets(qid)
        if targets is None:
            return "objective can't be placed"
        races = p.race_filter(qid)
        if races == []:
            return "race we can't filter on"
        return dict(start=sp[0] if sp else None, starter=spi[0][0] if sp else None,
                    start_inside=spi[0][2] if sp else None, item=item_start,
                    end=epi[0][1], ender=epi[0][0], end_inside=epi[0][2], targets=targets, races=races,
                    classes=class_names(q["requiredClasses"]) or [self.cls], dungeon=p.dungeon_of.get(qid))

    def anchor(self, point, level):
        """Where on the campaign route a pickup fits: the nearest route step once the route
        reaches that level (within the next 15 steps). Returns (index, guide id, title)."""
        if level < 12 or not point:
            return None
        gmap = self.db.area_to_map.get(point[0])
        ok = [i for i, r in enumerate(self.route) if r[3] >= level][:15] or [len(self.route) - 1]

        def d(i):
            s = self.route[i][2]
            if s.get("zoneMapId") != gmap or s.get("x") is None:
                return 500 + i
            return math.hypot(s["x"] - point[1], s["y"] - point[2])
        i = min(ok, key=d)
        return i, self.route[i][0], self.route[i][1]

    def build(self):
        db, cls = self.db, self.cls
        chosen, skipped = self.candidates()
        tr = trainers(db, cls, self.faction)
        if not tr and not chosen:
            self.report.append(f"  {cls} {self.faction}: no class trainer in the capitals and no class quests, skipped")
            return None
        # Forever's new pairs (Undead paladins, Dwarf shamans) have trainers QuestieDB doesn't
        # know yet; their guide opens at the first quest instead.
        tpt = tr[0][1] if tr else None
        tmap = db.area_to_map[tpt[0]] if tr else None
        notes = CLASSES[cls]

        # Each quest's level: its own required level, or later if its prerequisites come later.
        level = {}

        def qlevel(qid, seen=()):
            if qid in level:
                return level[qid]
            q = db.quest(qid)
            pre = [x for x in (q["preQuestSingle"] or []) + (q["preQuestGroup"] or []) if x in chosen and x not in seen]
            lv = max([q["requiredLevel"] or 1] + [qlevel(x, seen + (qid,)) for x in pre])
            level[qid] = lv
            return lv

        def depth(qid, seen=()):
            q = db.quest(qid)
            pre = [x for x in (q["preQuestSingle"] or []) + (q["preQuestGroup"] or []) if x in chosen and x not in seen]
            return 1 + max((depth(x, seen + (qid,)) for x in pre), default=0)

        anchors = {}
        for qid, c in chosen.items():
            pt = c["start"] or (c["targets"][0][1] if c["targets"] else c["end"])
            anchors[qid] = self.anchor(pt, qlevel(qid))
        pos = {qid: (anchors[qid][0] if anchors[qid] else -1) for qid in chosen}
        block = {qid: max(2, qlevel(qid) - qlevel(qid) % 2) for qid in chosen}
        order = sorted(chosen, key=lambda q: (block[q], depth(q), pos[q], q))
        # A follow-up never comes before its prerequisite.
        placed, ordered = set(), []
        pending = list(order)
        while pending:
            for qid in pending:
                q = db.quest(qid)
                pre = [x for x in (q["preQuestSingle"] or []) + (q["preQuestGroup"] or []) if x in chosen]
                single = [x for x in (q["preQuestSingle"] or []) if x in chosen]
                okp = all(x in placed for x in (q["preQuestGroup"] or []) if x in chosen) and \
                    (not single or any(x in placed for x in single) or any(x in self.known for x in q["preQuestSingle"]))
                if okp or not pre:
                    ordered.append(qid)
                    placed.add(qid)
                    pending.remove(qid)
                    break
            else:
                ordered.extend(pending)
                break

        by_block = {}
        for qid in ordered:
            by_block.setdefault(block[qid], []).append(qid)
        # Class quests only, in level order: no trainer visits and no level waits. The
        # abilities worth knowing ride on the first class quest of their level block.
        steps = []
        for lv in sorted(by_block):
            first = len(steps)
            for qid in by_block[lv]:
                steps += self.quest_steps(qid, chosen[qid], anchors[qid])
            new = notes["abilities"].get(lv) or notes["abilities"].get(lv - 1)
            if new and len(steps) > first:
                steps[first]["note"] += f" New around level {lv}: {new}"
        # What each quest rewards, last on its pickup (4.5): before you start it.
        for s in steps:
            if s["action"] == "ACCEPT" and REWARDS:
                r = REWARDS.text(s["questId"])
                if r:
                    s["note"] += " " + r
        problems = [f"{b['id']}: {p}" for b in BUILDS[cls] for p in validate(cls, b)]
        if problems:
            raise SystemExit(f"{cls} talent builds don't fit the trees:\n  " + "\n  ".join(problems))
        at = steps[0] if steps else dict(zoneMapId=tmap, x=round(tpt[1], 1), y=round(tpt[2], 1))
        steps.insert(0, dict(action="CHECKLIST", zoneMapId=at["zoneMapId"], x=at["x"], y=at["y"],
                             **{"class": cls}, optional=True, note=SPEC_LINE))
        # Races none of the quests are for see that first, rather than an empty guide.
        for_all = any(s["action"] == "ACCEPT" and not s.get("race") for s in steps)
        covered = {r for s in steps if s["action"] == "ACCEPT" for r in (s.get("race") or [])}
        nobody = [] if for_all else [r for r in RACES[self.faction] + ["Skyborne"] if r not in covered]
        if nobody:
            steps.insert(0, dict(action="CHECKLIST", zoneMapId=at["zoneMapId"], x=at["x"], y=at["y"],
                                 **{"class": cls}, race=nobody, optional=True, note=NO_QUESTS_LINE))
        add_requirements(db, self.faction, steps)
        gid = f"pack_dc_class_{cls.lower()}_{self.faction.lower()}"
        guide = dict(id=gid, title=f"{self.who}: talents and class quests",
                     category="Class guides", faction=self.faction, minLevel=1, maxLevel=60, pack=PACK_ID,
                     kind="class", protected=True, **{"class": cls},
                     talentBuilds=builds_with_why(cls), advice=class_advice(cls))
        self.report.append(f"  {cls} {self.faction}: {len(chosen)} quests, {len(steps)} steps, "
                           f"{len(skipped)} left out")
        for s in skipped:
            self.report.append("      left out: " + s)
        return guide, steps

    def quest_steps(self, qid, c, anchor):
        db, q = self.db, self.db.quest(qid)
        who = "/".join(qd.CLASS_NAMES[x] for x in c["classes"])
        head = f"{who}: " + (f"Dungeon ({c['dungeon']}): " if c["dungeon"] else "")
        common = {"questId": qid, "class": self.cls}
        if c["races"]:
            common["race"] = c["races"]
        if c["dungeon"]:
            common["optional"] = True
        fits = f" It fits in during {anchor[2]}." if anchor else ""
        if c["start"]:
            acc = dict(action="ACCEPT", zoneMapId=db.area_to_map.get(c["start"][0]), x=round(c["start"][1], 1),
                       y=round(c["start"][2], 1), **common,
                       note=f"{head}accept {q['name']} from {db.name(*c['starter'])}"
                            + (f" inside {c['start_inside']}" if c["start_inside"] else "") + f".{fits}")
            if c["start_inside"]:
                acc["dungeon"] = c["start_inside"]
        else:
            item = db.items.get(c["item"]) or {}
            pt = c["targets"][0][1] if c["targets"] else c["end"]
            acc = dict(action="ACCEPT", zoneMapId=db.area_to_map.get(pt[0]), x=round(pt[1], 1), y=round(pt[2], 1),
                       item=c["item"], **common,
                       note=f"{head}use {item.get('name') or 'the quest item'} from your bags to start "
                            f"{q['name']}.{fits}")
        if anchor:
            acc["routeGuide"] = anchor[1]
        out = [acc]
        for n_i, (label, pt, _) in enumerate(c["targets"]):
            note = br.TASK_NOTES.get(q["name"]) if label[0] == "task" else None
            s = dict(action="COMPLETE", zoneMapId=db.area_to_map.get(pt[0]), x=round(pt[1], 1), y=round(pt[2], 1),
                     **common, note=head + (note or self.p.objective_note(qid, [(label, pt, False)])))
            if len(c["targets"]) > 1 and n_i < len(c["targets"]) - 1 and label[0] in ("kill", "collect", "do"):
                s["objective"] = label[1]
                s["objectiveType"], s["objectiveSlot"] = self.p.objective_slot(qid, label)
            if qid in db.fcq_quests and (qid, str(label)) in self.p.at_giver:
                s["gameWaypoint"] = True       # Forever's own: ATT doesn't say where
            out.append(s)
        end = br.turnin_fields(db, qid, head, *c["ender"])
        if c["end_inside"]:
            end["note"] = f"{head}turn in {q['name']} to {db.name(*c['ender'])} inside {c['end_inside']}."
        out.append(dict(action="TURNIN", zoneMapId=db.area_to_map.get(c["end"][0]), x=round(c["end"][1], 1),
                        y=round(c["end"][2], 1), **common, **end))
        if c["end_inside"]:
            out[-1]["dungeon"] = c["end_inside"]
        return out


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    import starter_dir
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--starter", type=starter_dir.resolve, help="the free starter routes (AetherGuide_Starter), for quests done before 12")
    ap.add_argument("--att-world", default=str(TOOLS / "data" / "att_world.json"),
                    help="AllTheThings import (tools/att_world.py) for Forever's new dungeons")
    ap.add_argument("--att", help="AllTheThings checkout (read as text), for boss encounter IDs")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report, ids, files = [], [], []

    report.append("Dungeon walkthroughs:")
    fixes, extra_guides = load_encounters()
    floors = dungeon_routes.load_floors()
    dg = Dungeons(db, args.questiedb, report, att_encounters(args.att), fixes, floors)
    chunks = []
    for area in DUNGEONS:
        r = dg.build(area)
        if r:
            apply_encounters(r[0], r[1], fixes)
            ids.append(r[0]["id"])
            chunks.append(guide_lua(r[0], r[1], extra=("bosses", "tips")))
    (out / "Dungeons.lua").write_text(file_header("Dungeons.lua", "Dungeon walkthroughs for the classic dungeons.")
                                      + "\n\n".join(chunks) + "\n")
    files.append("Dungeons.lua")

    att_path = pathlib.Path(args.att_world)
    if att_path.exists():
        chunks = []
        built = forever_dungeons(db, corrections.load_att_world(att_path), report)
        for g in extra_guides:
            g = dict(g)
            built.append((g, g.pop("steps")))
        built.sort(key=lambda r: r[0]["dungeon"].lower().removeprefix("the "))
        for g, s in built:
            apply_encounters(g, s, fixes)
            if g.get("bosses") and not any(x["action"] == "BOSS" for x in s):
                # Forever's new dungeons: the boss steps after the entrance, then the quests.
                walk = boss_walk(floors.get(g.get("instanceId")) or [],
                                 [(b["name"], b.get("where") or "") for b in g["bosses"]], g["dungeon"],
                                 g.get("mapIds") or ())
                s[1:1] = [x for ps, bs in walk for x in ps + [bs]]
            ids.append(g["id"])
            chunks.append(guide_lua(g, s, extra=("bosses",)))
        if chunks:
            (out / "Dungeons_Forever.lua").write_text(
                file_header("Dungeons_Forever.lua", "Short walkthroughs for Forever's new dungeons "
                            "(quest data from AllTheThings, MIT).") + "\n\n".join(chunks) + "\n")
            files.append("Dungeons_Forever.lua")
    else:
        report.append(f"  no {att_path}: Forever's new dungeons left out (run tools/att_world.py first)")

    for name in DUNGEON_DATA:
        src = TOOLS / "data" / "dungeons" / name
        if src.exists():
            (out / name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            files.append(name)
    extra_files, extra_ids = dungeon_extras.write(out, db, args.att, report)
    files += extra_files
    ids += extra_ids

    report.append("Class guides:")
    # Forever's own class quests (AllTheThings), in QuestieDB's shape.
    import forever_class_quests
    forever_class_quests.inject(db)
    global REWARDS
    import class_quest_rewards
    REWARDS = class_quest_rewards.Rewards(db, args.att) if args.att else None
    for cls in CLASSES:
        chunks = []
        for faction in FACTIONS:
            r = ClassGuide(db, cls, faction, args.starter, report).build()
            if r:
                ids.append(r[0]["id"])
                chunks.append(guide_lua(r[0], r[1], extra=("talentBuilds",)))
        name = f"Class_{qd.CLASS_NAMES[cls]}.lua"
        (out / name).write_text(file_header(name, f"{qd.CLASS_NAMES[cls]}: talents and class quests.")
                                + "\n\n".join(chunks) + "\n")
        files.append(name)

    import class_extras  # epic class quests, grinding, pets, weapons, services, escapes
    more_ids, more_files = class_extras.write(db, out, report, args.att, args.att_world)
    ids += more_ids
    files += more_files
    import class_cards  # rotation cards, macros and the class trial (4.5)
    more_ids, more_files = class_cards.write(db, out, report, args.att)
    ids += more_ids
    files += more_files
    import dungeon_master  # level 60 dungeon notes (4.5)
    more_files = dungeon_master.write(db, out, report)
    files += more_files

    files += write_pack_text(out, report)

    pack = ("AetherGuide.RegisterPack is new in AetherGuide 2.0; older versions still get the guides.\n"
            "if AetherGuide.RegisterPack then\n"
            f"    AetherGuide:RegisterPack({{\n        id = {lua_val(PACK_ID)},\n        title = {lua_val(PACK_TITLE)},\n"
            f"        version = {lua_val(PACK_VERSION)},\n        kind = \"pack\",\n"
            f"        addon = \"AetherGuide_DungeonsAndClasses\",\n        routeSchema = 2,\n        author = \"Jon\",\n"
            "        guides = {\n" + "".join(f"            {lua_val(i)},\n" for i in ids) + "        },\n    })\nend\n")
    (out / "Pack.lua").write_text(file_header("Pack.lua", "Announces the pack to the pack manager.")
                                  + "-- " + pack)
    files.append("Pack.lua")
    toc = (f"## Interface: 16001\n## Title: AetherGuide - {PACK_TITLE}\n"
           "## Notes: Dungeon walkthroughs and class guides (talents and class quests) for AetherGuide.\n"
           f"## Author: Jon\n## Version: {PACK_VERSION}\n## Dependencies: AetherGuide\n## X-Part-Of: AetherGuide\n"
           "## X-AetherGuide-MinEngine: 20006\n## LoadOnDemand: 1\n## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon\n\n"
           "## Category: Quests & Leveling\n\n" + "\n".join(files) + "\n")
    (out / f"{ADDON}.toc").write_text(toc)
    print("\n".join(report))
    print(f"{len(ids)} guides in {len(files)} files")


if __name__ == "__main__":
    main()
