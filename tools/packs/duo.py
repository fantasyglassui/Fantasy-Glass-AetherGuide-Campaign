"""Duo route (12-60): the campaign for two players leveling together, tuned for a
strong pair (a tank and a healer, such as a warrior and a priest). Rules are in
tools/README.md ("Duo, hardcore duo and healer routes").

Group quests (objectives only elites give) are sorted by how far their elites are
over the quest's level (QuestieDB NPC levels; QuestieDB has no suggested group size):

- elites at most PAIR_GAP levels over the quest, and no boss: on the route, not
  optional, groupSize 2, counted in full by the level model;
- the rest stay optional with groupSize 3, or 5 when the elites are FIVE_GAP or
  more over the quest ("skip it as a pair");
- Forever's new zones have no monster levels: their group quests stay optional
  with groupSize 3.

Dungeon quests stay optional with groupSize 5. Everything else is the campaign.

    python3 tools/packs/duo.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes Duo_Alliance.lua and Duo_Horde.lua in AetherGuide_Campaign_Duo/ (tools/layout.py).
"""
import sys

import routes as rt
from routes import br
from hardcore import ELITE_RANKS, mob_sources, rank

PAIR_GAP = 1          # elites up to this many levels over the quest: a strong pair can do it
FIVE_GAP = 5          # elites this many levels over the quest or more: a group of five
BOSS_RANK = 3
TRIO, FIVE = 3, 5
DUNGEON_SIZE = 5

PAIR_WARN = ("Elite enemies, fine for a pair with a tank and a healer: pull one at a time. "
             "Two damage dealers may want a third player.")
NEW_ZONE_WARN = ("Elite enemies. This zone has no monster levels in our data, so bring a third player unless "
                 "you know the two of you can manage.")
INTRO = ("Duo route: the campaign for two players. Strong pairs have a tank and a healer (a warrior and a "
         "priest, a paladin with anyone, or a druid or shaman who heals). Group quests a pair can do are "
         "on the route; the harder ones say how many players they need. Share each quest as you pick it up "
         "(right-click it in your quest log).")


def elite_gap(db, qid):
    """(how many levels the elite objective monsters go over the quest, any boss) or None."""
    q = db.quest(qid)
    if not q:
        return None
    elites = [n for n in mob_sources(db, qid) if rank(db, n) in ELITE_RANKS]
    if not elites:
        return None
    lvl = q["questLevel"] or 0
    return (max((db.npcs[n].get("maxLevel") or 0) - lvl for n in elites),
            any(rank(db, n) == BOSS_RANK for n in elites))


def group_size(db, qid):
    """Players a group quest wants: 2 for a strong pair, else 3 or 5."""
    g = elite_gap(db, qid)
    if g is None:
        return TRIO
    gap, boss = g
    if not boss and gap <= PAIR_GAP:
        return 2
    return FIVE if gap >= FIVE_GAP else TRIO


class DuoPlanner(br.Planner):
    def candidates(self):
        found = super().candidates()
        for qid, c in found.items():
            if c.get("group"):
                c["size"] = group_size(self.db, qid)
        return found

    def qfields(self, c):
        f = super().qfields(c)
        if c.get("dungeon"):
            f["groupSize"] = DUNGEON_SIZE
        elif c.get("group"):
            n = c.get("size") or TRIO
            f["groupSize"] = n
            if n == 2:
                f.pop("optional", None)
                f["warn"] = c.get("warn") or PAIR_WARN
            else:
                f["warn"] = c.get("warn") or f"Elite enemies: meant for {n} players. Skip it as a pair."
        return f

    def prefix(self, c):
        head = super().prefix(c)
        if c.get("group"):
            word = "Duo quest: " if c.get("size") == 2 else "Group quest (skip it as a pair): "
            head = head.replace("Group quest (skip if you're solo): ", word)
        return head

    def gain(self, qid, c=None):
        # A pair does the quests meant for two, so they count in full.
        if c and c.get("group") and c.get("size") == 2:
            c = dict(c, group=False)
        super().gain(qid, c)


class Duo(rt.Variant):
    key, stem, category = "duo", "Duo", "Duo route (12-60)"
    title_prefix = "Duo: "
    planner_cls = DuoPlanner
    intro = INTRO

    def grind_note(self, level):
        return (f"Reach level {level} before the next part: kill monsters together near here (you share the "
                f"kill XP, so this is slower than solo), or run a dungeon at your level.")

    def after_guide(self, faction, g, steps, planner):
        steps = super().after_guide(faction, g, steps, planner)
        if g.get("new_zone"):
            for s in steps:
                if s.get("warn") == "Elite enemies: bring a group." and not s.get("groupSize"):
                    s["groupSize"] = TRIO
                    s["warn"] = NEW_ZONE_WARN
                    s["note"] = s["note"].replace("Group quest (skip if you're solo): ",
                                                  "Group quest (skip it as a pair): ")
        return steps

    def after_route(self, faction, parts):
        parts = super().after_route(faction, parts)
        if parts and parts[0][1]:
            parts[0][1][0]["note"] = self.intro + " " + parts[0][1][0]["note"]
        return parts


if __name__ == "__main__":
    v, out = rt.write(Duo, sys.argv[1:])
    for faction, parts in out.items():
        sizes = {}
        for _, steps in parts:
            for s in steps:
                if s["action"] == "ACCEPT" and s.get("groupSize") and not s.get("dungeon"):
                    sizes[s["groupSize"]] = sizes.get(s["groupSize"], 0) + 1
        print(f"{faction}: group quest pickups by size {dict(sorted(sizes.items()))}")
