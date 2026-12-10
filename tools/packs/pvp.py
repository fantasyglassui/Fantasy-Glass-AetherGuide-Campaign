"""PvP realm route (12-60): the campaign for players on a PvP realm, steered by
where the other faction quests (QuestieDB; tools/packs/contested.py). Rules are in
tools/README.md ("PvP realm and quiet routes").

- Route choices: the option whose zones have the fewest of the other faction's
  quests for each of yours, at that part's levels, becomes the default (only when
  it's clearly fewer: contested.SWITCH_MARGIN). The other options stay in the picker.
- A warning on the first step of each visit to a contested zone (the other faction
  has contested.CONTESTED_MIN or more quests there at your levels), with the counts.
- A warning on steps near one of the other faction's towns (its flight master or
  innkeeper, not in a neutral town): guards attack, and its players stop there.

QuestieDB has no player counts and nothing about times of day, so the route says
nothing about busy hours; AetherGuide learns those from what you see in game.

    python3 tools/packs/pvp.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes PvP_Alliance.lua and PvP_Horde.lua in AetherGuide_Campaign_Pvp/ (tools/layout.py).
"""
import sys

import contested as ct
import routes as rt

INTRO = ("PvP realm route: it keeps you out of zones where the {other} quests at your levels where there's a "
         "good way round, and warns you before contested zones and {other} towns. It goes by quest data, "
         "not by when people play.")


def article(word):
    return "An" if word[:1] in "AEIOU" else "A"


class PvP(rt.Variant):
    key, stem, category = "pvp", "PvP", "PvP realm route (12-60)"
    title_prefix = "PvP: "

    def __init__(self, db):
        super().__init__(db)
        self.zones = ct.Zones(db)
        self.switched = {}
        self.towns = {}

    def guides(self, faction):
        out = []
        least = f" (fewest {ct.other(faction)} quests)"
        for g in super().guides(faction):
            if g.get("choices"):
                k, rows = ct.pick_option(self.zones, faction, g)
                best = min(range(len(rows)), key=lambda i: (rows[i][3], -rows[i][2]))
                g = ct.swap_choice(g, k)
                if k:
                    self.switched.setdefault(faction, []).append((g["id"], rows[k][0], rows))
                for o in g["choices"]["options"]:
                    if o["id"] == rows[best][0] and rows[best][3] < max(r[3] for r in rows):
                        o["text"] = o["text"] + least
            out.append(g)
        return out

    def after_route(self, faction, parts):
        parts = super().after_route(faction, parts)
        self.towns[faction] = ct.enemy_towns(self.db, faction)
        parts = rt.per_path(parts, lambda sub: self.warnings(faction, sub))
        first = parts[0][1][0] if parts and parts[0][1] else None
        if first is not None:
            text = INTRO.format(other=ct.other(faction))
            slower = ct.slower_note(self.db, faction, parts, self.switched.get(faction))
            first["note"] = text + (" " + slower if slower else "") + " " + first["note"]
        return parts

    def warnings(self, faction, parts):
        them = ct.other(faction)
        towns = self.towns[faction]
        zone, last_town = None, None
        for meta, steps in parts:
            lo, hi = meta["minLevel"], meta["maxLevel"]
            told = set()                              # one warning per zone per part
            for s in steps:
                notes = []
                if rt.universal(s) and s.get("zoneMapId") and s["zoneMapId"] != zone:
                    zone = s["zoneMapId"]
                    area = self.db.map_to_area.get(zone)
                    if area is not None and zone not in told:
                        told.add(zone)
                        t = self.zones.quests(them, area, lo, hi)
                        m = self.zones.quests(faction, area, lo, hi, need_base=False)
                        if t >= ct.CONTESTED_MIN:
                            notes.append(f"PvP: the {them} can take {t} quests in {ct.area_name(self.db, zone)} "
                                         f"at these levels (you can take {m}), so expect {them} players here.")
                town = ct.town_near(self.db, towns, s)
                if town and town != last_town:
                    notes.append(f"{article(them)} {them} town is close ({town[2]}, {town[3]}): its guards attack you, "
                                 f"and {them} players stop there.")
                last_town = town
                if notes:
                    w = " ".join(notes)
                    s["warn"] = (s["warn"] + " " + w) if s.get("warn") else w
        return parts


if __name__ == "__main__":
    v, out = rt.write(PvP, sys.argv[1:])
    for faction, rows in v.switched.items():
        for gid, opt, table in rows:
            print(f"{faction} {gid}: default is now {opt} ("
                  + ", ".join(f"{o}: {t} theirs / {m} yours" for o, t, m, _ in table) + ")")
    warned = sum(1 for parts in out.values() for _, steps in parts for s in steps if "PvP: " in (s.get("warn") or "")
                 or " town is close" in (s.get("warn") or ""))
    print(f"{warned} steps carry a PvP warning")
