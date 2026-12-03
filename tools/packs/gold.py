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
PACK_ID, PACK_TITLE, PACK_VERSION = "gold", "Gold maker", "1.0.0"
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
    4306: "Silk is wanted by tailors from 125 to 200 and for Silk Bandages.",
    4338: "Mageweave goes to tailors leveling to 250 and to Mageweave Bandages.",
    14047: "Runecloth sells to tailors, and the cloth quartermasters in the capitals take stacks for reputation.",
}
EXTRA_SELLS = {
    "elemental reagents": "Elemental reagents sell to alchemists, blacksmiths, engineers and enchanters.",
    "essences and Felcloth": "Essences go to alchemists and enchanters (and Arcanite transmutes); Felcloth to "
                             "tailors for Mooncloth and warlock gear.",
}
BANKERS = {"Alliance": [(1519, "Stormwind"), (1537, "Ironforge"), (1657, "Darnassus")],
           "Horde": [(1637, "Orgrimmar"), (1497, "the Undercity"), (1638, "Thunder Bluff")]}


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

    def build(self):
        for faction in ("Alliance", "Horde"):
            guides = []
            for b in BRACKETS:
                g = self.bracket_guide(faction, *b)
                if g:
                    guides.append(g)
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
        toc = ["## Interface: 16001", "## Title: AetherGuide - Gold maker",
               "## Notes: Farms that pay at each level range, and where to sell what you farm.",
               "## Author: Jon", f"## Version: {PACK_VERSION}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
               "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1",
               "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling",
               ""] + list(self.files) + ["Pack.lua", ""]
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
