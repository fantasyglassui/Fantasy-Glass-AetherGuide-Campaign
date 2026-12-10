"""Speed route (12-60): the fastest way to 60. The alt route's rules (alt.py: no
one-time chains, the quickest zones, dungeon runs for levels where the time model
says they beat killing monsters alone, flights and hearthstones between zones) plus fewer small quests and dungeon quests counted
as done. Rules are in tools/README.md ("Route variants").

    python3 tools/packs/speed.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes Speed_Alliance.lua and Speed_Horde.lua in AetherGuide_Campaign_Speed/ (tools/layout.py).
"""
import sys

import alt
import routes as rt
from routes import estimate

# A quest stays if it earns at least as much XP a minute (tools/packs/estimate.py
# model, the quest on its own) as killing monsters of its level alone, or leads
# to one that does. Dungeon quests, chains toward them, and group quests (optional
# anyway) aren't judged this way.
KEEP_FACTOR = 1.0


class SpeedPlanner(alt.AltPlanner):
    def candidates(self):
        found = super().candidates()
        pool = {q: c for q, c in found.items()
                if not c.get("dungeon") and not c.get("group") and q not in self.lead_ins and q not in self.include}
        keep = set()
        for q, c in pool.items():
            rate = rt.quest_rate(self, q, c)[2]
            lvl = self.db.quest(q)["questLevel"] or self.lo
            if rate and rate >= estimate.grind_rate(lvl) * KEEP_FACTOR:
                keep.add(q)
        keep = rt.with_ancestors(self.db, keep, pool)
        self.dropped = {q for q in pool if q not in keep}
        return {q: c for q, c in found.items() if q not in self.dropped}

    def gain(self, qid, c=None):
        # Speed players run the dungeons, so dungeon quests count in full.
        if c and c.get("dungeon") and not c.get("classes"):
            c = dict(c, dungeon=None, group=False)
        super().gain(qid, c)


class Speed(alt.Alt):
    key, stem, category = "speed", "Speed", "Speed route (12-60)"
    title_prefix = "Speed: "

    def guides(self, faction):
        out = super().guides(faction)
        self.planner_cls = type("SpeedPlanner" + faction, (SpeedPlanner,), {"skip": self.skips[faction]})
        return out


if __name__ == "__main__":
    rt.write(Speed, sys.argv[1:])
