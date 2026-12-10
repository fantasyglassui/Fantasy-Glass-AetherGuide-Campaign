"""Alt route (12-60): for a second character and beyond. Skips one-time chains
(attunements and keys, and long story chains that pay little XP for the time)
and keeps to the campaign's quickest zones. Rules are in tools/README.md
("Route variants").

    python3 tools/packs/alt.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Reads the campaign files (Alliance/Horde_Campaign_12_60.lua) to time each zone,
and writes Alt_Alliance.lua and Alt_Horde.lua in AetherGuide_Campaign_Alt/ (tools/layout.py).
"""
import collections
import sys

import routes as rt
from routes import br, estimate

# Level-up stops become dungeon runs, and flights and hearthstones between zones
# are added (routes.FastTravel), as in the speed route.
# Chains that unlock something you only need once per account's worth of play:
# raid attunements and dungeon keys. Any chain holding one of these quests
# (checked against QuestieDB by name), or a quest that rewards a key item, is skipped.
ATTUNEMENT_QUESTS = {"Dragonkin Menace", "Warlord's Command", "Seal of Ascension", "Attunement to the Core",
                     "The Key to Scholomance"}
KEY_ITEM_CLASS = 13
# A story chain is "long" with this many quests whose givers are in this many zones,
# and it's skipped when it pays less XP a minute than KEEP_MARGIN times killing
# monsters alone at its level (estimate.py's grind rate); a zone is left out the
# same way. The margin covers the travel and waiting a quest has that killing
# monsters doesn't.
LONG_CHAIN, CHAIN_ZONES = 5, 3
KEEP_MARGIN = 1.5


def dungeon_rate(level):
    """The XP a minute a zone or long chain must beat (the name is historical)."""
    return estimate.grind_rate(level) * KEEP_MARGIN


def one_time_chains(db, faction):
    """{quest id: reason} for every quest in a skipped chain."""
    areas = sorted(set(db.area_to_map))
    p = br.Planner(db, faction, areas=areas, level_range=(10, 62), extra_areas=areas)
    cands = p.candidates()
    parent = {q: q for q in cands}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for q in cands:
        for pre in rt.prereqs(db, q):
            if pre in cands:
                parent[find(pre)] = find(q)
    chains = collections.defaultdict(list)
    for q in cands:
        chains[find(q)].append(q)
    key_quests = {q for i in db.items.values() if i.get("class") == KEY_ITEM_CLASS
                  for q in (i.get("questRewards") or [])}
    out = {}
    for qs in chains.values():
        names = {db.quest(q)["name"] for q in qs}
        if names & ATTUNEMENT_QUESTS or "Attunement" in " ".join(names) or set(qs) & key_quests:
            out.update({q: "attunement or key chain" for q in qs})
            continue
        if len(qs) < LONG_CHAIN:
            continue
        xp = minutes = 0.0
        zones = set()
        for q in qs:
            x, m, _ = rt.quest_rate(p, q, cands[q])
            xp, minutes = xp + x, minutes + (m or 0)
            zones |= {pt[0] for pt in (p.npc_point(k, e) for k, e in cands[q]["starts"]) if pt}
        lvl = sorted(db.quest(q)["questLevel"] or 0 for q in qs)[len(qs) // 2]
        if len(zones) >= CHAIN_ZONES and minutes and xp / minutes < dungeon_rate(lvl):
            out.update({q: "long story chain" for q in qs})
    return out


def zone_rates(db, faction):
    """{campaign guide id: {zone map id: (XP a minute, turn-ins)}} and {guide id: XP a minute}
    from the campaign file, with the estimate.py model."""
    import verify
    guides = verify.load_guides(rt.layout.route_path(f"{faction}_Campaign_12_60.lua"))
    race = "Human" if faction == "Alliance" else "Orc"
    per_zone, per_guide = {}, {}
    for g in guides:
        clock = estimate.Clock(db, level=g["minLevel"])
        seg = collections.defaultdict(lambda: [0.0, 0.0, 0])
        total = [0.0, 0.0]
        defaults = {c["options"][0]["id"] for c in g["choices"] if c["options"]}
        for s in g["steps"]:
            # The default route only: not the other route choices or the clan reputation sections.
            if s.get("rep") or s.get("choice") not in (None, *defaults):
                continue
            if not estimate.applies(s, race=race) or s["action"] == "GRIND":
                continue
            m0, x0 = clock.minutes, clock.xp + sum(br.XP_TO_NEXT[:clock.level])
            clock.step(s)
            dm, dx = clock.minutes - m0, clock.xp + sum(br.XP_TO_NEXT[:clock.level]) - x0
            seg[s["zoneMapId"]][0] += dm
            seg[s["zoneMapId"]][1] += dx
            seg[s["zoneMapId"]][2] += s["action"] == "TURNIN"
            total[0] += dm
            total[1] += dx
        per_zone[g["id"]] = {z: (x / m if m else 0, n) for z, (m, x, n) in seg.items()}
        per_guide[g["id"]] = total[1] / total[0] if total[0] else 0
    return per_zone, per_guide


class AltPlanner(br.Planner):
    skip = {}

    def eligible(self, qid):
        if qid in self.skip and qid not in self.include:
            return "one-time chain"
        return super().eligible(qid)


class Alt(rt.FastTravel, rt.Variant):
    key, stem, category = "alt", "Alt", "Alt route (12-60)"
    title_prefix = "Alt: "

    def __init__(self, db):
        super().__init__(db)
        self.skips = {}
        self.dropped = {}

    def guides(self, faction):
        skip = one_time_chains(self.db, faction)
        self.skips[faction] = skip
        self.planner_cls = type("AltPlanner" + faction, (AltPlanner,), {"skip": skip})
        per_zone, per_guide = zone_rates(self.db, faction)
        out = []
        for g in super().guides(faction):
            if g.get("branch"):
                continue                               # one way through
            # Quests a part forces in (the Shadowforge Key chain) are skipped too when they're one-time chains.
            if g.get("include"):
                g["include"] = [q for q in g["include"] if q not in skip]
            cid = g["id"].replace(self.key + "_", "campaign_", 1)
            rate = per_guide.get(cid, 0)
            if g.get("new_zone"):
                if rate < dungeon_rate(g["levels"][0]):
                    self.dropped.setdefault(faction, []).append(g["title"])
                    continue
                out.append(g)
                continue
            areas = g.get("areas") or [a for a, _ in g["visits"]]
            slow = set()
            for a in dict.fromkeys(areas):
                m = self.db.area_to_map.get(a)
                zr = per_zone.get(cid, {}).get(m)
                # A zone with no turn-ins is the way to a dungeon (Gnomeregan, Scarlet
                # Monastery): its quests are handed in elsewhere, so it stays.
                if zr is not None and zr[1] and zr[0] < dungeon_rate(g["levels"][0]):
                    slow.add(a)
            if slow and len(slow) < len(set(areas)):
                self.dropped.setdefault(faction, []).extend(
                    f"{rt.zone_name(self.db.area_to_map.get(a))} ({g['levels'][0]}-{g['levels'][1]})" for a in slow)
                if g.get("areas"):
                    g["areas"] = [a for a in g["areas"] if a not in slow]
                else:
                    g["visits"] = [v for v in g["visits"] if v[0] not in slow]
                g["extra"] = list(g.get("extra", [])) + sorted(slow)   # objectives there still count
                kept = list(dict.fromkeys(a for a in (g.get("areas") or [v[0] for v in g["visits"]])))
                names = [rt.zone_name(self.db.area_to_map.get(a)) for a in kept]
                names = [n[4].upper() + n[5:] if n.startswith("the ") else n for n in names]
                title = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " & " + names[-1]
                g["title"] = f"{title} ({g['levels'][0]}-{g['levels'][1]})"
            out.append(g)
        return out


if __name__ == "__main__":
    alt, _ = rt.write(Alt, sys.argv[1:])
    for faction in ("Alliance", "Horde"):
        why = collections.Counter(alt.skips[faction].values())
        print(f"{faction}: skipped {dict(why)} quests; zones dropped: {', '.join(alt.dropped.get(faction, [])) or 'none'}")
