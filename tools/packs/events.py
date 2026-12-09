"""World events pack (3.0): holidays, invasions and the war effort.

One guide per event, per faction:
- Holidays (Lunar Festival, Darkmoon Faire, Winter Veil, Love is in the Air,
  Midsummer, Hallow's End, Children's Week, the Stranglethorn Fishing
  Extravaganza, Harvest Festival): which quests belong to each comes from
  AllTheThings' Forever holiday files; the quests are planned with
  packlib.Router from QuestieDB (givers, objectives, turn-ins, lead-ins).
- The Scourge Invasion and the Ahn'Qiraj War Effort: QuestieDB's quests filed
  under them, the same way.
- Elemental Invasions: the four invasion bosses at their spawn points, with
  what they drop (AllTheThings).

The game decides when each event is on; the guides say what to do while it is.
4.0: each event guide names the rewards worth chasing (rare or better quest
rewards and companion pets of its quests, from QuestieDB and AllTheThings'
item export) in guide.rewards, which the engine's /ag events shows next to
the game calendar's countdown. Darkmoon Faire decks: one guide per faction
with each deck's cards (where the Ace drops, the level of the monsters the
other cards drop from), the trinket and reputation each deck gives, and the
turn-in at the faire.

    python3 tools/packs/events.py --questiedb ../QuestieDB --att ../AllTheThings --att-world tools/data/att_world.json
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
import corrections  # noqa: E402
import questdata as qd  # noqa: E402
import treasure as T  # noqa: E402

PACK = {"id": "world_events", "title": "World events", "version": "1.1.0", "kind": "pack",
        "addon": "AetherGuide_WorldEvents", "routeSchema": 2, "author": "Fantasy Glass UI"}
FOLDER = "AetherGuide_WorldEvents"
CATEGORY = "World events"
OUT = pl.ROOT / "packs" / FOLDER
HOLIDAYS = [("lunar festival", "Lunar Festival", "Honor the elders across Azeroth for Coins of Ancestry."),
            ("darkmoon faire", "Darkmoon Faire", "Turn in faire tickets and decks while the faire is in town."),
            ("feast of the winter veil", "Feast of the Winter Veil", "Winter Veil quests and gifts."),
            ("love is in the air", "Love is in the Air", "Love is in the Air quests."),
            ("midsummer fire festival", "Midsummer Fire Festival", "Honor the flames and the bonfires."),
            ("hallow's end", "Hallow's End", "Hallow's End quests and tricks."),
            ("children's week", "Children's Week", "Adopt an orphan and show them around."),
            ("stranglethorn fishing extravaganza", "Stranglethorn Fishing Extravaganza",
             "The Sunday fishing contest in Stranglethorn."),
            ("harvest festival", "Harvest Festival", "Harvest Festival quests.")]
SORT_EVENTS = [(-368, "scourge_invasion", "The Scourge Invasion",
                "While the Scourge invade, the Argent Dawn hand out quests and rewards for Necrotic Runes."),
               (-365, "aq_war_effort", "The Ahn'Qiraj War Effort",
                "The war effort hand-ins, while your realm gathers supplies for the gates of Ahn'Qiraj.")]
INVASION_FILE = ".contrib/.db/forever/world events/Elemental Invasions.lua"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


ATT_ITEMS = {}


def worth_chasing(db, quest_ids):
    """[{id, name}] of the rare-or-better quest rewards and companion pets of these quests."""
    out, seen = [], set()
    for iid, it in sorted(db.items.items()):
        if iid in seen or not set(it.get("questRewards") or []) & set(quest_ids):
            continue
        a = ATT_ITEMS.get(iid) or {}
        pet = a.get("class") == 15 and a.get("subclass") == 2
        if a.get("q", 0) >= 3 or pet:
            seen.add(iid)
            out.append((not pet, -a.get("q", 0), {"id": iid, "name": pl.item_name(db, ATT_ITEMS, iid)}))
    return [x[2] for x in sorted(out, key=lambda x: (x[0], x[1], x[2]["id"]))][:8]


def routed(db, faction, aw, quest_ids, gid, title, intro, report, lo=1):
    r = pl.Router(db, faction, att_world=aw)
    targets = [q for q in quest_ids if db.quest(q) and db.faction_ok(q, faction) and r.info(q) is not None]
    if not targets:
        report.append(f"{faction} {title}: no quests we can place")
        return None
    # Quests the route can't take to their hand-in (flames inside dungeons, items
    # looted in enemy cities) come out, with whatever needs them, and the rest is
    # planned again: one unreachable objective shouldn't sink the whole event.
    dropped = set()
    for _ in range(20):
        r = pl.Router(db, faction, att_world=aw)
        order = r.closure([q for q in targets if q not in dropped])
        steps = r.route(order)
        handed = {st.get("questId") for st in steps if st["action"] == "TURNIN"}
        open_ = {q for q in order if q not in handed}
        if not open_:
            break
        # The route stops at the first objective it can't reach: drop that quest and
        # try again; only when there's no such quest drop everything left open.
        last = steps[-1] if steps else {}
        stuck = {last.get("questId")} & open_ if last.get("action") != "TURNIN" else set()
        dropped |= stuck or open_
    steps = [st for st in steps if st.get("questId") is None or st["questId"] in handed]
    for st in steps:
        # Midsummer's stolen flames come from the bonfire in an enemy capital, not from monsters.
        q = db.quest(st.get("questId") or 0) or {}
        if st["action"] == "ACCEPT" and st.get("item") and q.get("name", "").startswith("Stealing "):
            flame = pl.item_name(db, None, st["item"])
            st["note"] = (f"Click the bonfire in the enemy capital to take {flame}, then right-click it to start "
                          f"{q['name']}. City guards will attack you.")
            st["optional"] = True
            st["warn"] = "Enemy capital: city guards will attack you."
    turnins = sum(1 for st in steps if st["action"] == "TURNIN")
    report.append(f"{faction} {title}: {len(order)} quests, {turnins} turn-ins, {len(steps)} steps; "
                  f"left out {len(r.skipped) + len(dropped)}")
    # Only events the data covers well: a few quests planned through to their turn-in,
    # or every quest of a small event.
    whole = len(targets) <= 2 and turnins == len(targets)
    if not steps or (turnins < 3 and not whole):
        report.append(f"  {title} left out: too few of its quests can be planned to the end yet")
        return None
    pl.add_requirements(db, faction, steps)
    pl.check_coords(steps)
    first = steps[0]
    steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                     "radius": 60, "optional": True,
                     "note": f"{title}: {intro} These quests are only offered while the event is on."})
    rewards = worth_chasing(db, handed)
    return ({"id": gid, "title": title, "category": CATEGORY, "pack": PACK["id"], "faction": faction,
             "minLevel": lo, "maxLevel": 60, "repeatable": True, "protected": True, "eventTitle": title,
             "rewards": rewards or None}, steps)


DECKS = [(7907, 19228), (7927, 19277), (7928, 19257), (7929, 19267)]


def deck_guide(db, faction, report):
    sys.path.insert(0, str(pl.ROOT / "tools" / "packs"))
    import common as C
    turnin = None
    for q, deck in DECKS:
        enders = [e for k, e in db.enders(q) if k == "npc"]
        if enders:
            turnin = enders[0]
    pts = [(db.area_to_map[a], x, y, C.zone_name(a)) for a, x, y in C.spawn_list(db, "npc", turnin or 0)
           if a in db.area_to_map]
    if not pts:
        report.append(f"{faction} Darkmoon decks: no position for the turn-in, left out")
        return None
    side = "Elwynn Forest" if faction == "Alliance" else "Mulgore"
    pts.sort(key=lambda p: p[3] != side)
    z, x, y, zname = pts[0]
    others = " or ".join(p[3] for p in pts[1:])
    who = db.name("npc", turnin)
    steps, lines = [], []
    for q, deck in DECKS:
        v = db.quest(q)
        if not v:
            continue
        cards = [i for i, it in sorted(db.items.items()) if (it.get("name") or "").endswith(" of " + db.items[deck]["name"].replace(" Deck", ""))]
        ace = next((i for i in cards if db.items[i]["name"].startswith("Ace of")), None)
        rest = [i for i in cards if i != ace]
        reward = [i for i, it in db.items.items() if q in (it.get("questRewards") or [])]
        rep = next((a for f, a in v["reputationReward"] or [] if f == 909), None)
        bits = [f"{db.items[deck]['name']}: collect the Ace to Eight of {db.items[deck]['name'].replace(' Deck', '')}, "
                f"then right-click the Ace to make the deck"]
        if ace:
            srcs = []
            for n in (db.items[ace].get("npcDrops") or [])[:3]:
                area = (db.npcs.get(n) or {}).get("zoneID") or 0
                d = db.dungeon_area.get(area)
                place = db.dungeons[d][0] if d else C.zone_name(area) if area in C.ZONES else None
                srcs.append(db.name("npc", n) + (f" ({place})" if place else ""))
            if srcs:
                bits.append(f"the Ace drops from {C.name_list(srcs)}")
        levels = [(db.npcs[n].get("minLevel"), db.npcs[n].get("maxLevel")) for i in rest
                  for n in (db.items[i].get("npcDrops") or []) if n in db.npcs and db.npcs[n].get("minLevel")]
        if levels:
            bits.append(f"the other cards drop now and then from monsters level {min(a for a, _ in levels)}-"
                        f"{max(b for _, b in levels)}")
        pay = []
        if reward:
            pay.append(pl.item_name(db, ATT_ITEMS, reward[0]))
        if rep:
            pay.append(f"{rep} Darkmoon Faire reputation")
        if pay:
            bits.append("it gives " + " and ".join(pay))
        lines.append((rep or 0, v["name"]))
        steps.append({"action": "ACCEPT", "questId": q, "zoneMapId": z, "x": x, "y": y, "optional": True,
                      "item": deck, "itemName": db.items[deck]["name"], "note": "; ".join(bits) + "."})
        steps.append({"action": "TURNIN", "questId": q, "zoneMapId": z, "x": x, "y": y, "optional": True,
                      "gameWaypoint": True, "item": deck, "itemName": db.items[deck]["name"],
                      "note": f"Turn in {v['name']} to {who} at the Darkmoon Faire"
                              + (f" (here in {zname}, or in {others} when the faire is there)" if others else "") + "."})
    if not steps:
        return None
    best = sorted(lines, reverse=True)
    top = [n for r, n in best if r == best[0][0] and r]
    intro = ("Darkmoon Faire decks: every card, where it comes from and what each deck pays. "
             + (f"For reputation, {C.name_list(top)} pay best ({best[0][0]} each). " if top else "")
             + "For gold, check what each trinket sells for on your realm's auction house. "
               "Decks can be turned in only while the faire is in town (/ag events).")
    pl.check_coords(steps)
    steps.insert(0, {"action": "TRAVEL", "zoneMapId": z, "x": x, "y": y, "radius": 60, "optional": True, "note": intro})
    report.append(f"{faction} Darkmoon decks: {len(DECKS)} decks, {len(steps)} steps")
    return ({"id": f"events_{faction.lower()}_darkmoon_decks", "title": "Darkmoon Faire decks", "category": CATEGORY,
             "pack": PACK["id"], "faction": faction, "minLevel": 1, "maxLevel": 60, "repeatable": True,
             "protected": True, "eventTitle": "Darkmoon Faire",
             "rewards": [{"id": i, "name": pl.item_name(db, ATT_ITEMS, i)} for q, _ in DECKS
                         for i, it in sorted(db.items.items()) if q in (it.get("questRewards") or [])]}, steps)


def invasion_guide(db, att, att_root, faction):
    sys.path.insert(0, str(pl.ROOT / "tools"))
    import att_world
    text = (pathlib.Path(att_root) / INVASION_FILE).read_text()
    steps = []
    for m in re.finditer(r"(?m)^\t\t\tn\((\d+),\s*\{\s*--\s*([^\n]+)\n", text):
        i, depth = m.end(), 1
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        body = text[m.end():i - 1]
        pts = T.points(body, att_world.UIMAP)
        if not pts:
            continue
        what = T.drops(body, db, att)
        mp, x, y = pts[0]
        steps.append({"action": "TRAVEL", "zoneMapId": mp, "x": x, "y": y, "radius": 60, "optional": True,
                      "note": f"{m.group(2).strip()}, an invasion boss" + (f" (drops {', '.join(what[:4])})" if what else "")
                              + f". {len(pts)} spawn points around here; it only appears during an invasion. "
                                f"Bring a raid group."})
    if not steps:
        return None
    first = steps[0]
    steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                     "radius": 60, "optional": True,
                     "note": "Elemental Invasions: every few days elementals break into Azshara, Un'Goro Crater, "
                             "Winterspring and Silithus. Each zone's invasion ends with a boss: here's where each "
                             "one appears."})
    return ({"id": f"events_{faction.lower()}_elemental_invasions", "title": "Elemental Invasions", "category": CATEGORY,
             "pack": PACK["id"], "faction": faction, "minLevel": 58, "maxLevel": 60, "repeatable": True,
             "protected": True}, steps)


def build(db, att, att_root, aw, att_quests):
    report, files = [], []
    for faction in ("Alliance", "Horde"):
        guides = []
        for key, title, intro in HOLIDAYS:
            ids = sorted(int(q) for q, v in att_quests.items() if v["file"] == f"holidays/{key}.lua")
            g = routed(db, faction, aw, ids, f"events_{faction.lower()}_{slug(key)}", title, intro, report)
            if g:
                guides.append(g)
        for sort, key, title, intro in SORT_EVENTS:
            ids = sorted(q for q, v in db.quests.items() if v["zoneOrSort"] == sort)
            g = routed(db, faction, aw, ids, f"events_{faction.lower()}_{key}", title, intro, report, lo=55)
            if g:
                guides.append(g)
        g = deck_guide(db, faction, report)
        if g:
            guides.append(g)
        g = invasion_guide(db, att, att_root, faction)
        if g:
            guides.append(g)
        files.append((f"WorldEvents_{faction}.lua", guides))
    return files, report


def write_pack(files):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/events.py"
    ids, names = [], []
    for fname, guides in files:
        body = "\n\n".join(pl.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        names.append(fname)
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = ["## Interface: 16001", "## Title: AetherGuide - World events",
           "## Notes: Holidays, Darkmoon Faire decks, the Scourge Invasion, the war effort and Elemental Invasions.",
           "## Author: Jon", f"## Version: {PACK['version']}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
           "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1",
           "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling", ""]
    (OUT / f"{FOLDER}.toc").write_text("\n".join(toc + names + ["Pack.lua"]) + "\n")
    (OUT / "THIRD_PARTY_NOTICES.txt").write_text(
        "AetherGuide World events pack: third-party data\n\n"
        "Quests, givers and objectives come from the QuestieDB database\n"
        "(https://github.com/Questie/Questie), used with the Questie team's permission.\n"
        "Which quests belong to each holiday, and the invasion bosses, come from\n"
        "AllTheThings' Forever data (MIT licence, https://github.com/ATTWoWAddon/AllTheThings).\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att", required=True)
    ap.add_argument("--att-world", required=True)
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    att = pl.load_att_items(args.att)
    ATT_ITEMS.update(att)
    awj = corrections.load_att_world(args.att_world)
    files, report = build(db, att, args.att, awj["quests"], awj["quests"])
    write_pack(files)
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
