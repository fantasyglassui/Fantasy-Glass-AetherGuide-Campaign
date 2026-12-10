"""Hardcore-safe route (12-60): the campaign without risky elites and deadly
quests, a level of margin on every quest, and a warning (`warn`) on steps that
lead to a danger spot. Rules are in tools/README.md ("Route variants").

    python3 tools/packs/hardcore.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes Hardcore_Alliance.lua and Hardcore_Horde.lua in AetherGuide_Campaign_Hardcore/ (tools/layout.py).
"""
import math
import sys

import routes as rt
from routes import bnz, br, estimate, qd, universal
import drop_notes as dn  # noqa: E402
import mastery  # noqa: E402

ELITE_RANKS = {1, 2, 3}          # QuestieDB NPC rank: 1 elite, 2 rare elite, 3 boss
RARE_RANK = 4
ESCORT_FLAG = 2                  # questFlags: party accept, which QuestieDB sets on escort quests
LEVEL_MARGIN = 2                 # take a quest only at its level minus this, or higher
MOB_GAP = 2                      # objective monsters more than this over the quest's level: quest left out
WARN_OVER = 2                    # warn when objective monsters reach your level plus this
DANGER_RADIUS = 5.0              # map units around a step checked for elites and rares
ELITE_WARN_UNDER = 3             # elites this many levels under you, or higher, get a warning
# Quests that need you to die (Dark Iron Legacy, the Shadowforge Key: Franclorn is a
# spirit you only see while dead). A death ends a hardcore character, so they're out.
DEATH_QUESTS = {q for q, w in br.QUEST_WARN.items() if "while you're dead" in w}
# Class escape plans are the Dungeons and classes pack's escape guides (the engine's
# EscapeHints.lua reads them); the route only points there.
ESCAPES = ("Escape plans: with the Dungeons and classes pack, /ag escape lists your class's ways out of a bad "
           "pull, and /ag escape on names the ones ready when your health drops.")


def mob_sources(db, qid):
    """NPC ids behind a quest's kill and collect objectives."""
    q = db.quest(qid)
    objs = q["objectives"] or []
    objs = qd._seq(objs, 6) if objs else [None] * 6
    out = []
    for entry in objs[0] or []:
        out.append(entry[0] if isinstance(entry, list) else entry)
    for entry in objs[2] or []:
        iid = entry[0] if isinstance(entry, list) else entry
        out += (db.items.get(iid) or {}).get("npcDrops") or []
    for entry in objs[4] or []:
        if isinstance(entry, list) and isinstance(entry[0], list):
            out += entry[0]
    return [n for n in out if n in db.npcs]


def rank(db, nid):
    return (db.npcs.get(nid) or {}).get("rank") or 0


def risky(db, qid):
    """Why a quest is left out of the hardcore route, or None."""
    q = db.quest(qid)
    if (q["questFlags"] or 0) & ESCORT_FLAG:
        return "escort"
    mobs = mob_sources(db, qid)
    if mobs and all(rank(db, n) in ELITE_RANKS for n in mobs):
        return "elite objectives"
    return None


class HardcorePlanner(br.Planner):
    def eligible(self, qid):
        if qid in DEATH_QUESTS:
            return "needs you to die"
        if (self.db.quest(qid)["questFlags"] or 0) & ESCORT_FLAG:
            return "escort"
        return super().eligible(qid)

    def candidates(self):
        found = super().candidates()
        drop = set()
        for qid, c in found.items():
            if c.get("dungeon"):
                continue                                # optional, with a warning
            if c.get("group") or any(t[2] for t in c["targets"]) or risky(self.db, qid):
                drop.add(qid)                           # elite objectives
                continue
            plain = [n for n in mob_sources(self.db, qid) if rank(self.db, n) not in ELITE_RANKS]
            lows = [(self.db.npcs[n].get("minLevel") or 0) for n in plain]
            ql = self.db.quest(qid)["questLevel"] or 0
            if lows and min(lows) > ql + MOB_GAP:
                drop.add(qid)                           # monsters well over the quest's level
        self.dropped = drop
        return {q: c for q, c in found.items() if q not in drop}


class Hardcore(rt.Variant):
    key, stem, category = "hardcore", "Hardcore", "Hardcore-safe route (12-60)"
    title_prefix = "Hardcore-safe: "
    planner_cls = HardcorePlanner
    zone_mastery = False                  # 4.5 Hardcore mastery: danger spots, safe grinding spots, escape plans

    def __init__(self, db):
        super().__init__(db)
        self.left_out = {}           # faction -> class quests left out
        self.danger = {}             # area -> [(x, y, name, max level, rank)] hostile elites and rares
        self.warned = 0
        self.fields = {}             # faction -> mastery.Field (pulls, danger spots)
        self.spots = None            # safe grinding spots (route_data.grind_spots)
        self.counts = {"pulls": 0, "danger": 0, "grind": 0}

    def build(self, faction, starter_dir, new_zones):
        if faction not in self.fields:
            self.fields[faction] = mastery.Field(self.db, faction, mastery.map_yards(starter_dir))
        return super().build(faction, starter_dir, new_zones)

    def grind_spots(self):
        if self.spots is None:
            import route_data
            self.spots = route_data.grind_spots(self.db, set(self.db.area_to_map.values()))
        return self.spots

    def guides(self, faction):
        out = super().guides(faction)
        for g in out:
            if g.get("include"):
                g["include"] = [q for q in g["include"] if q not in DEATH_QUESTS]
        return out

    def grind_note(self, level):
        return (f"Reach level {level} before the next part: kill monsters at or below your level near here, "
                f"one at a time.")

    # -- Forever's new zones (AllTheThings data: no monster data) ----------------
    def new_zone(self, name, data):
        data = dict(data)
        data["quests"] = [q for q in data["quests"] if q["name"] not in bnz.ELITE]
        return data

    # -- warnings ----------------------------------------------------------------
    def danger_spots(self, faction):
        if faction in self.danger:
            return self.danger[faction]
        side = "A" if faction == "Alliance" else "H"
        out = {}
        for nid, n in self.db.npcs.items():
            r = n.get("rank") or 0
            if r not in ELITE_RANKS and r != RARE_RANK:
                continue
            if side in (n.get("friendlyToFaction") or ""):
                continue
            if n.get("npcFlags"):
                continue          # flight masters, vendors and the like in neutral towns don't come after you
            for area, pts in qd.area_dict(n.get("spawns")).items():
                for p in pts:
                    out.setdefault(area, []).append((p[0], p[1], n["name"], n.get("maxLevel") or 0, r))
        self.danger[faction] = out
        return out

    def warn_for(self, faction, s, level):
        """The danger warning for a step, or None."""
        notes = []
        if s.get("action") == "COMPLETE" and "Dungeon (" in (s.get("note") or ""):
            notes.append("Dungeon: go in only with a full group at the right level, and leave if it goes wrong.")
        area = self.db.map_to_area.get(s.get("zoneMapId"))
        if s.get("x") is not None and area is not None:
            near = [d for d in self.danger_spots(faction).get(area, [])
                    if math.hypot(d[0] - s["x"], d[1] - s["y"]) <= DANGER_RADIUS]
            elites = sorted({(d[3], d[2]) for d in near if d[4] in ELITE_RANKS and d[3] >= level - ELITE_WARN_UNDER},
                            reverse=True)
            rares = sorted({(d[3], d[2]) for d in near if d[4] == RARE_RANK and d[3] >= level}, reverse=True)
            if elites:
                lvl, name = elites[0]
                more = f" and {len(elites) - 1} more" if len(elites) > 1 else ""
                notes.append(f"Elites near here ({name}, level {lvl}{more}): give them a wide berth.")
            if rares:
                lvl, name = rares[0]
                notes.append(f"A rare monster can roam here ({name}, level {lvl}).")
        q = s.get("questId")
        if s.get("action") == "COMPLETE" and q and self.db.quest(q):
            plain = [n for n in mob_sources(self.db, q) if rank(self.db, n) not in ELITE_RANKS]
            # Only the objective monsters that spawn near the step (an item many monsters
            # drop, such as Linen Cloth, isn't fought everywhere they live).
            top = mastery.nearby_top_level(self.fields[faction], s, plain) or 0
            if top >= level + WARN_OVER:
                notes.append(f"Monsters here go up to level {top}: pull one at a time and keep a way out.")
        return " ".join(notes) or None

    def zone_visits(self, steps):
        """{index of the first step of each zone visit: [(x, y) of that visit's steps]}, for
        every player's steps (class steps can be anywhere in the world)."""
        out, cur, start = {}, None, None
        for i, s in enumerate(steps):
            if not universal(s) or s.get("x") is None:
                continue
            if s["zoneMapId"] != cur:
                cur, start = s["zoneMapId"], i
                out[start] = []
            out[start].append((s["x"], s["y"]))
        return out

    def safe_grind(self, faction, s, level):
        """A level-up stop moves to the nearest safe grinding spot on its map (no elites or
        rares, monsters at or under your level): route_data.py's spots, the engine's /ag grind."""
        if not self.zone_mastery:
            return s
        spot = mastery.safe_spot(self.grind_spots(), s["zoneMapId"], level, (s["x"], s["y"]))
        if not spot:
            return s
        self.counts["grind"] += 1
        return dict(s, x=spot["x"], y=spot["y"],
                    note=s["note"] + f" Safe spot: {spot['mobs']} ({mastery.levels(spot['lo'], spot['hi'])}, "
                                     f"{spot['n']} spawn points, no elites or rares) around {spot['x']:.0f}, {spot['y']:.0f}; "
                                     f"work round its edge so you never pull into the middle.")

    def after_guide(self, faction, g, steps, planner):
        if g.get("new_zone") and steps:
            steps[0]["warn"] = ("This zone's monster data isn't available yet, so its steps have no danger "
                                "warnings: check monster levels before you pull, and skip group quests.")
        return steps

    def class_quests(self, faction, steps, added):
        # Class quests that are escorts or have elite objectives (and what follows them) are left out.
        p = br.Planner(self.db, faction, areas=[], visits=[(0, 99)], level_range=(1, 60),
                       extra_areas=set(self.db.area_to_map))
        bad = self.left_out.setdefault(faction, set())     # carried across parts, so chains stay cut
        for qid in added:
            t = p.objective_targets(qid)
            if p.dungeon_of.get(qid):
                continue
            if (t and any(x[2] for x in t)) or risky(self.db, qid):
                bad.add(qid)
        changed = True
        while changed:
            changed = False
            for qid in added:
                if qid not in bad and any(x in bad for x in rt.prereqs(self.db, qid)):
                    bad.add(qid)
                    changed = True
        return [s for s in steps if s.get("questId") not in bad]

    def drop_note_ok(self, qid, level):
        """Rare-drop notes (drop_notes.py) only for quests the hardcore rules would take: no
        escorts or quests that need you to die, no objective that only elites give, no monsters
        well over the quest's level, and the level margin."""
        q = self.db.quest(qid)
        if qid in DEATH_QUESTS or (q["questFlags"] or 0) & ESCORT_FLAG or risky(self.db, qid):
            return False
        if (q["questLevel"] or 0) - LEVEL_MARGIN > level:
            return False
        for _, mobs in dn.objective_entries(self.db, qid):
            known = [n for n in mobs if n in self.db.npcs]
            if known and all(rank(self.db, n) in ELITE_RANKS for n in known):
                return False                            # a group objective
        plain = [n for n in mob_sources(self.db, qid) if rank(self.db, n) not in ELITE_RANKS]
        lows = [(self.db.npcs[n].get("minLevel") or 0) for n in plain]
        if lows and min(lows) > (q["questLevel"] or 0) + MOB_GAP:
            return False
        return True

    def quest_level(self, qid):
        nz = rt.gen.NEW_ZONE_QUESTS.get(qid)
        if nz is not None:
            return (nz["minLevel"] or 1) + 2          # as build_new_zones.py: quests sit ~2 over their minimum
        q = self.db.quest(qid)
        return (q["questLevel"] or 0) if q else 0

    def after_route(self, faction, parts):
        """Shorter walks (route_polish.py), then the level margin and warnings, along
        each path through the route choices."""
        import route_polish
        parts, _ = route_polish.polish(self.db, parts)
        parts = rt.per_path(parts, lambda sub: self.margin_and_warnings(faction, sub))
        if parts and parts[0][1] and self.zone_mastery:
            parts[0][1][0]["note"] += " " + ESCAPES
        return parts

    def margin_and_warnings(self, faction, parts):
        """Level margin and warnings, following the model character's level (estimate.py)."""
        race = "Human" if faction == "Alliance" else "Orc"
        pointed = {m["nextGuideId"] for m, _ in parts}
        out, main = [], None
        for gi, (meta, steps) in enumerate(parts):
            if main is None:
                main = estimate.Clock(self.db, level=meta["minLevel"])
            side = gi > 0 and meta["id"] not in pointed     # a side branch (Silverpine) starts fresh
            clock = estimate.Clock(self.db, level=meta["minLevel"]) if side else main
            new, last_warn = [], None
            visits = self.zone_visits(steps)
            for i, s in enumerate(steps):
                mine = estimate.applies(s, race=race)
                if s["action"] == "GRIND":
                    s = self.safe_grind(faction, s, clock.level)
                if i in visits and self.zone_mastery:
                    line = mastery.danger_line(self.fields[faction], s["zoneMapId"], clock.level, visits[i])
                    if line:
                        s["note"] = s["note"] + " " + line
                        self.counts["danger"] += 1
                pull = mastery.pull_note(self.fields[faction], s, clock.level)
                if pull:
                    s["note"] = s["note"] + " " + pull
                    self.counts["pulls"] += 1
                if s["action"] == "ACCEPT" and s.get("questId"):
                    need = self.quest_level(s["questId"]) - LEVEL_MARGIN
                    if need > (s.get("minLevel") or 0):
                        s["minLevel"] = need
                    if mine and universal(s) and need > clock.level:
                        g = {"action": "GRIND", "zoneMapId": s["zoneMapId"], "x": s["x"], "y": s["y"], "level": need,
                             "note": f"Reach level {need} before taking the next quest: kill monsters at or below "
                                     f"your level around here, one at a time."}
                        g = self.safe_grind(faction, g, clock.level)
                        new.append(g)
                        clock.step(g)
                w = self.warn_for(faction, s, clock.level)
                shown = w if w != last_warn else None      # same as the step before: once is enough
                last_warn = w
                if shown:
                    s["warn"] = (s["warn"] + " " + shown) if s.get("warn") else shown
                    self.warned += 1
                new.append(s)
                if mine:
                    clock.step(s)
            out.append((meta, new))
        return out


if __name__ == "__main__":
    hc, out = rt.write(Hardcore, sys.argv[1:])
    warned = sum(1 for parts in out.values() for _, steps in parts for s in steps if s.get("warn"))
    print(f"{warned} steps carry a danger warning")
    print(f"mastery notes (counted per path): {hc.counts}")
