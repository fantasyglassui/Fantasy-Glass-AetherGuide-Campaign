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

import math

import mastery
import routes as rt
from routes import br, estimate, gen, qd, universal

GROUP_SIZE, DUNGEON_SIZE = 3, 5

# 4.5 raid-group leveling (group family only). In the classic game, kills and quest
# loot don't count for ordinary quests while you're in a raid group, so a big group
# levels as parties of five. Each zone visit's objectives are split into areas (up
# to MAX_AREAS, by position) so parties start in different places; objectives whose
# monsters have few spawn points near the step say so, since parties there take
# turns. QuestieDB has no respawn times: the engine learns them in game (Respawns.lua).
MAX_AREAS = 4
FEW_SPAWNS = 5
RAID = ("Raid group (6 to 20 players)? Quest kills and quest loot don't count for these quests while you're in a "
        "raid group, so split into parties of up to five. Each zone below says where its objectives are, so every "
        "party can start in a different area and swap round; meet up again at the turn-ins.")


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

    def grind_note(self, level):
        return f"Reach level {level} before the next part: run a dungeon together, or kill monsters near here."

    def after_guide(self, faction, g, steps, planner):
        steps = super().after_guide(faction, g, steps, planner)
        for s in steps:
            if s["action"] == "ACCEPT" and not s.get("class") and not s.get("race"):
                s["note"] = s["note"] + " Share it with your group (right-click the quest in your log)."
                break
        return steps

    # -- 4.5 raid-group leveling ------------------------------------------------------
    def build(self, faction, starter_dir, new_zones):
        self.field = mastery.Field(self.db, faction, mastery.map_yards(starter_dir))
        return super().build(faction, starter_dir, new_zones)

    def after_route(self, faction, parts):
        parts = super().after_route(faction, parts)
        if self.key != "group":
            return parts
        parts = rt.per_path(parts, lambda sub: [(m, self.raid_notes(steps)) for m, steps in sub])
        if parts and parts[0][1]:
            first = parts[0][1][0]
            head, sep, zone = first["note"].partition(" Raid group: this zone")
            first["note"] = head + " " + RAID + (sep + zone if sep else "")
        return parts

    def raid_notes(self, steps):
        out = list(steps)
        visits, cur = [], None
        for i, s in enumerate(out):
            if not universal(s) or s.get("x") is None:
                continue
            if s["zoneMapId"] != cur:
                cur = s["zoneMapId"]
                visits.append((i, []))
            if s["action"] == "COMPLETE" and s.get("questId") and not s.get("dungeon"):
                visits[-1][1].append(s)
        for first, comp in visits:
            line = self.split_line(comp)
            if line:
                out[first] = dict(out[first], note=out[first]["note"] + " " + line)
        for i, s in enumerate(out):
            line = self.few_spawns(s)
            if line:
                out[i] = dict(s, note=s["note"] + " " + line)
        return out

    def split_line(self, comp):
        """'Raid group: this zone's objectives are in N areas: ...' for a zone visit, or None."""
        quests = list(dict.fromkeys(s["questId"] for s in comp))
        if len(quests) < 4:
            return None
        pts = [(s["x"], s["y"]) for s in comp]
        k = min(MAX_AREAS, len(quests) // 2)
        areas = clusters(pts, k)
        groups = []
        for c, members in areas:
            qs = list(dict.fromkeys(comp[i]["questId"] for i in members))
            groups.append((c, qs))
        groups = [g for g in groups if g[1]]
        if len(groups) < 2:
            return None
        parts = []
        for (x, y), qs in groups:
            names = [self.db.quest(q)["name"] if self.db.quest(q) else rt.gen.NEW_ZONE_QUESTS.get(q, {}).get("name", f"quest {q}")
                     for q in qs[:3]]
            more = f" and {len(qs) - 3} more" if len(qs) > 3 else ""
            parts.append(f"around {x:.0f}, {y:.0f} ({', '.join(names)}{more})")
        return (f"Raid group: this zone's objectives are in {len(groups)} areas: " + "; ".join(parts) +
                ". Start each party in a different one.")

    def few_spawns(self, s):
        """A kill or collect objective whose monsters have few spawn points near the step."""
        q = s.get("questId")
        if s["action"] != "COMPLETE" or not q or s.get("dungeon") or s.get("x") is None or not self.db.quest(q):
            return None
        mobs = set(mastery.objective_npcs(self.db, q))
        if not mobs:
            return None
        near = [n for n, _, _ in self.field.near(s["zoneMapId"], s["x"], s["y"]) if n in mobs]
        if not near or len(near) > FEW_SPAWNS:
            return None
        name = self.db.npcs[sorted(set(near), key=lambda n: (-near.count(n), n))[0]]["name"]
        return (f"Big group: only {len(near)} spawn point{'s' if len(near) > 1 else ''} of {name} here, so parties "
                f"take turns; AetherGuide learns how long they take to come back as you play.")


def clusters(pts, k):
    """k groups of nearby points (k-means, started from the points farthest apart; deterministic).
    Returns [((x, y) centre, [indexes])]."""
    centres = [pts[0]]
    while len(centres) < k:
        centres.append(max(pts, key=lambda p: (min(math.dist(p, c) for c in centres), p)))
    for _ in range(20):
        members = [[] for _ in centres]
        for i, p in enumerate(pts):
            members[min(range(len(centres)), key=lambda c: (math.dist(p, centres[c]), c))].append(i)
        new = [(sum(pts[i][0] for i in m) / len(m), sum(pts[i][1] for i in m) / len(m)) if m else c
               for m, c in zip(members, centres)]
        if new == centres:
            break
        centres = new
    return sorted(zip(centres, members), key=lambda t: (t[0][1], t[0][0]))


if __name__ == "__main__":
    rt.write(Group, sys.argv[1:])
