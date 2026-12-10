"""Dungeon extras for the dungeons and classes pack (4.0).

Called from dungeons_classes.py after the walkthroughs are written:

    files, guide_ids = dungeon_extras.write(out, db, att_root, report)

Writes:
  DungeonExtras.lua     AetherGuide.DungeonExtras, data the engine's dungeon features read:
                          loot[instanceId]  = { { npc, name, items, other }, ..., { trash = true, items } }
                                              boss (roster order, then others) and trash drops (uncommon and better gear, and
                                              anything in a dungeon set), from AllTheThings
                          items[itemId]     = { quality, required level, inventory type, item class,
                                              subclass, class mask or -1 }  (AllTheThings' item export)
                          sets[CLASS]       = { name, items = { { id, sources } } }  the dungeon set and
                                              where each piece drops (instance, boss NPC or trash)
                          roles[instanceId] = { [npcId] = { tank, healer, damage } }  boss cards
                          tank[instanceId]  = { lines }, tankGeneral = { lines }   tank training notes
                          par[instanceId]   = { gold, silver, bronze }  target clear times (seconds)
                        and adds the Gordok Tribute Chest to the loot panel's other sources.
  Dungeons_Tribute.lua  the Dire Maul tribute run walkthrough

Facts come from QuestieDB (quests, NPCs) and AllTheThings (who drops what, item
records); the words are ours, in dungeons_classes_dungeon_notes.py.
"""
import csv
import pathlib
import re

import att_loot
from dungeons_classes_dungeon_notes import PAR_MINUTES, ROLES, SET_NAMES, TANK, TANK_GENERAL, TRIBUTE, par
from dungeons_classes_dungeons import DUNGEONS

TRIBUTE_ID = "pack_dc_dungeon_dire_maul_tribute"
CHEST = 179564          # Gordok Tribute Chest (object)
MIZZLE = 14353          # Mizzle the Crafty
DIRE_MAUL = 2557        # area
NORTH = ["Guard Mol'dar", "Stomper Kreeg", "Guard Fengus", "Guard Slip'kik", "Captain Kromcrush", "King Gordok"]
CLASS_BITS = {1: "WARRIOR", 2: "PALADIN", 4: "HUNTER", 8: "ROGUE", 16: "PRIEST", 64: "SHAMAN", 128: "MAGE",
              256: "WARLOCK", 1024: "DRUID"}


def norm(s):
    s = re.sub(r"^\d+(\.\d+)* - ", "", s.lower())
    return re.sub(r"[^a-z0-9]+", "", re.sub(r"^the ", "", s))


def lua(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (list, tuple)):
        return "{" + ", ".join(lua(x) for x in v) + "}"
    if isinstance(v, dict):
        parts = []
        for k, x in v.items():
            if x is None:
                continue
            key = k if isinstance(k, str) and re.match(r"^[A-Za-z_]\w*$", k) else f"[{lua(k)}]"
            parts.append(f"{key} = {lua(x)}")
        return "{" + ", ".join(parts) + "}"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


def load_guides(out):
    """The walkthroughs just written (Dungeons.lua, Dungeons_Forever.lua)."""
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute("guides = {}; AetherGuide = { API_VERSION = 1 }; function AetherGuide:RegisterGuide(g) table.insert(guides, g) end")
    for name in ("Dungeons.lua", "Dungeons_Forever.lua"):
        p = out / name
        if p.exists():
            rt.execute(p.read_text(encoding="utf-8"))

    def py(v):
        if hasattr(v, "items"):
            d = {k: py(x) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}  # Lua's key order varies by run
            if d and all(isinstance(k, int) for k in d):
                return [d[i] for i in sorted(d)]
            return d
        return v
    return [py(g) for g in rt.globals().guides.values()]


def item_records(att_root):
    """{item: dict(q, lvl, inv, cls, sub, mask, equip)} from AllTheThings' copies of the
    client's Item and ItemSearchName tables (class mask -1: any class)."""
    wago = pathlib.Path(att_root) / ".contrib" / ".db" / "forever" / ".config" / ".wago"
    out = {}
    with sorted(wago.glob("Item.[0-9]*.csv"))[-1].open(encoding="utf-8", errors="replace") as fh:
        for row in csv.DictReader(fh):
            cls, inv = int(row["ClassID"]), int(row["InventoryType"])
            out[int(row["ID"])] = dict(q=1, lvl=0, inv=inv, cls=cls, sub=int(row["SubclassID"]), mask=-1,
                                      equip=cls in (2, 4) and inv > 0)
    with sorted(wago.glob("ItemSearchName.[0-9]*.csv"))[-1].open(encoding="utf-8", errors="replace") as fh:
        for row in csv.DictReader(fh):
            rec = out.get(int(row["ID"]))
            if rec:
                mask = int(row.get("AllowableClass") or -1)
                rec["mask"] = -1 if mask in (-1, 0) or mask & 0x5DF == 0x5DF else mask
                rec["q"] = int(row.get("OverallQualityID") or 1)
                rec["lvl"] = int(row.get("RequiredLevel") or 0)
    return out


def set_pieces(att_root):
    """{CLASS: [item]} the dungeon set pieces each class trades in for the upgrade quests."""
    path = pathlib.Path(att_root) / ".contrib" / ".db" / "forever" / "dungeons & raids" / "0.5 - dungeon sets.lua"
    text = path.read_text(encoding="utf-8", errors="replace")
    heads = list(re.finditer(r"\bcl\((\w+),\s*\{", text))
    out = {}
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        ids = re.findall(r'\{\s*"i",\s*(\d+),\s*1\s*\}', text[m.end():end])
        out[m.group(1)] = list(dict.fromkeys(int(x) for x in ids))
    return out


def is_set_piece(rec):
    return bool(rec) and rec["cls"] == 4 and rec["q"] == 3 and rec["equip"]


def dungeon_files(att_root):
    folder = pathlib.Path(att_root) / ".contrib" / ".db" / "forever" / "dungeons & raids"
    return {norm(f.stem): f for f in folder.glob("*.lua")}


def write(out, db, att_root, report):
    out = pathlib.Path(out)
    report.append("Dungeon extras:")
    if not att_root:
        report.append("  no --att: dungeon extras left out")
        return [], []
    guides = [g for g in load_guides(out) if g.get("instanceId")]
    items = item_records(att_root)
    files = dungeon_files(att_root)
    by_area_name = {DUNGEONS_NAME(db, a): a for a in DUNGEONS}

    loot, used, sources = {}, set(), {}
    roles, tank, pars = {}, {}, {}
    chest = []
    for g in guides:
        iid = int(g["instanceId"])
        f = files.get(norm(g["dungeon"]))
        roster = {int(b["npcId"]): b["name"] for b in g.get("bosses") or [] if b.get("npcId")}
        named = {b["name"]: int(b["npcId"]) for b in g.get("bosses") or [] if b.get("npcId")}
        area = by_area_name.get(g["dungeon"])
        if f:
            per_boss, trash, others = {}, [], {}
            all_drops = att_loot.drops(f)
            # Roster bosses AllTheThings files under no creature of theirs (an encounter whose
            # first creature is another, such as The Shaper's Terrace's Ravasaur Hunters) take
            # that encounter's drops (5.0 #73). By encounter only then: AllTheThings' encounter
            # numbers are off by one in places (its Maraudon e(423) is Noxxion).
            by_creature = {d.npc for d in all_drops if d.source == "boss"} | \
                {c for d in all_drops if d.source == "boss" for c in d.creatures}
            by_enc = {}
            for b in g.get("bosses") or []:
                if b.get("npcId") and int(b["npcId"]) not in by_creature and b.get("name") not in \
                        {d.name for d in all_drops}:
                    for e in [b.get("encounterId")] + list(b.get("alternateEncounterIds") or []):
                        if e:
                            by_enc[int(e)] = int(b["npcId"])
            for d in all_drops:
                rec = items.get(d.item)
                if not rec or not rec["equip"] or rec["q"] < 2:
                    continue
                npc = d.npc
                if d.source == "boss" and npc not in roster and d.name in named:
                    npc = named[d.name]
                if d.source == "boss" and npc not in roster and d.encounter in by_enc:
                    npc = by_enc[d.encounter]
                # One encounter, several roster bosses (the Sunken Temple's four dragons):
                # each of them drops it.
                shared = [c for c in d.creatures if c in roster and c != npc] if d.source == "boss" else []
                if d.source == "boss" and npc:
                    for n in [npc] + shared:
                        if n not in roster:
                            others.setdefault(n, d.name)
                        lst = per_boss.setdefault(n, [])
                        if d.item not in lst:
                            lst.append(d.item)
                        sources.setdefault(d.item, []).append((iid, n))
                elif d.source in ("trash", "bosses"):
                    if d.item not in trash:
                        trash.append(d.item)
                    sources.setdefault(d.item, []).append((iid, 0))
                elif d.source == "object" and d.object == CHEST and d.item not in chest:
                    chest.append(d.item)
                    continue
                else:
                    continue
                used.add(d.item)
            rows = [dict(npc=n, name=roster[n], items=sorted(per_boss[n]))
                    for n in [int(b["npcId"]) for b in g["bosses"] if b.get("npcId")] if n in per_boss]
            rows += [dict(npc=n, name=nm, other=True, items=sorted(per_boss[n])) for n, nm in others.items()]
            if trash:
                rows.append(dict(trash=True, items=sorted(trash)))
            if rows:
                loot[iid] = rows
        if area in ROLES:
            cards = {}
            for boss, (t, h, dmg) in ROLES[area].items():
                if boss in named:
                    cards[named[boss]] = dict(tank=t, healer=h, damage=dmg)
                else:
                    report.append(f"  {g['dungeon']}: role card for {boss}, who isn't on the roster")
            roles[iid] = cards
        if area in TANK:
            tank[iid] = TANK[area]
        if g.get("bosses"):
            pars[iid] = par(len(g["bosses"]))
    used |= set(chest)

    sets = {}
    for cls, pieces in set_pieces(att_root).items():
        if cls not in SET_NAMES:
            continue
        rows = []
        for it in pieces:
            if not is_set_piece(items.get(it)):
                continue
            src = sorted(set(sources.get(it, [])))
            rows.append(dict(id=it, sources=[list(s) for s in src]))
            used.add(it)
            if not src:
                report.append(f"  {cls}: no dungeon source for set piece {it}")
        sets[cls] = dict(name=SET_NAMES[cls], items=rows)

    recs = {}
    for it in sorted(used):
        r = items.get(it)
        if r:
            recs[it] = [r["q"], r["lvl"], r["inv"], r["cls"], r["sub"], r["mask"]]

    lines = ["-- " + "AetherGuide_DungeonsAndClasses/DungeonExtras.lua",
             "-- Dungeon loot, dungeon sets, boss role cards, tank notes and target clear times.",
             "-- Who drops what and the item records come from AllTheThings (MIT, see THIRD_PARTY_NOTICES.txt);",
             "-- the role cards, tank notes and target times are our own.",
             "-- Generated by tools/packs/dungeons_classes_dungeon_extras.py. Edit the generator, not this file.",
             "if not AetherGuide then return end",
             "local X = {}",
             "AetherGuide.DungeonExtras = X",
             "-- items[id] = { quality, required level, inventory type, item class, subclass, class mask (-1 any) }",
             "X.items = {"]
    for it, r in recs.items():
        lines.append(f"    [{it}] = {lua(r)},")
    lines.append("}")
    lines.append("X.loot = {")
    for iid, rows in sorted(loot.items()):
        lines.append(f"    [{iid}] = {{")
        for r in rows:
            lines.append(f"        {lua(r)},")
        lines.append("    },")
    lines.append("}")
    lines.append("X.sets = {")
    for cls, s in sets.items():
        lines.append(f"    {cls} = {{ name = {lua(s['name'])}, items = {{")
        for r in s["items"]:
            lines.append(f"        {lua(r)},")
        lines.append("    } },")
    lines.append("}")
    lines.append("X.roles = {")
    for iid, cards in sorted(roles.items()):
        lines.append(f"    [{iid}] = {{")
        for npc, c in cards.items():
            lines.append(f"        [{npc}] = {lua(c)},")
        lines.append("    },")
    lines.append("}")
    lines.append("X.tank = " + lua({iid: v for iid, v in sorted(tank.items())}))
    lines.append("X.tankGeneral = " + lua(TANK_GENERAL))
    lines.append(f"-- Our targets: {', '.join(f'{k} {v} min' for k, v in PAR_MINUTES.items())} per boss, "
                 "rounded up to 5 minutes, at least 15.")
    lines.append("X.par = " + lua({iid: v for iid, v in sorted(pars.items())}))
    if chest:
        lines.append("X.tributeChest = " + lua(sorted(chest)))
        lines.append("local other = AetherGuide.DungeonLootOtherSources")
        lines.append("if type(other) == \"table\" then")
        lines.append("    other[429] = other[429] or {}")
        lines.append("    other[429][\"Gordok Tribute Chest\"] = X.tributeChest")
        lines.append("end")
    (out / "DungeonExtras.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")
    report.append(f"  {len(recs)} items, loot for {len(loot)} dungeons, sets for {len(sets)} classes, "
                  f"role cards for {sum(len(c) for c in roles.values())} bosses, tribute chest {len(chest)} items")

    written, ids = ["DungeonExtras.lua"], []
    trib = tribute_guide(db, guides, chest, report)
    if trib:
        (out / "Dungeons_Tribute.lua").write_text(trib, encoding="utf-8")
        written.append("Dungeons_Tribute.lua")
        ids.append(TRIBUTE_ID)
    return written, ids


def DUNGEONS_NAME(db, area):
    return db.dungeons[area][0] if area in db.dungeons else None


def tribute_guide(db, guides, chest, report):
    """The Dire Maul tribute run: a walkthrough of the North wing that kills only the king."""
    from dungeons_classes import file_header, guide_lua
    dm = next((g for g in guides if g.get("dungeon") == "Dire Maul"), None)
    if not dm:
        report.append("  no Dire Maul walkthrough: tribute run left out")
        return None
    bosses = [b for b in dm["bosses"] if b["name"] in NORTH]
    if len(bosses) != len(NORTH):
        report.append("  Dire Maul North bosses missing from the roster: tribute run left out")
        return None
    king = next(i for i, b in enumerate(bosses, 1) if b["name"] == "King Gordok")
    inst_map = dm["mapIds"][0]
    e = dm["entrance"]

    def qstep(action, qid, note, **kw):
        q = db.quest(qid)
        assert q, qid
        return dict(action=action, questId=qid, zoneMapId=inst_map, gameWaypoint=True, dungeon="Dire Maul",
                    note=note.format(name=q["name"]), **kw)

    def objective_items(qid):
        q = db.quest(qid)
        objs = (q["objectives"] or {}).get(3) or []
        return [db.items.get(o[0] if isinstance(o, list) else o, {}).get("name") for o in objs]

    trap_items = " and ".join(n for n in objective_items(1193) if n)
    suit_items = ", ".join(n for n in objective_items(5518) if n)
    mizzle = db.npcs.get(MIZZLE, {}).get("name", "Mizzle the Crafty")
    note_chest = TRIBUTE["chest"].replace("Mizzle the Crafty", mizzle)
    steps = [
        qstep("ACCEPT", 1193, TRIBUTE["trap"] + " Accept {name} at the broken trap.", minLevel=db.quest(1193)["requiredLevel"]),
        dict(action="TRAVEL", zoneMapId=e["zoneMapId"], x=e["x"], y=e["y"], radius=40, optional=True, dungeon="Dire Maul",
             note=TRIBUTE["entrance"], warn=" ".join(TRIBUTE["tips"])),
        qstep("COMPLETE", 1193, "{name}: bring " + (trap_items or "what the quest asks for") + "."),
        qstep("TURNIN", 1193, "Turn in {name} at the trap, then lure Guard Slip'kik into it."),
        qstep("ACCEPT", 5518, TRIBUTE["suit"] + " Accept {name} from Knot Thimblejack.",
              minLevel=db.quest(5518)["requiredLevel"]),
        qstep("COMPLETE", 5518, "{name}: bring " + (suit_items or "what the quest asks for") + "."),
        qstep("TURNIN", 5518, "Turn in {name} to Knot Thimblejack and put on the suit before Captain Kromcrush."),
        qstep("ACCEPT", 5525, TRIBUTE["knot"] + " Accept {name} from Knot Thimblejack.", optional=True,
              minLevel=db.quest(5525)["requiredLevel"]),
        qstep("TURNIN", 5525, "Turn in {name} to Knot Thimblejack.", optional=True),
        dict(action="BOSS", bossIndex=king, stepId="tribute:king", note=TRIBUTE["king"] + " " + note_chest,
             warn="Every guard you kill makes the tribute smaller."),
    ]
    guide = dict(id=TRIBUTE_ID, title="Dire Maul tribute run", category="Dungeon walkthroughs", faction="Both",
                 minLevel=dm.get("minLevel"), maxLevel=dm.get("maxLevel"), pack="dungeons_classes", kind="walkthrough",
                 dungeon="Dire Maul", instanceId=dm["instanceId"], mapIds=dm["mapIds"],
                 entrance=dict(zoneMapId=e["zoneMapId"], x=e["x"], y=e["y"]), protected=True,
                 bosses=[{k: b.get(k) for k in ("name", "npcId", "encounterId", "where")} for b in bosses],
                 tips=[dict(text=t) for t in TRIBUTE["tips"] + [note_chest]])
    report.append(f"  Dire Maul tribute run: {len(steps)} steps, {len(chest)} chest items")
    return file_header("Dungeons_Tribute.lua", "The Dire Maul tribute run (North wing, only the king dies).") \
        + guide_lua(guide, steps, extra=("bosses", "tips")) + "\n"
