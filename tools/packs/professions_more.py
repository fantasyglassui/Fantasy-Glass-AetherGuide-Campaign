"""The 4.0 parts of the Professions pack, built by tools/packs/professions.py.

- Endgame crafts (one guide per profession; you pick the rare or epic craft at level 55+): where the
  recipe comes from (vendor, quest, the monsters or objects that drop it), the
  skill it needs, learning it and making it. The materials aren't in the data:
  the engine reads them from the game (the profession window or the recipe's
  tooltip) and shows where each comes from with the pack's material table.
- Specializations: Armorsmith or Weaponsmith (and the master weaponsmith
  quests), Gnomish or Goblin Engineering, the three Leatherworking paths, as
  route choices; and the transmute recipes for Alchemy.
- Recipe vendors: every recipe a vendor sells, per profession and faction, in
  order of the skill it needs. Which vendors have limited stock, and when it
  comes back, is learned in game (the engine notes it at the merchant).
- Lockpicking (Rogues): the footlockers and strongboxes AllTheThings lists
  with the skill they need, as loops through their spawn points.
- ProfessionData.lua: the tables the engine's profession helpers read
  (AetherGuide:RegisterProfessionData): reagents of the 1-300 guides' recipes,
  where every trade good and reagent comes from, recipe vendors, world-drop
  recipes, gathering node names and items with a cooldown.

Sources: QuestieDB (quests, NPCs, objects, items, spawns, vendors, drops) and
AllTheThings' Forever database (recipe item to spell, the skill each recipe
needs, item quality, lockpicking objects and the skill they need), read as
text. Reagents per craft for the leveling recipes come from the checked
ledger tools/offline_checks/CraftingSources.csv. No prices: the engine only
shows prices the player has seen at the auction house or a merchant.
"""
import collections
import csv
import pathlib
import re

import common as C

CRAFT_PROFS = ["Alchemy", "Blacksmithing", "Enchanting", "Engineering", "Leatherworking", "Tailoring", "Cooking"]
GEAR_PROFS = ["Blacksmithing", "Engineering", "Leatherworking", "Tailoring"]
PREFIX = {"Alchemy": "Recipe", "Blacksmithing": "Plans", "Enchanting": "Formula", "Engineering": "Schematic",
          "Leatherworking": "Pattern", "Tailoring": "Pattern", "Cooking": "Recipe", "First Aid": "Manual"}
ATT_FILES = {"alchemy": "Alchemy", "blacksmithing": "Blacksmithing", "enchanting": "Enchanting",
             "engineering": "Engineering", "leatherworking": "Leatherworking", "tailoring": "Tailoring",
             "cooking": "Cooking", "first aid": "First Aid"}
LEDGER = C.ROOT / "tools" / "offline_checks" / "CraftingSources.csv"
CAT_ENDGAME = "Endgame crafts: {prof}"
CAT_SPEC = "Specializations"
CAT_VENDORS = "Recipe vendors"
WORLD_DROP = 8          # more kinds of monster than this drop it: a world drop
ENDGAME_LEVEL = 55      # crafted items you wear from this level
ENDGAME_QUALITY = 3     # rare and epic


# --------------------------------------------------------------------------
# AllTheThings (read as text, nothing executed)
# --------------------------------------------------------------------------
class ATT:
    def __init__(self, root):
        base = pathlib.Path(root) / ".contrib" / ".db" / "forever"
        self.base = base
        self.recipe_spell, self.recipe_prof = {}, {}
        for f in sorted((base / "profession db").glob("*.lua")):
            prof = ATT_FILES.get(f.stem)
            for item, spell in re.findall(r"^i\((\d+),\s*(\d+)\b", f.read_text(), re.M):
                if int(item) and prof:
                    self.recipe_spell[int(item)] = int(spell)
                    self.recipe_prof[int(item)] = prof
        self.skill, self.spell_name = {}, {}
        text = (base / ".config" / "exports" / "Skill Level Requirements.lua").read_text()
        for spell, lvl, name in re.findall(r"^\s*\[(\d+)\] = (\d+),\s*-- (.+?)\s*$", text, re.M):
            self.skill[int(spell)] = int(lvl)
            self.spell_name[int(spell)] = name
        self.items = {}
        text = (base / ".config" / "exports" / "ItemDB.lua").read_text()
        for iid, body in re.findall(r"^\[(\d+)\]=\{(.*)\},$", text, re.M):
            d = {}
            for k, v in re.findall(r"(\w+)=(\d+)", body):
                d[k] = int(v)
            m = re.search(r'name="((?:[^"\\]|\\.)*)"', body)
            d["name"] = m.group(1).replace('\\"', '"') if m else None
            self.items[int(iid)] = d
        self.locks = []   # (object id, name, skill, races or None, has cost)
        for f in sorted((base / "zones").rglob("*.lua")):
            text = f.read_text()
            for start in [m.start() for m in re.finditer(r"lockpicking\(\{", text)]:
                depth, j = 0, start
                while True:
                    if text[j] == "(":
                        depth += 1
                    elif text[j] == ")":
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                block = text[start:j]
                for m in re.finditer(r"o\((\d+), \{\s*-- ([^\n]+)\n(.*?)learnedAt = (\d+)", block, re.S):
                    body = m.group(3)
                    races = re.search(r"races = (\w+)", body)
                    self.locks.append((int(m.group(1)), C.att_name(m.group(2).strip()), int(m.group(4)),
                                       races.group(1) if races else None, "cost =" in body))


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def lua(v, indent=""):
    """Lua for the data table: dicts with identifier keys or integer keys, lists, numbers, strings."""
    if isinstance(v, dict):
        if not v:
            return "{}"
        parts = []
        for k in sorted(v, key=lambda k: (isinstance(k, str), k)):
            key = f"[{k}]" if isinstance(k, int) else k if re.match(r"^[A-Za-z_]\w*$", k) else f"[{C.lua_val(k)}]"
            parts.append(f"{key} = {lua(v[k])}")
        return "{ " + ", ".join(parts) + " }"
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua(x) for x in v) + " }"
    return C.lua_val(v)


def side_of(db, nid):
    f = (db.npcs.get(nid) or {}).get("friendlyToFaction") or ""
    a, h = "A" in f, "H" in f
    return "Both" if a == h else "Alliance" if a else "Horde"


class More:
    def __init__(self, pack, att):
        self.p, self.db, self.att = pack, pack.db, att
        self.byname = collections.defaultdict(list)
        for iid, it in self.db.items.items():
            self.byname[it.get("name")].append(iid)
        self.npc_table = {}           # npc id -> {name, map, x, y, side}
        self.log = pack.log

    # -- places ---------------------------------------------------------
    def place(self, area):
        if area in self.db.dungeons:
            return self.db.dungeons[area][0]
        if area in self.db.dungeon_area:
            return self.db.dungeons[self.db.dungeon_area[area]][0]
        return {493: "Moonglade"}.get(area) or C.zone_name(area)

    def best_spawn(self, kind, ids):
        """(area, x, y, id) of the spawn in the area where these have most spawns, at the busiest spot."""
        by_area = collections.defaultdict(list)
        for eid in ids:
            for area, x, y in C.spawn_list(self.db, kind, eid):
                if area in self.db.area_to_map:
                    by_area[area].append((x, y, eid))
        if not by_area:
            return None
        area = max(by_area, key=lambda a: (len(by_area[a]), a in C.ZONES or a in C.CITIES, -a))
        rep = C.clusters(by_area[area], 5.0, 1, 1)[0][0]
        return area, rep[0], rep[1], rep[2]

    def npc_ref(self, nid):
        """Add an NPC to the data table (name, where, side) and return its id, or None without a spawn."""
        if nid in self.npc_table:
            return nid
        spot = self.best_spawn("npc", [nid])
        if not spot:
            return None
        area, x, y, _ = spot
        self.npc_table[nid] = {"name": self.db.npcs[nid]["name"], "map": self.db.area_to_map[area],
                               "x": round(x, 2), "y": round(y, 2), "zone": self.place(area),
                               "side": side_of(self.db, nid)}
        return nid

    def vendors_of(self, item_id):
        """[(npc id, area, x, y, side)] for vendors of the item with a spawn, cities and zones first."""
        out = []
        for nid in sorted((self.db.items.get(item_id) or {}).get("vendors") or []):
            pts = [p for p in C.spawn_list(self.db, "npc", nid) if p[0] in self.db.area_to_map]
            if not pts:
                continue
            pts.sort(key=lambda p: (p[0] not in C.CITIES and p[0] not in C.ZONES, p))
            out.append((nid, pts[0][0], pts[0][1], pts[0][2], side_of(self.db, nid)))
        return out

    def item_name(self, iid):
        return (self.db.items.get(iid) or {}).get("name") or (self.att.items.get(iid) or {}).get("name") \
            or f"item {iid}"

    def step(self, action, area, x, y, **f):
        return self.p.step(action, area, x, y, **f)

    @staticmethod
    def bare(action, **f):
        s = {"action": action}
        s.update({k: v for k, v in f.items() if v is not None})
        return s

    def recipe_items(self, prof):
        return sorted(i for i, p in self.att.recipe_prof.items() if p == prof and i in self.db.items)

    # -- leveling recipe reagents (the checked ledger) -------------------
    def ledger_recipes(self):
        out = {}
        for r in csv.DictReader(LEDGER.open(encoding="utf-8")):
            prof = r["profession"].title().replace("First Aid", "First Aid")
            items = []
            for part in r["reagents_per_craft"].split(","):
                m = re.match(r"\s*(\d+) (.+?)\s*$", part)
                ids = [i for i in self.byname.get(m.group(2), [])] if m else []
                if not ids:
                    ids = [i for i, d in self.att.items.items() if m and d.get("name") == m.group(2)]
                if len(ids) != 1:
                    self.log.append(f"ledger: reagent {part.strip()!r} of {r['recipe']} isn't one item in the data")
                    items = None
                    break
                items.append([ids[0], int(m.group(1))])
            if items:
                out[int(r["spell_id"])] = {"name": r["recipe"], "profession": prof, "reagents": items,
                                           "from": int(r["from_skill"]), "to": int(r["target_skill"])}
                # 4.5: the item it makes (same name), for the engine's crafting queues.
                made = sorted(self.byname.get(r["recipe"], []))
                if len(made) == 1:
                    out[int(r["spell_id"])]["makes"] = made[0]
        return out

    # -- where materials come from ----------------------------------------
    def sources(self, item_ids):
        out = {}
        for iid in sorted(item_ids):
            it = self.db.items.get(iid) or {}
            src = {}
            vend = [self.npc_ref(v[0]) for v in self.vendors_of(iid)[:6]]
            vend = [v for v in vend if v]
            if vend:
                src["vendors"] = vend
            objs = sorted({self.db.objects[o]["name"] for o in it.get("objectDrops") or []
                           if o in self.db.objects and self.db.objects[o].get("name")})
            if objs:
                src["objects"] = objs[:4]
            drops = [n for n in it.get("npcDrops") or [] if n in self.db.npcs]
            if drops:
                spawns = {n: len(C.spawn_list(self.db, "npc", n)) for n in drops}
                top = sorted(drops, key=lambda n: (-spawns[n], n))[:3]
                src["drops"] = [self.db.npcs[n]["name"] for n in top]
                src["dropCount"] = len(drops)
                spot = self.best_spawn("npc", top)
                if spot:
                    src["dropZone"] = self.place(spot[0])
            if src:
                out[iid] = src
        return out

    # ------------------------------------------------------------------
    # Endgame crafts
    # ------------------------------------------------------------------
    def crafted_by(self, recipe_id):
        it = self.db.items[recipe_id]
        m = re.match(r"(?:Plans|Pattern|Schematic|Formula|Recipe|Manual): (.+)$", it.get("name") or "")
        if not m:
            return None
        made = [j for j in self.byname.get(m.group(1), []) if (self.db.items[j].get("class") in (2, 4))]
        return made[0] if made else None

    def recipe_source_steps(self, recipe_id, prof):
        """Steps to get a recipe, and a sentence saying where it comes from."""
        it = self.db.items[recipe_id]
        rname = it["name"]
        steps, says = [], []
        vends = self.vendors_of(recipe_id)
        sides = {}
        for nid, area, x, y, side in vends:
            sides.setdefault(side, (nid, area, x, y))
        for side in ("Both", "Alliance", "Horde"):
            if side not in sides or (side != "Both" and "Both" in sides):
                continue
            nid, area, x, y = sides[side]
            who = self.db.npcs[nid]["name"]
            steps.append(self.step("BUY", area, x, y, itemId=recipe_id, count=1, profession=prof,
                                   faction=None if side == "Both" else side,
                                   note=f"Buy {rname} from {who} in {self.place(area)}."))
            says.append(f"{who} in {self.place(area)} sells it")
        for qid in sorted(it.get("questRewards") or []):
            for faction in ("Alliance", "Horde"):
                qs = self.quest_chain(qid, faction, prof)
                if qs:
                    steps += qs
                    says.append(f"it's the reward of {self.db.quest(qid)['name']}")
                    if all(s.get("faction") is None for s in qs):
                        break
        drops = [n for n in it.get("npcDrops") or [] if n in self.db.npcs]
        if drops and len(drops) <= WORLD_DROP:
            spot = self.best_spawn("npc", drops)
            nset = sorted({self.db.npcs[n]["name"] for n in drops})
            names = C.name_list(nset[:3])
            verb = "drops" if len(nset) == 1 else "drop"
            areas = sorted({a for n in drops for a in self.db.spawns("npc", n)})
            if spot:
                area, x, y, nid = spot
                steps.append(self.step("TRAVEL", area, x, y, profession=prof, radius=30,
                                       note=f"{rname} drops from {names} in {self.place(area)}. "
                                            f"It doesn't always drop; it can also turn up at the auction house."))
                says.append(f"{names} in {self.place(area)} {verb} it")
            elif areas:
                says.append(f"{names} in {self.place(areas[0])} {verb} it")
            else:
                says.append(f"{names} {verb} it")
        elif drops:
            says.append(f"it's a world drop from {len(drops)} kinds of monster; look at the auction house too")
        objs = [o for o in it.get("objectDrops") or [] if o in self.db.objects]
        if objs:
            spot = self.best_spawn("object", objs)
            if spot:
                area, x, y, oid = spot
                oname = self.db.objects[oid]["name"]
                steps.append(self.step("TRAVEL", area, x, y, profession=prof, radius=30,
                                       note=f"{rname} can be found in {oname} in {self.place(area)}."))
                says.append(f"it can be found in {oname} in {self.place(area)}")
        return steps, says

    def quest_chain(self, qid, faction, prof):
        """Steps for a quest and the quests before it (one path), for one faction, or None."""
        chain, q = [qid], qid
        for _ in range(8):
            quest = self.db.quest(q)
            pre = [p for p in (quest.get("preQuestSingle") or []) + (quest.get("preQuestGroup") or [])
                   if self.db.quest(p) and self.db.faction_ok(p, faction)]
            if not pre:
                break
            q = pre[0]
            chain.insert(0, q)
        if not self.db.faction_ok(qid, faction):
            return None
        out = []
        for c in chain:
            qs = self.p.quest_steps(c, faction, prof)
            if not qs:
                return None
            out += qs
        both = all(self.db.faction_ok(c, "Alliance") and self.db.faction_ok(c, "Horde") for c in chain)
        if not both:
            for s in out:
                s["faction"] = faction
        return [{k: s[k] for k in C.STEP_ORDER if k in s} for s in out]

    def endgame_guides(self):
        """One guide per profession; you pick the craft you want from its list
        (a route choice), and the guide shows only that craft's steps."""
        guides = []
        for prof in GEAR_PROFS:
            crafts = []
            for rid in self.recipe_items(prof):
                made = self.crafted_by(rid)
                if not made:
                    continue
                mi = self.db.items[made]
                q = (self.att.items.get(made) or {}).get("q") or 0
                if (mi.get("requiredLevel") or 0) < ENDGAME_LEVEL or q < ENDGAME_QUALITY:
                    continue
                spell = self.att.recipe_spell.get(rid)
                skill = self.att.skill.get(spell) if spell else None
                rname, name = self.db.items[rid]["name"], mi["name"]
                steps, says = self.recipe_source_steps(rid, prof)
                need = (self.att.items.get(rid) or {}).get("requireSkill")
                spec = self.att.spell_name.get(need) if need else None
                if skill and skill > 1:
                    steps.append(self.bare("SKILL_TARGET", skillName=prof, skillTarget=skill, profession=prof,
                                           note=f"Raise {prof} to {skill}: {name} needs it. The {prof} (1-300) "
                                                f"guide shows the way."))
                learn = f"Learn {rname}"
                learn += (": " + "; ".join(says) + ".") if says else ". Where it comes from isn't in our data."
                if spec:
                    learn += f" Only for the {spec} specialization."
                if spell:
                    steps.append(self.bare("LEARN_RECIPE", recipeId=spell, itemId=rid, profession=prof,
                                           note=learn))
                steps.append(self.bare("CRAFT", itemId=made, count=1, profession=prof,
                                       note=f"Make {name}. The lines under this step list its materials (from your "
                                            f"profession window or the recipe), where each comes from and which "
                                            f"of your characters has them."))
                crafts.append((name, made, mi.get("requiredLevel") or 55, steps))
            if not crafts:
                continue
            crafts.sort(key=lambda c: c[0])
            all_steps = []
            for name, made, _, steps in crafts:
                for st in steps:
                    st["choice"] = f"c{made}"
                    all_steps.append(st)
            guides.append((dict(id=f"professions_endgame_{prof.lower()}", title=f"{prof}: endgame crafts",
                                category=CAT_ENDGAME.format(prof=prof), faction="Both",
                                minLevel=min(c[2] for c in crafts), maxLevel=60, pack="professions",
                                kind="profession", protected=True,
                                choices=[dict(group="craft", text="What you want to make",
                                              options=[dict(id=f"c{made}", text=name) for name, made, _, _ in crafts])]),
                           all_steps))
        return guides

    # ------------------------------------------------------------------
    # Specializations
    # ------------------------------------------------------------------
    SPECS = {
        "Blacksmithing": [("armorsmith", "Armorsmith", {"Alliance": [5283], "Horde": [5301]}, []),
                          ("weaponsmith", "Weaponsmith", {"Alliance": [5284], "Horde": [5302]},
                           [5305, 5306, 5307])],
        "Engineering": [("gnomish", "Gnomish Engineering",
                         {"Alliance": [3630, 3632, 3634], "Horde": [3635, 3637]},
                         {"Alliance": [3640, 3641], "Horde": [3642, 3643]}),
                        ("goblin", "Goblin Engineering",
                         {"Alliance": [3629, 4181, 3633], "Horde": [3526, 3633]}, [3638, 3639])],
        "Leatherworking": [("dragonscale", "Dragonscale Leatherworking", {"Alliance": [5141], "Horde": [5145]}, []),
                           ("elemental", "Elemental Leatherworking", {"Alliance": [5144], "Horde": [5146]}, []),
                           ("tribal", "Tribal Leatherworking", {"Alliance": [5143], "Horde": [5148]}, [])],
    }
    MASTER = {5305: "Master Hammersmith", 5306: "Master Swordsmith", 5307: "Master Axesmith"}

    def crafted_note(self, steps, prof):
        """Quest items nobody sells or drops are made with the profession: say so."""
        for s in steps:
            m = re.match(r"(.*): Get (.+) \(your quest log says where; it isn't on the map\)\.$", s.get("note") or "")
            if m and self.byname.get(f"{PREFIX[prof]}: {m.group(2)}"):
                s["note"] = f"{m.group(1)}: Make {m.group(2)} ({prof}), or buy it at the auction house."
            elif m:
                s["note"] = f"{m.group(1)}: Make or get {m.group(2)} (your quest log says what it needs)."
        return steps

    def spec_guides(self):
        guides = []
        for prof, options in self.SPECS.items():
            for faction in ("Alliance", "Horde"):
                steps, opts = [], []
                for oid, title, starts, after in options:
                    placed = None
                    for qid in starts.get(faction, []):
                        if not self.db.faction_ok(qid, faction):
                            continue
                        qs = self.p.quest_steps(qid, faction, prof)
                        if qs:
                            placed = qs
                            break
                    if not placed:
                        self.log.append(f"{faction} {title}: no quest that places")
                        continue
                    more = after.get(faction, []) if isinstance(after, dict) else after
                    for qid in more:
                        if not self.db.faction_ok(qid, faction):
                            continue
                        qs = self.p.quest_steps(qid, faction, prof, optional=True if qid in self.MASTER else None)
                        if not qs:
                            self.log.append(f"{faction} {title}: quest {qid} doesn't place")
                            continue
                        if qid in self.MASTER:
                            qs[0]["note"] += f" Optional: it makes you a {self.MASTER[qid]}; you can only be one."
                        placed += qs
                    for s in self.crafted_note(placed, prof):
                        s["choice"] = oid
                    placed[0]["note"] = (f"{title}: " + placed[0]["note"] + " Pick your path with /ag path; "
                                         "you can only have one specialization.")
                    steps += placed
                    opts.append(dict(id=oid, text=title))
                if len(opts) < 2:
                    continue
                guides.append((dict(id=f"professions_spec_{prof.lower()}_{faction.lower()}",
                                    title=f"{prof} specializations", category=CAT_SPEC, faction=faction,
                                    minLevel=30, maxLevel=60, pack="professions", kind="profession", protected=True,
                                    choices=[dict(group="spec", text=f"Your {prof} specialization",
                                                  options=opts)]),
                               steps))
        guides += self.transmute_guides()
        return guides

    def transmute_guides(self):
        prof = "Alchemy"
        out = []
        recipes = [r for r in self.recipe_items(prof) if "Transmute" in (self.db.items[r].get("name") or "")]
        for faction in ("Alliance", "Horde"):
            steps = []
            for rid in sorted(recipes, key=lambda r: (self.att.skill.get(self.att.recipe_spell.get(r), 0), r)):
                spell = self.att.recipe_spell.get(rid)
                skill = self.att.skill.get(spell)
                src, says = self.recipe_source_steps(rid, prof)
                src = [s for s in src if s.get("faction") in (None, faction)]
                for s in src:
                    s.pop("faction", None)
                    s["optional"] = True
                    if skill:
                        s["note"] += f" Needs Alchemy {skill}."
                steps += src
                if spell:
                    steps.append(self.bare("LEARN_RECIPE", recipeId=spell, itemId=rid, profession=prof,
                                           optional=True,
                                           note=f"Learn {self.db.items[rid]['name']}"
                                                + (f" (Alchemy {skill})" if skill else "")
                                                + (": " + "; ".join(says) + "." if says else ".")
                                                + " Transmutes share a cooldown: /ag cooldowns shows when each "
                                                  "character can make the next one."))
            if steps:
                out.append((dict(id=f"professions_transmutes_{faction.lower()}", title="Alchemy transmutes",
                                 category=CAT_SPEC, faction=faction, minLevel=35, maxLevel=60,
                                 pack="professions", kind="profession", protected=True), steps))
        return out

    # ------------------------------------------------------------------
    # Recipe vendors
    # ------------------------------------------------------------------
    def vendor_guides(self):
        guides = []
        for prof in CRAFT_PROFS:
            for faction in ("Alliance", "Horde"):
                rows = []
                for rid in self.recipe_items(prof):
                    spell = self.att.recipe_spell.get(rid)
                    skill = self.att.skill.get(spell) or 0
                    for nid, area, x, y, side in self.vendors_of(rid):
                        if side not in ("Both", faction):
                            continue
                        if area not in C.CITIES and area not in C.ZONES and area not in self.db.dungeon_area:
                            continue
                        rows.append((skill, area, nid, rid, x, y))
                        break
                rows.sort(key=lambda r: (r[0], C.zone_name(r[1]), r[2], r[3]))
                steps = []
                for skill, area, nid, rid, x, y in rows:
                    who = self.db.npcs[nid]["name"]
                    steps.append(self.step("BUY", area, x, y, itemId=rid, count=1, profession=prof,
                                           note=f"Buy {self.db.items[rid]['name']} from {who} in {self.place(area)}"
                                                + (f" (needs {prof} {skill} to learn)." if skill > 1 else ".")
                                                + " Skip it if you know it already."))
                if steps:
                    guides.append((dict(id=f"professions_vendors_{prof.lower()}_{faction.lower()}",
                                        title=f"{prof} recipe vendors", category=CAT_VENDORS, faction=faction,
                                        minLevel=1, maxLevel=60, pack="professions", kind="profession",
                                        protected=True), steps))
        return guides

    def vendor_table(self):
        """{npc id: [recipe item ids]} for every recipe vendor, for the map."""
        out = collections.defaultdict(list)
        for prof in CRAFT_PROFS:
            for rid in self.recipe_items(prof):
                for nid, *_ in self.vendors_of(rid):
                    if self.npc_ref(nid):
                        out[nid].append(rid)
        return {k: sorted(v) for k, v in out.items()}

    def world_drops(self):
        out = {}
        for prof in CRAFT_PROFS:
            for rid in self.recipe_items(prof):
                drops = [n for n in self.db.items[rid].get("npcDrops") or [] if n in self.db.npcs]
                if len(drops) <= WORLD_DROP:
                    continue
                lv = sorted(self.db.npcs[n].get("minLevel") or 0 for n in drops)
                spell = self.att.recipe_spell.get(rid)
                out[rid] = {"profession": prof, "spell": spell, "skill": self.att.skill.get(spell),
                            "monsters": len(drops), "minLevel": lv[len(lv) // 10], "maxLevel": lv[-1]}
        return out

    # ------------------------------------------------------------------
    # Lockpicking (Rogues)
    # ------------------------------------------------------------------
    def lockpicking_guides(self):
        locks = {}
        for oid, name, skill, races, cost in self.att.locks:
            if races or cost or oid not in self.db.objects:
                continue
            if not re.search(r"Footlocker|Strongbox|Lockbox|Chest", name):
                continue
            if sum(len(p) for p in self.db.spawns("object", oid).values()) < 3:
                continue
            locks[oid] = (self.db.objects[oid]["name"], skill)
        bands = sorted({s for _, s in locks.values()})
        guides = []
        for faction in ("Alliance", "Horde"):
            intro = ("Learn Pick Lock from your class trainer first (Rogues get it at level 16). Your Lockpicking "
                     "can go up to five times your level, so level up as you go. Any lock you open raises it while "
                     "the lock isn't too easy for you. ")
            steps = []
            for bi, lo in enumerate(bands):
                hi = bands[bi + 1] if bi + 1 < len(bands) else 300
                ids = [o for o, (_, s) in locks.items() if s == lo]
                by_area = collections.defaultdict(list)
                for oid in ids:
                    for area, pts in self.db.spawns("object", oid).items():
                        if area in C.ZONES and C.safe_for(area, faction):
                            by_area[area] += [(p[0], p[1], oid) for p in pts]
                if not by_area:
                    self.log.append(f"{faction} Lockpicking {lo}: no zone")
                    continue
                area = max(by_area, key=lambda a: (len(by_area[a]), -a))
                names = C.name_list(sorted({locks[p[2]][0] for p in by_area[area]}))
                level = max(1, -(-hi // 5))
                first = ("" if steps else intro) + (f"Lockpicking {lo}-{hi} in {C.zone_name(area)}: open every {names} on this loop "
                         f"(they need {lo}). Reaching {hi} needs level {level}.")
                start = len(steps) + 1

                def stop_note(i, n, kinds, total):
                    return f"Stop {i} of {n}: {C.name_list(sorted({locks[k][0] for k in kinds}))} here."
                last = f"Go round again from stop 1 until your Lockpicking is {hi}."
                loop = self.p.loop_steps(by_area[area], area, faction, None, 6.0, 8, 1, first, stop_note, last)
                for s in loop:
                    s["class"] = "ROGUE"
                if loop:
                    end = loop[-1]
                    end.update(action="GATHER_LOOP", skillName="Lockpicking", skillTarget=hi, loopStart=start)
                    loop[-1] = {k: end[k] for k in C.STEP_ORDER if k in end}
                steps += loop
            guides.append((dict(id=f"professions_lockpicking_{faction.lower()}", title="Lockpicking (1-300)",
                                category="Professions", faction=faction, minLevel=16, maxLevel=60,
                                pack="professions", protected=True, **{"class": "ROGUE"}), steps))
        return guides

    # ------------------------------------------------------------------
    # The data table
    # ------------------------------------------------------------------
    def data_lua(self, node_names):
        recipes = self.ledger_recipes()
        mats = {i for i, it in self.db.items.items() if it.get("class") in (5, 7)}
        mats |= {r[0] for rec in recipes.values() for r in rec["reagents"]}
        sources = self.sources(mats)
        vendors = self.vendor_table()
        recipe_items = {}
        for prof in CRAFT_PROFS:
            for rid in self.recipe_items(prof):
                d = {"profession": prof}
                spell = self.att.recipe_spell.get(rid)
                if spell:
                    d["spell"] = spell
                    if self.att.skill.get(spell):
                        d["skill"] = self.att.skill[spell]
                made = self.crafted_by(rid)
                if made:
                    d["makes"] = made
                recipe_items[rid] = d
        names = {}
        for iid in set(sources) | {r[0] for rec in recipes.values() for r in rec["reagents"]} | set(recipe_items):
            names[iid] = self.item_name(iid)
        cooldown_items = sorted(self.byname.get("Salt Shaker", []))
        data = {
            "pack": "professions",
            "recipes": recipes,
            "sources": sources,
            "npcs": self.npc_table,
            "recipeVendors": vendors,
            "recipeItems": recipe_items,
            "worldDrops": self.world_drops(),
            "itemNames": names,
            "nodes": sorted(node_names),
            # 8.2: the skill each node needs (the game's rule, professions.NODE_SKILL)
            # for the engine's gathering skill map.
            "nodeSkill": dict(node_names) if isinstance(node_names, dict) else {},
            "cooldownItems": cooldown_items,
        }
        lines = ["-- AetherGuide_Professions/ProfessionData.lua",
                 "-- Generated by tools/packs/professions.py (professions_more.py) from QuestieDB, AllTheThings and the",
                 "-- checked crafting ledger. Edit the generator, not this file.",
                 "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end",
                 "if not AetherGuide.RegisterProfessionData then return end",
                 "", "AetherGuide:RegisterProfessionData({"]
        for k in ["pack", "recipes", "sources", "npcs", "recipeVendors", "recipeItems", "worldDrops", "itemNames",
                  "nodes", "nodeSkill", "cooldownItems"]:
            v = data[k]
            if isinstance(v, dict) and v and k != "pack":
                lines.append(f"    {k} = {{")
                for kk in sorted(v):
                    key = C.lua_val(kk) if isinstance(kk, str) else kk
                    lines.append(f"        [{key}] = {lua(v[kk])},")
                lines.append("    },")
            else:
                lines.append(f"    {k} = {lua(v)},")
        lines += ["})", ""]
        return "\n".join(lines)
