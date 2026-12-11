"""How complete the dungeon and raid walkthroughs are (AetherGuide 5.0 #71-#73).

    python3 tools/dungeon_coverage.py --att ../AllTheThings           # writes tools/audit/DUNGEONS.md
    python3 tools/dungeon_coverage.py --att ../AllTheThings --check   # fails when it's out of date or wrong

For every 5-man dungeon and raid of WoW: Forever (the 1.12 ones and Forever's new
dungeons) it reads the generated guides and says:

  - whether there's a walkthrough (Dungeons and classes pack, or the Endgame pack's raid
    walkthroughs);
  - every boss, in the walkthrough's order, and whether it has its own BOSS step in that
    order;
  - where each boss is (floor and spot, from tools/data/dungeons/DungeonFloorData.lua)
    and the way from the boss before it (same floor, floor change with or without the
    spot where it is, another wing): dungeon_routes.py, as the generator uses it;
  - each boss's loot in the pack (DungeonExtras.lua for dungeons, the raid guide's own
    boss.loot) against AllTheThings' dungeon and raid files (att_loot.py), filtered the
    same way the pack filters it.

Missing data is listed as missing; nothing is filled in here. --check fails when the
report is out of date, when a walkthrough's boss steps are missing or out of order, or
when the pack lists loot for a boss that AllTheThings doesn't.
"""
import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "packs"))
import att_loot  # noqa: E402
import dungeon_routes  # noqa: E402

from endgame_raids import RAIDS  # noqa: E402

# A raid boss's loot is in these AllTheThings blocks (the Endgame pack's own list).
RAID_HEADERS = {b["npcId"]: b["headers"] for r in RAIDS.values() for b in r["bosses"]}
DC = ROOT / "packs" / "AetherGuide_DungeonsAndClasses"
ENDGAME = ROOT / "packs" / "AetherGuide_Endgame"
OUT = HERE / "audit" / "DUNGEONS.md"
ATT_DIR = pathlib.Path(".contrib") / ".db" / "forever" / "dungeons & raids"

# (name, instance ID, kind, AllTheThings file stem). The 1.12 dungeons and raids and
# Forever's new dungeons; the instance IDs are the ones GetInstanceInfo() returns.
INSTANCES = [
    ("Ragefire Chasm", 389, "dungeon", "ragefire chasm"),
    ("Wailing Caverns", 43, "dungeon", "wailing caverns"),
    ("The Deadmines", 36, "dungeon", "the deadmines"),
    ("Shadowfang Keep", 33, "dungeon", "shadowfang keep"),
    ("Blackfathom Deeps", 48, "dungeon", "blackfathom deeps"),
    ("The Stockade", 34, "dungeon", "the stockade"),
    ("Gnomeregan", 90, "dungeon", "gnomeregan"),
    ("Razorfen Kraul", 47, "dungeon", "razorfen kraul"),
    ("Scarlet Monastery", 189, "dungeon", "scarlet monastery"),
    ("Razorfen Downs", 129, "dungeon", "razorfen downs"),
    ("Uldaman", 70, "dungeon", "uldaman"),
    ("Zul'Farrak", 209, "dungeon", "zul'farrak"),
    ("Maraudon", 349, "dungeon", "maraudon"),
    ("The Temple of Atal'Hakkar", 109, "dungeon", "the temple of atal'hakkar"),
    ("Blackrock Depths", 230, "dungeon", "blackrock depths"),
    ("Blackrock Spire", 229, "dungeon", "blackrock spire"),
    ("Dire Maul", 429, "dungeon", "dire maul"),
    ("Scholomance", 289, "dungeon", "scholomance"),
    ("Stratholme", 329, "dungeon", "stratholme"),
    ("Alcaz Prison", 2994, "Forever dungeon", "alcaz prison"),
    ("Blackmaw Hold", 2974, "Forever dungeon", "blackmaw hold"),
    ("City of Dalaran", 2959, "Forever dungeon", "city of dalaran"),
    ("Excavation Site: Wetlands", 2998, "Forever dungeon", "excavation site wetlands"),
    ("Krol'dok Stronghold", 3039, "Forever dungeon", "krol'dok stronghold"),
    ("Ruins of Lordaeron", 2999, "Forever dungeon", "ruins of lordaeron"),
    ("The Drowned City", 2970, "Forever dungeon", "the drowned city"),
    ("The Shaper's Terrace", 3001, "Forever dungeon", "the shaper's terrace"),
    ("The Hall of Thanes", 3065, "Forever dungeon", "the hall of thanes"),
    ("Onyxia's Lair", 249, "raid", "onyxia's lair"),
    ("Molten Core", 409, "raid", "molten core"),
    ("Blackwing Lair", 469, "raid", "blackwing lair"),
    ("Zul'Gurub", 309, "raid", "zul'gurub"),
    ("Ruins of Ahn'Qiraj", 509, "raid", "ruins of ahn'qiraj"),
    ("Temple of Ahn'Qiraj", 531, "raid", "temple of ahn'qiraj"),
    ("Naxxramas", 533, "raid", "naxxramas"),
]


def norm(s):
    s = re.sub(r"^\d+(\.\d+)* - ", "", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", "", re.sub(r"^the ", "", s))


# --------------------------------------------------------------------------- reading the pack
def _py(v):
    if hasattr(v, "items"):
        d = {k: _py(x) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}
        if d and set(d) == set(range(1, len(d) + 1)):
            return [d[i] for i in range(1, len(d) + 1)]
        return d
    return v


def lua_runtime():
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute("""
        guides = {}
        AetherGuide = setmetatable({ API_VERSION = 1 }, { __index = function() return function() end end })
        function AetherGuide:RegisterGuide(g) table.insert(guides, g) end
    """)
    return rt


def load_guides(paths):
    rt = lua_runtime()
    for p in paths:
        if p.exists():
            rt.execute(p.read_text(encoding="utf-8"))
    return [_py(g) for g in rt.globals().guides.values()]


def load_table(path, name):
    rt = lua_runtime()
    if not path.exists():
        return {}
    rt.execute(path.read_text(encoding="utf-8"))
    v = rt.eval(f"AetherGuide.{name}")
    return _raw(v) if v is not None else {}


def _raw(v):
    """Lua table -> Python dict keyed as in Lua (numbers stay numbers, lists stay dicts)."""
    if hasattr(v, "items"):
        return {k: _raw(x) for k, x in v.items()}
    return v


def seq(d):
    return [d[i] for i in sorted(d)] if isinstance(d, dict) else list(d or [])


# --------------------------------------------------------------------------- AllTheThings
class Att:
    def __init__(self, root):
        self.root = pathlib.Path(root) if root else None
        self.files = {}
        self.items = {}
        if self.root:
            folder = self.root / ATT_DIR
            self.files = {norm(f.stem): f for f in folder.glob("*.lua")}
            import dungeons_classes_dungeon_extras as dx
            self.items = dx.item_records(self.root)
        self._drops = {}

    def drops(self, stem, commented=False):
        f = self.files.get(norm(stem))
        if not f:
            return None
        if (f, commented) not in self._drops:
            self._drops[(f, commented)] = att_loot.drops(f, whole=True, commented=commented)
        return self._drops[(f, commented)]

    def switched_off(self, stem):
        """Is the instance's whole AllTheThings file commented out (not confirmed for Forever)?"""
        f = self.files.get(norm(stem))
        return bool(f) and att_loot.uncomment(f.read_text(encoding="utf-8", errors="replace")) != \
            f.read_text(encoding="utf-8", errors="replace")

    def boss_items(self, stem, boss, headers=None, commented=False):
        """Items AllTheThings lists under this boss (by NPC, encounter or name; or, for a raid
        boss, under each of its blocks in endgame_raids.py), or None when there's no
        AllTheThings file for the instance. commented: count switched-off blocks too."""
        ds = self.drops(stem, commented)
        if ds is None:
            return None
        if headers:
            want = {norm(h) for h in headers}
            npc = boss.get("npcId")
            out = []
            for d in ds:
                if d.source in ("boss", "group") and (norm(d.name) in want or (npc and d.npc == npc)) \
                        and d.item not in out:
                    out.append(d.item)
            return out
        npc, enc, name = boss.get("npcId"), boss.get("encounterId"), norm(boss.get("name"))
        encs = ({enc} | set(seq(boss.get("alternateEncounterIds")))) - {None}
        # By the creature first: AllTheThings' encounter numbers are off by one in places
        # (its Maraudon e(423) is Noxxion; the game's 423 is Razorlash). Then by encounter,
        # then by name, for bosses filed under another creature (an encounter's first one).
        tests = [lambda d: npc and (d.npc == npc or npc in d.creatures),
                 lambda d: d.encounter in encs,
                 lambda d: name and norm(d.name) == name]
        for test in tests:
            out = []
            for d in ds:
                if d.source == "boss" and test(d) and d.item not in out:
                    out.append(d.item)
            if out:
                return out
        return []

    def keep_dungeon(self, item):
        """The Dungeons and classes pack's rule (DungeonExtras.lua): gear, uncommon or better."""
        r = self.items.get(item)
        return bool(r) and r["equip"] and r["q"] >= 2

    def keep_raid(self, item):
        """The Endgame pack's rule: rare or better, quest items, and items the export lacks."""
        r = self.items.get(item)
        return r is None or r["q"] >= 3 or r["cls"] == 12


# --------------------------------------------------------------------------- the report
def boss_steps(guide):
    """[(step index, boss index)] of the guide's BOSS steps."""
    return [(i, s["bossIndex"]) for i, s in enumerate(seq(guide.get("steps")), 1)
            if s.get("action") == "BOSS" and s.get("bossIndex")]


def check_instance(inst, guides, floors, extras_loot, ref_loot, att):
    name, iid, kind, stem = inst
    out = dict(name=name, iid=iid, kind=kind, problems=[], missing=[], notes=[], rows=[])
    mine = [g for g in guides if g.get("instanceId") == iid or norm(g.get("dungeon")) == norm(name)]
    main = next((g for g in mine if g.get("kind") == "walkthrough" and "tribute" not in g["id"]), None)
    out["guides"] = [g["id"] for g in mine]
    if not main:
        out["missing"].append("no walkthrough")
        return out
    out["guide"] = main["id"]
    if main.get("instanceId") != iid:
        out["problems"].append(f"{main['id']}: instanceId is {main.get('instanceId')}, the game's is {iid}")
    bosses = seq(main.get("bosses"))
    out["bosses"] = bosses
    if not bosses:
        out["missing"].append("no boss list")
        return out
    # Boss steps: one per boss, in order.
    bs = boss_steps(main)
    have = [b for _, b in bs]
    out["boss_steps"] = len(set(have))
    if have != sorted(have):
        out["problems"].append(f"{main['id']}: boss steps out of order: {have}")
    for k in range(1, len(bosses) + 1):
        if k not in have:
            out["problems"].append(f"{main['id']}: no step for boss {k} ({bosses[k - 1].get('name')})")
    # Spots and ways.
    routes = floors.get(iid) or []
    maps = set(seq(main.get("mapIds")))
    spots, graphs = dungeon_routes.plan(routes, [b.get("name") for b in bosses])
    loot_rows, loot_named = {}, {}
    for r in seq(extras_loot.get(iid)):
        if r.get("npc"):
            loot_rows[r["npc"]] = seq(r.get("items"))
            loot_named[norm(r.get("name"))] = seq(r.get("items"))
    raid = kind == "raid"
    if att.root and att.switched_off(stem):
        out["notes"].append("AllTheThings has this whole file switched off (not confirmed for Forever); "
                            "the loot is checked against it all the same.")
    for k, b in enumerate(bosses, 1):
        sp = spots[k - 1]
        row = dict(i=k, name=b.get("name"), npc=b.get("npcId"))
        if sp is None:
            row["floor"] = "missing" if routes else "no floor data"
            row["spot"] = "-"
            out["missing"].append(f"{b.get('name')}: no spot in the floor data")
        else:
            route = routes[sp.route]
            floor = route.floors[sp.floor]
            row["floor"] = floor.name + ("" if len(routes) == 1 else f" ({route.name})")
            if dungeon_routes.real_map(route, floor, maps):
                row["spot"] = f"{floor.id} {sp.x / 10:.1f}, {sp.y / 10:.1f}"
            elif dungeon_routes.real_map(route, floor):
                row["spot"] = f"floor {floor.id} isn't a known map (no position)"
                out["missing"].append(f"{b.get('name')}: floor {floor.id} ({floor.name}) isn't one of the dungeon's "
                                      "maps in QuestieDB, so its spot isn't used")
            else:
                row["spot"] = "approximate (no map)"
                out["missing"].append(f"{b.get('name')}: floor diagram only, no map position")
        if k == 1:
            row["way"] = "-"
        else:
            lg = dungeon_routes.leg(routes, graphs, spots[k - 2], sp)
            if lg["kind"] == "unknown":
                row["way"] = "missing"
            elif lg["kind"] == "wing":
                row["way"] = f"other part: {lg['to_route']}"
            elif lg["kind"] == "same floor":
                r1 = routes[sp.route]
                row["way"] = "same floor" + (" (bend step)" if lg["bend"] and
                                             dungeon_routes.real_map(r1, r1.floors[sp.floor], maps) else "")
            else:
                r0 = routes[spots[k - 2].route]
                parts = []
                for fi, at, ti in lg["changes"]:
                    step = at and dungeon_routes.real_map(r0, r0.floors[fi], maps)
                    parts.append(f"{r0.floors[fi].name} > {r0.floors[ti].name}"
                                 + ((" (step at the drawn join)" if step else " at the drawn join (no step: map "
                                    "not known)") if at else " (where: not in the data)"))
                    if not at:
                        out["missing"].append(f"{b.get('name')}: where {r0.floors[fi].name} meets "
                                              f"{r0.floors[ti].name} isn't in the floor data")
                row["way"] = "; ".join(parts)
        # Loot: the pack's list against AllTheThings'.
        listed = seq(b.get("loot")) if raid else loot_rows.get(b.get("npcId"))
        if not raid and not b.get("npcId"):
            listed = loot_named.get(norm(b.get("name")))    # the pack's row under AllTheThings' creature
        headers = RAID_HEADERS.get(b.get("npcId")) if raid else None
        att_items = att.boss_items(stem, b, headers) if att.root else None
        switched_off = []
        if att_items is not None:
            every = att.boss_items(stem, b, headers, commented=True) or []
            switched_off = [i for i in every if i not in att_items]
        if not raid and not b.get("npcId") and listed is None:
            row["loot"] = "no NPC ID (the pack keys loot by NPC)"
            out["missing"].append(f"{b.get('name')}: no NPC ID, so its loot can't be listed")
            out["rows"].append(row)
            continue
        if att_items is None:
            row["loot"] = (f"{len(listed or [])} listed" if listed is not None else "none listed") + \
                ("; AllTheThings not read" if not att.root else "; no AllTheThings file")
            if att.root:
                out["missing"].append(f"{b.get('name')}: no AllTheThings file for its loot")
        else:
            keep = att.keep_raid if raid else att.keep_dungeon
            want = [i for i in att_items if keep(i)]
            got = list(listed or [])
            off = [i for i in got if i in switched_off]
            extra = [i for i in got if i not in att_items and i not in off]
            if off:
                out["notes"].append(f"{b.get('name')}: {len(off)} listed items are switched off (commented out) "
                                    f"in AllTheThings, not confirmed for Forever: {off}")
            lack = [i for i in want if i not in got]
            if not att_items:
                row["loot"] = "AllTheThings lists none" + (f"; {len(got)} listed" if got else "")
                out["missing"].append(f"{b.get('name')}: AllTheThings lists no loot")
            elif not extra and not lack:
                row["loot"] = f"{len(got)} match" + (f" ({len(off)} unconfirmed)" if off else "")
            else:
                row["loot"] = f"{len(got)} listed, {len(want)} in AllTheThings" + \
                    (f", not in AllTheThings: {extra}" if extra else "") + (f", not listed: {lack}" if lack else "")
            if extra:
                out["problems"].append(f"{b.get('name')}: listed loot AllTheThings doesn't have for this boss: {extra}")
            if lack:
                out["problems"].append(f"{b.get('name')}: AllTheThings loot the pack doesn't list: {lack}")
        # The bundled reference list (DungeonLootData.lua), checked against AllTheThings too.
        ref = seq((ref_loot.get(iid) or {}).get(b.get("npcId"))) if b.get("npcId") else []
        if ref and att_items is not None:
            off = [i for i in ref if i not in att_items]
            if off:
                row["loot"] += f"; reference list not in AllTheThings: {len(off)}"
        out["rows"].append(row)
    return out


def render(results, att_read):
    lines = ["# Dungeon and raid coverage", "",
             "Written by `tools/dungeon_coverage.py` (5.0 #71-#73). Don't edit by hand.", "",
             "Spots and floors come from `tools/data/dungeons/DungeonFloorData.lua`; loot from "
             "AllTheThings' dungeon and raid files" + ("" if att_read else " (not read for this run)") + ". "
             "Boss order is the walkthrough's (the checked rosters in `tools/data/dungeons/encounters.json` "
             "and `tools/packs/endgame_raids.py`): the floor data numbers its stops floor by floor, so it "
             "doesn't give the order you kill them in.", "",
             "| Instance | Kind | Walkthrough | Bosses | Boss steps | Spots on the map | Ways known | Loot checked | Problems |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in results:
        rows = r["rows"]
        n = len(r.get("bosses") or [])
        spots = sum(1 for x in rows if x.get("spot", "-")[:1].isdigit())
        ways = sum(1 for x in rows[1:] if x.get("way") not in ("missing",) and "not in the data" not in x.get("way", ""))
        loot = sum(1 for x in rows if "match" in x.get("loot", ""))
        lines.append(f"| {r['name']} | {r['kind']} | {r.get('guide') or 'missing'} | {n} | "
                     f"{r.get('boss_steps', 0)}/{n} | {spots}/{n} | {ways}/{max(n - 1, 0)} | {loot}/{n} | "
                     f"{len(r['problems'])} |")
    for r in results:
        lines += ["", f"## {r['name']}", ""]
        if not r.get("guide"):
            lines.append("No walkthrough.")
            continue
        lines.append(f"Walkthrough `{r['guide']}`, instance {r['iid']}.")
        if r["rows"]:
            lines += ["", "| # | Boss | NPC | Floor | Spot (map x, y) | Way from the boss before | Loot |",
                      "| --- | --- | --- | --- | --- | --- | --- |"]
            for x in r["rows"]:
                lines.append(f"| {x['i']} | {x['name']} | {x['npc'] or '-'} | {x['floor']} | {x['spot']} | "
                             f"{x['way']} | {x['loot']} |")
        if r["problems"]:
            lines += ["", "Problems:", ""] + [f"- {p}" for p in r["problems"]]
        if r["notes"]:
            lines += ["", "Notes:", ""] + [f"- {m}" for m in r["notes"]]
        if r["missing"]:
            lines += ["", "Missing in the data:", ""] + [f"- {m}" for m in dict.fromkeys(r["missing"])]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--att", help="AllTheThings checkout (read as text), for the loot check")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    guides = load_guides([DC / "Dungeons.lua", DC / "Dungeons_Forever.lua", DC / "Dungeons_Tribute.lua",
                          ENDGAME / "Raids.lua"])
    floors = dungeon_routes.load_floors()
    extras = load_table(DC / "DungeonExtras.lua", "DungeonExtras")
    ref = load_table(DC / "DungeonLootData.lua", "DungeonLootReference")
    att = Att(args.att)
    results = [check_instance(i, guides, floors, extras.get("loot") or {}, ref, att) for i in INSTANCES]
    text = render(results, bool(args.att))
    out = pathlib.Path(args.out)
    problems = [p for r in results for p in r["problems"]] + [f"{r['name']}: no walkthrough" for r in results
                                                              if not r.get("guide")]
    if args.check:
        bad = False
        if not out.exists() or out.read_text(encoding="utf-8") != text:
            print(f"{out} is out of date: run tools/dungeon_coverage.py" + (" --att ..." if args.att else ""))
            bad = True
        for p in problems:
            print("problem:", p)
        sys.exit(1 if bad or problems else 0)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out}: {len(results)} instances, {len(problems)} problems")
    for p in problems:
        print("  ", p)


if __name__ == "__main__":
    main()
