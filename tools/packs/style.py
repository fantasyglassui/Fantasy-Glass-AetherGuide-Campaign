"""Melee and caster routes (12-60): the speed route (speed.py), plus the slower
quests it drops when they reward gear for your style. Rules are in tools/README.md
("Melee and caster routes").

Gear comes from QuestieDB's item data (questRewards, item class and subclass):

- melee: one- and two-handed axes, maces and swords, polearms and fist weapons;
  mail, plate and shields;
- caster: staves and wands; cloth armor.

Daggers, bows, guns, crossbows, thrown weapons and leather suit both or neither, so
they don't count. Each kept quest's turn-in names its rewards for your style (the
add-on's reward picker still chooses among them for your class). Everything else is
the speed route.

    python3 tools/packs/style.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter
    python3 tools/packs/style.py --only melee ...     # or caster

Writes Melee_*.lua in AetherGuide_Campaign_Melee/ and Caster_*.lua in
AetherGuide_Campaign_Caster/ (tools/layout.py).
"""
import sys

import alt
import routes as rt
import speed
from routes import estimate

WEAPON, ARMOR = 2, 4
WEAPON_NAMES = {0: "one-handed axe", 1: "two-handed axe", 4: "one-handed mace", 5: "two-handed mace",
                6: "polearm", 7: "one-handed sword", 8: "two-handed sword", 13: "fist weapon",
                10: "staff", 19: "wand"}
ARMOR_NAMES = {1: "cloth", 3: "mail", 4: "plate", 6: "shield"}
GEAR = {
    "melee": {WEAPON: {0, 1, 4, 5, 6, 7, 8, 13}, ARMOR: {3, 4, 6}},
    "caster": {WEAPON: {10, 19}, ARMOR: {1}},
}
WORD = {"melee": "melee", "caster": "casters"}
MAX_NAMED = 2


def rewards(db):
    """{quest id: [(item name, class, subclass)]} for every quest reward item."""
    out = {}
    for item in db.items.values():
        for q in item.get("questRewards") or []:
            out.setdefault(q, []).append((item["name"], item.get("class"), item.get("subClass")))
    return out


def style_gear(items, style):
    want = GEAR[style]
    return [(n, c, sc) for n, c, sc in items if sc in want.get(c, ())]


def gear_word(c, sc):
    return WEAPON_NAMES.get(sc, "weapon") if c == WEAPON else (
        "shield" if sc == 6 else f"{ARMOR_NAMES.get(sc, '')} armor".strip())


class StylePlanner(speed.SpeedPlanner):
    style = "melee"
    reward_items = {}

    def candidates(self):
        # speed.SpeedPlanner's rule, with one more reason to keep a quest: gear for this style.
        found = alt.AltPlanner.candidates(self)
        pool = {q: c for q, c in found.items()
                if not c.get("dungeon") and not c.get("group") and q not in self.lead_ins and q not in self.include}
        keep, gear = set(), set()
        for q, c in pool.items():
            rate = rt.quest_rate(self, q, c)[2]
            lvl = self.db.quest(q)["questLevel"] or self.lo
            if rate and rate >= estimate.grind_rate(lvl) * speed.KEEP_FACTOR:
                keep.add(q)
            elif style_gear(self.reward_items.get(q, []), self.style):
                gear.add(q)
        keep = rt.with_ancestors(self.db, keep | gear, pool)
        self.dropped = {q for q in pool if q not in keep}
        self.for_gear = gear
        return {q: c for q, c in found.items() if q not in self.dropped}


class Style(speed.Speed):
    style = "melee"

    def __init__(self, db):
        super().__init__(db)
        self.reward_items = rewards(db)
        self.kept = {}

    def guides(self, faction):
        out = super().guides(faction)
        self.planner_cls = type(f"{self.stem}Planner{faction}", (StylePlanner,),
                                {"skip": self.skips[faction], "style": self.style,
                                 "reward_items": self.reward_items})
        return out

    def after_guide(self, faction, g, steps, planner):
        steps = super().after_guide(faction, g, steps, planner)
        self.kept.setdefault(faction, set()).update(getattr(planner, "for_gear", set()))
        for s in steps:
            if s["action"] != "TURNIN" or not s.get("questId"):
                continue
            gear = style_gear(self.reward_items.get(s["questId"], []), self.style)
            if gear:
                named = ", ".join(f"{n} ({gear_word(c, sc)})" for n, c, sc in gear[:MAX_NAMED])
                more = f" and {len(gear) - MAX_NAMED} more" if len(gear) > MAX_NAMED else ""
                s["note"] = s["note"] + f" Rewards for {WORD[self.style]}: {named}{more}."
        return steps


class Melee(Style):
    key, stem, category = "melee", "Melee", "Melee route (12-60)"
    title_prefix = "Melee: "
    style = "melee"


class Caster(Style):
    key, stem, category = "caster", "Caster", "Caster route (12-60)"
    title_prefix = "Caster: "
    style = "caster"


if __name__ == "__main__":
    argv = sys.argv[1:]
    only = None
    if "--only" in argv:
        i = argv.index("--only")
        only = argv[i + 1]
        del argv[i:i + 2]
    for cls in (Melee, Caster):
        if only and cls.style != only:
            continue
        v, _ = rt.write(cls, argv)
        for faction, qs in v.kept.items():
            print(f"{cls.stem} {faction}: {len(qs)} slower quests kept for their {cls.style} rewards")
