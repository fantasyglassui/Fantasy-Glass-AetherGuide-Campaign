"""Group routes: the 12-60 campaign for friends leveling together, part of the
campaign since 3.1 (it was the Group and duo pack in 3.0). Players turn it on
with the "Leveling with friends" setting (Group.lua) or pick it in the guide menu.

The same zones and order as the campaign (routes.Variant), with:
- group quests (elite objectives) on the route, not optional: each says how many
  players it wants (groupSize, so the add-on's /ag lfg can offer a message);
- dungeon quests on the route too, counted in full, with a group of 5;
- level-up stops become dungeon runs, and flights and hearthstones between zones
  (routes.FastTravel, as in the speed and alt routes);
- a note on the first step of each part to share quests as you pick them up.

    python3 tools/packs/group.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes Group_Alliance.lua and Group_Horde.lua in AetherGuide_Campaign_Group/ (tools/layout.py).
"""
import sys

import routes as rt
from routes import br, estimate, gen, qd

GROUP_SIZE, DUNGEON_SIZE = 3, 5


class GroupPlanner(br.Planner):
    def qfields(self, c):
        f = super().qfields(c)
        if c.get("dungeon"):
            f.pop("optional", None)
            f["groupSize"] = DUNGEON_SIZE
        elif c.get("group"):
            f.pop("optional", None)
            f["groupSize"] = GROUP_SIZE
            f["warn"] = "Elite enemies: do this one together."
        return f

    def prefix(self, c):
        return super().prefix(c).replace("Group quest (skip if you're solo): ", "Group quest: ")

    def gain(self, qid, c=None):
        # A group does the group and dungeon quests, so they count in full.
        if c and (c.get("group") or c.get("dungeon")):
            c = dict(c, group=False, dungeon=None)
        super().gain(qid, c)


class Group(rt.FastTravel, rt.Variant):
    key, stem, category = "group", "Group", "Group route (12-60)"
    title_prefix = "Group: "
    planner_cls = GroupPlanner
    group_runs = True

    def grind_note(self, level):
        return f"Reach level {level} before the next part: run a dungeon together, or kill monsters near here."

    def after_guide(self, faction, g, steps, planner):
        steps = super().after_guide(faction, g, steps, planner)
        for s in steps:
            if s["action"] == "ACCEPT" and not s.get("class") and not s.get("race"):
                s["note"] = s["note"] + " Share it with your group (right-click the quest in your log)."
                break
        return steps


if __name__ == "__main__":
    rt.write(Group, sys.argv[1:])
