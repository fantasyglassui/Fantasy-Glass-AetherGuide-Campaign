"""Generate the Professions pack (packs/AetherGuide_Professions).

Usage:
    python3 tools/packs/professions.py --questiedb PATH/TO/QuestieDB --att PATH/TO/AllTheThings

What it builds, all from QuestieDB's Forever data:

- Profession guides (Mining, Herbalism, Skinning, First Aid, Cooking, Fishing),
  one per faction: trainers picked from NPC data by faction and place, then
  each skill range with where to farm (herb and ore node spawns, beasts to
  skin, mobs that drop the cloth or meat), vendors for tools, books and
  recipes, and the profession quests.
- Gathering routes: herb and ore loops through the busiest node spawns of
  each zone, for each level band, ordered into a short closed loop.
- Fishing and cooking: fishing spots by skill (where fishermen stand and
  fish schools spawn), the Stranglethorn fishing contest and cooking quests.

Every coordinate is a spawn point from the data (an NPC or an object): loops
and farm spots use the real spawn nearest the middle of each busy group.
Skill thresholds (what skill a node or recipe needs, when ranks are trained)
aren't in QuestieDB; they're the game's rules, written in the tables below.
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C  # noqa: E402
from common import qd  # noqa: E402

PACK_ID, PACK_TITLE, PACK_VERSION = "professions", "Professions pack", "1.3.0"
ADDON = "AetherGuide_Professions"
FOLDER = C.ROOT / "packs" / ADDON
GEN = "tools/packs/professions.py"
CAT_PROF, CAT_ROUTES, CAT_FISH = "Professions", "Gathering routes", "Fishing and cooking"
import professions_more as M  # noqa: E402  (4.0: endgame crafts, specializations, recipe vendors, lockpicking)
import professions_45 as X  # noqa: E402  (4.5: enchants by slot, engineering schematics, Forever's First Aid)
# The engine needs 2.0 (engine 20006) for the profession step types (AdaptiveProgress.lua).
MIN_ENGINE = 20006
CRAFTS = ["Alchemy", "Blacksmithing", "Enchanting", "Engineering", "Leatherworking", "Tailoring"]
ADAPTIVE = C.ROOT / "tools" / "data" / "adaptive_steps.json"


GUIDES = C.ROOT / "tools" / "data" / "professions" / "guides.json"


def guide_data():
    return json.loads(GUIDES.read_text(encoding="utf-8"))


def crafting_starters():
    """The 1-300 crafting guides (and fish Cooking): each stage's recipe, skill range and
    reagents per craft come from the ledger in tools/offline_checks/CraftingSources.csv.
    The game reports skill and cap, so every step completes on its own."""
    out = []
    for g in guide_data()["crafting"]:
        g = dict(g)
        out.append((g, g.pop("steps")))
    return out


def apply_guide_steps(files):
    """Guides whose steps are kept as checked data (First Aid) rather than generated."""
    fixed = guide_data()["steps"]
    for guides in files.values():
        for i, (g, s) in enumerate(guides):
            if g["id"] in fixed:
                guides[i] = (g, [dict(x) for x in fixed[g["id"]]])


def apply_adaptive(files):
    """The DEV7 profession step types (tools/data/adaptive_steps.json): set each
    listed step's fields, after checking it's still the step they were made for."""
    data = json.loads(ADAPTIVE.read_text())
    by_id = {g["id"]: s for guides in files.values() for g, s in guides}
    problems = []
    for e in data["steps"]:
        steps = by_id.get(e["guide"])
        if steps is None or e["step"] > len(steps):
            problems.append(f"{e['guide']} #{e['step']}: no such step")
            continue
        s = steps[e["step"] - 1]
        if s["action"] != e["was"]["action"] or not (s.get("note") or "").startswith(e["was"]["note"]):
            problems.append(f"{e['guide']} #{e['step']}: now {s['action']} {(s.get('note') or '')[:60]!r}")
            continue
        for k, v in e["set"].items():
            if v is None:
                s.pop(k, None)
            else:
                s[k] = v
    if problems:
        raise SystemExit("tools/data/adaptive_steps.json no longer matches the routes; look at these steps again:\n  "
                         + "\n  ".join(problems))
FACTIONS = ("Alliance", "Horde")
LOOP_RADIUS = 30          # yards: how close counts as "at" a loop stop

# --------------------------------------------------------------------------
# Game rules (not in QuestieDB)
# --------------------------------------------------------------------------
# Skill a node needs before you can gather it.
NODE_SKILL = {
    "Copper Vein": 1, "Tin Vein": 65, "Silver Vein": 75, "Iron Deposit": 125, "Gold Vein": 155,
    "Mithril Deposit": 175, "Truesilver Deposit": 230, "Dark Iron Deposit": 230,
    "Small Thorium Vein": 245, "Rich Thorium Vein": 275,
    "Peacebloom": 1, "Silverleaf": 1, "Earthroot": 15, "Mageroyal": 50, "Briarthorn": 70,
    "Stranglekelp": 85, "Bruiseweed": 100, "Wild Steelbloom": 115, "Grave Moss": 120, "Kingsblood": 125,
    "Liferoot": 150, "Fadeleaf": 160, "Goldthorn": 170, "Khadgar's Whisker": 185, "Wintersbite": 195,
    "Firebloom": 205, "Purple Lotus": 210, "Arthas' Tears": 220, "Sungrass": 230, "Blindweed": 235,
    "Ghost Mushroom": 245, "Gromsblood": 250, "Golden Sansam": 260, "Dreamfoil": 270,
    "Mountain Silversage": 280, "Plaguebloom": 285, "Icecap": 290, "Black Lotus": 300,
}
ORES = [k for k, v in NODE_SKILL.items() if k.endswith(("Vein", "Deposit"))]
HERBS = [k for k in NODE_SKILL if k not in ORES]
# (rank, skill needed, new cap, character level needed). Levels 5/10/20/35 are Forever's
# (AllTheThings .contrib/.db/forever/professions/*.lua, the rank spells' lvl).
RANKS = {"Apprentice": (1, 75, 5), "Journeyman": (50, 150, 10), "Expert": (125, 225, 20),
         "Artisan": (200, 300, 35)}

# Profession leveling plans. Each entry is either ("train", rank) or a farm
# bracket: skill lo-hi, what to gather, and the character levels it suits
# (used to pick a zone you can survive in).
MINING_PLAN = [
    ("train", "Apprentice"),
    dict(lo=1, hi=65, nodes=["Copper Vein"], levels=(1, 15)),
    ("train", "Journeyman"),
    dict(lo=65, hi=125, nodes=["Tin Vein", "Silver Vein"], levels=(10, 30)),
    ("train", "Expert"),
    dict(lo=125, hi=175, nodes=["Iron Deposit", "Gold Vein"], levels=(25, 40)),
    dict(lo=175, hi=205, nodes=["Mithril Deposit", "Gold Vein"], levels=(35, 50)),
    ("train", "Artisan"),
    dict(lo=205, hi=250, nodes=["Mithril Deposit", "Truesilver Deposit"], levels=(40, 55)),
    dict(lo=250, hi=300, nodes=["Small Thorium Vein", "Rich Thorium Vein"], levels=(48, 60)),
]
HERB_PLAN = [
    ("train", "Apprentice"),
    dict(lo=1, hi=50, nodes=["Peacebloom", "Silverleaf", "Earthroot"], levels=(1, 15)),
    ("train", "Journeyman"),
    dict(lo=50, hi=100, nodes=["Mageroyal", "Briarthorn", "Stranglekelp", "Earthroot"], levels=(10, 25)),
    dict(lo=100, hi=125, nodes=["Bruiseweed", "Wild Steelbloom", "Briarthorn", "Grave Moss"], levels=(15, 30)),
    ("train", "Expert"),
    dict(lo=125, hi=170, nodes=["Kingsblood", "Liferoot", "Fadeleaf", "Wild Steelbloom"], levels=(25, 40)),
    dict(lo=170, hi=205, nodes=["Goldthorn", "Khadgar's Whisker", "Fadeleaf", "Liferoot"], levels=(30, 45)),
    ("train", "Artisan"),
    dict(lo=205, hi=235, nodes=["Firebloom", "Purple Lotus", "Arthas' Tears", "Sungrass"], levels=(40, 55)),
    dict(lo=235, hi=270, nodes=["Sungrass", "Blindweed", "Gromsblood", "Golden Sansam", "Ghost Mushroom"],
         levels=(45, 58)),
    dict(lo=270, hi=300, nodes=["Dreamfoil", "Mountain Silversage", "Plaguebloom", "Icecap", "Golden Sansam"],
         levels=(50, 60)),
]
# Skinning: beast levels to look for at each skill range. You can skin a beast
# up to level skill/10 + 10 (under 100 skill) or skill/5 (from 100).
SKIN_PLAN = [
    ("train", "Apprentice"),
    dict(lo=1, hi=50, mobs=(5, 13), levels=(1, 15)),
    ("train", "Journeyman"),
    dict(lo=50, hi=125, mobs=(14, 24), levels=(12, 28)),
    ("train", "Expert"),
    dict(lo=125, hi=200, mobs=(25, 39), levels=(24, 42)),
    ("train", "Artisan"),
    dict(lo=200, hi=260, mobs=(40, 51), levels=(38, 54)),
    dict(lo=260, hi=300, mobs=(52, 60), levels=(50, 60)),
]
BEAST_WORDS = {"Boar", "Wolf", "Bear", "Raptor", "Plainstrider", "Strider", "Kodo", "Crocolisk", "Stag",
               "Panther", "Tiger", "Gorilla", "Hyena", "Lion", "Lioness", "Basilisk", "Worg", "Prowler",
               "Owlbeast", "Yeti", "Devilsaur", "Stegodon", "Chimaera", "Ravasaur", "Diemetradon", "Coyote",
               "Jaguar", "Leopard", "Scorpid", "Ravager", "Snapjaw", "Courser", "Thunderhawk", "Screecher",
               "Scytheclaw", "Razormaw", "Calf", "Bull", "Matriarch", "Mastiff", "Silverback", "Frostsaber",
               "Nightsaber", "Shardtooth", "Thunderhead", "Bonepaw", "Lasher", "Ripper"}
NOT_BEASTS = ("Riding", "Pet ", "Tame", "[", "Bristleback", "Razormane", "Forsaken", "Spirit", "Brave ",
              "Quilboar", "Kurzen", "Silvermane Stalker", "Lasher", "Ripper")

# First Aid: cloth, the mob levels that drop it well, and the skill range it covers.
CLOTH = [
    dict(item=2589, lo=1, hi=80, mobs=(6, 16), levels=(1, 18),
         craft="Make Linen Bandages until your skill is 40, then Heavy Linen Bandages until 80."),
    dict(item=2592, lo=80, hi=150, mobs=(16, 28), levels=(14, 30),
         craft="Make Wool Bandages until your skill is 115, then Heavy Wool Bandages until 150."),
    dict(item=4306, lo=150, hi=210, mobs=(28, 40), levels=(26, 42),
         craft="Make Silk Bandages until 180, then Heavy Silk Bandages until 210."),
    dict(item=4338, lo=210, hi=240, mobs=(38, 50), levels=(36, 52),
         craft="Make Mageweave Bandages until 225. You need Artisan First Aid to go past 225."),
    dict(item=14047, lo=240, hi=300, mobs=(50, 60), levels=(48, 60),
         craft="Make Heavy Mageweave Bandages until 260, Runecloth Bandages until 290, then Heavy "
               "Runecloth Bandages to 300."),
]
FIRST_AID_BOOKS = [(16084, "Expert First Aid - Under Wraps", 125), (16112, "Manual: Heavy Silk Bandage", 180),
                   (16113, "Manual: Mageweave Bandage", 210)]

# Cooking recipes bought from vendors after the Expert Cookbook:
# (recipe item, dish, skill, ingredient item).
COOK_RECIPES = [
    (12228, "Roast Raptor", 175, 12184), (12231, "Jungle Stew", 175, 12202),
    (12233, "Mystery Stew", 175, 12037), (12232, "Carrion Surprise", 175, 12037),
    (12240, "Heavy Kodo Stew", 200, 12204),
    (16110, "Monster Omelet", 225, 12207), (18046, "Tender Wolf Steak", 225, 12208),
    (16111, "Spiced Chili Crab", 225, 12206),
]
COOK_START_MEAT = [2672, 769]                # Stringy Wolf Meat, Chunk of Boar Meat
EXPERT_COOKBOOK, EXPERT_FISHING = 16072, 16083
FISHING_POLE, SKINNING_KNIFE, MINING_PICK = 6256, 7005, 2901
ARTISAN_QUESTS = {  # profession: (Alliance lead-in, Horde lead-in, the artisan quest)
    "Cooking": (6612, 6611, 6610), "Fishing": (6609, 6608, 6607), "First Aid": (6625, 6623, None),
}
TRIAGE = {"Alliance": 6624, "Horde": 6622}
SKILL_IDS = {186: "Mining", 182: "Herbalism", 393: "Skinning", 129: "First Aid", 185: "Cooking", 356: "Fishing"}
# Crafting profession quests that are in no other guide, placed in that profession's
# 1-300 guide right after the stage that reaches the skill they need (QuestieDB's
# requiredSkill), for the faction that can take them. Barbaric Battlements (Horde,
# Blacksmithing 140) used to be in the elite quest guides.
CRAFT_QUESTS = {"Blacksmithing": [2751]}
# Fishing: the skill range a zone's water suits, by the zone's lowest level.
FISH_BANDS = [(1, 75, 1, 10), (75, 150, 10, 20), (150, 225, 20, 35), (225, 300, 35, 61)]

TRAINER_TITLES = {
    "Mining": {"Mining Trainer", "Miner"},
    "Herbalism": {"Herbalism Trainer", "Herbalist", "Apprentice Herbalist"},
    "Skinning": {"Skinning Trainer", "Skinner"},
    "First Aid": {"First Aid Trainer", "Physician"},
    "Cooking": {"Cooking Trainer", "Cook"},
    "Fishing": {"Fishing Trainer", "Fisherman", "Fishing Trainer & Supplies"},
}
VERB = {"Mining": "mine", "Herbalism": "pick"}


class Pack:
    def __init__(self, db, att=None):
        self.db = db
        self.att = att
        self.files = {}           # file name -> [(guide, steps)]
        self.log = []             # what was left out, and why
        self._spawn_cache = {}

    # -- data helpers ---------------------------------------------------
    def map_id(self, area):
        return self.db.area_to_map[area]

    def step(self, action, area, x, y, **f):
        s = {"action": action, "zoneMapId": self.map_id(area), "x": x, "y": y}
        s.update({k: v for k, v in f.items() if v is not None})
        return s

    def node_ids(self, name):
        return sorted(oid for oid, o in self.db.objects.items() if o.get("name") == name)

    def node_points(self, names, area):
        """[(x, y, name)] for every spawn of these node types in the zone."""
        out = []
        for name in names:
            for oid in self.node_ids(name):
                for p in self.db.spawns("object", oid).get(area, []):
                    out.append((p[0], p[1], name))
        return out

    def npc_points(self, ids, area):
        out = []
        for nid in ids:
            for p in self.db.spawns("npc", nid).get(area, []):
                out.append((p[0], p[1], nid))
        return out

    def zones_for(self, faction, levels):
        lo, hi = levels
        return [a for a, z in C.ZONES.items() if C.safe_for(a, faction) and z[1] < hi and z[2] > lo]

    def best_zones(self, faction, levels, count_fn, n=2):
        scored = sorted(((count_fn(a), -C.ZONES[a][1], a) for a in self.zones_for(faction, levels)), reverse=True)
        return [a for c, _, a in scored if c > 0][:n]

    # -- NPCs -----------------------------------------------------------
    def trainers(self, prof, faction):
        out = []
        for nid, n in sorted(self.db.npcs.items()):
            if (n.get("subName") or "") not in TRAINER_TITLES[prof]:
                continue
            if not (n.get("npcFlags") or 0) & qd.NPC_TRAINER or not C.friendly(self.db, nid, faction):
                continue
            for area, x, y in C.spawn_list(self.db, "npc", nid):
                out.append(dict(id=nid, name=n["name"], area=area, x=x, y=y, level=n.get("minLevel") or 0))
        return out

    def pick_trainer(self, prof, faction, near_area, rank):
        ts = [t for t in self.trainers(prof, faction) if t["area"] in C.ZONES or t["area"] in C.CITIES]
        if rank in ("Apprentice", "Journeyman"):
            here = [t for t in ts if t["area"] == near_area]
            if here:
                return here[0]
        for city in C.HOME_CITIES[(faction, C.continent(near_area))]:
            here = [t for t in ts if t["area"] == city]
            if here:
                return here[0]
        return None

    def vendor_for(self, item_id, faction, near_area=None):
        """(npc id, name, area, x, y) of a friendly vendor with a spawn, nearest the given zone."""
        best = None
        for nid in (self.db.items.get(item_id) or {}).get("vendors") or []:
            if not C.friendly(self.db, nid, faction) and not (faction != "Both" and C.friendly(self.db, nid, "Both")):
                continue
            for area, x, y in C.spawn_list(self.db, "npc", nid):
                if area not in C.ZONES and area not in C.CITIES:
                    continue
                rank = (area != near_area, near_area is not None and C.continent(area) != C.continent(near_area),
                        area not in C.CITIES, nid)
                if best is None or rank < best[0]:
                    best = (rank, (nid, self.db.npcs[nid]["name"], area, x, y))
        return best[1] if best else None

    def where(self, area):
        return C.zone_name(area)

    # -- steps ----------------------------------------------------------
    def train_step(self, prof, faction, rank, near_area, extra=""):
        t = self.pick_trainer(prof, faction, near_area, rank)
        if not t:
            self.log.append(f"{faction} {prof}: no {rank} trainer found")
            return []
        need, cap, lvl = RANKS[rank]
        if rank == "Apprentice":
            text = f"Learn {prof} from {t['name']} in {self.where(t['area'])}."
        else:
            text = (f"When your {prof} skill is {need} and you're level {lvl}, learn {rank} {prof} from "
                    f"{t['name']} in {self.where(t['area'])} (any {prof} trainer can teach it). "
                    f"It raises your skill cap to {cap}.")
        if rank == "Apprentice":
            extra = (extra + f" You need level {lvl}.").strip()
        s = self.step("TRAIN", t["area"], t["x"], t["y"], note=(text + (" " + extra if extra else "")).strip())
        if rank != "Apprentice":
            s["profession"] = prof
        return [s]

    def buy_step(self, item_id, faction, near_area, note, prof=None, count=1, optional=None):
        v = self.vendor_for(item_id, faction, near_area)
        if not v:
            self.log.append(f"{faction}: no vendor for item {item_id}")
            return []
        nid, name, area, x, y = v
        return [self.step("BUY", area, x, y, itemId=item_id, count=count, profession=prof, optional=optional,
                          note=note.format(vendor=name, place=self.where(area)))]

    def loop_steps(self, points, area, faction, prof, radius, max_stops, min_group, first_note, stop_note,
                   last_note, min_skill_of=None, start_near=None):
        # Several node types often share one spawn point: merge them so each
        # spot counts once.
        merged = {}
        for x, y, tag in points:
            merged.setdefault((x, y), set()).add(tag)
        points = [(x, y, tuple(sorted(tags, key=str))) for (x, y), tags in merged.items()]
        stops = C.clusters(points, radius, max_stops, min_group)
        if not stops:
            return []
        stops = C.tour(stops, start_near or C.flight_master_spot(self.db, area, faction))
        out = []
        for i, (rep, group) in enumerate(stops, 1):
            kinds = {}
            for p in group:
                for tag in p[2]:
                    kinds[tag] = kinds.get(tag, 0) + 1
            note = stop_note(i, len(stops), kinds, len(group))
            if i == 1:
                note = first_note + " " + note
            if i == len(stops):
                note += " " + last_note
            s = self.step("TRAVEL", area, rep[0], rep[1], radius=LOOP_RADIUS, profession=prof, note=note)
            if min_skill_of:
                ms = min_skill_of(kinds)
                if ms and ms > 1:
                    s["minSkill"] = ms
            out.append(s)
        return out

    # -- quests ---------------------------------------------------------
    def entity_spot(self, kind, eid, faction, near_area=None):
        if kind == "npc" and faction != "Both" and not C.friendly(self.db, eid, faction) \
                and not C.friendly(self.db, eid, "Both"):
            n = self.db.npcs.get(eid) or {}
            if n.get("friendlyToFaction"):
                return None
        pts = [p for p in C.spawn_list(self.db, kind, eid) if p[0] in C.ZONES or p[0] in C.CITIES]
        if not pts:
            return None
        pts.sort(key=lambda p: (p[0] != near_area, p))
        return pts[0]

    def densest_spot(self, sources, faction, home=None, elites=False):
        """Real spawn point at the middle of the busiest group of these sources'
        spawns, in the quest's own zone if it has some, else the zone with most.
        Elite monsters only count with elites=True (when nothing else has it)."""
        by_area = {}
        for kind, eid in sources:
            rec = (self.db.npcs if kind == "npc" else self.db.objects).get(eid) or {}
            if kind == "npc" and (rec.get("rank") or 0) in (1, 2) and not elites:
                continue
            for area, x, y in C.spawn_list(self.db, kind, eid):
                if area in C.ZONES and C.safe_for(area, faction):
                    by_area.setdefault(area, []).append((x, y, eid))
        if not by_area:
            return None
        area = home if home in by_area else max(by_area, key=lambda a: (len(by_area[a]), -a))
        best = C.clusters(by_area[area], 5.0, 1, 1)
        rep = best[0][0]
        return area, rep[0], rep[1], sorted({p[2] for p in best[0][1]})

    def dungeon_spot(self, sources):
        """(entrance area, x, y, ids, dungeon name) when the sources are only met
        inside a dungeon (Shadow Hunter Vosh'gajin, Blackrock Spire)."""
        for kind, eid in sources:
            for area in sorted(self.db.spawn_areas(kind, eid)):
                d = self.db.dungeon_area.get(area)
                if d and self.db.dungeons[d][3]:
                    z, x, y = self.db.dungeons[d][3][0]
                    return z, round(x, 2), round(y, 2), [eid], self.db.dungeons[d][0]
        return None

    def quest_steps(self, qid, faction, prof=None, optional=None, giver_note=None):
        """ACCEPT, COMPLETE and TURNIN steps for a quest, or None if it can't be placed."""
        db, q = self.db, self.db.quest(qid)
        if not q:
            self.log.append(f"quest {qid}: not in the data")
            return None
        if faction != "Both" and not db.faction_ok(qid, faction):
            return None
        start = next((s for k, e in db.starters(qid) if k != "item"
                      for s in [self.entity_spot(k, e, faction)] if s), None)
        start_who = next((db.name(k, e) for k, e in db.starters(qid) if k != "item"
                          and self.entity_spot(k, e, faction)), None)
        end = next((s for k, e in db.enders(qid) for s in [self.entity_spot(k, e, faction, start and start[0])] if s),
                   None)
        end_who = next((db.name(k, e) for k, e in db.enders(qid) if self.entity_spot(k, e, faction)), None)
        if not start or not end:
            self.log.append(f"quest {qid} {q['name']}: no friendly giver or turn-in with a position")
            return None
        rs = q.get("requiredSkill")
        fields = {"profession": prof}
        if isinstance(rs, list) and rs and rs[0] in SKILL_IDS:
            fields["profession"] = SKILL_IDS[rs[0]]
            if len(rs) > 1 and (rs[1] or 0) > 1:
                fields["minSkill"] = rs[1]
        fields["optional"] = optional
        name = q["name"]
        acc = self.step("ACCEPT", start[0], start[1], start[2], questId=qid, **fields,
                        note=f"Accept {name} from {start_who}." + (" " + giver_note if giver_note else ""))
        _add_requirements(db, faction, acc)
        steps = [acc]
        objs = q["objectives"] or []
        objs = qd._seq(objs, 6) if objs else [None] * 6
        targets = []
        home = q["zoneOrSort"] if (q["zoneOrSort"] or 0) > 0 else start[0]
        for slot, entry in enumerate(objs[0] or [], 1):
            cid = entry[0] if isinstance(entry, list) else entry
            spot = self.densest_spot([("npc", cid)], faction, home)
            if not spot:
                self.log.append(f"quest {qid} {name}: can't place creature {cid}")
                return None
            targets.append((spot, f"kill {db.name('npc', cid)}", db.name("npc", cid), "monster", slot))
        for slot, entry in enumerate(objs[1] or [], 1):
            oid = entry[0] if isinstance(entry, list) else entry
            spot = self.densest_spot([("object", oid)], faction, home)
            if not spot:
                self.log.append(f"quest {qid} {name}: can't place object {oid}")
                return None
            targets.append((spot, f"use {db.name('object', oid)}", db.name("object", oid), "object", slot))
        for slot, entry in enumerate(objs[2] or [], 1):
            iid = entry[0] if isinstance(entry, list) else entry
            item = db.items.get(iid) or {}
            iname = item.get("name") or f"item {iid}"
            vend = self.vendor_for(iid, faction, start[0])
            if vend:
                nid, vname, area, x, y = vend
                targets.append(((area, x, y, []), f"buy {iname} from {vname}", iname, "item", slot))
                continue
            sources = [("npc", n) for n in item.get("npcDrops") or []] + \
                      [("object", o) for o in item.get("objectDrops") or []]
            spot = self.densest_spot(sources, faction, home) if sources else None
            elite = False
            if not spot and sources:
                # Only elites drop it (Worn Dragonscale, from the dragons' guards).
                spot = self.densest_spot(sources, faction, home, elites=True)
                elite = bool(spot)
            if not spot and sources:
                spot = self.dungeon_spot(sources)
            if spot and len(spot) > 4:
                who = C.name_list([db.name(k, e) for k, e in sources[:2]])
                targets.append((spot, f"collect {iname} from {who} inside {spot[4]}", iname, "item", slot))
            elif spot:
                who = C.name_list([db.name("npc" if any(k == "npc" and e == i for k, e in sources) else "object", i)
                                   for i in spot[3][:2]])
                targets.append((spot, f"collect {iname} from {who}" + (" (elite: bring a group)" if elite else ""),
                                iname, "item", slot))
            elif iid == q.get("sourceItemId"):
                continue
            else:
                # Nothing in the data says where it comes from (fish caught in a
                # zone's waters, clams opened from other loot): the quest text says.
                targets.append(((start[0], start[1], start[2], []),
                                f"get {iname} (your quest log says where; it isn't on the map)", iname, "item", slot))
        if (objs[4] or []) or (q.get("triggerEnd") and not targets):
            self.log.append(f"quest {qid} {name}: objective type this pack doesn't place")
            return None
        for i, (spot, text, oname, otype, slot) in enumerate(targets):
            s = self.step("COMPLETE", spot[0], spot[1], spot[2], questId=qid, **fields,
                          dungeon=spot[4] if len(spot) > 4 else None,
                          note=f"{name}: {text[0].upper() + text[1:]}.")
            if len(targets) > 1:
                s["objective"], s["objectiveType"], s["objectiveSlot"] = oname, otype, slot
                # keep step order stable in the Lua file
                s = {k: s[k] for k in C.STEP_ORDER if k in s}
            steps.append(s)
        steps.append(self.step("TURNIN", end[0], end[1], end[2], questId=qid, **fields,
                               note=f"Turn in {name} to {end_who}."))
        return steps

    # ------------------------------------------------------------------
    # Mining and Herbalism
    # ------------------------------------------------------------------
    def gathering_guide(self, prof, faction, plan):
        steps, first_area = [], None
        brackets = [b for b in plan if isinstance(b, dict)]
        zones = []
        for b in brackets:
            def count(a, b=b):
                return len([p for p in self.node_points(b["nodes"], a) if NODE_SKILL[p[2]] <= b["hi"]])
            zs = self.best_zones(faction, b["levels"], count)
            zones.append(zs)
        bi = 0
        for item in plan:
            if isinstance(item, tuple):
                rank = item[1]
                near = zones[bi][0] if bi < len(zones) and zones[bi] else zones[bi - 1][0]
                tool = ""
                if rank == "Apprentice" and prof == "Mining":
                    tool = "You also need a Mining Pick in your bags (next step)."
                steps += self.train_step(prof, faction, rank, near, tool)
                if rank == "Apprentice" and prof == "Mining":
                    steps += self.buy_step(MINING_PICK, faction, near,
                                           "Buy a Mining Pick from {vendor} in {place}.", prof)
                continue
            b, zs = item, zones[bi]
            bi += 1
            if not zs:
                self.log.append(f"{faction} {prof} {b['lo']}-{b['hi']}: no zone with nodes")
                continue
            area = zs[0]
            pts = [p for p in self.node_points(b["nodes"], area) if NODE_SKILL[p[2]] <= b["hi"]]
            names = [n for n in b["nodes"] if any(p[2] == n for p in pts)]
            also = f" Also good: {C.zone_name(zs[1])}." if len(zs) > 1 else ""
            verb = VERB[prof]
            first = (f"{prof} {b['lo']}-{b['hi']} in {C.zone_name(area)}: follow this loop and {verb} every "
                     f"{C.name_list(names)} you pass.{also}")

            def stop_note(i, n, kinds, total, verb=verb):
                top = [k for k, _ in sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0]))][:3]
                return f"Stop {i} of {n}: {C.name_list(top)} spawn around here ({total} spots)."
            last = f"Go round the loop again from stop 1 until your {prof} skill is {b['hi']}."
            steps += self.loop_steps(pts, area, faction, prof, 4.0, 8, 3, first, stop_note, last)
            first_area = first_area or area
        return steps

    # ------------------------------------------------------------------
    # Skinning
    # ------------------------------------------------------------------
    def is_beast(self, n):
        name = n.get("name") or ""
        if n.get("subName") or (n.get("rank") or 0) or any(w in name for w in NOT_BEASTS) or " the " in name:
            return False
        return name.split()[-1] in BEAST_WORDS if name else False

    def skinning_guide(self, faction):
        steps = []
        brackets = [b for b in SKIN_PLAN if isinstance(b, dict)]
        picks = []
        for b in brackets:
            lo, hi = b["mobs"]
            mobs = [nid for nid, n in self.db.npcs.items() if self.is_beast(n)
                    and (n.get("minLevel") or 0) >= lo and (n.get("maxLevel") or n.get("minLevel") or 99) <= hi]
            zs = self.best_zones(faction, b["levels"], lambda a, mobs=mobs: len(self.npc_points(mobs, a)))
            picks.append((mobs, zs))
        bi = 0
        for item in SKIN_PLAN:
            if isinstance(item, tuple):
                rank = item[1]
                near = picks[min(bi, len(picks) - 1)][1][0]
                steps += self.train_step("Skinning", faction, rank, near,
                                         "You also need a Skinning Knife (next step)." if rank == "Apprentice" else "")
                if rank == "Apprentice":
                    steps += self.buy_step(SKINNING_KNIFE, faction, near,
                                           "Buy a Skinning Knife from {vendor} in {place}.", "Skinning")
                continue
            b, (mobs, zs) = item, picks[bi]
            bi += 1
            if not zs:
                self.log.append(f"{faction} Skinning {b['lo']}-{b['hi']}: no zone")
                continue
            area = zs[0]
            pts = self.npc_points(mobs, area)
            cap = b["lo"] // 10 + 10 if b["lo"] < 100 else b["lo"] // 5
            names = sorted({self.db.npcs[p[2]]["name"] for p in pts},
                           key=lambda nm: (-sum(1 for p in pts if self.db.npcs[p[2]]["name"] == nm), nm))[:3]
            also = f" Also good: {C.zone_name(zs[1])}." if len(zs) > 1 else ""
            first = (f"Skinning {b['lo']}-{b['hi']} in {C.zone_name(area)}: kill and skin beasts of level "
                     f"{b['mobs'][0]}-{b['mobs'][1]} ({C.name_list(names)}). At skill {b['lo']} you can skin "
                     f"beasts up to level {max(cap, 10)}; skin everything you kill.{also}")

            def stop_note(i, n, kinds, total):
                top = sorted(kinds, key=lambda k: -kinds[k])[:2]
                return f"Stop {i} of {n}: {C.name_list([self.db.npcs[k]['name'] for k in top])} here."
            last = f"Go round again until your Skinning skill is {b['hi']}."
            steps += self.loop_steps(pts, area, faction, "Skinning", 6.0, 5, 4, first, stop_note, last)
        return steps

    # ------------------------------------------------------------------
    # First Aid
    # ------------------------------------------------------------------
    def drop_farm(self, item_id, faction, levels, mob_levels, prof, first, last, max_stops=4):
        """Farm loop on the mobs that drop an item (from the item's drop list)."""
        lo, hi = mob_levels
        mobs = [nid for nid in (self.db.items[item_id].get("npcDrops") or [])
                if not (self.db.npcs.get(nid, {}).get("rank") or 0)
                and lo <= (self.db.npcs.get(nid, {}).get("minLevel") or 0) <= hi]
        zs = self.best_zones(faction, levels, lambda a: len(self.npc_points(mobs, a)))
        if not zs:
            self.log.append(f"{faction}: no farm zone for item {item_id}")
            return [], None
        area = zs[0]
        pts = self.npc_points(mobs, area)
        item = self.db.items[item_id]["name"]

        def stop_note(i, n, kinds, total):
            top = sorted(kinds, key=lambda k: -kinds[k])[:2]
            return f"Stop {i} of {n}: {C.name_list([self.db.npcs[k]['name'] for k in top])} drop {item} here."
        f = first.format(zone=C.zone_name(area), item=item) + \
            (f" Also good: {C.zone_name(zs[1])}." if len(zs) > 1 else "")
        return self.loop_steps(pts, area, faction, prof, 6.0, max_stops, 4, f, stop_note, last), area

    def first_aid_guide(self, faction):
        P = "First Aid"
        steps = []
        farms = []
        for c in CLOTH:
            farms.append(self.drop_farm(c["item"], faction, c["levels"], c["mobs"], P,
                                        f"First Aid {c['lo']}-{c['hi']}: collect {{item}} in {{zone}}. {c['craft']}",
                                        "Go round again until you have plenty of cloth."))
        a0 = farms[0][1]
        steps += self.train_step(P, faction, "Apprentice", a0, "It comes with the Linen Bandage recipe.")
        steps += farms[0][0]
        steps += self.train_step(P, faction, "Journeyman", farms[1][1] or a0,
                                 "Also learn Heavy Linen Bandage (skill 40), then Wool Bandage (80) and "
                                 "Heavy Wool Bandage (115) when you reach them.")
        steps += farms[1][0]
        lead_in = TRIAGE[faction]
        for item_id, name, skill in FIRST_AID_BOOKS:
            steps += self.buy_step(item_id, faction, farms[2][1],
                                   f"At skill {skill}: buy {name} from {{vendor}} in {{place}}, then use it."
                                   + (" Silk Bandage (150) is taught by any First Aid trainer." if skill == 125
                                      else ""), P)
        steps += farms[2][0]
        steps += farms[3][0]
        # Artisan: the trainer sends you to the field doctor, who runs Triage.
        al, hl, _ = ARTISAN_QUESTS[P]
        for qid in ([al] if faction == "Alliance" else [hl]) + [lead_in]:
            qs = self.quest_steps(qid, faction, P)
            if qs:
                if qid == lead_in and not any(s["action"] == "COMPLETE" for s in qs):
                    # Triage is done in the doctor's tent, so the step stands at the doctor.
                    done = dict(qs[-1], action="COMPLETE",
                                note="Triage: save the wounded soldiers in the doctor's tent (bandage the most "
                                     "hurt first) before time runs out.")
                    qs.insert(len(qs) - 1, {k: done[k] for k in C.STEP_ORDER if k in done})
                steps += qs
        doc = steps[-1] if steps and steps[-1].get("questId") == lead_in else None
        if doc:
            steps.append({"action": "TRAIN", "zoneMapId": doc["zoneMapId"], "x": doc["x"], "y": doc["y"],
                          "profession": P,
                          "note": "Learn Artisan First Aid and the Heavy Mageweave, Runecloth and Heavy Runecloth "
                                  "Bandage recipes here. Your cap is now 300."})
        steps += farms[4][0]
        return steps

    # ------------------------------------------------------------------
    # Cooking
    # ------------------------------------------------------------------
    def cooking_quests(self, faction, max_skill=224):
        """Cooking quests from the data: the cooking quest list plus every quest
        that rewards a cooking recipe, that this faction can do."""
        db = self.db
        ids = {qid for qid, q in db.quests.items() if q.get("zoneOrSort") == -304}
        for it in db.items.values():
            if it.get("class") == 9 and it.get("subClass") == 5:
                ids |= set(it.get("questRewards") or [])
        out = []
        for qid in sorted(ids):
            q = db.quest(qid)
            if not q or not db.faction_ok(qid, faction):
                continue
            rs = q.get("requiredSkill")
            if isinstance(rs, list) and len(rs) > 1 and (rs[1] or 0) > max_skill:
                continue
            if q.get("requiredClasses"):
                continue
            out.append(qid)
        return out

    def ordered_quests(self, faction, qids, prof):
        """Quest steps in level order, keeping only quests whose prerequisites
        come earlier in the same list."""
        db = self.db
        built, done, steps = {}, set(), []
        # Bring in the quests that lead to these (a recipe quest's earlier
        # chain steps), a few links back.
        want = set(qids)
        for _ in range(3):
            for qid in list(want):
                q = db.quest(qid)
                group = [p for p in q["preQuestGroup"] or [] if db.quest(p) and db.faction_ok(p, faction)]
                single = [p for p in q["preQuestSingle"] or [] if db.quest(p) and db.faction_ok(p, faction)]
                want |= set(group)
                if single and not any(p in want for p in single):
                    want.add(single[0])
        def zone_of(i):
            z = db.quest(i)["zoneOrSort"] or 0
            return z if z > 0 else 0

        qids = sorted(want, key=lambda i: ((db.quest(i)["questLevel"] or 0) // 8, C.continent(zone_of(i)),
                                           zone_of(i), db.quest(i)["questLevel"] or 0, i))
        progress = True
        pending = list(qids)
        while pending and progress:
            progress = False
            for qid in list(pending):
                q = db.quest(qid)
                single = [p for p in q["preQuestSingle"] or [] if db.quest(p) and db.faction_ok(p, faction)]
                group = [p for p in q["preQuestGroup"] or [] if db.quest(p) and db.faction_ok(p, faction)]
                if (single and not any(p in done for p in single)) or (group and not all(p in done for p in group)):
                    continue
                pending.remove(qid)
                progress = True
                qs = self.quest_steps(qid, faction, prof)
                if qs:
                    steps += qs
                    done.add(qid)
                    built[qid] = qs
        for qid in pending:
            self.log.append(f"{faction} {prof}: quest {qid} {db.quest(qid)['name']} left out (prerequisite "
                            f"not in this guide)")
        return steps, built

    def cooking_guide(self, faction):
        P = "Cooking"
        steps = []
        meat, area0 = self.drop_farm_multi(COOK_START_MEAT, faction, (1, 14), (1, 12), P,
                                           "Cooking 1-50 in {zone}: collect {items}. Cook Charred Wolf Meat or "
                                           "Roasted Boar Meat (the trainer teaches both) until your skill is 50.",
                                           "Go round again if you need more meat.")
        steps += self.train_step(P, faction, "Apprentice", area0 or (12 if faction == "Alliance" else 14))
        steps += meat
        steps += self.train_step(P, faction, "Journeyman", area0 or (12 if faction == "Alliance" else 14),
                                 "Also learn the new recipes the trainer has for your skill.")
        qs, _ = self.ordered_quests(faction, self.cooking_quests(faction), P)
        if qs:
            qs[0]["note"] = "Cooking quests, by level: each gives a recipe. " + qs[0]["note"]
        steps += qs
        near = 331 if faction == "Alliance" else 405
        steps += self.buy_step(EXPERT_COOKBOOK, faction, near,
                               "At skill 125: buy the Expert Cookbook from {vendor} in {place} and use it "
                               "(your cap goes to 225).", P)
        steps += self.recipe_block(faction, [r for r in COOK_RECIPES if r[2] < 225], P)
        al, hl, art = ARTISAN_QUESTS[P]
        for qid in ([al] if faction == "Alliance" else [hl]) + [art]:
            steps += self.quest_steps(qid, faction, P) or []
        if steps and steps[-1].get("questId") == art:
            last = steps[-1]
            steps.append({"action": "TRAIN", "zoneMapId": last["zoneMapId"], "x": last["x"], "y": last["y"],
                          "profession": P, "note": "Learn Artisan Cooking here. Your cap is now 300."})
        steps += self.recipe_block(faction, [r for r in COOK_RECIPES if r[2] >= 225], P)
        return steps

    def drop_farm_multi(self, items, faction, levels, mob_levels, prof, first, last):
        lo, hi = mob_levels
        mobs = sorted({nid for i in items for nid in (self.db.items[i].get("npcDrops") or [])
                       if not (self.db.npcs.get(nid, {}).get("rank") or 0)
                       and lo <= (self.db.npcs.get(nid, {}).get("minLevel") or 0) <= hi})
        zs = self.best_zones(faction, levels, lambda a: len(self.npc_points(mobs, a)))
        if not zs:
            return [], None
        area = zs[0]
        pts = self.npc_points(mobs, area)
        names = C.name_list([self.db.items[i]["name"] for i in items])

        def stop_note(i, n, kinds, total):
            top = sorted(kinds, key=lambda k: -kinds[k])[:2]
            return f"Stop {i} of {n}: {C.name_list([self.db.npcs[k]['name'] for k in top])} here."
        return self.loop_steps(pts, area, faction, prof, 6.0, 4, 4, first.format(zone=C.zone_name(area), items=names),
                               stop_note, last), area

    def recipe_block(self, faction, recipes, prof):
        steps = []
        farmed = set()
        for rid, dish, skill, ingredient in recipes:
            v = self.vendor_for(rid, faction)
            if not v:
                self.log.append(f"{faction} {prof}: no vendor for {dish}")
                continue
            steps += self.buy_step(rid, faction, v[2],
                                   f"At skill {skill}: buy Recipe: {dish} from {{vendor}} in {{place}}.", prof)
            if ingredient in farmed:
                continue
            farmed.add(ingredient)
            item = self.db.items[ingredient]
            mobs = item.get("npcDrops") or []
            lv = sorted(self.db.npcs[m].get("minLevel") or 0 for m in mobs if m in self.db.npcs)
            if not lv:
                continue
            mid = lv[len(lv) // 2]
            band = (max(1, mid - 6), min(60, mid + 6))
            farm, _ = self.drop_farm(ingredient, faction, (band[0] - 3, band[1] + 3), band, prof,
                                     f"Collect {{item}} in {{zone}} for {dish} (and the other dishes that use it). "
                                     f"Cook until it stops giving skill.",
                                     "Go round again if you need more.", max_stops=3)
            steps += farm
        return steps

    # ------------------------------------------------------------------
    # Fishing
    # ------------------------------------------------------------------
    def fishing_spots(self, faction):
        """Fishermen and fishing trainers stand at the water: [(band, area, x, y, npc name)]."""
        out = []
        for nid, n in sorted(self.db.npcs.items()):
            if (n.get("subName") or "") not in TRAINER_TITLES["Fishing"] | {"Superior Fisherman"}:
                continue
            if not C.friendly(self.db, nid, faction) and not C.friendly(self.db, nid, "Both"):
                continue
            for area, x, y in C.spawn_list(self.db, "npc", nid):
                if area not in C.ZONES or not C.safe_for(area, faction):
                    continue
                zlo = C.ZONES[area][1]
                for band in FISH_BANDS:
                    if band[2] <= zlo < band[3]:
                        out.append((band, area, x, y, n["name"]))
        return out

    def fishing_guide(self, faction):
        P = "Fishing"
        steps = []
        spots = self.fishing_spots(faction)
        starts = [s for s in spots if s[0] == FISH_BANDS[0]]
        start_area = starts[0][1] if starts else (12 if faction == "Alliance" else 14)
        steps += self.train_step(P, faction, "Apprentice", start_area, "You also need a Fishing Pole (next step).")
        steps += self.buy_step(FISHING_POLE, faction, start_area, "Buy a Fishing Pole from {vendor} in {place}.", P)
        pools = {}
        for oid, o in self.db.objects.items():
            if (o.get("name") or "").endswith("School") and o.get("name") != "School of Tastyfish":
                for area, x, y in C.spawn_list(self.db, "object", oid):
                    pools.setdefault(area, []).append((x, y, o["name"]))
        for bi, band in enumerate(FISH_BANDS):
            if band[0] == 75:
                steps += self.fishing_quests(faction)
                steps += self.train_step(P, faction, "Journeyman", start_area)
            if band[0] == 150:
                lvl = self.db.items[EXPERT_FISHING].get("requiredLevel") or 1
                steps += self.buy_step(EXPERT_FISHING, faction, 33,
                                       f"At skill 125 (and level {lvl}): buy Expert Fishing - The Bass and You from "
                                       "{vendor} in {place} and read it (your cap goes to 225).", P)
            if band[0] == 225:
                al, hl, art = ARTISAN_QUESTS[P]
                for qid in ([al] if faction == "Alliance" else [hl]) + [art]:
                    steps += self.quest_steps(qid, faction, P) or []
                if steps and steps[-1].get("questId") == art:
                    last = steps[-1]
                    steps.append({"action": "TRAIN", "zoneMapId": last["zoneMapId"], "x": last["x"],
                                  "y": last["y"], "profession": P,
                                  "note": "Learn Artisan Fishing from Nat Pagle. Your cap is now 300."})
            here = [s for s in spots if s[0] == band]
            here.sort(key=lambda s: (s[1] != start_area, C.ZONES[s[1]][3] == "C", C.ZONES[s[1]][1], s[1], s[4]))
            seen = set()
            picked = []
            for s in here:
                if s[1] in seen:
                    continue
                seen.add(s[1])
                picked.append(s)
            for i, (_, area, x, y, who) in enumerate(picked[:3]):
                lead = (f"Fishing {band[0]}-{band[1]}: " if i == 0 else "Or: ")
                steps.append(self.step("TRAVEL", area, x, y, radius=LOOP_RADIUS, profession=P,
                                       optional=True if i else None,
                                       note=f"{lead}fish in the water by {who} in {C.zone_name(area)} until your "
                                            f"Fishing skill is {band[1]}."
                                            + (" Fish here or at one of the next spots." if i == 0 and len(picked) > 1
                                               else "")))
                pts = pools.get(area)
                if pts:
                    stops = C.clusters(pts, 5.0, 1, 3)
                    if stops:
                        rep, group = stops[0]
                        steps.append(self.step("TRAVEL", area, rep[0], rep[1], radius=LOOP_RADIUS, profession=P,
                                               optional=True,
                                               note=f"{group[0][2]} pools show up around here: fish from "
                                                    f"them for better catches."))
        return steps

    def fishing_quests(self, faction):
        """Fishing quests from the data that aren't the Artisan or contest ones."""
        others = [qid for qid, q in self.db.quests.items() if q.get("zoneOrSort") == -101
                  and qid not in ARTISAN_QUESTS["Fishing"] and qid not in CONTEST_QUESTS
                  and not (q.get("requiredLevel") or 0) >= 55 and self.db.faction_ok(qid, faction)]
        qs, _ = self.ordered_quests(faction, others, "Fishing")
        if qs:
            qs[0]["note"] = "Fishing quest: " + qs[0]["note"]
        return qs

    def contest_guide(self):
        """The Stranglethorn fishing contest in Booty Bay."""
        P = "Fishing"
        steps = []
        riggle = self.entity_spot("npc", 15077, "Both")
        if not riggle:
            self.log.append("contest: no Riggle Bassbait position")
            return []
        steps.append(self.step("TRAVEL", riggle[0], riggle[1], riggle[2], radius=LOOP_RADIUS, profession=P,
                               note="Be in Booty Bay when Riggle Bassbait starts the Stranglethorn fishing contest "
                                    "(he announces it to the zone). Bring a fishing pole and bait."))
        for qid in (8194, 8193):
            qs = self.quest_steps(qid, "Both", P)
            if not qs:
                continue
            acc, *mid, tin = qs
            steps.append(acc)
        pts = []
        for oid in self.node_ids("School of Tastyfish"):
            for p in self.db.spawns("object", oid).get(33, []):
                pts.append((p[0], p[1], "School of Tastyfish"))

        def stop_note(i, n, kinds, total):
            return f"Stop {i} of {n}: look for School of Tastyfish pools along this shore."
        steps += self.loop_steps(pts, 33, "Both", P, 5.0, 8, 2,
                                 "Fish from the Tastyfish schools for Speckled Tastyfish. You need 40 to win the "
                                 "contest; the rare fish also turn up here.",
                                 stop_note, "Hand in your fish as soon as you have 40: the first one back wins.",
                                 start_near=(riggle[1], riggle[2]))
        for qid in (8193, 8194):
            qs = self.quest_steps(qid, "Both", P)
            if qs:
                steps.append(qs[-1])
        for qid in (8221, 8224, 8225):
            qs = self.quest_steps(qid, "Both", P, optional=True)
            if qs:
                acc = qs[0]
                acc["note"] = (f"If you caught one, give it to Fishbot 5000 for a reward. " + acc["note"])
                steps += [acc, qs[-1]]
        return steps

    # ------------------------------------------------------------------
    # Gathering routes
    # ------------------------------------------------------------------
    def gathering_routes(self):
        bands = [(10, 20), (20, 30), (30, 40), (40, 50), (50, 60)]
        guides = []
        for kind, names, prof in (("ore", ORES, "Mining"), ("herb", HERBS, "Herbalism")):
            for band in bands:
                chosen = {}
                for faction in FACTIONS:
                    # Each zone goes in the band its level range sits in.
                    zs = [a for a in self.zones_for(faction, band)
                          if band[0] <= (C.ZONES[a][1] + C.ZONES[a][2]) / 2 < band[1]]
                    scored = sorted(((len({(p[0], p[1]) for p in self.node_points(names, a)}), a) for a in zs),
                                    reverse=True)
                    for c, a in scored[:2]:
                        if c:
                            chosen.setdefault(a, set()).add(faction)
                for area, facs in sorted(chosen.items(), key=lambda kv: (C.ZONES[kv[0]][1], kv[0])):
                    side = C.ZONES[area][3]
                    gf = "Both" if side == "C" else ("Alliance" if side == "A" else "Horde")
                    gid = f"professions_route_{kind}_{band[0]}_{area}"
                    if any(g["id"] == gid for g, _ in guides):
                        continue
                    pts = self.node_points(names, area)
                    noun = "ore" if kind == "ore" else "herb"
                    zn = C.zone_name(area)

                    def stop_note(i, n, kinds, total):
                        top = [k for k, _ in sorted(kinds.items(), key=lambda kv: (-NODE_SKILL[kv[0]], kv[0]))]
                        top = sorted(top, key=lambda k: -kinds[k])[:3]
                        return f"Stop {i} of {n}: {C.name_list(top)} ({total} spots)."
                    first = (f"{zn} {noun} loop: {VERB[prof]} everything along the way. Stops you can't "
                             f"gather yet are skipped.")
                    last = "Back to stop 1 for another round; nodes respawn while you loop."
                    steps = self.loop_steps(pts, area, gf, prof, 4.0, 12, 3, first, stop_note, last,
                                            min_skill_of=lambda kinds: min(NODE_SKILL[k] for k in kinds))
                    if len(steps) < 3:
                        continue
                    title = f"{zn} {noun} loop ({band[0]}-{band[1]})"
                    guides.append((dict(id=gid, title=title, category=CAT_ROUTES, faction=gf, minLevel=band[0],
                                        maxLevel=band[1], pack=PACK_ID, repeatable=True, protected=True), steps))
        return guides

    # ------------------------------------------------------------------
    def add_craft_quests(self, guides):
        """CRAFT_QUESTS into the 1-300 crafting guides (faction "Both"): optional steps for
        the faction that can take each quest, after the stage that reaches its skill."""
        by_prof = {g["id"]: (g, steps) for g, steps in guides}
        for prof, qids in CRAFT_QUESTS.items():
            g, steps = by_prof[f"professions_crafting_{prof.lower()}"]
            for qid in qids:
                q = self.db.quest(qid)
                need = (q.get("requiredSkill") or [0, 0])[1] or 0
                rewards = [it["name"] for it in self.db.items.values() if qid in (it.get("questRewards") or [])]
                for faction in FACTIONS:
                    qs = self.quest_steps(qid, faction, prof, optional=True)
                    if not qs:
                        continue
                    for s in qs:
                        s["faction"] = faction
                        if need > 1:
                            s["minSkill"] = need
                    qs[0]["note"] = (f"At {prof} {need} ({faction}): " + qs[0]["note"]
                                     + (f" It rewards {C.name_list(rewards)}." if rewards else ""))
                    qs = self.more.crafted_note([{k: s[k] for k in C.STEP_ORDER if k in s} for s in qs], prof)
                    at = next((i + 1 for i, s in enumerate(steps) if s.get("action") == "SKILL_TARGET"
                               and (s.get("skillTarget") or 0) >= need), len(steps))
                    steps[at:at] = qs

    def build(self):
        prof_guides = {f: [] for f in FACTIONS}
        fish_guides = {f: [] for f in FACTIONS}
        for faction in FACTIONS:
            fs = faction.lower()
            for prof, fn in (("Mining", lambda f: self.gathering_guide("Mining", f, MINING_PLAN)),
                             ("Herbalism", lambda f: self.gathering_guide("Herbalism", f, HERB_PLAN)),
                             ("Skinning", self.skinning_guide), ("First Aid", self.first_aid_guide)):
                steps = fn(faction)
                gid = f"professions_{prof.lower().replace(' ', '')}_{fs}"
                prof_guides[faction].append((dict(id=gid, title=f"{prof} (1-300)", category=CAT_PROF,
                                                  faction=faction, minLevel=1, maxLevel=60, pack=PACK_ID,
                                                  protected=True), steps))
            for prof, fn in (("Cooking", self.cooking_guide), ("Fishing", self.fishing_guide)):
                steps = fn(faction)
                gid = f"professions_{prof.lower()}_{fs}"
                fish_guides[faction].append((dict(id=gid, title=f"{prof} (1-300)", category=CAT_FISH,
                                                  faction=faction, minLevel=1, maxLevel=60, pack=PACK_ID,
                                                  protected=True), steps))
        contest = [(dict(id="professions_fishing_contest", title="Stranglethorn fishing contest",
                         category=CAT_FISH, faction="Both", minLevel=10, maxLevel=60, pack=PACK_ID,
                         repeatable=True, protected=True),
                    self.contest_guide())]
        self.files = {
            "Professions_Alliance.lua": prof_guides["Alliance"],
            "Professions_Horde.lua": prof_guides["Horde"],
            "FishingCooking_Alliance.lua": fish_guides["Alliance"],
            "FishingCooking_Horde.lua": fish_guides["Horde"],
            "FishingContest.lua": contest,
            "GatheringRoutes.lua": self.gathering_routes(),
            "CraftingStarter.lua": crafting_starters(),
        }
        more = M.More(self, self.att)
        self.more = more
        self.files["EndgameCrafts.lua"] = more.endgame_guides()
        self.files["Specializations.lua"] = more.spec_guides()
        self.files["RecipeVendors.lua"] = more.vendor_guides()
        self.files["Lockpicking.lua"] = more.lockpicking_guides()
        extra = X.Extra(more)
        self.files["EnchantingEngineering.lua"] = [extra.enchanting_guide(), extra.engineering_guide()]
        self.report = extra.report
        apply_adaptive(self.files)
        apply_guide_steps(self.files)
        extra.first_aid_forever(self.files)
        X.add_disenchant_steps(self.files)
        self.add_craft_quests(self.files["CraftingStarter.lua"])
        for name, guides in self.files.items():
            for g, s in guides:
                assert s, f"{g['id']} has no steps"

    def write(self):
        FOLDER.mkdir(parents=True, exist_ok=True)
        ids = []
        for name, guides in self.files.items():
            (FOLDER / name).write_text(C.file_lua(f"{ADDON}/{name}", GEN, guides))
            ids += [g["id"] for g, _ in guides]
        pack = ["-- " + ADDON + "/Pack.lua",
                f"-- Generated by {GEN}. Announces the pack to AetherGuide's pack list (AetherGuide 2.0 and newer).",
                "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end",
                "if not AetherGuide.RegisterPack then return end",
                "",
                "AetherGuide:RegisterPack({",
                f"    id = {C.lua_val(PACK_ID)},",
                f"    title = {C.lua_val(PACK_TITLE)},",
                f"    version = {C.lua_val(PACK_VERSION)},",
                '    kind = "pack",',
                f"    addon = {C.lua_val(ADDON)},",
                "    routeSchema = 2,",
                "    guides = {"]
        pack += [f"        {C.lua_val(i)}," for i in ids]
        pack += ["    },", "})", ""]
        (FOLDER / "Pack.lua").write_text("\n".join(pack))
        (FOLDER / "ProfessionData.lua").write_text(self.more.data_lua(NODE_SKILL))
        toc = [
            "## Interface: 16001",
            "## Title: AetherGuide - Professions pack",
            "## Notes: Profession guides (Mining, Herbalism, Skinning, First Aid, Cooking, Fishing, crafting, "
            "Lockpicking), endgame crafts, specializations, recipe vendors, enchants by slot, engineering "
            "schematics, herb and ore gathering loops, and the Stranglethorn fishing contest.",
            "## Author: Jon",
            f"## Version: {PACK_VERSION}",
            "## Dependencies: AetherGuide",
            "## X-Part-Of: AetherGuide",
            f"## X-AetherGuide-MinEngine: {MIN_ENGINE}",
            "## LoadOnDemand: 1",
            "## IconTexture: Interface\\Icons\\Trade_Mining",
            "",
            "## Category: Quests & Leveling",
            "",
        ] + list(self.files) + ["ProfessionData.lua", "Pack.lua", ""]
        (FOLDER / f"{ADDON}.toc").write_text("\n".join(toc))
        return ids


CONTEST_QUESTS = {8193, 8194, 8221, 8224, 8225, 8228, 8229}


def _add_requirements(db, faction, step):
    """pre, preNeed, excl and minLevel on an ACCEPT step, like the campaign."""
    q = db.quest(step["questId"])
    fac = faction if faction != "Both" else None

    def ok(p):
        return db.quest(p) and (fac is None or db.faction_ok(p, fac))
    group = [p for p in (q["preQuestGroup"] or []) if ok(p)]
    single = [p for p in (q["preQuestSingle"] or []) if ok(p)]
    if group:
        step["pre"], step["preNeed"] = group, len(group)
    elif single:
        step["pre"], step["preNeed"] = single, 1
    excl = [e for e in (q["exclusiveTo"] or []) if ok(e)]
    if excl:
        step["excl"] = excl
    if (q["requiredLevel"] or 0) > 1:
        step["minLevel"] = q["requiredLevel"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att", required=True, help="AllTheThings checkout (read as text)")
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    pack = Pack(db, M.ATT(args.att))
    pack.build()
    ids = pack.write()
    for name, guides in pack.files.items():
        print(f"{name}:")
        for g, s in guides:
            print(f"  {g['id']:<45} {len(s):4d} steps  {g['title']}")
    print(f"{len(ids)} guides")
    for line in getattr(pack, "report", []):
        print("  " + line)
    if pack.log:
        print("Left out:")
        for line in sorted(set(pack.log)):
            print("  " + line)


if __name__ == "__main__":
    main()
