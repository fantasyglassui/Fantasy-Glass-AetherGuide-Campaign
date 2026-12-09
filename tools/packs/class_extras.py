"""Class extras for the Dungeons and classes pack (packs/AetherGuide_DungeonsAndClasses).

    python3 tools/packs/class_extras.py --questiedb ../QuestieDB --att ../AllTheThings \
        --att-world tools/data/att_world.json

Writes, next to the class guides (dungeons_classes.py calls write() too, so a
full regenerate of the pack includes these):

  ClassEpic.lua      level-60 class chains: Rhok'delar (Hunter), Benediction
                     (Priest), the Dreadsteed (Warlock), the Charger (Paladin)
                     and Quel'Serrar (Warrior and Paladin). Whole chains, planned
                     with packlib.Router from QuestieDB; AllTheThings' Forever
                     files fill in what QuestieDB has no position for (the four
                     demons for Rhok'delar, and that the Dreadsteed, the Ancient
                     Equine Spirit and Darkreaver's Charger are inside Dire Maul
                     and Scholomance).
  ClassGrind.lua     a grinding route per class: for every two levels, a spot
                     with monsters of the right level, chosen by how the class
                     fights (mages: packs close together for AoE; everyone else:
                     plenty of monsters, spread out, for single pulls). From
                     QuestieDB's monster spawns.
  ClassPets.lua      Hunter: where to tame each rank of every pet ability (the
                     lowest level beast that teaches it, on your side of the
                     world), and the rare tameable beasts. Which beast teaches
                     what comes from AllTheThings' beast training file; spawns
                     from QuestieDB. Every beast is also in guide.tameables, for
                     the engine's tooltip line.
  ClassWeapons.lua   where each class trains each weapon skill (AllTheThings'
                     weapon masters, with Forever's changes), and how to raise it.
  ClassServices.lua  Mage portals, Warlock summons, Rogue lockpicking: the
                     trainer and reagents (vendors from QuestieDB) and where
                     players look for them (each capital's bank).
  ClassEscapes.lua   Hardcore: the abilities that get each class out of a bad
                     pull, by level, with when to use them (our words in
                     class_extras_words.py). guide.escapes feeds the engine's
                     low-health hint.

Run on its own, it also adds its guides and files to Pack.lua and the TOC, so
the five-minute full pack build isn't needed for a change here.
"""
import argparse
import math
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402
import corrections  # noqa: E402
import packlib as pl  # noqa: E402
import questdata as qd  # noqa: E402
import class_extras_words as W  # noqa: E402

PACK_ID = "dungeons_classes"
ADDON = "AetherGuide_DungeonsAndClasses"
OUT = pl.ROOT / "packs" / ADDON
CATEGORY = "Class guides"
KIND = "class_extra"
FACTIONS = ("Alliance", "Horde")
CLASSES = ["WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID"]
ATT_BEASTS = ".contrib/.db/forever/character/hunter/beast training.lua"
ATT_WEAPONS = ".contrib/.db/forever/character/weapon masters.lua"
ATT_FILES = {"rhok": ".contrib/.db/forever/dungeons & raids/1.0 - onyxia's lair.lua"}
FILES = ["ClassEpic.lua", "ClassGrind.lua", "ClassPets.lua", "ClassWeapons.lua", "ClassServices.lua",
         "ClassEscapes.lua"]


def who(cls):
    return qd.CLASS_NAMES[cls]


MAP_NAMES = {}   # uiMapId -> name, for zones common.ZONES doesn't list (filled from att_world.UIMAP)
SPELLING = {"Shendralas": "Shen'dralas", "Ungoro Crater": "Un'Goro Crater", "Zephras Isle": "Zephra's Isle"}


def zname(db, area):
    n = C.zone_name(area)
    if not n.startswith("area "):
        return n
    raw = MAP_NAMES.get(db.area_to_map.get(area))
    return SPELLING.get(raw, raw) if raw else "the wild"


# --------------------------------------------------------------------------- Lua output
STEP_ORDER = pl.STEP_ORDER + ["npcId", "weaponSkills"]
GUIDE_ORDER = ["id", "title", "category", "faction", "minLevel", "maxLevel", "pack", "kind", "class", "protected"]


def val(v):
    if isinstance(v, dict) and v and all(isinstance(k, int) for k in v):
        return "{ " + ", ".join(f"[{k}] = {val(x)}" for k, x in sorted(v.items())) + " }"
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(val(x) for x in v) + " }"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {val(x)}" for k, x in v.items() if x is not None) + " }"
    return pl.val(v)


def guide_lua(guide, steps, extra=()):
    lines = ["AetherGuide:RegisterGuide({"]
    for k in GUIDE_ORDER:
        if guide.get(k) is not None:
            lines.append(f"    {k} = {val(guide[k])},")
    for k in extra:
        v = guide.get(k)
        if not v:
            continue
        lines.append(f"    {k} = {{")
        items = sorted(v.items()) if isinstance(v, dict) else enumerate(v)
        for key, rec in items:
            lines.append(f"        [{key}] = {val(rec)}," if isinstance(v, dict) else f"        {val(rec)},")
        lines.append("    },")
    lines.append("    steps = {")
    for s in steps:
        unknown = set(s) - set(STEP_ORDER)
        assert not unknown, f"unknown step fields {unknown}"
        pl.check_coords([s])
        lines.append("        { " + ", ".join(f"{k} = {val(s[k])}" for k in STEP_ORDER if s.get(k) is not None) + " },")
    lines.append("    },")
    lines.append("})")
    return "\n".join(lines)


def header(name, what):
    return (f"-- {ADDON}/{name}\n-- {what}\n"
            "-- Generated by tools/packs/class_extras.py from QuestieDB's and AllTheThings' Forever data.\n"
            "-- Edit the generator, not this file.\n"
            "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n")


def guide(gid, title, faction, lo=1, hi=60, cls=None):
    return {"id": gid, "title": title, "category": CATEGORY, "faction": faction, "minLevel": lo, "maxLevel": hi,
            "pack": PACK_ID, "kind": KIND, "class": cls, "protected": True}


# --------------------------------------------------------------------------- shared helpers
class Data:
    def __init__(self, db, att_root, att_world):
        self.db, self.att_root, self.att_world = db, pathlib.Path(att_root) if att_root else None, att_world
        import att_world as aw
        self.uimap = aw.UIMAP
        for k, m in aw.UIMAP.items():
            MAP_NAMES.setdefault(m, k.replace("_", " ").title().replace("Of The", "of the").replace(" Of ", " of "))

    def att_text(self, rel):
        if not self.att_root:
            raise SystemExit("--att (the AllTheThings checkout) is needed for the class extras")
        return (self.att_root / rel).read_text(encoding="utf-8")

    def att_point(self, body):
        """(area, x, y) of the first coord in an ATT block."""
        m = re.search(r"coords?\s*=\s*\{\s*([\d.]+),\s*([\d.]+),\s*MAP\.([A-Z_]+)", body)
        if not m or m.group(3) not in self.uimap:
            return None
        area = self.db.map_to_area.get(self.uimap[m.group(3)])
        return (area, float(m.group(1)), float(m.group(2))) if area else None

    def city_npcs(self, faction, pred):
        """[(city area, npc id, (area, x, y))] friendly NPCs in the faction's capitals."""
        out = []
        for i, v in sorted(self.db.npcs.items()):
            if not pred(v) or not C.friendly(self.db, i, faction):
                continue
            for area, x, y in C.spawn_list(self.db, "npc", i):
                if area in C.CITIES and C.CITY_SIDE[area] == ("A" if faction == "Alliance" else "H"):
                    out.append((area, i, (area, x, y)))
                    break
        order = C.HOME_CITIES[(faction, "EK")]
        return sorted(out, key=lambda r: (order.index(r[0]), r[1]))

    def step(self, action, point, **kw):
        s = {"action": action, "zoneMapId": self.db.area_to_map[point[0]], "x": round(point[1], 1),
             "y": round(point[2], 1)}
        s.update({k: v for k, v in kw.items() if v is not None})
        return s

    def trainer(self, cls, faction):
        r = self.city_npcs(faction, lambda v: (v.get("subName") or "") == f"{who(cls)} Trainer")
        return r[0] if r else None


def spot(db, area, pts, radius=6.0):
    """The busiest point among pts [(x, y, ...)] in one area: (area, x, y)."""
    (rep, _), = C.clusters([(p[0], p[1], i) for i, p in enumerate(pts)], radius, 1, 1)
    return (area, rep[0], rep[1])


# --------------------------------------------------------------------------- epic class quests
# NPCs QuestieDB has no spawn for; AllTheThings files them under these dungeons.
INSIDE = {14504: "Dire Maul", 14566: "Dire Maul", 14568: "Scholomance"}
INSIDE_QUESTS = {7631: "Dire Maul", 7647: "Scholomance"}
EPICS = [
    # key, title, classes, target quests, factions, intro
    ("rhokdelar", "Rhok'delar (Hunter, 60)", ["HUNTER"], [7634, 7635, 7636], FACTIONS,
     "Rhok'delar, the hunter's epic bow. It starts from the Ancient Petrified Leaf in the Cache of the Firelord "
     "(Molten Core), and needs Azuregos, Onyxia and four demons you fight alone, with no pet."),
    ("benediction", "Benediction (Priest, 60)", ["PRIEST"], [7621, 7622], FACTIONS,
     "Benediction, the priest's epic staff. You need The Eye of Divinity, from the Cache of the Firelord in Molten "
     "Core, for Eris Havenfire's quest."),
    ("dreadsteed", "Dreadsteed (Warlock, 60)", ["WARLOCK"], [7631], FACTIONS,
     "The Dreadsteed, the warlock's epic mount. The last part is a ritual inside Dire Maul: bring a group."),
    ("charger", "Charger (Paladin, 60)", ["PALADIN"], [7647, 7648], FACTIONS,
     "The Charger, the paladin's epic mount. Parts are in Stratholme, Dire Maul and Scholomance: bring a group."),
    ("quelserrar", "Quel'Serrar (Warrior and Paladin, 60)", ["WARRIOR", "PALADIN"], [7509], FACTIONS,
     "Quel'Serrar, a tank's sword. Foror's Compendium drops in Dire Maul; the sword is tempered in Onyxia's "
     "Lair."),
]
EPIC_NOTES = {
    ("COMPLETE", 7631): "Warlock: Dungeon (Dire Maul): Dreadsteed of Xoroth: inside Dire Maul, start the ritual with "
                        "the bell, wheel and candle from Gorzeeki, defeat the Xorothian Dreadsteed, then talk to "
                        "its spirit.",
    ("COMPLETE", 7647): "Paladin: Dungeon (Scholomance): Judgment and Redemption: inside Scholomance, defeat Death "
                        "Knight Darkreaver for Charger's Redeemed Soul. Keep the Blessed Arcanite Barding.",
    ("COMPLETE", 7622): "Priest: The Balance of Light and Shadow: bring The Eye of Divinity and do what Eris "
                        "Havenfire asks (read the quest text first: it's timed).",
}


class EpicRouter(pl.Router):
    def entrance(self, name):
        for area, (n, _, _, locs) in sorted(self.db.dungeons.items()):
            if n == name and locs:
                return locs[0]
        raise KeyError(name)

    def place(self, kind, eid, near=None):
        if kind == "npc" and eid in INSIDE:
            return self.entrance(INSIDE[eid]), INSIDE[eid]
        return super().place(kind, eid, near)

    def info(self, qid):
        fresh = qid not in self._info
        if fresh and qid in self.fixes and not getattr(self.p, "_epic_fixed", False):
            # Objectives QuestieDB can't place (or places at the giver): ours.
            plain = self.p.objective_targets
            self.p.objective_targets = lambda q: self.fixes[q](self) if q in self.fixes else plain(q)
            self.p._epic_fixed = True
        c = super().info(qid)
        if c and fresh and qid in INSIDE_QUESTS:
            c["dungeon"] = INSIDE_QUESTS[qid]
        return c


def demon_targets(data):
    """The four demons for Stave of the Ancients, from AllTheThings' objectives."""
    text = data.att_text(ATT_FILES["rhok"])
    body = text[text.index("q(7636,"):]
    body = body[:body.index("i(18707")]
    out = []
    for m in re.finditer(r"--\s*0/1 ([^\n]+)\n(.*?)crs", body, re.S):
        pt = data.att_point(m.group(2))
        names = re.findall(r"\d+,\s*--\s*([^\n]+)", body[m.end():m.end() + 300])[:2]
        if pt:
            out.append((("collect", m.group(1).strip(), [n.strip() for n in names]), pt, False))
    if len(out) != 4:
        raise SystemExit(f"Stave of the Ancients: expected 4 demons in AllTheThings' file, found {len(out)}")
    return out


def epic_guides(data, faction, report):
    db = data.db
    out = []
    for key, title, classes, targets, factions, intro in EPICS:
        if faction not in factions:
            continue
        r = EpicRouter(db, faction, dungeon_optional=False, att_world=data.att_world)
        r.fixes = {
            7636: lambda rr: demon_targets(data),
            7631: lambda rr: [(("do", "Defeat the Xorothian Dreadsteed inside Dire Maul"),
                               rr.entrance("Dire Maul"), False)],
            7647: lambda rr: [(("do", "Charger's Redeemed Soul inside Scholomance"), rr.entrance("Scholomance"),
                               False)],
        }
        want = [q for q in targets if db.quest(q) and db.faction_ok(q, faction)]
        if not want:
            report.append(f"  epic {key} {faction}: not for this faction")
            continue
        order = r.closure(want)
        steps = r.route(order, extra_notes=EPIC_NOTES)
        missing = [q for q in want if q not in order]
        report.append(f"  epic {key} {faction}: {len(order)} quests, {len(steps)} steps"
                      + (f"; left out {sorted(r.skipped.items())}" if missing else ""))
        if missing or not steps:
            continue
        pl.add_requirements(db, faction, steps)
        mark_estimated(db, steps)
        first = steps[0]
        cls = classes[0] if len(classes) == 1 else classes
        steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                         "radius": 60, "optional": True, "class": cls, "note": intro})
        g = guide(f"pack_dc_epic_{key}_{faction.lower()}", title, faction, 58, 60,
                  classes[0] if len(classes) == 1 else None)
        out.append((g, steps))
    return out


def mark_estimated(db, steps):
    """gameWaypoint on pickups and hand-ins whose NPC QuestieDB has no spawn near the
    step (AllTheThings' position, or a dungeon entrance): the game's own marker is better."""
    for s in steps:
        if s["action"] not in ("ACCEPT", "TURNIN") or s.get("item"):
            continue
        q = s["questId"]
        who_ = [x for x in db.starters(q) if x[0] != "item"] if s["action"] == "ACCEPT" else db.enders(q)
        area = db.map_to_area.get(s["zoneMapId"])
        near = min((math.hypot(p[0] - s["x"], p[1] - s["y"]) for k, e in who_
                    for p in (db.spawns(k, e).get(area) or [])), default=None)
        if near is None or near > 1.0:
            s["gameWaypoint"] = True


# --------------------------------------------------------------------------- grinding routes
def hostile_spawns(db):
    """{area: [(x, y, npc id, level)]} of plain hostile monsters in the open world."""
    out = {}
    for i, v in db.npcs.items():
        if v.get("rank") or v.get("npcFlags") or v.get("friendlyToFaction") or v.get("questStarts") \
                or v.get("questEnds") or v.get("subName"):
            continue
        lo, hi = v.get("minLevel") or 0, v.get("maxLevel") or 0
        if lo < 5 or hi > 63 or (v.get("maxLevelHealth") or 0) < 40:
            continue
        for area, pts in db.spawns("npc", i).items():
            if area in C.ZONES:
                for x, y in pts:
                    out.setdefault(area, []).append((x, y, i, (lo + hi) / 2))
    return out


def best_spot(spawns, faction, lo, hi, style):
    best = None
    for area, pts in spawns.items():
        if not C.safe_for(area, faction):
            continue
        cand = [p for p in pts if lo <= p[3] <= hi]
        if len(cand) < 6:
            continue
        for p in cand:
            if style == "aoe":
                near = [q for q in cand if math.hypot(q[0] - p[0], q[1] - p[1]) <= 3.0]
                score = len(near)
            else:
                near = [q for q in cand if math.hypot(q[0] - p[0], q[1] - p[1]) <= 6.0]
                crowd = sum(1 for q in near if math.hypot(q[0] - p[0], q[1] - p[1]) <= 1.5)
                score = len(near) - 3 * max(0, crowd - 2)
            key = (score, -abs((lo + hi) / 2 - sum(q[3] for q in near) / len(near)), area, p[0], p[1])
            if best is None or key > best[0]:
                best = (key, area, p, near)
    return best


def grind_guides(data, faction, spawns, report):
    db = data.db
    out = []
    for cls in CLASSES:
        style, offset, tactic = W.GRIND[cls]
        steps = []
        for lv in range(10, 60, 2):
            st = style if (style != "aoe" or lv >= 22) else "pull"
            off = offset if st == style else 0
            lo, hi = lv + off - 0.5, lv + off + 2.5
            b = best_spot(spawns, faction, lo, hi, st)
            if not b:
                report.append(f"  grind {cls} {faction} {lv}: no spot")
                continue
            _, area, p, near = b
            if (st == "aoe" and b[0][0] < 6) or (st == "pull" and b[0][0] < 6):
                report.append(f"  grind {cls} {faction} {lv}: best spot too thin ({b[0][0]}), left out")
                continue
            names = [db.name("npc", n) for n, _ in Counter(q[2] for q in near).most_common(2)]
            levels = sorted({int(db.npcs[q[2]]["minLevel"]) for q in near} | {int(db.npcs[q[2]]["maxLevel"]) for q in near})
            kind = "packs of " if st == "aoe" else ""
            note = (f"{who(cls)} {lv}-{lv + 2}: grind {kind}{C.name_list(names)} (level {levels[0]}-{levels[-1]}) "
                    f"here in {zname(db, area)}. Only between quests, when your route says to grind.")
            if not steps:
                note += " " + tactic
            elif st == "aoe" and not any("packs of" in s["note"] for s in steps):
                note += " " + tactic
            steps.append(data.step("GRIND", (area, p[0], p[1]), level=lv + 2, radius=40, optional=True,
                                   **{"class": cls}, note=note))
        if not steps:
            continue
        title = f"{who(cls)}: AoE grinding route" if style == "aoe" else f"{who(cls)}: grinding route"
        out.append((guide(f"pack_dc_grind_{cls.lower()}_{faction.lower()}", title, faction, 10, 60, cls), steps))
        report.append(f"  grind {cls} {faction}: {len(steps)} spots")
    return out


# --------------------------------------------------------------------------- hunter pets
def beast_training(data):
    """[(ability, rank, pet level, [(npc id, comment)])] from AllTheThings' beast training file."""
    text = data.att_text(ATT_BEASTS)
    out = []
    blocks = list(re.finditer(r"recipeID\s*=\s*\d+,\s*--\s*([^\[\n]+?)\s*\[Rank (\d+)\]", text))
    for n, m in enumerate(blocks):
        body = text[m.end():blocks[n + 1].start() if n + 1 < len(blocks) else len(text)]
        lvl = re.search(r"\blvl\s*=\s*(\d+)", body)
        crs = re.search(r"crs\s*=\s*\{(.*?)\}", body, re.S)
        beasts = re.findall(r"(\d+),\s*--\s*([^\n]+)", crs.group(1)) if crs else []
        out.append((m.group(1).strip(), int(m.group(2)), int(lvl.group(1)) if lvl else 1,
                    [(int(i), c.strip()) for i, c in beasts]))
    return out


def article(name):
    return ("an " if name[:1].upper() in "AEIOU" else "a ") + name


def beast_family(comment):
    m = re.search(r"\(([^,]+),", comment)
    return m.group(1).strip() if m else None


def beast_spot(db, nid, faction):
    """(area, x, y) where the beast is thickest, on our side of the world if it lives
    there, or None (only inside dungeons, or no spawn in the data)."""
    by_area = {}
    for area, x, y in C.spawn_list(db, "npc", nid):
        if area in db.area_to_map and area not in db.dungeon_area and area not in C.CITIES:
            by_area.setdefault(area, []).append((x, y))
    if not by_area:
        return None
    area = max(sorted(by_area), key=lambda a: (a not in C.ZONES or C.safe_for(a, faction), len(by_area[a])))
    return spot(db, area, by_area[area], 8.0)


def pet_guides(data, faction, report):
    db = data.db
    training = beast_training(data)
    teaches = {}
    for ability, rank, _, beasts in training:
        for nid, _ in beasts:
            teaches.setdefault(nid, []).append(f"{ability} {rank}")
    tameables = {nid: sorted(set(v)) for nid, v in teaches.items() if nid in db.npcs}
    steps = []
    taught = {a for a, _, _, b in training if b}
    trainer_only = {a for a, _, _, _ in training} - taught
    for ability, rank, lvl, beasts in sorted(training, key=lambda r: (r[2], r[0], r[1])):
        if not beasts:
            continue
        cands = []
        for nid, comment in beasts:
            v = db.npcs.get(nid)
            pt = v and beast_spot(db, nid, faction)
            if pt:
                risky = pt[0] in C.ZONES and not C.safe_for(pt[0], faction)
                cands.append((risky, (v.get("rank") or 0) in (2, 4), v.get("minLevel") or 0, nid, comment, pt))
        if not cands:
            report.append(f"  pets {faction}: {ability} {rank}: no beast on our side with a spawn")
            continue
        cands.sort(key=lambda c: (c[0], c[1], c[2], c[3]))
        risky, rare, lo, nid, comment, pt = cands[0]
        v = db.npcs[nid]
        also = [t for t in tameables.get(nid, []) if t != f"{ability} {rank}"]
        others = [f"{db.name('npc', c[3])} ({zname(db, c[5][0])})" for c in cands[1:3]]
        note = (f"{ability} rank {rank} (your pet needs level {lvl}): tame {article(db.name('npc', nid))} "
                f"({(beast_family(comment) or 'beast').lower()}, level {v['minLevel']}"
                + (f"-{v['maxLevel']}" if v["maxLevel"] != v["minLevel"] else "") + f") here in {zname(db, pt[0])}"
                + (", a rare one" if rare else "") + (" (the other faction's land: careful)" if risky else "")
                + ". Keep it until your main pet has learned it at the pet trainer."
                + (f" It also teaches {C.name_list(also)}." if also else "")
                + (f" Also: {C.name_list(others)}." if others else ""))
        steps.append(data.step("TRAVEL", pt, radius=30, optional=True, npcId=nid, **{"class": "HUNTER"}, note=note))
    trainers = data.city_npcs(faction, lambda v: (v.get("subName") or "") == "Pet Trainer")
    if trainers and trainer_only:
        city, nid, pt = trainers[0]
        names = sorted(set(trainer_only))
        steps.insert(0, data.step("CHECKLIST", pt, optional=True, **{"class": "HUNTER"},
                                  note=f"Hunter: {db.name('npc', nid)} in {zname(db, city)} (or any pet trainer) "
                                       f"teaches {C.name_list(names)}. The others below come from taming a beast "
                                       "that knows them, then teaching your pet at the trainer."))
    report.append(f"  pets {faction}: {len(steps)} steps, {len(tameables)} tameable beasts")
    g = guide(f"pack_dc_pets_abilities_{faction.lower()}", "Hunter: pet abilities, where to tame each rank",
              faction, 10, 60, "HUNTER")
    g["tameables"] = tameables
    out = [(g, steps)]

    rare_steps = []
    seen = set()
    for ability, rank, lvl, beasts in training:
        for nid, comment in beasts:
            v = db.npcs.get(nid)
            if nid in seen or not v or (v.get("rank") or 0) not in (2, 4):
                continue
            seen.add(nid)
            pt = beast_spot(db, nid, faction)
            if not pt:
                continue
            rare_steps.append((v.get("minLevel") or 0, nid, data.step(
                "TRAVEL", pt, radius=30, optional=True, npcId=nid, **{"class": "HUNTER"},
                note=f"Rare {(beast_family(comment) or 'beast').lower()}: {db.name('npc', nid)} (level "
                     f"{v['minLevel']}) in {zname(db, pt[0])}. It teaches {C.name_list(tameables.get(nid, []))}. "
                     "Rares aren't always up: look around, and come back later if it's not here.")))
    rare_steps = [s for _, _, s in sorted(rare_steps, key=lambda r: (r[0], r[1]))]
    if rare_steps:
        g = guide(f"pack_dc_pets_rare_{faction.lower()}", "Hunter: rare pets to tame", faction, 10, 60, "HUNTER")
        g["tameables"] = {s["npcId"]: tameables.get(s["npcId"], []) for s in rare_steps}
        out.append((g, rare_steps))
    report.append(f"  rare pets {faction}: {len(rare_steps)}")
    return out


# --------------------------------------------------------------------------- weapon skills
def weapon_masters(data):
    """[(npc id, name, side, att point, [(skill, [classes])])] from AllTheThings' weapon masters."""
    text = data.att_text(ATT_WEAPONS)
    skills = {}
    for m in re.finditer(r"local (WEAPON_SKILL_\w+) = \{\s*recipeID = \d+,\s*--\s*([^\n]+)(.*?)\n\};", text, re.S):
        cl = re.search(r"classes = \{(.*?)\}", m.group(3), re.S).group(1)
        skills[m.group(1)] = (m.group(2).strip(), re.findall(r"([A-Z]+),", cl))
    out = []
    for m in re.finditer(r"n\((\d+), \{\s*--\s*([^<\n]+)<Weapon Master>(.*?)\}\),", text, re.S):
        body = m.group(3)
        side = "Alliance" if "ALLIANCE_ONLY" in body else "Horde" if "HORDE_ONLY" in body else None
        teach = [skills[k] for k in re.findall(r"(WEAPON_SKILL_\w+)", body)]
        out.append((int(m.group(1)), m.group(2).strip(), side, data.att_point(body), teach))
    return out


def weapon_guide(data, faction, report):
    db = data.db
    masters = [m for m in weapon_masters(data) if m[2] == faction]
    steps = []
    for cls in CLASSES:
        first = None
        for nid, name, _, att_pt, teach in masters:
            mine = [s for s, classes in teach if cls in classes]
            if not mine:
                continue
            pts = [p for p in C.spawn_list(db, "npc", nid) if p[0] in db.area_to_map]
            pt = pts[0] if pts else att_pt
            if not pt:
                report.append(f"  weapons {faction}: {name} has no position")
                continue
            city = zname(db, pt[0])
            s = data.step("TRAVEL", pt, radius=8, optional=True, npcId=nid, weaponSkills=mine, **{"class": cls},
                          note=f"{who(cls)}: {name} in {city} teaches you {C.name_list(mine)}. Train the ones "
                               "you'll use; each costs a little money.")
            if not pts:
                s["gameWaypoint"] = True
            steps.append(s)
            first = first or pt
        if first:
            steps.append(data.step("CHECKLIST", first, optional=True, **{"class": cls},
                                   note=f"{who(cls)}: {W.WEAPON_RAISE} /ag weapons lists your weapon skills."))
    report.append(f"  weapons {faction}: {len(masters)} weapon masters, {len(steps)} steps")
    return [(guide(f"pack_dc_weapons_{faction.lower()}", "Weapon skills: where to train them", faction, 1, 60),
             steps)]


# --------------------------------------------------------------------------- class services
def vendor_step(data, faction, item_name, count, cls, note):
    db = data.db
    iid = pl.find_item(db, None, item_name)
    vendors = set((db.items.get(iid) or {}).get("vendors") or [])
    found = []
    for city in C.HOME_CITIES[(faction, "EK")]:
        for nid in sorted(vendors):
            if not C.friendly(db, nid, faction):
                continue
            pts = (db.spawns("npc", nid) or {}).get(city)
            if pts:
                found.append((city, nid, (city, pts[0][0], pts[0][1])))
        if found:
            break
    if not found:
        return None
    city, nid, pt = found[0]
    return data.step("BUY", pt, itemId=iid, count=count, optional=True, **{"class": cls},
                     note=f"{who(cls)}: buy {item_name} from {db.name('npc', nid)} in {zname(db, city)}. {note}")


def service_guides(data, faction, report):
    db = data.db
    banks = {}
    for city, nid, pt in data.city_npcs(faction, lambda v: (v.get("subName") or "") == "Banker"):
        banks.setdefault(city, pt)
    out = []
    for cls, (title, text) in W.SERVICES.items():
        steps = []
        if cls == "MAGE":
            for city, nid, pt in data.city_npcs(faction, lambda v: (v.get("subName") or "") == "Portal Trainer"):
                steps.append(data.step("CHECKLIST", pt, optional=True, **{"class": cls},
                                       note=f"Mage: {db.name('npc', nid)} in {zname(db, city)} teaches teleports "
                                            "and portals once you're high enough level for them."))
                break
            s = vendor_step(data, faction, "Rune of Portals", 5, cls, "One for each portal.")
            if s:
                steps.append(s)
        elif cls == "ROGUE":
            s = vendor_step(data, faction, "Thieves' Tools", 1, cls, "Pick Lock needs them in your bags.")
            if s:
                steps.append(s)
        for city, pt in banks.items():
            steps.append(data.step("TRAVEL", pt, radius=25, optional=True, **{"class": cls},
                                   note=f"{text} The bank in {zname(db, city)} is where players ask."))
        out.append((guide(f"pack_dc_service_{cls.lower()}_{faction.lower()}", f"{who(cls)}: {title.lower()} "
                          "for other players", faction, 1, 60, cls), steps))
        report.append(f"  services {cls} {faction}: {len(steps)} steps")
    return out


# --------------------------------------------------------------------------- hardcore escapes
def escape_guides(data, faction, report):
    db = data.db
    out = []
    items = []
    for name, when in W.ESCAPE_ITEMS:
        items.append({"itemId": pl.find_item(db, None, name), "name": name, "when": when})
    for cls in CLASSES:
        tr = data.trainer(cls, faction)
        if not tr:
            report.append(f"  escapes {cls} {faction}: no trainer in a capital, left out")
            continue
        city, nid, pt = tr
        steps = [data.step("CHECKLIST", pt, optional=True, **{"class": cls}, note=f"{who(cls)}: {W.ESCAPE_INTRO}")]
        rows = sorted(W.ESCAPES[cls], key=lambda r: (r[0], r[2]))
        for lv, sid, name, when in rows:
            steps.append(data.step("CHECKLIST", pt, optional=True, **{"class": cls},
                                   note=f"{who(cls)} level {lv}: {name}. {when} Learn it from {db.name('npc', nid)} "
                                        f"in {zname(db, city)} or any {who(cls)} trainer."))
        side_races = {"Alliance": ("Human", "Dwarf", "NightElf", "Gnome"), "Horde": ("Orc", "Scourge", "Tauren", "Troll")}
        for race, lv, sid, name, when in W.RACIAL_ESCAPES:
            if race in side_races[faction]:
                steps.append(data.step("CHECKLIST", pt, optional=True, race=[race], **{"class": cls},
                                       note=f"{race.replace('Scourge', 'Undead')}: {name}. {when}"))
        steps.append(data.step("CHECKLIST", pt, optional=True, **{"class": cls},
                               note="Potions for a bad pull: " + " ".join(f"{i['name']}: {i['when']}" for i in items)))
        g = guide(f"pack_dc_escape_{cls.lower()}_{faction.lower()}", f"{who(cls)}: Hardcore escapes", faction, 1, 60, cls)
        g["escapes"] = ([{"level": lv, "spellId": sid, "name": name, "when": when} for lv, sid, name, when in W.ESCAPES[cls]]
                        + [{"level": lv, "spellId": sid, "name": name, "when": when, "race": race}
                           for race, lv, sid, name, when in W.RACIAL_ESCAPES if race in side_races[faction]]
                        + [{"itemId": i["itemId"], "name": i["name"], "when": i["when"]} for i in items])
        out.append((g, steps))
    report.append(f"  escapes {faction}: {len(out)} guides")
    return out


# --------------------------------------------------------------------------- write
def write(db, out_dir, report, att_root, att_world_path):
    """Writes the class extras into out_dir; returns (guide ids, file names) for Pack.lua and the TOC."""
    att_world = corrections.load_att_world(att_world_path)["quests"] if att_world_path and \
        pathlib.Path(att_world_path).exists() else {}
    data = Data(db, att_root, att_world)
    out_dir = pathlib.Path(out_dir)
    report.append("Class extras:")
    spawns = hostile_spawns(db)
    built = {f: [] for f in FILES}
    for faction in FACTIONS:
        built["ClassEpic.lua"] += epic_guides(data, faction, report)
        built["ClassGrind.lua"] += grind_guides(data, faction, spawns, report)
        built["ClassPets.lua"] += pet_guides(data, faction, report)
        built["ClassWeapons.lua"] += weapon_guide(data, faction, report)
        built["ClassServices.lua"] += service_guides(data, faction, report)
        built["ClassEscapes.lua"] += escape_guides(data, faction, report)
    what = {"ClassEpic.lua": "Epic class quests: Rhok'delar, Benediction, the Dreadsteed, the Charger, Quel'Serrar.",
            "ClassGrind.lua": "Grinding routes tuned to each class.",
            "ClassPets.lua": "Hunter pets: where to tame each ability rank, and the rare beasts.",
            "ClassWeapons.lua": "Weapon skills: where each class trains them, and how to raise them.",
            "ClassServices.lua": "Class services: portals, summons and lockpicking for other players.",
            "ClassEscapes.lua": "Hardcore escapes: the abilities that get each class out of a bad pull."}
    ids = []
    for f in FILES:
        chunks = [guide_lua(g, s, extra=("escapes", "tameables")) for g, s in built[f]]
        (out_dir / f).write_text(header(f, what[f]) + "\n\n".join(chunks) + "\n")
        ids += [g["id"] for g, _ in built[f]]
    report.append(f"  {len(ids)} class extra guides")
    return ids, list(FILES)


def sync_pack(out_dir, ids, files):
    """Standalone run: put our guides and files into Pack.lua and the TOC (dungeons_classes.py
    writes both in a full build)."""
    pack = out_dir / "Pack.lua"
    text = pack.read_text()
    old = set(re.findall(r'"(pack_dc_(?:epic|grind|pets|weapons|service|escape)_[a-z_]+)"', text))
    lines = [l for l in text.splitlines(True) if not any(f'"{i}"' in l for i in old)]
    text = "".join(lines)
    at = text.index("        },\n    })")
    text = text[:at] + "".join(f'            "{i}",\n' for i in ids) + text[at:]
    pack.write_text(text)
    toc = out_dir / f"{ADDON}.toc"
    t = [l for l in toc.read_text().splitlines() if l.strip() not in files]
    i = t.index("Pack.lua")
    toc.write_text("\n".join(t[:i] + files + t[i:]) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--att", required=True, help="AllTheThings checkout (read as text)")
    ap.add_argument("--att-world", default=str(TOOLS / "data" / "att_world.json"))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    report = []
    ids, files = write(db, args.out, report, args.att, args.att_world)
    sync_pack(pathlib.Path(args.out), ids, files)
    print("\n".join(report))


if __name__ == "__main__":
    main()
