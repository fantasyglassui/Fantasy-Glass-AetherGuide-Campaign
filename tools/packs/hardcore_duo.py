"""Hardcore duo route (12-60): the hardcore-safe route (hardcore.py) for two
players. Rules are in tools/README.md ("Duo, hardcore duo and healer routes").

Everything in the hardcore-safe route (no escorts, no quests that need you to die,
the level margin, danger warnings, no Forever new-zone group quests), except that a
group quest comes back when a pair can do it safely, from QuestieDB's NPC data:

- every elite it needs is a plain elite (no rare elites or bosses), and
- none is over the quest's level;

and then it's taken only at the quest's own level or higher (minLevel), with
groupSize 2 and a warning to do it together. Group quests with stronger elites,
escorts and dungeon quests stay out (dungeons optional, as in the hardcore route).

    python3 tools/packs/hardcore_duo.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes HardcoreDuo_Alliance.lua and HardcoreDuo_Horde.lua in AetherGuide_Campaign_Hardcoreduo/ (tools/layout.py).
"""
import sys

import duo
import hardcore as hc
import routes as rt
from routes import br

PAIR_GAP = 0          # elites no higher than the quest's level
PLAIN_ELITE = 1       # QuestieDB NPC rank

INTRO = ("Hardcore duo route: the hardcore-safe route for two. Elite quests that two players at the right "
         "level can do safely are back on the route; take each only at its level or higher, stay together, "
         "and leave if a second elite joins. Escorts and stronger elites stay out.")


def pair_safe(db, qid):
    """Whether a quest's elites are all plain elites at or under the quest's level (and it isn't an escort)."""
    q = db.quest(qid)
    if not q or (q["questFlags"] or 0) & hc.ESCORT_FLAG or qid in hc.DEATH_QUESTS:
        return False
    elites = [n for n in hc.mob_sources(db, qid) if hc.rank(db, n) in hc.ELITE_RANKS]
    if not elites or any(hc.rank(db, n) != PLAIN_ELITE for n in elites):
        return False
    g = duo.elite_gap(db, qid)
    return g is not None and g[0] <= PAIR_GAP


def pair_level(db, qid):
    """The level a pair should be for a pair-safe quest: the quest's level and its elites' top level."""
    q = db.quest(qid)
    elites = [n for n in hc.mob_sources(db, qid) if hc.rank(db, n) in hc.ELITE_RANKS]
    return max([q["questLevel"] or 0] + [(db.npcs[n].get("maxLevel") or 0) for n in elites])


class HardcoreDuoPlanner(hc.HardcorePlanner):
    def candidates(self):
        found = br.Planner.candidates(self)
        drop = set()
        for qid, c in found.items():
            if c.get("dungeon"):
                continue                                # optional, with a warning
            if c.get("group") or any(t[2] for t in c["targets"]) or hc.risky(self.db, qid):
                if pair_safe(self.db, qid):
                    c["pair"] = pair_level(self.db, qid)
                    c["group"] = True
                else:
                    drop.add(qid)
                    continue
            plain = [n for n in hc.mob_sources(self.db, qid) if hc.rank(self.db, n) not in hc.ELITE_RANKS]
            lows = [(self.db.npcs[n].get("minLevel") or 0) for n in plain]
            ql = self.db.quest(qid)["questLevel"] or 0
            if lows and min(lows) > ql + hc.MOB_GAP:
                drop.add(qid)
        self.dropped = drop
        return {q: c for q, c in found.items() if q not in drop}

    def qfields(self, c):
        f = super().qfields(c)
        if c.get("pair"):
            f.pop("optional", None)
            f["groupSize"] = 2
            f["warn"] = (f"Elite enemies: only as a pair, both level {c['pair']} or higher. Pull one at a time, "
                         f"and leave if a second elite joins.")
        elif c.get("dungeon"):
            f["groupSize"] = duo.DUNGEON_SIZE
        return f

    def prefix(self, c):
        head = super().prefix(c)
        if c.get("pair"):
            head = head.replace("Group quest (skip if you're solo): ", "Duo quest: ")
        return head

    def gain(self, qid, c=None):
        if c and c.get("pair"):
            c = dict(c, group=False)
        super().gain(qid, c)


class HardcoreDuo(hc.Hardcore):
    key, stem, category = "hardcoreduo", "HardcoreDuo", "Hardcore duo route (12-60)"
    title_prefix = "Hardcore duo: "
    planner_cls = HardcoreDuoPlanner

    def grind_note(self, level):
        return (f"Reach level {level} before the next part: kill monsters at or below your level near here, "
                f"together, one at a time.")

    def quest_level(self, qid):
        # The level margin (hardcore.py) asks for the quest's level minus 2; a pair quest asks
        # for its elites' level, so it adds the margin back.
        if rt.gen.NEW_ZONE_QUESTS.get(qid) is None and self.db.quest(qid) and pair_safe(self.db, qid):
            return pair_level(self.db, qid) + hc.LEVEL_MARGIN
        return super().quest_level(qid)

    def after_route(self, faction, parts):
        parts = super().after_route(faction, parts)
        if parts and parts[0][1]:
            parts[0][1][0]["note"] = INTRO + " " + parts[0][1][0]["note"]
        return parts


if __name__ == "__main__":
    v, out = rt.write(HardcoreDuo, sys.argv[1:])
    for faction, parts in out.items():
        n = len({s["questId"] for _, steps in parts for s in steps
                 if s["action"] == "ACCEPT" and s.get("groupSize") == 2})
        print(f"{faction}: {n} pair quests back on the hardcore route")
