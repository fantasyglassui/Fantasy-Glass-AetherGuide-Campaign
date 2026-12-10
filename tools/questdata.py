"""Load QuestieDB's Forever tables (quests, NPCs, objects, zones, XP) into Python.

Reads the data files from a QuestieDB checkout (GPLv3, https://github.com/Questie/QuestieDB);
nothing from it is copied into the route files except individual facts (IDs, coordinates).
"""
import json
import functools
import pathlib
from lupa import LuaRuntime

QKEYS = ["name", "startedBy", "finishedBy", "requiredLevel", "questLevel", "requiredRaces",
         "requiredClasses", "objectivesText", "triggerEnd", "objectives", "sourceItemId",
         "preQuestGroup", "preQuestSingle", "childQuests", "inGroupWith", "exclusiveTo",
         "zoneOrSort", "requiredSkill", "requiredMinRep", "requiredMaxRep", "requiredSourceItems",
         "nextQuestInChain", "questFlags", "specialFlags", "parentQuest", "reputationReward",
         "breadcrumbForQuestId", "breadcrumbs", "extraObjectives", "requiredSpell",
         "requiredSpecialization", "requiredMaxLevel", "availableUntilCompleted",
         "availableStartingWith", "requiredRanks", "disabledByQuest"]
NKEYS = ["name", "minLevelHealth", "maxLevelHealth", "minLevel", "maxLevel", "rank", "spawns",
         "waypoints", "zoneID", "questStarts", "questEnds", "factionID", "friendlyToFaction",
         "subName", "npcFlags"]
OKEYS = ["name", "questStarts", "questEnds", "spawns", "zoneID", "factionID", "waypoints"]
IKEYS = ["name", "npcDrops", "objectDrops", "itemDrops", "startQuest", "questRewards", "flags",
         "foodType", "itemLevel", "requiredLevel", "ammoType", "class", "subClass", "vendors",
         "relatedQuests"]

# Class mask bits (requiredClasses).
CLASS_BITS = {1: "WARRIOR", 2: "PALADIN", 4: "HUNTER", 8: "ROGUE", 16: "PRIEST", 64: "SHAMAN",
              128: "MAGE", 256: "WARLOCK", 1024: "DRUID"}
CLASS_NAMES = {"WARRIOR": "Warrior", "PALADIN": "Paladin", "HUNTER": "Hunter", "ROGUE": "Rogue",
               "PRIEST": "Priest", "SHAMAN": "Shaman", "MAGE": "Mage", "WARLOCK": "Warlock", "DRUID": "Druid"}

# NPC flag bits (classic): FLIGHTMASTER 8, TRAINER 16, INNKEEPER 128
NPC_FLIGHTMASTER, NPC_TRAINER, NPC_INNKEEPER = 8, 16, 128

# Playable race mask bits (requiredRaces); Skyborne use bits 32/33.
RACE_BITS = {"Human": 1, "Orc": 2, "Dwarf": 4, "NightElf": 8, "Scourge": 16, "Tauren": 32,
             "Gnome": 64, "Troll": 128}
ALLIANCE_MASK = 1 | 4 | 8 | 64 | (1 << 32)
HORDE_MASK = 2 | 16 | 32 | 128 | (1 << 33)


def _py(v):
    """Convert a lupa Lua table to Python (dicts with int keys 1..n become lists)."""
    if v is None or isinstance(v, (int, float, str, bool)):
        return v
    try:
        items = list(v.items())
    except AttributeError:
        return v
    if any(isinstance(k, str) for k, _ in items):
        # Lua's order for string keys changes from run to run: sort them.
        items.sort(key=lambda kv: (not isinstance(kv[0], str), str(kv[0])))
    d = {k: _py(val) for k, val in items}
    if d and all(isinstance(k, int) for k in d) and set(d) == set(range(1, max(d) + 1)):
        return [d[i] for i in range(1, max(d) + 1)]
    return d


def _seq(v, n):
    """Positional record (dict with int keys or list) -> list of length n with None holes."""
    if isinstance(v, list):
        return (v + [None] * n)[:n]
    return [v.get(i + 1) for i in range(n)]


def area_dict(v):
    """{areaId: [(x, y), ...]} even when the Lua table had keys 1..n and became a list.
    Points with unknown positions (negative coordinates) are dropped."""
    if not v:
        return {}
    if isinstance(v, list):
        v = {i + 1: x for i, x in enumerate(v) if x}
    out = {}
    for area, pts in v.items():
        good = [p for p in (pts or []) if isinstance(p, list) and len(p) >= 2
                and p[0] is not None and p[1] is not None and p[0] >= 0 and p[1] >= 0]
        if good:
            out[area] = good
    return out


class DB:
    def __init__(self, root):
        root = pathlib.Path(root)
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            QuestieLoader = { modules = {} }
            function QuestieLoader:ImportModule(n)
                self.modules[n] = self.modules[n] or { private = {} }
                return self.modules[n]
            end
        """)
        for f in ["data/Forever/foreverQuestDB.lua", "data/Forever/foreverNpcDB.lua",
                  "data/Forever/foreverObjectDB.lua", "data/Forever/foreverItemDB.lua", "support/Forever/Zones/areaIdToUiMapId.lua",
                  "support/Forever/Zones/uiMapIdToAreaId.lua", "support/Forever/QuestXP/xpDB-classic.lua"]:
            lua.execute((root / f).read_text())
        g = lua.globals()
        qdb = g.QuestieLoader.modules["QuestieDB"]
        load = lua.eval("function(s) return load(s)() end")
        self.quests = {int(k): dict(zip(QKEYS, _seq(_py(v), len(QKEYS))))
                       for k, v in load(qdb.questData).items()}
        self.npcs = {int(k): dict(zip(NKEYS, _seq(_py(v), len(NKEYS))))
                     for k, v in load(qdb.npcData).items()}
        self.objects = {int(k): dict(zip(OKEYS, _seq(_py(v), len(OKEYS))))
                        for k, v in load(qdb.objectData).items()}
        self.items = {int(k): dict(zip(IKEYS, _seq(_py(v), len(IKEYS))))
                      for k, v in load(qdb.itemData).items()}
        zone = g.QuestieLoader.modules["ZoneDB"].private
        self.area_to_map = {}
        for name in ("areaIdToUiMapId", "areaIdToUiMapIdOverride"):
            src = zone[name]
            if src:
                t = load(src) if isinstance(src, str) else src
                self.area_to_map.update({int(k): int(v) for k, v in _py(t).items()})
        self.map_to_area = {}
        for name in ("uiMapIdToAreaId", "uiMapIdToAreaIdOverride"):
            src = zone[name]
            if src:
                t = load(src) if isinstance(src, str) else src
                self.map_to_area.update({int(k): int(v) for k, v in _py(t).items()})
        # Dungeons: area -> (name, [other area ids], parent zone, [(zone, x, y), ...]).
        # Forever runs Era content, so the Era entrances apply (no expansion overrides).
        lua.execute("""
            function UnitFactionGroup() return "Alliance" end
            QuestieLoader.modules["Expansions"] = { Current = 1, Era = 1, Tbc = 2, Wotlk = 3, Cata = 4 }
        """)
        lua.execute((root / "support/Forever/Zones/dungeons.lua").read_text())
        self.dungeons = {}
        raw = g.QuestieLoader.modules["ZoneDB"].private.dungeons
        for area, entry in raw.items():
            e = _seq(_py(entry), 4)
            locs = [tuple(l) for l in (e[3] or []) if isinstance(l, list) and len(l) == 3]
            self.dungeons[int(area)] = (e[0], list(e[1] or []), e[2], locs)
        self.dungeon_area = {}
        for area, (name, alts, parent, locs) in self.dungeons.items():
            for a in [area] + alts:
                self.dungeon_area[a] = area
        # Level requirements where Forever differs (tools/data/corrections.json).
        corr = pathlib.Path(__file__).resolve().parent / "data" / "corrections.json"
        if corr.exists():
            for qid, lvl in json.loads(corr.read_text()).get("min_levels", {}).get("quests", {}).items():
                if int(qid) in self.quests:
                    self.quests[int(qid)]["requiredLevel"] = int(lvl)
        xp = g.QuestieLoader.modules["QuestXP"].db
        self.xp = {int(k): _py(v) for k, v in (xp.items() if xp else [])}

    # -- helpers -----------------------------------------------------------
    def quest(self, qid):
        return self.quests.get(qid)

    def starters(self, qid):
        """[(kind, id)] for NPCs/objects/items that start the quest."""
        s = self.quests[qid]["startedBy"] or []
        s = _seq(s, 3) if s else [None] * 3
        out = [("npc", i) for i in (s[0] or [])] + [("object", i) for i in (s[1] or [])]
        out += [("item", i) for i in (s[2] or [])]
        return out

    def enders(self, qid):
        e = self.quests[qid]["finishedBy"] or []
        e = _seq(e, 2) if e else [None] * 2
        return [("npc", i) for i in (e[0] or [])] + [("object", i) for i in (e[1] or [])]

    def spawns(self, kind, eid):
        rec = (self.npcs if kind == "npc" else self.objects).get(eid)
        return area_dict((rec or {}).get("spawns"))

    def spawn_areas(self, kind, eid):
        """Every area the entity appears in, including dungeons, where QuestieDB
        records spawns without a position (-1, -1)."""
        rec = (self.npcs if kind == "npc" else self.objects).get(eid)
        raw = (rec or {}).get("spawns")
        if not raw:
            return set()
        if isinstance(raw, list):
            return {i + 1 for i, x in enumerate(raw) if x}
        return {a for a, pts in raw.items() if pts}

    def name(self, kind, eid):
        rec = (self.npcs if kind == "npc" else self.objects).get(eid)
        return (rec or {}).get("name") or f"{kind} {eid}"

    def faction_ok(self, qid, faction):
        mask = self.quests[qid]["requiredRaces"] or 0
        if mask == 0:
            return True
        return bool(mask & (ALLIANCE_MASK if faction == "Alliance" else HORDE_MASK))

    def friendly(self, kind, eid, faction):
        if kind != "npc":
            return True
        f = (self.npcs.get(eid) or {}).get("friendlyToFaction") or ""
        return ("A" if faction == "Alliance" else "H") in f


@functools.lru_cache(maxsize=1)
def load(root="../QuestieDB"):
    return DB(root)
