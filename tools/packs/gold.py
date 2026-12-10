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

Every spot is a real spawn point from the data. Prices change from realm to
realm, so the notes say what sells, not for how much.

    python3 tools/packs/gold.py --questiedb ../QuestieDB
"""
import argparse
import sys

import common as C
import professions as P
from common import qd

ADDON = "AetherGuide_Gold"
FOLDER = C.ROOT / "packs" / ADDON
GEN = "tools/packs/gold.py"
PACK_ID, PACK_TITLE, PACK_VERSION = "gold", "Gold maker", "1.2.0"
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
    ("first_aid", 5, 60, 5, "Keep bandages: cheap healing between fights saves time eating.", []),
]
# What a row costs in all, in copper, where it's a set price: /ag spend says how much of
# it you have. The first mount at 40: 100 gold in all on Forever (owner confirmed in game; 90 with the
# 10% reputation discount at Honored, per Forever guide sites).
FIRST_MOUNT_COST = 100 * 10000
SPEND_COST = {"mount": FIRST_MOUNT_COST}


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

    def build(self):
        for faction in ("Alliance", "Horde"):
            guides = []
            for b in BRACKETS:
                g = self.bracket_guide(faction, *b)
                if g:
                    guides.append(g)
            guides.append(self.neutral_guide(faction))
            self.files[f"Gold_{faction}.lua"] = guides

    def write(self):
        FOLDER.mkdir(parents=True, exist_ok=True)
        ids = []
        for name, guides in self.files.items():
            (FOLDER / name).write_text(C.file_lua(f"{ADDON}/{name}", GEN, guides))
            ids += [g["id"] for g, _ in guides]
        pack = [f"-- {ADDON}/Pack.lua", f"-- Generated by {GEN}. Edit the generator, not this file.",
                "if not AetherGuide or AetherGuide.API_VERSION ~= 1 or not AetherGuide.RegisterPack then return end", "",
                "AetherGuide:RegisterPack({", f"    id = {C.lua_val(PACK_ID)},", f"    title = {C.lua_val(PACK_TITLE)},",
                f"    version = {C.lua_val(PACK_VERSION)},", '    kind = "pack",', f"    addon = {C.lua_val(ADDON)},",
                "    routeSchema = 2,", "    guides = {"] + [f"        {C.lua_val(i)}," for i in ids] + ["    },", "})", ""]
        (FOLDER / "Pack.lua").write_text("\n".join(pack))
        (FOLDER / "Plan.lua").write_text(self.plan_lua())
        toc = ["## Interface: 16001", "## Title: AetherGuide - Gold maker",
               "## Notes: Farms that pay at each level range, where to sell what you farm, neutral auction trading and gold planners.",
               "## Author: Jon", f"## Version: {PACK_VERSION}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
               "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1",
               "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling",
               ""] + list(self.files) + ["Plan.lua", "Pack.lua", ""]
        (FOLDER / f"{ADDON}.toc").write_text("\n".join(toc))
        (FOLDER / "THIRD_PARTY_NOTICES.txt").write_text(
            "AetherGuide Gold maker pack: third-party data\n\n"
            "Thanks to the Questie team (https://github.com/Questie/Questie). The guides\n"
            "are built from facts in the QuestieDB database (which creatures drop which\n"
            "items, creature and banker positions), used with the Questie team's\n"
            "permission. Questie's name and logo are theirs; this add-on isn't made or\n"
            "endorsed by the Questie team.\n")
        return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    args = ap.parse_args()
    pack = Gold(qd.DB(args.questiedb))
    pack.build()
    ids = pack.write()
    for name, guides in pack.files.items():
        print(f"{name}:")
        for g, s in guides:
            print(f"  {g['id']:<28} {len(s):3d} steps  {g['title']}")
    print(f"{len(ids)} guides")
    for line in sorted(set(pack.log)):
        print("  left out: " + line)


if __name__ == "__main__":
    main()
