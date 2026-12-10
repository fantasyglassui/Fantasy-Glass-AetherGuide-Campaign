"""Quiet route (12-60): the campaign steered away from crowds, as far as quest data
can tell (tools/packs/contested.py). Rules are in tools/README.md ("PvP realm and
quiet routes").

- Route choices: every quest in a zone draws players of whichever faction can take
  it, so the players you share each quest with grow with (both factions' quests) /
  (yours) = 1 + the other faction's quests for each of yours. The option with the
  fewest becomes the default (the same pick as the PvP realm route; only when it's
  clearly fewer, contested.SWITCH_MARGIN). The other options stay in the picker.
- One-spawn objectives: a kill or loot objective whose monsters stand at a single
  spawn point in QuestieDB (a named monster), or an object with a single spawn
  point, says so on its step: when the zone is busy, players wait for it.

QuestieDB has no player counts or times of day, so the route can't know when a zone
is busy; AetherGuide learns that from what you see in game.

    python3 tools/packs/quiet.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes Quiet_Alliance.lua and Quiet_Horde.lua in AetherGuide_Campaign_Quiet/ (tools/layout.py).
"""
import sys

import contested as ct
import drop_notes as dn
import routes as rt
from routes import qd

INTRO = ("Quiet route: where there's a choice of zones, it takes the one where fewer players of either "
         "faction share each quest with you (by quest data), and it marks objectives with only one spawn "
         "point, where people queue when it's busy. It can't know when a zone is busy.")
LEAST = " (fewer players for each quest)"


def spawn_points(db, kind, ids):
    return sum(len(pts) for i in ids for pts in db.spawns(kind, i).values())


def single_spawns(db, qid, objective=None):
    """Names of the quest's kill, loot or object objectives that have one spawn point (for one
    objective when `objective` names it)."""
    out = []
    for name, mobs in dn.objective_entries(db, qid):
        if objective and name != objective:
            continue
        mobs = [m for m in mobs if m in db.npcs]
        if mobs and spawn_points(db, "npc", mobs) == 1:
            out.append(name or db.name("npc", mobs[0]))
    q = db.quest(qid)
    objs = (q["objectives"] or []) if q else []
    objs = qd._seq(objs, 6) if objs else [None] * 6
    for entry in objs[1] or []:
        oid = entry[0] if isinstance(entry, list) else entry
        name = db.name("object", oid)
        if objective and name != objective:
            continue
        if oid in db.objects and spawn_points(db, "object", [oid]) == 1:
            out.append(name)
    return list(dict.fromkeys(n for n in out if n))


class Quiet(rt.Variant):
    key, stem, category = "quiet", "Quiet", "Quiet route (12-60)"
    title_prefix = "Quiet: "

    def __init__(self, db):
        super().__init__(db)
        self.zones = ct.Zones(db)
        self.switched = {}
        self.marked = {}

    def guides(self, faction):
        out = []
        for g in super().guides(faction):
            if g.get("choices"):
                k, rows = ct.pick_option(self.zones, faction, g)
                best = min(range(len(rows)), key=lambda i: (rows[i][3], -rows[i][2]))
                g = ct.swap_choice(g, k)
                if k:
                    self.switched.setdefault(faction, []).append((g["id"], rows[k][0], rows))
                for o in g["choices"]["options"]:
                    if o["id"] == rows[best][0] and rows[best][3] < max(r[3] for r in rows):
                        o["text"] = o["text"] + LEAST
            out.append(g)
        return out

    def after_guide(self, faction, g, steps, planner):
        steps = super().after_guide(faction, g, steps, planner)
        for s in steps:
            q = s.get("questId")
            if s["action"] != "COMPLETE" or not q or not self.db.quest(q):
                continue
            names = single_spawns(self.db, q, s.get("objective"))
            if names:
                s["note"] = (s["note"] + f" {' and '.join(names)}: one spawn point, so when it's busy others "
                             f"wait for it too. If there's a queue, do the next steps and come back.")
                self.marked.setdefault(faction, set()).add(q)
        return steps

    def after_route(self, faction, parts):
        parts = super().after_route(faction, parts)
        if parts and parts[0][1]:
            slower = ct.slower_note(self.db, faction, parts, self.switched.get(faction))
            parts[0][1][0]["note"] = INTRO + (" " + slower if slower else "") + " " + parts[0][1][0]["note"]
        return parts


if __name__ == "__main__":
    v, out = rt.write(Quiet, sys.argv[1:])
    for faction, rows in v.switched.items():
        for gid, opt, table in rows:
            print(f"{faction} {gid}: default is now {opt} ("
                  + ", ".join(f"{o}: {t} theirs / {m} yours" for o, t, m, _ in table) + ")")
    for faction, qs in v.marked.items():
        print(f"{faction}: {len(qs)} quests with a one-spawn objective")
