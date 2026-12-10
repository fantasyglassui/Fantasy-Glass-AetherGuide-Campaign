"""Speed route (12-60): the fastest way to 60. The alt route's rules (alt.py: no
one-time chains, the quickest zones, dungeon runs for levels, flights and
hearthstones between zones) plus fewer small quests and dungeon quests counted
as done. Rules are in tools/README.md ("Route variants").

    python3 tools/packs/speed.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes Speed_Alliance.lua and Speed_Horde.lua in AetherGuide_Campaign_Speed/ (tools/layout.py).
"""
import sys

import alt
import mastery
import routes as rt
from routes import br, estimate, universal

# A quest stays if it earns at least as much XP a minute (tools/packs/estimate.py
# model, the quest on its own) as killing monsters of its level alone, or leads
# to one that does. Dungeon quests, chains toward them, and group quests (optional
# anyway) aren't judged this way.
KEEP_FACTOR = 1.0
# 4.5 speedrun notes (speed family only, not the melee and caster routes built on it):
PULL_YARDS = 60.0            # objectives of different quests this close together, one after another: one pull plan
SPEEDRUN = ("Speedrun: turn on \"Route split times\" in the settings and each zone you leave says how long you "
            "took against the route's estimate; /ag review afterwards shows where you lost time and why.")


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

    # -- 4.5 speedrun: quest items to use, pull plans, split times ------------------
    def build(self, faction, starter_dir, new_zones):
        self.dims = mastery.map_yards(starter_dir)
        return super().build(faction, starter_dir, new_zones)

    def after_route(self, faction, parts):
        parts = super().after_route(faction, parts)
        if self.key != "speed":
            return parts
        parts = rt.per_path(parts, lambda sub: [(m, self.speedrun_notes(m, steps)) for m, steps in sub])
        if parts and parts[0][1]:
            parts[0][1][0]["note"] += " " + SPEEDRUN
        return parts

    def item_note(self, s):
        """A step whose quest gives you an item to use for it gets the item's button
        (itemId and useItem: the engine's item button) and a line saying so."""
        item = mastery.used_item(self.db, s["questId"])
        if not item:
            return s
        name = self.db.items[item]["name"]
        s = dict(s, itemId=item, useItem=True)
        if f"Use {name}" not in s["note"] and f"Use the {name}" not in s["note"]:
            s["note"] += f" Use {name} here (the quest gave it to you; its button is on the step)."
        return s

    def speedrun_notes(self, meta, steps):
        out = [self.item_note(s) if s["action"] == "COMPLETE" and s.get("questId") and self.db.quest(s["questId"]) else s
               for s in steps]
        i = 0
        while i < len(out):
            s = out[i]
            if not self.fight(s):
                i += 1
                continue
            run = [i]
            j = i + 1
            while j < len(out):
                t = out[j]
                if not universal(t):
                    j += 1
                    continue
                if not self.fight(t) or t["zoneMapId"] != s["zoneMapId"] or self.yards(out[run[-1]], t) is None \
                        or self.yards(out[run[-1]], t) > PULL_YARDS:
                    break
                run.append(j)
                j += 1
            quests = list(dict.fromkeys(out[k]["questId"] for k in run))
            if len(quests) >= 2:
                names = [self.db.quest(q)["name"] for q in quests]
                listed = ", ".join(names[:-1]) + " and " + names[-1]
                out[i] = dict(out[i], note=out[i]["note"] + f" Pull plan: the next {len(run)} objectives ({listed}) are "
                                                               f"within {int(PULL_YARDS)} yards of each other: fight for them "
                                                               f"together and take every monster that counts for any of them.")
            i = j if len(run) > 1 else i + 1
        return out

    def fight(self, s):
        """A kill or collect objective every character does."""
        return (s["action"] == "COMPLETE" and s.get("questId") and self.db.quest(s["questId"]) and universal(s)
                and not s.get("dungeon")
                and not s.get("optional") and s.get("x") is not None
                and estimate.objective_minutes(s.get("note")) == estimate.KILL_STEP)

    def yards(self, a, b):
        d = self.dims.get(a["zoneMapId"])
        if not d or a["zoneMapId"] != b["zoneMapId"]:
            return None
        import math
        return math.hypot((a["x"] - b["x"]) / 100.0 * d[0], (a["y"] - b["y"]) / 100.0 * d[1])


if __name__ == "__main__":
    rt.write(Speed, sys.argv[1:])
