"""Pre-raid gear candidates for the Endgame pack (4.5), for the engine's pre-raid planner (PreRaid.lua).

Writes packs/AetherGuide_Endgame/PreRaid.lua:

    AetherGuide:RegisterPackData("preraid", {
        [itemId] = { e = effort, src = "where", side = "Alliance" | "Horde", rep = { factionId, standing } },
    })

Candidates are rare or epic weapons and armor of item level 58 or more (or, where the item
level isn't known, needing level 55 or more), from:

  e = 1  quest rewards (QuestieDB; quests of level 55+, no raid kill, no class or profession quests)
  e = 2  5-player dungeon drops (AllTheThings' Forever dungeon files, read as text)
  e = 3  10-player Upper Blackrock Spire drops (by boss: the UBRS bosses are named below)
  e = 4  reputation rewards (AllTheThings' item export: the faction and standing they need; the vendor
         from QuestieDB where it has one)

Not in it: crafted items (their materials aren't in the data), raid and world boss drops (not pre-raid)
and world drops. The engine ranks the candidates for your class and role from the stats the game
reports for each item: nothing here says which item is best.
"""
import pathlib
import re

import att_loot
import dungeons_classes_dungeon_extras as dce
import packlib as pl

DUNGEONS = ".contrib/.db/forever/dungeons & raids"
ITEMS = ".contrib/.db/forever/.config/exports/ItemDB.lua"
# Upper Blackrock Spire's bosses (the rest of Blackrock Spire is the 5-player lower half).
UBRS = {"Pyroguard Emberseer", "Solakar Flamewreath", "Goraluk Anvilcrack", "Jed Runewatcher", "Warchief Rend Blackhand",
        "Gyth", "The Beast", "General Drakkisath", "Lord Valthalak"}
RAW_STANDING = [(42000, 8), (21000, 7), (9000, 6), (3000, 5), (0, 4)]


def standing(raw):
    return next(n for start, n in RAW_STANDING if raw >= start)


def item_level(db, att, iid):
    return (db.items.get(iid) or {}).get("itemLevel") or (att.get(iid) or {}).get("iLvl") or 0


def wanted(db, att, recs, iid):
    rec = recs.get(iid)
    if not rec or not rec["equip"] or rec["cls"] not in (2, 4):
        return False
    # The client table's quality is missing for many items (left at 1); AllTheThings' export has more.
    q = max(rec["q"], (att.get(iid) or {}).get("q") or 0)
    known = q > 1 or (att.get(iid) or {}).get("q") is not None
    if known and q < 3:
        return False
    ilvl = item_level(db, att, iid)
    return ilvl >= 58 if ilvl else rec["lvl"] >= 55


def dungeon_files(att_root):
    out = []
    for f in sorted((pathlib.Path(att_root) / DUNGEONS).glob("*.lua")):
        head = f.read_text(errors="replace").splitlines()[:40]
        if f.stem.startswith("0.") or any(re.match(r"^--\[=*\[", h) for h in head[:8]) \
                or any("isRaid = true" in h for h in head):
            continue
        out.append(f)
    return out


def rep_minimums(att_root):
    """{item: (factionId, raw points)} from AllTheThings' item export (minReputation={id,points})."""
    text = (pathlib.Path(att_root) / ITEMS).read_text(errors="replace")
    return {int(m.group(1)): (int(m.group(2)), int(m.group(3)))
            for m in re.finditer(r"^\[(\d+)\]=\{.*?minReputation=\{(\d+),(\d+)\}", text, re.M)}


def candidates(db, att, att_root, quest_picks, report):
    """{item: {e, src, side?, rep?}}. quest_picks: {faction: {questId: [items]}} from the gear guide."""
    recs = dce.item_records(att_root)
    out = {}

    def add(iid, row):
        cur = out.get(iid)
        if cur is None or row["e"] < cur["e"]:
            out[iid] = row
        elif cur.get("side") and row.get("side") and cur["side"] != row["side"] and row["e"] == cur["e"]:
            cur.pop("side")          # both factions get it

    for faction, picks in sorted(quest_picks.items()):
        for qid, items in sorted(picks.items()):
            for iid in items:
                if wanted(db, att, recs, iid):
                    add(iid, {"e": 1, "src": db.quest(qid)["name"], "side": faction})
    names = {dce.norm(v[0]): v[0] for v in db.dungeons.values()}
    n_drop = 0
    for f in dungeon_files(att_root):
        dungeon = names.get(dce.norm(f.stem), f.stem.title())
        for d in att_loot.drops(f):
            if d.source not in ("boss", "trash", "bosses") or not wanted(db, att, recs, d.item):
                continue
            who = re.sub(r"\s*\(Rare\)$", "", d.name or "")
            effort = 3 if who in UBRS else 2
            src = f"{who}, {dungeon}" if d.source == "boss" and who else f"{dungeon} (any monster)"
            add(d.item, {"e": effort, "src": src})
            n_drop += 1
    n_rep = 0
    for iid, (fac, raw) in sorted(rep_minimums(att_root).items()):
        if not wanted(db, att, recs, iid):
            continue
        vend = sorted((db.items.get(iid) or {}).get("vendors") or [])
        row = {"e": 4, "rep": [fac, standing(raw)], "src": db.npcs[vend[0]]["name"] if vend and vend[0] in db.npcs
               else "a reputation reward"}
        add(iid, row)
        n_rep += 1
    by = {}
    for r in out.values():
        by[r["e"]] = by.get(r["e"], 0) + 1
    report.append(f"Pre-raid candidates: {len(out)} items (quests {by.get(1, 0)}, dungeons {by.get(2, 0)}, "
                  f"UBRS {by.get(3, 0)}, reputation {by.get(4, 0)}); {n_drop} dungeon drops and {n_rep} "
                  f"reputation rewards looked at")
    return out


def lua(out, header):
    lines = [header.rstrip("\n"), "if not AetherGuide.RegisterPackData then return end", "",
             'AetherGuide:RegisterPackData("preraid", {']
    for iid, r in sorted(out.items()):
        parts = [f"e = {r['e']}", f"src = {pl.val(r['src'])}"]
        if r.get("side"):
            parts.append(f"side = {pl.val(r['side'])}")
        if r.get("rep"):
            parts.append(f"rep = {pl.val(r['rep'])}")
        lines.append(f"    [{iid}] = {{ " + ", ".join(parts) + " },")
    lines.append("})")
    return "\n".join(lines) + "\n"
