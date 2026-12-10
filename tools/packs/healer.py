"""Healer route (12-60): the campaign for priests, druids, shamans and paladins who
heal, with group quest timing. Rules are in tools/README.md ("Duo, hardcore duo and
healer routes").

- Group quest timing: in each zone visit, the group quests (objectives only elites
  give) are gathered so their objectives come one after another, right after the
  last of them is picked up, as long as each is still handed in after its
  objectives. The first of them says how many there are and which, so you find
  one group for all of them. groupSize from their elites' levels (duo.group_size: 3,
  or 5 for elites 5 or more levels over the quest).
- Dungeon quests stay optional with groupSize 5, and level-up stops become dungeon
  runs where a dungeon at that level is on the same continent (routes.FastTravel).
- A few general tips for healers on the first step (general rules, not data).

    python3 tools/packs/healer.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes Healer_Alliance.lua and Healer_Horde.lua in AetherGuide_Campaign_Healer/ (tools/layout.py).
"""
import sys

import duo
import routes as rt
from routes import br

INTRO = ("Healer route: for priests, druids, shamans and paladins. Solo, spend your talents on damage and "
         "use your damage spells (or a wand) on everything; save mana for healing yourself. Groups want "
         "healers, so this route bunches each zone's group quests together and tells you when to look for "
         "a group, and its level-up stops are dungeon runs.")
GROUP_PREFIX = "Group quest (skip if you're solo): "


class HealerPlanner(br.Planner):
    def candidates(self):
        found = super().candidates()
        for qid, c in found.items():
            if c.get("group"):
                c["size"] = max(duo.TRIO, duo.group_size(self.db, qid))
        return found

    def qfields(self, c):
        f = super().qfields(c)
        if c.get("dungeon"):
            f["groupSize"] = duo.DUNGEON_SIZE
        elif c.get("group"):
            f["groupSize"] = c.get("size") or duo.TRIO
        return f

    def prefix(self, c):
        return super().prefix(c).replace(GROUP_PREFIX, "Group quest: ")


def is_group(s):
    return bool(s.get("groupSize")) and not s.get("dungeon") and s.get("questId") and rt.universal(s)


def quest_name(s):
    note = s.get("note") or ""
    if s["action"] == "ACCEPT" and " from " in note:
        return note.split("Accept ", 1)[-1].rsplit(" from ", 1)[0]
    return None


def path_of(s):
    return (s.get("choice"), (s.get("rep") or {}).get("factionId"))


def visits(steps):
    """[(start, end)] index ranges of consecutive steps in one zone on one path through the
    route choices (class steps don't break a visit)."""
    out, start, zone, path = [], 0, None, None
    for i, s in enumerate(steps):
        if (rt.universal(s) and s.get("zoneMapId") != zone) or path_of(s) != path:
            if zone is not None or path is not None:
                out.append((start, i))
            start, path = i, path_of(s)
            if rt.universal(s):
                zone = s.get("zoneMapId")
    if steps:
        out.append((start, len(steps)))
    return out


def gather(steps):
    """Group quest timing for one part: move each visit's group quest objectives to
    just after the last group quest pickup of that visit (when each one's turn-in
    still comes after), then label the first of them with all their names (and any
    done before on their own). Returns how many labels."""
    windows = 0
    for a, b in reversed(visits(steps)):
        seg = steps[a:b]
        if not any(is_group(s) and s["action"] == "COMPLETE" for s in seg):
            continue
        last_accept = max((i for i, s in enumerate(seg) if is_group(s) and s["action"] == "ACCEPT"), default=-1)
        moving, keep, pos = [], [], 0
        for i, s in enumerate(seg):
            if i < last_accept and is_group(s) and s["action"] == "COMPLETE":
                turnin = next((j for j, t in enumerate(seg) if t["action"] == "TURNIN"
                               and t.get("questId") == s["questId"]), None)
                if turnin is not None and turnin > last_accept:
                    moving.append(s)
                    continue
            keep.append(s)
            if i == last_accept:
                pos = len(keep)
        seg = keep[:pos] + moving + keep[pos:]
        names = {}
        for s in seg:
            if is_group(s) and s["action"] == "ACCEPT" and quest_name(s):
                names[s["questId"]] = quest_name(s)
        firsts = {}
        for i, s in enumerate(seg):
            if is_group(s) and s["action"] == "COMPLETE" and s["questId"] not in firsts:
                firsts[s["questId"]] = i
        # The window: group quests whose objectives come after the last group pickup here,
        # so all of them are in your log by then. Any done earlier (handed in before the
        # window) get a line of their own.
        window = [q for q, i in sorted(firsts.items(), key=lambda kv: kv[1]) if i >= pos]
        for q, i in firsts.items():
            if q in window and i != firsts[window[0]]:
                continue
            group = window if q in window else [q]
            size = max(t.get("groupSize") or 0 for t in seg if is_group(t) and t["questId"] in group)
            listed = [names[x] for x in group if x in names]
            if len(listed) > 1:
                text = (f"Group quest timing: {len(listed)} group quests here ({', '.join(listed)}). Find a group "
                        f"of {size} for all of them now; a healer usually gets one quickly.")
            else:
                text = f"Group quest timing: find a group of {size} for this one now."
            seg[i]["note"] = text + " " + seg[i]["note"]
            windows += 1
        steps[a:b] = seg
    return windows


class Healer(rt.FastTravel, rt.Variant):
    key, stem, category = "healer", "Healer", "Healer route (12-60)"
    title_prefix = "Healer: "
    planner_cls = HealerPlanner
    group_runs = True

    def grind_note(self, level):
        return (f"Reach level {level} before the next part: run a dungeon at your level (groups look for "
                f"healers), or kill monsters near here.")

    def after_route(self, faction, parts):
        parts = super().after_route(faction, parts)
        # Moves steps within one zone visit on one path, so it runs on the whole route
        # (routes.per_path keeps each step where it was).
        for _, steps in parts:
            gather(steps)
        if parts and parts[0][1]:
            parts[0][1][0]["note"] = INTRO + " " + parts[0][1][0]["note"]
        return parts


if __name__ == "__main__":
    v, out = rt.write(Healer, sys.argv[1:])
    for faction, parts in out.items():
        n = sum(1 for _, steps in parts for s in steps if (s.get("note") or "").startswith("Group quest timing"))
        print(f"{faction}: {n} group quest windows")
