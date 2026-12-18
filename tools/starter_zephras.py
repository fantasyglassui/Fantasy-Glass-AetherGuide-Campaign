"""The free Zephras Isle starter route (Skyborne, 1-12), from AllTheThings' data.

Zephras Isle isn't in QuestieDB, so this uses tools/data/att_world.json (the
island's quests, givers and prerequisites) and AllTheThings' zone file for the
objective lines ("0/6 Al'Aketh Brute slain") and the objective spots it has.
build_new_zones.ZoneRoute plans the route hub by hub, as for Forever's other
new zones.

Left out: the hidden tracking quests, the Camping 101 profession lessons, the
class trainer quests from level 10 (the class's own guides cover those), and
riding. Class quests below 10 stay, for that class only.

Usage:
    python3 tools/starter_zephras.py --att PATH/TO/AllTheThings --out PATH/TO/Fantasy-Glass-AetherGuide/AetherGuide_Starter/Skyborne_ZephrasIsle.lua [--check]

The engine's file is the one copy (10.0, 10-804): step lines it already has
are kept as written there (tools/starter_keep.py); --check writes nothing and
fails when planning again would change it.
"""
import argparse
import json
import pathlib
import re

import build_new_zones as bnz

HERE = pathlib.Path(__file__).resolve().parent
MAP = 2521
ZONE_FILE = ".contrib/.db/forever/zones/zephras isle.lua"
SKIP_NAMES = re.compile(r"^(Completed|Reported|Triggered|Camping 101)")
# "A Sacrifice in Vain" and "Unnerving Silence" are either/or; only Unnerving
# Silence opens the Thornpaw den chain, so the route takes that one.
SKIP_IDS = {94493}
# The quest that sends each faction off the island: the route ends on it.
DEPART = {"Alliance": 94946, "Horde": 95349}
CLASS_NAMES = {"WARRIOR": "Warrior", "PALADIN": "Paladin", "HUNTER": "Hunter", "ROGUE": "Rogue", "PRIEST": "Priest",
               "SHAMAN": "Shaman", "MAGE": "Mage", "WARLOCK": "Warlock", "DRUID": "Druid"}
GUIDES = {
    "Alliance": dict(id="starter_skyborne_zephras_alliance_1_12", title="Zephras Isle - High Order Skyborne (1-12)",
                     next="campaign_alliance_westfall_12_20"),
    "Horde": dict(id="starter_skyborne_zephras_horde_1_12", title="Zephras Isle - Skyshaper Skyborne (1-12)",
                  next="campaign_horde_barrens_12_20"),
}


def blocks(text):
    """{questId: body of its q(...) block} from the zone file."""
    out = {}
    for m in re.finditer(r"\bq\((\d+),\s*\{", text):
        i, depth = m.end(), 1
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        out.setdefault(int(m.group(1)), text[m.end():i - 1])
    return out


def objective_lines(body):
    """[(text, (x, y) or None)] for each objective(...) in a quest block."""
    out = []
    for m in re.finditer(r"objective\(\d+,\s*\{\s*--\s*([^\n]+)\n(.*?)\}\),", body, re.S):
        text = m.group(1).strip()
        c = re.search(r"coord\s*=\s*\{\s*([\d.]+),\s*([\d.]+),\s*MAP\.ZEPHRAS_ISLE", m.group(2))
        out.append((text, (float(c.group(1)), float(c.group(2))) if c else None))
    return out


def say_objective(text):
    """'0/6 Al'Aketh Brute slain' -> 'kill 6 Al'Aketh Brute'; '0/1 X slain' -> 'kill X'; '0/8 Y' -> '8 Y'."""
    m = re.match(r"0/(\d+)\s+(.+?)\s+slain$", text)
    if m:
        n, what = int(m.group(1)), m.group(2)
        return f"kill {what}" if n == 1 else f"kill {n} {what}"
    m = re.match(r"0/(\d+)\s+(.+)$", text)
    if m:
        n, what = int(m.group(1)), m.group(2)
        return what if n == 1 else f"{n} {what}"
    text = re.sub(r"^\d+/(\d+)\s+", r"\1 ", text)          # "10/10 Ripe Stormapple" -> "10 Ripe Stormapple"
    return text[0].lower() + text[1:] if text else text


def load(att):
    world = json.loads((HERE / "data" / "att_world.json").read_text())
    text = (pathlib.Path(att) / ZONE_FILE).read_text()
    qblocks = blocks(text)
    quests = []
    for q in world["quests"].values():
        if "zephras" not in (q["file"] or ""):
            continue
        if SKIP_NAMES.match(q["name"]) or q["id"] in SKIP_IDS or not q["points"] or q["points"][0][0] != MAP:
            continue
        if (q["minLevel"] or 0) >= 20:
            continue
        classes = q["classes"]
        if classes and (q["minLevel"] or 0) >= 10:
            continue
        races = q["races"] or []
        faction = q["faction"]
        if not faction and races and all(r == "SKYBORNE_ALLIANCE" for r in races):
            faction = "Alliance"
        if not faction and races and all(r == "SKYBORNE_HORDE" for r in races):
            faction = "Horde"
        objs = objective_lines(qblocks.get(q["id"], ""))
        quests.append({
            "id": q["id"], "name": q["name"], "giver": q["giver"], "giverName": q["giverName"],
            "giverIsItem": bool(q["giverItem"]) and not q["giver"],
            "giverItem": None if q["giver"] else q["giverItem"],
            "giverItemName": None, "giverObject": None, "giverObjectName": None,
            "points": q["points"], "faction": faction, "minLevel": q["minLevel"],
            "pre": q["pre"], "preNeeded": q["preNeeded"], "repeatable": q["repeatable"],
            "breadcrumb": q["breadcrumb"], "altQuests": q["altQuests"], "minReputation": q["minReputation"],
            "objectives": len(q["objectives"]) or len(objs), "classes": None,
            "classList": classes, "objLines": objs,
        })
    return {"uiMapId": MAP, "flightPoints": [], "quests": quests}


class Zephras(bnz.ZoneRoute):
    def gain(self, q):
        # Starter-zone quest XP (ATT has no amounts): about 80 a quest level plus 100,
        # with the usual drop-off for low quests; twice that for the kills on the way.
        qlvl = (q["minLevel"] or self.level) + 1
        full = 80 * qlvl + 100
        if not q["objectives"]:
            full *= 0.3
        diff = self.level - qlvl
        factor = 1.0 if diff <= 5 else {6: 0.8, 7: 0.6, 8: 0.4, 9: 0.2}.get(diff, 0.1)
        self.xp += full * factor * 2.0
        while self.level < 60 and self.xp >= bnz.br.XP_TO_NEXT[self.level]:
            self.xp -= bnz.br.XP_TO_NEXT[self.level]
            self.level += 1

    def emit(self, action, point, **kw):
        qid = kw.get("questId")
        q = self.quests.get(qid) if qid else None
        if q and q.get("classList"):
            kw["class"] = q["classList"][0] if len(q["classList"]) == 1 else q["classList"]
            who = "/".join(CLASS_NAMES.get(c, c) for c in q["classList"])
            kw["note"] = f"{who}: " + kw["note"][0].lower() + kw["note"][1:]
        super().emit(action, point, **kw)

    def do_objectives(self, pending, ready):
        for qid in pending:
            q = self.quests[qid]
            lines = q.get("objLines") or []
            spot = next((c for _, c in lines if c), None)
            point = [MAP, spot[0], spot[1]] if spot else self.giver_point(q)
            what = [say_objective(t) for t, _ in lines if t]
            if what:
                todo = what[0] if len(what) == 1 else ", ".join(what[:-1]) + " and " + what[-1]
                note = f"{q['name']}: {todo}."
            else:
                note = f"{q['name']}: do the objectives in your quest log, around where you got it."
            extra = {} if spot else {"gameWaypoint": True}
            self.emit("COMPLETE", point, questId=qid, **extra, note=note)
            ready.add(qid)


def lua_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua_value(x) for x in v) + " }"
    return json.dumps(v, ensure_ascii=False)


ORDER = ["action", "questId", "zoneMapId", "x", "y", "radius", "class", "optional", "item", "level", "gameWaypoint", "note"]


def step_lua(s):
    keys = [k for k in ORDER if k in s] + [k for k in s if k not in ORDER]
    return "        { " + ", ".join(f"{k} = {lua_value(s[k])}" for k in keys) + " },"


def build(att):
    data = load(att)
    out = ["-- AetherGuide_Starter/Skyborne_ZephrasIsle.lua",
           "-- Generated by the campaign repo's tools/starter_zephras.py from AllTheThings' Forever data",
           "-- (MIT licence, https://github.com/ATTWoWAddon/AllTheThings). The steps' text here is the one copy:",
           "-- edit it here; the generator keeps it (tools/starter_keep.py in the campaign repo).",
           "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end", "",
           "local Engine = AetherGuide", ""]
    counts = {}
    for faction, g in GUIDES.items():
        # ATT lists both factions' versions of a quest as prerequisites ("Welcome to
        # Shen'dar Village" (A) and (H)): for one faction only its own counts.
        side = {q["id"]: q["faction"] for q in data["quests"]}
        fdata = dict(data, quests=[dict(q, pre=[p for p in q["pre"] if side.get(p) in (None, faction)])
                                   for q in data["quests"]])
        depart = next(q for q in fdata["quests"] if q["id"] == DEPART[faction])
        fdata["quests"] = [q for q in fdata["quests"] if q["id"] != depart["id"]]
        r = Zephras("Zephras Isle", fdata, faction, 1, done=[])
        steps = r.plan("Zephras Isle: start at Thendal Village, where you arrive.")
        # Last of all, the quest that takes you to Azeroth (handed in there).
        p = depart["points"][0]
        steps.append({"action": "ACCEPT", "questId": depart["id"], "zoneMapId": p[0], "x": p[1], "y": p[2],
                      "note": f"Accept {depart['name']} from {depart['giverName']}. It takes you off the island "
                              f"to start your journey in Azeroth: hand it in there."})
        counts[faction] = (len(steps), sum(1 for s in steps if s["action"] == "ACCEPT"), r.level)
        out += ["Engine:RegisterGuide({",
                f'    id = "{g["id"]}",',
                f'    title = "{g["title"]}",',
                '    category = "Starter Zones (Free)",',
                f'    faction = "{faction}",',
                "    minLevel = 1,",
                "    maxLevel = 12,",
                f'    nextGuideId = "{g["next"]}",',
                "    steps = {"]
        out += [step_lua(s) for s in steps]
        out += ["    },", "})", ""]
    return "\n".join(out), counts


if __name__ == "__main__":
    import sys
    import starter_keep
    ap = argparse.ArgumentParser()
    ap.add_argument("--att", required=True)
    ap.add_argument("--out", required=True, help="the engine's AetherGuide_Starter/Skyborne_ZephrasIsle.lua")
    ap.add_argument("--check", action="store_true",
                    help="write nothing; fail when planning again would change the engine's file")
    a = ap.parse_args()
    planned, counts = build(a.att)
    # 10.0 (10-804): the engine's file is the one copy; its step lines are kept.
    target = pathlib.Path(a.out)
    existing = target.read_text() if target.exists() else ""
    text, report = starter_keep.keep(planned, existing)
    print(starter_keep.describe(target.name, report))
    for f, (n, acc, lvl) in counts.items():
        print(f"{f}: {n} steps, {acc} quests, ends around level {lvl}")
    if text != existing:
        if a.check:
            print(f"STARTER: planning again would change {target}")
            sys.exit(1)
        target.write_text(text)
