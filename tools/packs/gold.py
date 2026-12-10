"""Gold maker pack (3.0): farms that pay at each level range, and where to sell.

For each level range, one guide per faction:
- a cloth farm: the zone (safe for the faction, at your level) with the most
  non-elite humanoids that drop that range's cloth, as a loop through its
  busiest spots (QuestieDB's drop lists and spawn points, like the Professions
  pack's farms);
- from 30, a second loop for the trade goods that sell best there: elemental
  reagents (Elemental Earth, Fire, Water and Air) from 30 to 50, and the
  essences and Felcloth from 50;
- a last stop at your capital's bank, next to the auction house, to sell or
  store what you farmed.

Also (4.0):
- a neutral auction house guide per faction (Booty Bay, Gadgetzan, Everlook:
  auctioneer positions from QuestieDB), for /ag prices trade;
- Plan.lua: what the gold planners (/ag spend, /ag bagplan, GoldPlanner.lua)
  read: what pays off at each level, and the bags worth buying with where to
  get them. No prices: those come from the player's own scans.

Also (4.5, version 1.3.0):
- questing for gold at 60: per faction and continent, the quests at level 55+
  with the most experience in QuestieDB's table (at 60 the game pays a
  quest's experience as money), routed with their lead-ins. QuestieDB has no
  money rewards, so the engine learns what each hand-in paid you
  (QuestLearn.lua) and shows it on the step;
- flipping between auction houses: your capital's auctioneer, then the
  nearest neutral one, with the engine's best flips from your own scans
  under each step (`flips = true`);
- a daily gold loop at 60: Runecloth spots and Thorium and high-level herb
  nodes in the busiest level 53-60 zone, one closed loop of about 30 minutes
  by our time model, then the bank. The engine records what you loot and how
  long each round takes, and shows your gold an hour from your own prices
  (RouteProfit.lua).

Every spot is a real spawn point from the data. Prices change from realm to
realm, so the notes say what sells, not for how much.

    python3 tools/packs/gold.py --questiedb ../QuestieDB --att-world tools/data/att_world.json
"""
import argparse
import json
import math
import sys

import common as C
import packlib as pl
import professions as P
from common import qd

ADDON = "AetherGuide_Gold"
FOLDER = C.ROOT / "packs" / ADDON
GEN = "tools/packs/gold.py"
PACK_ID, PACK_TITLE, PACK_VERSION = "gold", "Gold maker", "1.3.0"
CATEGORY = "Gold maker"

# (levels, cloth item, cloth mob levels, extra items, extra mob levels, what the extra is)
BRACKETS = [
    ((10, 20), 2589, (8, 20), None, None, None),
    ((20, 30), 2592, (16, 30), None, None, None),
    ((30, 40), 4306, (28, 40), [7067, 7068, 7070, 7069], (28, 42), "elemental reagents"),
    ((40, 50), 4338, (38, 50), [7067, 7068, 7070, 7069], (38, 52), "elemental reagents"),
    ((50, 60), 14047, (48, 60), [7076, 7078, 7080, 7082, 12808, 14256], (48, 62), "essences and Felcloth"),
]
CLOTH_SELLS = {
    2589: "Linen sells to tailors and to players leveling First Aid.",
    2592: "Wool sells to tailors and First Aid levelers; Heavy Wool Bandages sell well too.",
    # Forever moved the tailoring bolts down (AllTheThings' Forever skill export: Bolt of Silk
    # Cloth 100, Bolt of Mageweave 140, Bolt of Runecloth 210; Classic had 125, 175 and 250).
    4306: "Silk is wanted by tailors from about 100 to 190 and for Silk Bandages.",
    4338: "Mageweave goes to tailors from about 140 until Runecloth takes over near 210, and to Mageweave Bandages.",
    14047: "Runecloth sells to tailors, and the cloth quartermasters in the capitals take stacks for reputation.",
}
EXTRA_SELLS = {
    "elemental reagents": "Elemental reagents sell to alchemists, blacksmiths, engineers and enchanters.",
    "essences and Felcloth": "Essences go to alchemists and enchanters (and Arcanite transmutes); Felcloth to "
                             "tailors for Mooncloth and warlock gear.",
}
BANKERS = {"Alliance": [(1519, "Stormwind"), (1537, "Ironforge"), (1657, "Darnassus")],
           "Horde": [(1637, "Orgrimmar"), (1497, "the Undercity"), (1638, "Thunder Bluff")]}

# Neutral auction houses: (area, town), auctioneers found in QuestieDB.
NEUTRAL_AH = {"Alliance": [(33, "Booty Bay"), (440, "Gadgetzan"), (618, "Everlook")],
              "Horde": [(440, "Gadgetzan"), (33, "Booty Bay"), (618, "Everlook")]}
AUCTIONEER_FLAG = 4096
# Questing for gold at 60 (4.5): quests of this level and up, the most experience first.
QUEST_GOLD_LEVEL = 55
QUEST_GOLD_COUNT = 14      # quests picked per continent (their lead-ins come too)
QUEST_GOLD_LEADINS = 2     # at most this many lead-ins for one picked quest
CONTINENTS = {"E": "Eastern Kingdoms", "K": "Kalimdor"}
# Capitals' auction houses, for the flipping guide: (area, city) in order of preference.
HOME_AH = {"Alliance": [(1519, "Stormwind"), (1537, "Ironforge"), (1657, "Darnassus")],
           "Horde": [(1637, "Orgrimmar"), (1497, "the Undercity"), (1638, "Thunder Bluff")]}
# The daily loop (4.5): a level 53-60 zone, Runecloth from humanoids, and nodes for 245+ skill.
DAILY_LEVELS = (53, 61)
DAILY_MOB_LEVELS = (52, 60)
DAILY_NODE_SKILL = 230
DAILY_MINUTES = 30
STOP_MINUTES = 2.0         # our time model: a stop's fights or gathering
MOUNT_SEC_PER_UNIT = 3.2   # the same as tools/packs/estimate.py at 40+
PATH_FACTOR = 1.3

# Bags tailors make (sold at the auction house) and general-goods bags (vendors).
TAILOR_BAGS = ["Linen Bag", "Red Linen Bag", "Woolen Bag", "Green Woolen Bag", "Red Woolen Bag", "Small Silk Pack",
               "Green Silk Pack", "Black Silk Pack", "Mageweave Bag", "Red Mageweave Bag", "Runecloth Bag"]
VENDOR_BAGS = ["Small Brown Pouch", "Brown Leather Satchel", "Heavy Brown Bag", "Huge Brown Sack"]
# What pays off at each level, for /ag spend: advice only, priced in game.
SPEND_PLAN = [
    ("bags_low", 5, 24, 2, "Bags: bigger bags mean fewer trips to sell. Tailors' cloth bags are the usual buy.",
     ["Linen Bag", "Woolen Bag", "Small Brown Pouch", "Brown Leather Satchel"]),
    ("bags_mid", 25, 44, 2, "Bags: swap your smallest bag for a bigger one when you can.",
     ["Woolen Bag", "Small Silk Pack", "Mageweave Bag", "Heavy Brown Bag"]),
    ("bags_high", 45, 60, 2, "Bags: the bigger cloth bags (Mageweave, Runecloth) are worth it now; /ag bagplan compares sizes and prices.",
     ["Mageweave Bag", "Runecloth Bag", "Huge Brown Sack"]),
    ("weapon", 10, 60, 3, "A weapon upgrade from the auction house before armor: it changes your damage most.", []),
    ("mount", 40, 60, 4, "No mount yet? Your first mount at 40 costs 100 gold in all (90 with the 10% discount at Honored), the biggest buy while "
     "leveling: save for it before other gear.", []),
    ("epic_mount", 55, 60, 4, "Saving for your epic mount at 60: Forever guides give epic riding as 1,000 gold "
     "and a swift mount as 200 gold, about 1,200 gold in all before any discount (not yet confirmed in game here).",
     []),
    ("first_aid", 5, 60, 5, "Keep bandages: cheap healing between fights saves time eating.", []),
]
# What a row costs in all, in copper, where it's a set price: /ag spend says how much of
# it you have. The first mount at 40: 100 gold in all on Forever (owner confirmed in game; 90 with the
# 10% reputation discount at Honored, per Forever guide sites).
FIRST_MOUNT_COST = 100 * 10000
# The epic mount at 60: 1,000 gold epic riding + 200 gold swift mount, from WoW: Forever guide sites
# (conquestcapped.com/guides/wow-forever/wow-forever-mount-cost/ reports it from the live servers; method.gg and
# guided.news from the beta). Not confirmed in game by us: the row's text says so. Discounts left out (the sites
# disagree: Honored with your home city, or Skyborne). See agents/source-research/SOURCES.md, item 6.
EPIC_MOUNT_COST = 1200 * 10000
SPEND_COST = {"mount": FIRST_MOUNT_COST, "epic_mount": EPIC_MOUNT_COST}


class Gold(P.Pack):
    def drop_farm_multi(self, items, faction, levels, mob_levels, prof, first, last):
        """The Professions pack's multi-item farm, naming only the items the chosen zone's mobs drop."""
        lo, hi = mob_levels
        drops = {i: {nid for nid in (self.db.items[i].get("npcDrops") or [])
                     if not (self.db.npcs.get(nid, {}).get("rank") or 0)
                     and lo <= (self.db.npcs.get(nid, {}).get("minLevel") or 0) <= hi} for i in items}
        mobs = sorted(set().union(*drops.values()))
        zs = self.best_zones(faction, levels, lambda a: len(self.npc_points(mobs, a)))
        if not zs:
            return [], None
        area = zs[0]
        here = [i for i in items if self.npc_points(sorted(drops[i]), area)]
        names = C.name_list([self.db.items[i]["name"] for i in here])
        pts = self.npc_points(sorted(set().union(*(drops[i] for i in here))), area)

        def stop_note(i, n, kinds, total):
            top = sorted(kinds, key=lambda k: -kinds[k])[:2]
            return f"Stop {i} of {n}: {C.name_list([self.db.npcs[k]['name'] for k in top])} here."
        return self.loop_steps(pts, area, faction, prof, 6.0, 4, 4, first.format(zone=C.zone_name(area), items=names),
                               stop_note, last), area

    def banker_step(self, faction, near_area):
        cont = C.continent(near_area)
        cities = sorted(BANKERS[faction], key=lambda c: C.continent(c[0]) != cont)
        for area, city in cities:
            for nid, n in sorted(self.db.npcs.items()):
                if (n.get("subName") or "") != "Banker" or not C.friendly(self.db, nid, faction):
                    continue
                pts = self.db.spawns("npc", nid).get(area)
                if pts:
                    return self.step("TRAVEL", area, pts[0][0], pts[0][1], radius=20,
                                     note=f"Sell what you farmed at the auction house in {city}, next to the bank "
                                          f"({n['name']} the banker stands here), or bank it for later. Sell "
                                          f"grey items to any vendor on the way.")
        return None

    def bracket_guide(self, faction, levels, cloth, cloth_mobs, extra, extra_mobs, extra_what):
        lo, hi = levels
        steps, areas = [], []
        name = self.db.items[cloth]["name"]
        farm, area = self.drop_farm(cloth, faction, levels, cloth_mobs, None,
                                    f"Farm {{item}} in {{zone}}. {CLOTH_SELLS[cloth]}",
                                    "Go round again until your bags are full.")
        steps += farm
        if area:
            areas.append(area)
        if extra:
            farm2, area2 = self.drop_farm_multi(extra, faction, levels, extra_mobs, None,
                                                f"Then farm {extra_what} in {{zone}} ({{items}}). "
                                                f"{EXTRA_SELLS[extra_what]}",
                                                "Go round again while they keep dropping.")
            steps += farm2
            if area2:
                areas.append(area2)
        if not steps:
            self.log.append(f"{faction} {lo}-{hi}: no farm found")
            return None
        bank = self.banker_step(faction, areas[-1])
        if bank:
            steps.append(bank)
        side = "alliance" if faction == "Alliance" else "horde"
        guide = {"id": f"gold_{side}_{lo}_{hi}", "title": f"Gold: {name} ({lo}-{hi})", "category": CATEGORY,
                 "faction": faction, "minLevel": lo, "maxLevel": hi, "pack": PACK_ID,
                 "repeatable": True, "protected": True}
        return guide, steps

    def neutral_guide(self, faction):
        steps = []
        for area, town in NEUTRAL_AH[faction]:
            names = []
            for nid, n in sorted(self.db.npcs.items()):
                pts = (n.get("npcFlags") or 0) & AUCTIONEER_FLAG and self.db.spawns("npc", nid).get(area)
                if pts:
                    names.append((nid, n["name"], pts[0]))
            if not names:
                self.log.append(f"no auctioneer in {town}")
                continue
            nid, name, pt = names[0]
            first = not steps
            note = (f"{name} runs the neutral auction house in {town}: both factions buy and sell here. "
                    f"Browse it to note its prices, then type /ag prices trade to see what sells better here "
                    f"or on the other faction's house. The neutral house takes a bigger cut of each sale.")
            if first:
                note = ("Neutral auction trading: scan your own auction house first, and the other faction's "
                        "with an alt if you have one (prices are saved for your account). " + note)
            steps.append(self.step("TRAVEL", area, pt[0], pt[1], radius=15, optional=True, note=note))
        side = "alliance" if faction == "Alliance" else "horde"
        return ({"id": f"gold_neutral_{side}", "title": "Gold: neutral auction houses", "category": CATEGORY,
                 "faction": faction, "minLevel": 10, "maxLevel": 60, "pack": PACK_ID, "repeatable": True,
                 "protected": True}, steps)

    # -- 4.5: questing for gold at 60 ------------------------------------
    def quest_gold_guides(self, faction, att_world):
        db = self.db
        out = []
        for cont, cname in CONTINENTS.items():
            r = pl.Router(db, faction, att_world=att_world)
            cands = []
            for qid, v in sorted(db.quests.items()):
                if (v["questLevel"] or 0) < QUEST_GOLD_LEVEL or (v["requiredLevel"] or 0) > 60:
                    continue
                if not db.faction_ok(qid, faction) or v["requiredClasses"] or (v["specialFlags"] or 0) & 1:
                    continue
                if v["requiredSkill"] or v["requiredSpecialization"] or v["requiredMinRep"]:
                    continue
                if (v["zoneOrSort"] or 0) in pl.RAID_AREAS | pl.PVP_AREAS or (v["zoneOrSort"] or 0) < 0:
                    continue
                if v["name"] in pl.br.NOT_LEVELING or v["name"].startswith("DND ") or not self.solo_items(qid):
                    continue
                xp = (db.xp.get(qid) or [0, 0])[1]
                c = xp and r.info(qid)
                if not c or c["dungeon"] or c["group"] or c["races"] or c["classes"]:
                    continue
                pts = [st["point"] for st in c["starts"]] + [e["point"] for e in c["ends"]] + [t[1] for t in c["targets"]]
                maps = {db.area_to_map.get(p[0]) for p in pts}
                if None in maps or {pl.continent(m) for m in maps} != {cont}:
                    continue
                cands.append((-xp, qid))
            picked, order = [], []
            for negxp, qid in sorted(cands):
                chain = r.closure([qid])
                extra = [q for q in chain if q != qid]
                if len(extra) > QUEST_GOLD_LEADINS or any(not r.info(q) or r.info(q)["dungeon"] or r.info(q)["group"]
                                                          for q in extra):
                    continue
                picked.append(qid)
                if len(picked) >= QUEST_GOLD_COUNT:
                    break
            if not picked:
                self.log.append(f"{faction} {cname}: no quests for gold")
                continue
            order = r.closure(picked)
            notes = {("TURNIN", q): (f"One of the quests with the most experience in the data "
                                     f"({db.xp[q][1]} XP): at 60 the game pays it as money instead.")
                     for q in picked}
            steps = r.route(order, extra_notes=notes)
            pl.add_requirements(db, faction, steps)
            pl.check_coords(steps)
            if not steps:
                continue
            first = steps[0]
            steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                             "radius": 60, "optional": True,
                             "note": f"Questing for gold at 60 in {cname}: the {len(picked)} quests here with the "
                                     f"most experience, which the game pays as money at 60, with the quests that "
                                     f"lead to them. Skip any you've done. What each hand-in paid you shows on its "
                                     f"step next time."})
            side = "alliance" if faction == "Alliance" else "horde"
            out.append(({"id": f"gold_{side}_quests_{'ek' if cont == 'E' else 'k'}",
                         "title": f"Gold: questing at 60 ({cname})", "category": CATEGORY, "faction": faction,
                         "minLevel": 58, "maxLevel": 60, "pack": PACK_ID, "protected": True}, steps))
            self.report.append(f"{faction} {cname}: {len(picked)} quests for gold, {len(order)} with lead-ins, "
                               f"{len(steps)} steps")
        return out

    def solo_items(self, qid):
        """Every item the quest asks for drops outdoors, sits in an outdoor object or is sold:
        no raid or dungeon drops, battleground marks or crafted tier pieces."""
        db = self.db
        objs = (db.quest(qid) or {}).get("objectives") or []
        objs = qd._seq(objs, 6) if objs else [None] * 6
        items = [o[0] for o in (objs[2] or []) if isinstance(o, list) and o]
        items += list((db.quest(qid) or {}).get("requiredSourceItems") or [])
        for iid in items:
            it = db.items.get(iid) or {}
            if it.get("vendors"):
                continue
            outdoor = False
            for kind, key in (("npc", "npcDrops"), ("object", "objectDrops")):
                for eid in it.get(key) or []:
                    if any(a not in db.dungeon_area and a in db.area_to_map for a in db.spawn_areas(kind, eid)):
                        outdoor = True
            if not outdoor:
                return False
        return True

    # -- 4.5: flipping between auction houses ----------------------------
    def auctioneer(self, area, faction):
        for nid, n in sorted(self.db.npcs.items()):
            if not (n.get("npcFlags") or 0) & AUCTIONEER_FLAG:
                continue
            if faction and not C.friendly(self.db, nid, faction):
                continue
            pts = self.db.spawns("npc", nid).get(area)
            if pts:
                return nid, n["name"], pts[0]
        return None

    def flip_guide(self, faction):
        steps = []
        home = None
        for area, city in HOME_AH[faction]:
            a = self.auctioneer(area, faction)
            if a:
                home = (area, city, a)
                break
        if not home:
            self.log.append(f"{faction}: no auctioneer in a capital")
            return None
        area, city, (nid, name, pt) = home
        scan = ("Search the auction house for what you trade in (or browse a few pages of trade goods): every page "
                "you look at is saved with today's prices.")
        steps.append(self.step("TRAVEL", area, pt[0], pt[1], radius=15,
                               note=f"Flipping: buy where an item is cheap and sell where it pays more. {name} "
                                    f"runs the auction house in {city}. {scan}"))
        for narea, town in NEUTRAL_AH[faction]:
            a = self.auctioneer(narea, None)
            if not a:
                continue
            _, nname, npt = a
            steps.append(self.step("TRAVEL", narea, npt[0], npt[1], radius=15,
                                   note=f"{nname} runs the neutral auction house in {town}. {scan} The flips "
                                        f"under this step compare it with your own house; buy what's cheap here "
                                        f"to sell at home, and list what pays more here. The neutral house takes "
                                        f"a bigger cut, which the list already counts."))
            break
        steps.append(self.step("TRAVEL", area, pt[0], pt[1], radius=15,
                               note=f"Back in {city}: list what sells for more here. Prices change from day to day, "
                                    f"so check a flip with a fresh search before you buy a lot."))
        side = "alliance" if faction == "Alliance" else "horde"
        return ({"id": f"gold_flip_{side}", "title": "Gold: flipping between auction houses", "category": CATEGORY,
                 "faction": faction, "minLevel": 20, "maxLevel": 60, "pack": PACK_ID, "repeatable": True,
                 "flips": True, "protected": True}, steps)

    # -- 4.5: a daily gold loop at 60 --------------------------------------
    @staticmethod
    def loop_minutes(stops):
        n = len(stops)
        if n == 0:
            return 0.0
        walk = C.loop_length(stops) * MOUNT_SEC_PER_UNIT * PATH_FACTOR / 60.0
        return walk + n * STOP_MINUTES

    def daily_guide(self, faction):
        db = self.db
        lo, hi = DAILY_MOB_LEVELS
        cloth = 14047
        mobs = sorted(nid for nid in (db.items[cloth].get("npcDrops") or [])
                      if not (db.npcs.get(nid, {}).get("rank") or 0)
                      and lo <= (db.npcs.get(nid, {}).get("minLevel") or 0) <= hi)
        ores = [k for k in P.ORES if P.NODE_SKILL[k] >= DAILY_NODE_SKILL]
        herbs = [k for k in P.HERBS if P.NODE_SKILL[k] >= DAILY_NODE_SKILL and k != "Black Lotus"]

        def count(a):
            return len(self.npc_points(mobs, a)) + len(self.node_points(ores, a)) + len(self.node_points(herbs, a))
        zs = [a for a in self.zones_for(faction, DAILY_LEVELS) if C.ZONES[a][1] >= DAILY_LEVELS[0] - 5]
        zs = sorted(((count(a), a) for a in zs), reverse=True)
        if not zs or not zs[0][0]:
            self.log.append(f"{faction}: no zone for the daily loop")
            return None
        area = zs[0][1]
        groups = []   # (rep, group, kind)
        for kind, pts, radius, n, mg in (("cloth", [(x, y, t) for x, y, t in self.npc_points(mobs, area)], 6.0, 8, 4),
                                         ("ore", self.node_points(ores, area), 4.0, 6, 2),
                                         ("herb", self.node_points(herbs, area), 4.0, 6, 2)):
            for rep, group in C.clusters(pts, radius, n, mg):
                groups.append((rep, group, kind))
        # Trim the smallest stops until the loop fits the time.
        groups.sort(key=lambda g: -len(g[1]))
        while len(groups) > 4 and self.loop_minutes(C.tour([(g[0], g[1]) for g in groups])) > DAILY_MINUTES:
            groups.pop()
        fm = C.flight_master_spot(db, area, faction)
        stops = C.tour([(g[0], (g[1], g[2])) for g in groups], fm)
        minutes = self.loop_minutes([(st[0], None) for st in stops])
        zn = C.zone_name(area)
        steps = []
        for i, (rep, (group, kind)) in enumerate(stops, 1):
            if kind == "cloth":
                kinds = {}
                for p in group:
                    kinds[p[2]] = kinds.get(p[2], 0) + 1
                top = [db.npcs[k]["name"] for k in sorted(kinds, key=lambda k: -kinds[k])[:2]]
                note = f"Stop {i} of {len(stops)}: {C.name_list(top)} drop Runecloth here."
                prof, ms = None, None
            else:
                names = sorted({p[2] for p in group}, key=lambda k: -P.NODE_SKILL[k])
                prof = "Mining" if kind == "ore" else "Herbalism"
                ms = min(P.NODE_SKILL[k] for k in names)
                note = (f"Stop {i} of {len(stops)}: {C.name_list(names)} ({len(group)} spawn points). Passed over if "
                        f"you don't have {prof} or the skill for it.")
            if i == 1:
                note = (f"Daily gold loop in {zn}: Runecloth from the humanoids and Thorium and herb nodes for your "
                        f"gathering professions, one round of about {int(math.ceil(minutes / 5.0) * 5)} minutes by our "
                        f"time model (riding between stops, about two minutes at each). What you loot and how long "
                        f"you take are saved, and this step shows your gold an hour at your own prices. " + note)
            if i == len(stops):
                note += " That's one round: sell at the auction house next, or go round again tomorrow."
            steps.append(self.step("TRAVEL", area, rep[0], rep[1], radius=P.LOOP_RADIUS, profession=prof,
                                   minSkill=ms if ms and ms > 1 else None, note=note))
        bank = self.banker_step(faction, area)
        if bank:
            steps.append(bank)
        self.report.append(f"{faction} daily loop: {zn}, {len(stops)} stops, about {minutes:.0f} minutes")
        side = "alliance" if faction == "Alliance" else "horde"
        return ({"id": f"gold_daily_{side}", "title": f"Gold: daily loop at 60 ({zn})", "category": CATEGORY,
                 "faction": faction, "minLevel": 58, "maxLevel": 60, "pack": PACK_ID, "repeatable": True,
                 "protected": True}, steps)

    def item_id(self, name):
        ids = sorted(i for i, it in self.db.items.items() if it.get("name") == name)
        if not ids:
            raise KeyError(f"item not in QuestieDB: {name}")
        return ids[0]

    def plan_lua(self):
        out = ["-- AetherGuide_Gold/Plan.lua", f"-- Generated by {GEN}. Edit the generator, not this file.",
               "-- What the gold planners read (/ag spend, /ag bagplan). Prices come from your own scans.",
               "if not AetherGuide or not AetherGuide.RegisterPackData then return end", "",
               'AetherGuide:RegisterPackData("spendPlan", {']
        for key, lo, hi, order, text, items in SPEND_PLAN:
            ids = ", ".join(str(self.item_id(n)) for n in items)
            cost = f"cost = {SPEND_COST[key]}, " if key in SPEND_COST else ""
            out.append(f"    {key} = {{ minLevel = {lo}, maxLevel = {hi}, order = {order}, text = {C.lua_val(text)}, "
                       f"{cost}items = {{ {ids} }} }},")
        out += ["})", "", 'AetherGuide:RegisterPackData("bags", {']
        for n in TAILOR_BAGS:
            out.append(f"    [{self.item_id(n)}] = {{ name = {C.lua_val(n)}, where = "
                       f"{C.lua_val('Made by tailors: look at the auction house.')} }},")
        for n in VENDOR_BAGS:
            out.append(f"    [{self.item_id(n)}] = {{ name = {C.lua_val(n)}, where = "
                       f"{C.lua_val('Sold by general goods vendors.')} }},")
        out += ["})", ""]
        return "\n".join(out)

    def build(self, att_world=None):
        self.report = []
        for faction in ("Alliance", "Horde"):
            guides = []
            for b in BRACKETS:
                g = self.bracket_guide(faction, *b)
                if g:
                    guides.append(g)
            guides.append(self.neutral_guide(faction))
            for g in (self.flip_guide(faction), self.daily_guide(faction)):
                if g:
                    guides.append(g)
            self.files[f"Gold_{faction}.lua"] = guides
        for faction in ("Alliance", "Horde"):
            self.files[f"Quests_{faction}.lua"] = self.quest_gold_guides(faction, att_world)

    def write(self):
        FOLDER.mkdir(parents=True, exist_ok=True)
        ids = []
        for name, guides in self.files.items():
            if name.startswith("Quests_"):
                # Routed quests (packlib's Router) carry fields the farm guides don't.
                text = pl.file_header(f"{ADDON}/{name}", GEN) + "\n\n".join(pl.guide_lua(g, s) for g, s in guides) + "\n"
            else:
                text = C.file_lua(f"{ADDON}/{name}", GEN, guides)
            (FOLDER / name).write_text(text)
            ids += [g["id"] for g, _ in guides]
        pack = [f"-- {ADDON}/Pack.lua", f"-- Generated by {GEN}. Edit the generator, not this file.",
                "if not AetherGuide or AetherGuide.API_VERSION ~= 1 or not AetherGuide.RegisterPack then return end", "",
                "AetherGuide:RegisterPack({", f"    id = {C.lua_val(PACK_ID)},", f"    title = {C.lua_val(PACK_TITLE)},",
                f"    version = {C.lua_val(PACK_VERSION)},", '    kind = "pack",', f"    addon = {C.lua_val(ADDON)},",
                "    routeSchema = 2,", "    guides = {"] + [f"        {C.lua_val(i)}," for i in ids] + ["    },", "})", ""]
        (FOLDER / "Pack.lua").write_text("\n".join(pack))
        (FOLDER / "Plan.lua").write_text(self.plan_lua())
        toc = ["## Interface: 16001", "## Title: AetherGuide - Gold maker",
               "## Notes: Farms that pay at each level range, where to sell what you farm, neutral auction trading and "
               "flipping, questing for gold at 60, a daily gold loop and gold planners.",
               "## Author: Jon", f"## Version: {PACK_VERSION}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
               "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1",
               "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling",
               ""] + list(self.files) + ["Plan.lua", "Pack.lua", ""]
        (FOLDER / f"{ADDON}.toc").write_text("\n".join(toc))
        (FOLDER / "THIRD_PARTY_NOTICES.txt").write_text(
            "AetherGuide Gold maker pack: third-party data\n\n"
            "Thanks to the Questie team (https://github.com/Questie/Questie). The guides\n"
            "are built from facts in the QuestieDB database (which creatures drop which\n"
            "items, creature, banker and auctioneer positions, quests and their\n"
            "experience), used with the Questie team's permission. Questie's name and\n"
            "logo are theirs; this add-on isn't made or endorsed by the Questie team.\n\n"
            "Some quest givers QuestieDB has no position for are placed with AllTheThings'\n"
            "data (https://github.com/ATTWoWAddon/AllTheThings), used under its license.\n")
        return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att-world", help="tools/data/att_world.json (quest givers QuestieDB has no position for)")
    args = ap.parse_args()
    att_world = json.loads(open(args.att_world).read())["quests"] if args.att_world else {}
    pack = Gold(qd.DB(args.questiedb))
    pack.build(att_world)
    ids = pack.write()
    for name, guides in pack.files.items():
        print(f"{name}:")
        for g, s in guides:
            print(f"  {g['id']:<28} {len(s):3d} steps  {g['title']}")
    print(f"{len(ids)} guides")
    for line in pack.report:
        print("  " + line)
    for line in sorted(set(pack.log)):
        print("  left out: " + line)


if __name__ == "__main__":
    main()
