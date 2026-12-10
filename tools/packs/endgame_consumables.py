"""Consumables planner data for the Endgame pack (4.5), for the engine's /ag consumables (Consumables.lua).

Writes packs/AetherGuide_Endgame/Consumables.lua:

    AetherGuide:RegisterPackData("consumables", {
        ["endgame_raid_molten_core"] = { raid = "Molten Core", items = {
            { id = 13457, n = 5, roles = { ... } | nil, why = "...", src = "..." }, ... } },
    })

What to bring is our suggestion for one raid night (counts included), said as such in the window. Where
each thing comes from is from QuestieDB: vendors, for crafted things the recipe and where the recipe comes
from, and for anything else the monsters that drop it (with their zones, when eight or fewer kinds do).
Materials aren't in the data: the engine shows them where the game has told it (a profession window
any of your characters opened).
"""
import collections

import packlib as pl
from routes import ZONE_NAMES

ALL = None
CASTER = ["caster", "healer"]
MELEE = ["melee", "tank"]
# (item name, count, roles, why) for every raid.
BASE = [
    ("Major Healing Potion", 5, ALL, "for emergencies"),
    ("Major Mana Potion", 5, CASTER, "for long fights"),
    ("Flask of the Titans", 1, ["tank"], "more health on progression nights"),
    ("Flask of Supreme Power", 1, ["caster"], "spell damage on progression nights"),
    ("Flask of Distilled Wisdom", 1, ["healer"], "more mana on progression nights"),
    ("Elixir of the Mongoose", 3, ["melee"], "agility and critical strike"),
    ("Elixir of Giants", 3, MELEE, "strength"),
    ("Greater Arcane Elixir", 3, ["caster"], "spell damage"),
    ("Elixir of Fortitude", 3, ["tank"], "more health"),
    ("Free Action Potion", 2, ALL, "for stuns and roots"),
    ("Winterfall Firewater", 3, ["melee"], "attack power"),
    ("Dense Sharpening Stone", 5, MELEE, "for bladed weapons"),
    ("Brilliant Wizard Oil", 1, ["caster"], "spell damage on your weapon"),
    ("Brilliant Mana Oil", 1, ["healer"], "mana and healing on your weapon"),
]
# Raid walkthrough area ID: extra (item name, count, roles, why).
EXTRA = {
    2159: [("Greater Fire Protection Potion", 2, ALL, "her breath and the lava are fire")],
    2717: [("Greater Fire Protection Potion", 5, ALL, "fire damage all through Molten Core, above all Ragnaros")],
    2677: [("Greater Fire Protection Potion", 3, ALL, "fire from the drakes and Nefarian"),
           ("Greater Shadow Protection Potion", 2, ALL, "shadow flame and Nefarian's calls")],
    1977: [("Greater Nature Protection Potion", 1, ALL, "poisons and nature damage on several bosses")],
    3429: [("Greater Nature Protection Potion", 2, ALL, "nature damage from Ossirian and the bugs")],
    3428: [("Greater Nature Protection Potion", 5, ALL, "Princess Huhuran and Viscidus' poison"),
           ("Greater Shadow Protection Potion", 2, ALL, "C'Thun's shadow damage")],
    3456: [("Greater Frost Protection Potion", 3, ALL, "Sapphiron and Kel'Thuzad"),
           ("Greater Shadow Protection Potion", 3, ALL, "Loatheb and the Four Horsemen"),
           ("Greater Nature Protection Potion", 2, ALL, "Grobbulus and Heigan")],
}
MAX_DROPPERS = 8


def zone_of(db, kind, eid):
    for area in sorted(db.spawn_areas(kind, eid)):
        m = db.area_to_map.get(area)
        if m in ZONE_NAMES:
            return ZONE_NAMES[m]
        d = db.dungeon_area.get(area)
        if d:
            return db.dungeons[d][0]
    return None


def droppers(db, item, key, kind):
    ids = item.get(key) or []
    if not ids or len(ids) > MAX_DROPPERS:
        return None
    zones = collections.Counter(z for z in (zone_of(db, kind, e) for e in ids) if z)
    names = sorted({db.name(kind, e) for e in ids})[:3]
    where = ", ".join(z for z, _ in zones.most_common(2))
    return ", ".join(names) + (f" ({where})" if where else "")


def source(db, att, iid, name):
    it = db.items.get(iid) or {}
    bits = []
    vend = sorted({db.name("npc", v) for v in it.get("vendors") or []})
    if vend:
        bits.append("sold by " + ", ".join(vend[:2]))
    crafted = None
    for prefix in ("Recipe: ", "Plans: ", "Formula: ", "Schematic: "):
        try:
            rid = pl.find_item(db, att, prefix + name)
        except KeyError:
            continue
        r = db.items.get(rid) or {}
        how = []
        rv = sorted({db.name("npc", v) for v in r.get("vendors") or []})
        if rv:
            how.append("sold by " + ", ".join(rv[:2]))
        d = droppers(db, r, "npcDrops", "npc")
        if d:
            how.append("dropped by " + d)
        crafted = "crafted (" + prefix + name + (": " + "; ".join(how) if how else "") + ")"
        break
    # Monsters that drop it, only for things nobody crafts (a crafted potion's rare drops aren't a farm).
    d = None if crafted else droppers(db, it, "npcDrops", "npc")
    if d:
        bits.append("dropped by " + d)
    if crafted:
        bits.append(crafted)
    return "; ".join(bits) or "the auction house or a crafter"


def plan(db, att, raids, report):
    """{guide id: {raid, items}} for each raid walkthrough: [(guide, steps)] from raid_guides."""
    out, missing = {}, set()
    by_name = {db.dungeons[a][0]: a for a in EXTRA if a in db.dungeons}
    for g, _ in raids:
        area = by_name.get(g.get("dungeon"))
        rows = []
        for name, n, roles, why in BASE + EXTRA.get(area, []):
            try:
                iid = pl.find_item(db, att, name)
            except KeyError:
                missing.add(name)
                continue
            row = {"id": iid, "n": n, "why": why, "src": source(db, att, iid, name)}
            if roles:
                row["roles"] = roles
            rows.append(row)
        out[g["id"]] = {"raid": g.get("dungeon"), "items": rows}
    report.append(f"Consumables: {len(out)} raids; not in the data: {sorted(missing) or 'none'}")
    return out


def lua(out, header):
    lines = [header.rstrip("\n"), "if not AetherGuide.RegisterPackData then return end", "",
             'AetherGuide:RegisterPackData("consumables", {']
    for gid, r in sorted(out.items()):
        lines.append(f"    [{pl.val(gid)}] = {{ raid = {pl.val(r['raid'])}, items = {{")
        for row in r["items"]:
            parts = [f"id = {row['id']}", f"n = {row['n']}"]
            if row.get("roles"):
                parts.append(f"roles = {pl.val(row['roles'])}")
            parts += [f"why = {pl.val(row['why'])}", f"src = {pl.val(row['src'])}"]
            lines.append("        { " + ", ".join(parts) + " },")
        lines.append("    } },")
    lines.append("})")
    return "\n".join(lines) + "\n"
