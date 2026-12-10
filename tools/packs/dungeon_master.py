"""Dungeon master: level 60 notes for each dungeon walkthrough (Dungeons and classes pack, 4.5).

    python3 tools/packs/dungeon_master.py --questiedb ../QuestieDB

Writes DungeonMaster.lua (after DungeonExtras.lua in the TOC): AetherGuide.DungeonExtras.master,
read by the engine's DungeonMaster.lua (/ag master, and a line under a walkthrough at 58+).

From the data, per dungeon:
  - how high its bosses' levels go (QuestieDB's creature levels), and from that whether a
    level 60 can usually solo it (rule of thumb below, said as one);
  - which bosses are worth killing and why: a quest objective in the walkthrough (the
    boss named in a step's note), a dungeon set piece or an epic in its loot (DungeonExtras);
  - which bosses none of those apply to: "skip them when farming, if the way past is open"
    (the data doesn't say which bosses open doors, so we don't claim a boss can be skipped).
Our own words, and general (no dungeon-specific skip routes or positions: the data has none):
  - pulls at 60 (GENERAL), and how each class solos old dungeons (SOLO).
"""
import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(HERE))
import packlib as pl  # noqa: E402
import questdata as qd  # noqa: E402
import dungeons_classes_dungeon_extras as extras  # noqa: E402

ADDON = "AetherGuide_DungeonsAndClasses"
OUT = pl.ROOT / "packs" / ADDON
FILE = "DungeonMaster.lua"

# Rule of thumb, by how far a level 60 is above the dungeon's highest boss.
EASY_GAP, CAREFUL_GAP = 15, 8
SOLO_LINE = {
    "easy": "Bosses here go up to level {lv}. At 60 most classes can clear it alone: pull two or three packs at a time.",
    "careful": "Bosses here go up to level {lv}. At 60 you can solo it with care if your class heals itself or fights "
               "many at once: one pack at a time, and rest between.",
    "group": "Bosses here go up to level {lv}. At 60 this is still a group dungeon.",
}
NO_LEVEL = "Boss levels for this dungeon aren't in our data yet: go in with a group the first time."

GENERAL = [
    "Pull casters around a corner: they run to you and you fight them all in one place.",
    "Mark a kill order (skull first) and crowd control on the packs that can hurt.",
    "Clear back to a wall before a big pull, so nothing comes from behind.",
    "Patrols walk into fights: wait for them to pass, or pull them on their own.",
]

# How each class solos old dungeons at 60: general advice, our own words.
SOLO = {
    "WARRIOR": "Gather a pack, Sweeping Strikes and Whirlwind; Retaliation when many are on you. Bring food and bandages.",
    "PALADIN": "Gather packs with Consecration and Holy Shield if you have them; heal yourself between packs.",
    "HUNTER": "Let your pet hold one target at a time; Feign Death to reset a bad pull, Freezing Trap the extra.",
    "ROGUE": "Stealth past packs you don't need; Sap and Blind to split pairs; Vanish resets a pull.",
    "PRIEST": "Shield, then Holy Nova or damage over time on small packs; Psychic Scream if they gather.",
    "SHAMAN": "One pack at a time with Windfury or shocks; drop totems before the pull and heal between.",
    "MAGE": "Gather a pack, Frost Nova, then Blizzard or Arcane Explosion; Blink away and Frost Nova again.",
    "WARLOCK": "Damage over time on several targets and Drain Life to stay up; let your Voidwalker hold the rest.",
    "DRUID": "Bear Form and Swipe for packs; Cat Form and Prowl to sneak past what you don't need.",
}


def lua(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua(x) for x in v) + " }"
    if isinstance(v, dict):
        return "{ " + ", ".join((f"{k} = " if isinstance(k, str) else f"[{k}] = ") + lua(x)
                                for k, x in v.items() if x is not None) + " }"
    raise TypeError(v)


def load_extras(out):
    """AetherGuide.DungeonExtras as written by the dungeon extras (loot, sets, items)."""
    p = out / "DungeonExtras.lua"
    if not p.exists():
        return {}
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute("AetherGuide = {}")
    rt.execute(p.read_text(encoding="utf-8"))

    def py(v):
        if hasattr(v, "items"):
            d = {k: py(x) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}  # Lua's key order varies by run
            if d and all(isinstance(k, int) for k in d) and sorted(d) == list(range(1, len(d) + 1)):
                return [d[i] for i in sorted(d)]
            return d
        return v
    return py(rt.globals().AetherGuide.DungeonExtras) or {}


def boss_reasons(guide, x):
    """{npc id: [reasons]}: "quest", "dungeon set", "epic"."""
    iid = int(guide["instanceId"])
    why = {}
    notes = " ".join(s.get("note") or "" for s in guide["steps"] if s.get("action") == "COMPLETE")
    for b in guide.get("bosses") or []:
        n = b.get("npcId")
        if n and re.search(r"(?<![\w'])" + re.escape(b["name"]) + r"(?![\w'])", notes):
            why.setdefault(int(n), []).append("quest")
    items = x.get("items") or {}
    for row in x.get("loot", {}).get(iid, []):
        if row.get("npc") and any((items.get(i) or [0])[0] == 4 for i in row.get("items") or []):
            why.setdefault(int(row["npc"]), []).append("epic")
    for s in (x.get("sets") or {}).values():
        for it in s.get("items") or []:
            for src in it.get("sources") or []:
                if int(src[0]) == iid and int(src[1]) and "dungeon set" not in why.get(int(src[1]), []):
                    why.setdefault(int(src[1]), []).append("dungeon set")
    return why


def master_for(db, guide, x):
    bosses = [b for b in guide.get("bosses") or []]
    levels = [db.npcs[int(b["npcId"])]["maxLevel"] for b in bosses
              if b.get("npcId") and int(b["npcId"]) in db.npcs and db.npcs[int(b["npcId"])].get("maxLevel")]
    lines = []
    lv = max(levels) if levels else None
    solo = None
    if lv:
        gap = 60 - lv
        solo = "easy" if gap >= EASY_GAP else "careful" if gap >= CAREFUL_GAP else "group"
        lines.append(SOLO_LINE[solo].format(lv=lv))
    else:
        lines.append(NO_LEVEL)
    why = boss_reasons(guide, x)
    worth = [f"{b['name']} ({', '.join(why[int(b['npcId'])])})" for b in bosses
             if b.get("npcId") and int(b["npcId"]) in why]
    rest = [b["name"] for b in bosses if not (b.get("npcId") and int(b["npcId"]) in why)]
    if worth:
        lines.append("Worth killing: " + ", ".join(worth) + ".")
    if worth and rest:
        lines.append("No quest, dungeon set piece or epic in our data: " + ", ".join(rest)
                     + ". Skip them when you farm, if the way past them is open.")
    return dict(level=lv, solo=solo, lines=lines)


def write(db, out_dir, report):
    out_dir = pathlib.Path(out_dir)
    report.append("Dungeon master:")
    x = load_extras(out_dir)
    master = {}
    for g in extras.load_guides(out_dir):
        if g.get("instanceId") and g.get("bosses"):
            master[int(g["instanceId"])] = master_for(db, g, x)
    out = [f"-- {ADDON}/{FILE}",
           "-- Dungeon master (4.5): level 60 notes per dungeon. Boss levels from QuestieDB; why a boss",
           "-- is worth killing from the walkthroughs and DungeonExtras (AllTheThings' loot); the pull and",
           "-- solo advice is general, in our own words. Generated by tools/packs/dungeon_master.py.",
           "if not AetherGuide or type(AetherGuide.DungeonExtras) ~= \"table\" then return end",
           "local X = AetherGuide.DungeonExtras",
           "X.master = {"]
    for iid, m in sorted(master.items()):
        out.append(f"    [{iid}] = {lua(m)},")
    out.append("}")
    out.append("X.masterGeneral = " + lua(GENERAL))
    out.append("X.masterSolo = " + lua(SOLO))
    (out_dir / FILE).write_text("\n".join(out) + "\n", encoding="utf-8")
    counts = {k: sum(1 for m in master.values() if m["solo"] == k) for k in ("easy", "careful", "group", None)}
    report.append(f"  {len(master)} dungeons: solo easy {counts['easy']}, careful {counts['careful']}, "
                  f"group {counts['group']}, no boss levels {counts[None]}")
    return [FILE]


def sync_toc(out_dir):
    toc = out_dir / f"{ADDON}.toc"
    t = [l for l in toc.read_text().splitlines() if l.strip() != FILE]
    i = t.index("Pack.lua")
    toc.write_text("\n".join(t[:i] + [FILE] + t[i:]) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    report = []
    write(db, args.out, report)
    sync_toc(pathlib.Path(args.out))
    print("\n".join(report))


if __name__ == "__main__":
    main()
