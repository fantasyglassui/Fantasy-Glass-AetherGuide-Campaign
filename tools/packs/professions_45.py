"""The 4.5 parts of the Professions pack (version 1.2.0), built by tools/packs/professions.py.

- Enchanting: every enchant by the slot it goes on (a route choice: boots,
  bracers, chest, cloak, gloves, shield, weapon, two-handed weapon, and rods,
  oils and wands), in order of the skill Forever asks for it, each with where
  its formula comes from: a trainer, a vendor (BUY), the quest and its
  lead-ins, or the monsters and objects that drop it. Skill levels are
  Forever's (AllTheThings' Forever skill export), not Classic's.
- Engineering: every schematic by what it makes (gadgets and trinkets,
  explosives, guns, scopes and ammo, goggles and gear, fireworks and the
  rest), with the same sources, then making it; and what Gnomish and Goblin
  Engineering each unlock (route choices), for picking a specialization.
  Which crafts are worth making isn't in the data: the CRAFT steps say to
  look at /ag crafts, which compares sale and material prices from your own
  auction scans.
- First Aid (Forever): the 1-300 guide's first steps follow Forever's skill
  levels: First Aid starts with Minor Healing Potion and Linen Bandage needs
  skill 30 (AllTheThings' Forever skill export), so the guide makes potions
  to 30 before the cloth starts.

Sources: AllTheThings' Forever profession files (which recipe the trainer
teaches, which come from quests and which from an item, the skill each
needs, the specialization an item asks for, item classes and slots) and
QuestieDB (vendors, quests, drops and spawns), read as text. Nothing about
prices: those only ever come from the player's own scans.
"""
import re

import common as C

ATT_DB = {"Enchanting": "enchanting", "Engineering": "engineering"}
GNOMISH, GOBLIN = 20219, 20222

ENCHANT_SLOTS = [("boots", "Boots"), ("bracer", "Bracer"), ("chest", "Chest"), ("cloak", "Cloak"),
                 ("gloves", "Gloves"), ("shield", "Shield"), ("weapon", "Weapon"), ("2h", "2H Weapon")]
ENCHANT_TEXT = {"boots": "Boots", "bracer": "Bracers", "chest": "Chest", "cloak": "Cloak", "gloves": "Gloves",
                "shield": "Shield", "weapon": "Weapon (one or two-handed)", "2h": "Two-handed weapon only",
                "other": "Rods, oils and wands"}
ENGINEERING_KINDS = [("gadgets", "Gadgets and trinkets"), ("explosives", "Explosives"),
                     ("guns", "Guns, scopes and ammo"), ("gear", "Goggles and gear"),
                     ("fun", "Fireworks, pets and toys"), ("gnomish", "Gnomish Engineering only"),
                     ("goblin", "Goblin Engineering only")]


class Extra:
    def __init__(self, more):
        self.m, self.p, self.db, self.att = more, more.p, more.db, more.att
        self.log = more.log
        self.spec_of = {}   # spell -> the specialization it needs

    # -- AllTheThings: how each recipe is learned ------------------------
    def learned_by(self, prof):
        """{spell: [("trainer"|"quest"|"item", item id)]} from the profession db file,
        live entries only (the commented-out "unknown" block is left out)."""
        path = self.att.base / "profession db" / f"{ATT_DB[prof]}.lua"
        text = path.read_text().split("--[[")[0]
        out, section = {}, None
        for line in text.splitlines():
            m = re.match(r"^--- (\w+) ---", line)
            if m:
                section = m.group(1).lower()
                continue
            m = re.match(r"^i\((\d+),\s*(\d+)(?:,\s*nil,\s*(\w+))?\)", line)
            if m and section in ("trainer", "quest", "item"):
                out.setdefault(int(m.group(2)), []).append((section, int(m.group(1))))
                if m.group(3):
                    self.spec_of[int(m.group(2))] = {"GNOMISH_ENGINEERING": GNOMISH,
                                                     "GOBLIN_ENGINEERING": GOBLIN}.get(m.group(3))
        return out

    def spell_skill(self, spell):
        return self.att.skill.get(spell)

    def made_item(self, spell, name):
        """The item a recipe makes: an item of the recipe's name in either database."""
        ids = [i for i in self.m.byname.get(name, [])]
        if not ids:
            ids = sorted(i for i, d in self.att.items.items() if d.get("name") == name)
        return ids[0] if ids else None

    def source(self, spell, prof, ways):
        """(steps, sentence, easy) for learning a recipe: easy when a trainer or vendor teaches or sells it."""
        skill = self.spell_skill(spell)
        if any(w == "trainer" for w, _ in ways):
            return [], f"any {prof} trainer teaches it at skill {skill}", True, None
        spec = self.spec_of.get(spell)
        if spec and all(item == 0 for _, item in ways):
            # AllTheThings lists it with the specialization's own recipes (its trainer's).
            name = "Gnomish" if spec == GNOMISH else "Goblin"
            return [], f"the {name} Engineering trainer teaches it at skill {skill}", True, None
        for w, item in ways:
            if w == "item" and item in self.db.items:
                steps, says = self.m.recipe_source_steps(item, prof)
                easy = any(s["action"] == "BUY" for s in steps)
                text = "; ".join(says) if says else "where its formula comes from isn't in our data"
                return steps, text, easy, item
        if any(w == "quest" for w, _ in ways):
            return [], "a quest teaches it (not in our quest data)", False, None
        return [], "where it comes from isn't in our data", False, None

    def recipe_steps(self, spell, name, prof, ways, choice, craft=None, spec=None):
        skill = self.spell_skill(spell) or 1
        steps, says, easy, item = self.source(spell, prof, ways)
        for s in steps:
            s["optional"] = True
        note = f"{name} (skill {skill}): {says}."
        if skill > 300:
            note += " That's above 300: only with something that raises your skill."
        if spec:
            note += f" Only for {spec}."
        steps.append(self.m.bare("LEARN_RECIPE", recipeId=spell, itemId=item, profession=prof,
                                 minSkill=skill if 1 < skill <= 300 else None, optional=None if easy else True,
                                 note=f"Learn {note}"))
        if craft and craft in self.db.items:   # only items QuestieDB knows (the pack checker's item list)
            steps.append(self.m.bare("CRAFT", itemId=craft, count=1, profession=prof, optional=True,
                                     note=f"Make {name} if you want one. The lines under this step list what it "
                                          f"takes and the parts to make first; /ag crafts says whether it sells "
                                          f"for more than its materials at the prices you've seen."))
        for s in steps:
            s["choice"] = choice
        return [{k: s[k] for k in C.STEP_ORDER if k in s} for s in steps]

    # ------------------------------------------------------------------
    # Enchanting
    # ------------------------------------------------------------------
    def enchant_slot(self, name):
        m = re.match(r"Enchant (Boots|Bracer|Chest|Cloak|Gloves|Shield|2H Weapon|Weapon) - ", name)
        if m:
            return {"2H Weapon": "2h"}.get(m.group(1), m.group(1).lower())
        if re.search(r"\b(Rod|Oil|Wand)\b", name):
            return "other"
        return None

    def enchanting_guide(self):
        prof = "Enchanting"
        ways = self.learned_by(prof)
        rows = []
        for spell, w in ways.items():
            name = self.att.spell_name.get(spell)
            skill = self.spell_skill(spell)
            if not name or skill is None or name.startswith("Enchanting ("):
                continue
            slot = self.enchant_slot(name)
            if not slot:
                continue
            craft = self.made_item(spell, name) if slot == "other" else None
            rows.append((slot, skill, name, spell, w, craft))
        order = [s for s, _ in ENCHANT_SLOTS] + ["other"]
        rows.sort(key=lambda r: (order.index(r[0]), r[1], r[2]))
        steps = [self.m.bare("LEARN_PROFESSION", skillName=prof,
                             note="Enchants by slot: pick the slot you want to enchant in the guide's options. "
                                  "Each enchant is in order of the skill Forever asks for it, with where its "
                                  "formula comes from; the route waits at the next one your skill can't learn "
                                  "yet. Formulas that drop are optional. Materials come from disenchanting "
                                  "green and blue items: the lines under each step list what the enchant takes "
                                  "once you've seen it in your profession window.")]
        used = []
        for slot, skill, name, spell, w, craft in rows:
            if slot not in used:
                used.append(slot)
            steps += self.recipe_steps(spell, name, prof, w, slot, craft=craft)
        guide = dict(id="professions_enchanting_slots", title="Enchanting: enchants by slot",
                     category="Crafting professions", faction="Both", minLevel=5, maxLevel=60,
                     pack="professions", kind="profession", protected=True,
                     choices=[dict(group="slot", text="What you want to enchant",
                                   options=[dict(id=s, text=ENCHANT_TEXT[s]) for s in order if s in used])])
        self.report = getattr(self, "report", [])
        self.report.append(f"Enchanting: {len(rows)} enchants in {len(used)} groups")
        return guide, steps

    # ------------------------------------------------------------------
    # Engineering
    # ------------------------------------------------------------------
    def engineering_kind(self, name, made, spell=None):
        a = self.att.items.get(made) or {}
        q = self.db.items.get(made) or {}
        spec = self.spec_of.get(spell) or (a.get("requireSkill") if a.get("requireSkill") in (GNOMISH, GOBLIN) else None)
        if spec:
            return "gnomish" if spec == GNOMISH else "goblin"
        cls, sub = q.get("class"), q.get("subClass")
        if (cls, sub) == (7, 1) or (cls == 7 and sub == 0 and not re.search(r"Bomb|Dynamite|Charge", name)):
            return None   # parts and bars: made on the way, /ag craftqueue lists them
        if re.search(r"Firework|Rocket|Flare|Cluster|Bombling|Smoky|Yeti|Squirrel|Target Dummy|Cart|Pet|"
                     r"Snowmaster|Battle Chicken|Toy", name):
            return "fun"
        if (cls, sub) == (7, 2) or re.search(r"Bomb|Dynamite|Grenade|Charge|Explosive|Sapper", name):
            return "explosives"
        if cls == 2 or cls == 6 or re.search(r"Scope|Shells|Slugs|Bullets|Shot\b", name):
            return "guns"
        if a.get("inventoryType") == 12 or (cls, sub) == (7, 3):
            return "gadgets"
        if cls == 4:
            return "gear"
        if cls == 0:
            return "gadgets"
        return None

    def engineering_guide(self):
        prof = "Engineering"
        ways = self.learned_by(prof)
        rows = []
        for spell, w in ways.items():
            name = self.att.spell_name.get(spell)
            skill = self.spell_skill(spell)
            if not name or skill is None or name.startswith(("Engineering (", "Gnomish Engineer", "Goblin Engineer")):
                continue
            made = self.made_item(spell, name)
            if not made:
                self.log.append(f"Engineering: no item made by {name}")
                continue
            kind = self.engineering_kind(name, made, spell)
            if not kind:
                continue
            spec = {"gnomish": "Gnomish Engineers", "goblin": "Goblin Engineers"}.get(kind)
            for _, item in w:
                need = (self.att.items.get(item) or {}).get("requireSkill")
                if need in (GNOMISH, GOBLIN) and kind not in ("gnomish", "goblin"):
                    kind = "gnomish" if need == GNOMISH else "goblin"
                    spec = "Gnomish Engineers" if need == GNOMISH else "Goblin Engineers"
            rows.append((kind, skill, name, spell, w, made, spec))
        order = [k for k, _ in ENGINEERING_KINDS]
        rows.sort(key=lambda r: (order.index(r[0]), r[1], r[2]))
        steps = [self.m.bare("LEARN_PROFESSION", skillName=prof,
                             note="Engineering schematics: pick what you want to make in the guide's options, or "
                                  "Gnomish or Goblin Engineering to see what each specialization unlocks before "
                                  "you choose (the Specializations guide takes you through the quests). Each is in "
                                  "order of the skill Forever asks for it, with where the schematic comes from. "
                                  "Which ones are worth making on your realm: /ag crafts, from your own auction "
                                  "scans.")]
        used = []
        for kind, skill, name, spell, w, made, spec in rows:
            if kind not in used:
                used.append(kind)
            steps += self.recipe_steps(spell, name, prof, w, kind, craft=made, spec=spec)
        texts = dict(ENGINEERING_KINDS)
        guide = dict(id="professions_engineering_schematics", title="Engineering: schematics and gadgets",
                     category="Crafting professions", faction="Both", minLevel=5, maxLevel=60,
                     pack="professions", kind="profession", protected=True,
                     choices=[dict(group="kind", text="What you want to make",
                                   options=[dict(id=k, text=texts[k]) for k in order if k in used])])
        self.report = getattr(self, "report", [])
        self.report.append(f"Engineering: {len(rows)} schematics in {len(used)} groups")
        return guide, steps

    # ------------------------------------------------------------------
    # First Aid: Forever's skill levels
    # ------------------------------------------------------------------
    MINOR_HEALING_POTION, LINEN_BANDAGE = 1244431, 3275

    def first_aid_forever(self, files):
        """Linen Bandage needs skill 30 in Forever: make Minor Healing Potions to 30 first."""
        potion, linen = self.MINOR_HEALING_POTION, self.LINEN_BANDAGE
        need = self.spell_skill(linen)
        if not need or need <= 1 or self.att.spell_name.get(potion) != "Minor Healing Potion":
            return
        for guides in files.values():
            for g, steps in guides:
                if not g["id"].startswith("professions_firstaid_"):
                    continue
                i = next(k for k, s in enumerate(steps) if s["action"] == "LEARN_PROFESSION")
                learn = steps[i]
                where = {k: learn[k] for k in ("zoneMapId", "x", "y") if k in learn}
                learn["note"] = learn["note"].replace(
                    " It comes with the Linen Bandage recipe.",
                    f" In Forever, First Aid starts with Minor Healing Potion; Linen Bandage needs skill {need}.")
                extra = [
                    dict(action="LEARN_RECIPE", skillName="First Aid", recipeId=potion, **where,
                         note="Learn Minor Healing Potion from the trainer if you don't have it yet."),
                    dict(action="SKILL_TARGET", skillName="First Aid", skillTarget=need, recipeId=potion,
                         note=f"Make Minor Healing Potion until First Aid reaches {need}. Your profession window "
                              f"lists what it takes. The adventurers in the starting zones also give Camping 101: "
                              f"First Aid, which teaches First Aid Kit (skill 20)."),
                    dict(action="LEARN_RECIPE", skillName="First Aid", recipeId=linen, **where,
                         note=f"At skill {need}, learn Linen Bandage from a First Aid trainer."),
                ]
                steps[i + 1:i + 1] = [{k: s[k] for k in C.STEP_ORDER if k in s} for s in extra]
                for s in steps:
                    if s.get("action") == "SKILL_TARGET" and s.get("skillTarget") == 40 and "Linen Bandage" in s.get("note", ""):
                        s["note"] = s["note"].replace("Make Linen Bandage until First Aid reaches 40.",
                                                      f"Make Linen Bandage from {need} until First Aid reaches 40.")


# ----------------------------------------------------------------------
# Disenchanting (Professions 1.4.0): what to disenchant for each stage of the Enchanting (1-300) guide.
# The table is Classic's, as two sources give it; neither says Forever changed it, and none confirms it for
# Forever, so the steps say "as in Classic". Sources (December 2026; agents/source-research/SOURCES.md):
#   https://warcraft.wiki.gg/wiki/Disenchanting_tables  item level ranges -> dust/essence/shard, quantities,
#       and the split: uncommon armor about 75% dust / 20% essence, weapons the other way round, rare = shard
#   https://www.wow-professions.com/forever/disenchanting-guide  (a WoW: Forever guide) the same table by
#       required level (item level minus about 5), and that disenchanting needs Enchanting 1 at any level
#   https://www.warcrafttavern.com/forever/guides/disenchanting/  Forever moves Disenchant to the Professions
#       tab (K) instead of the spellbook
# (material item ID, uncommon item levels, required levels, "armor" or "weapons")
DISENCHANT = {
    10940: ((5, 25), (1, 20), "armor"),      # Strange Dust
    11083: ((26, 35), (21, 30), "armor"),    # Soul Dust
    11137: ((36, 45), (31, 40), "armor"),    # Vision Dust
    11176: ((46, 55), (41, 50), "armor"),    # Dream Dust
    16204: ((56, 65), (51, 60), "armor"),    # Illusion Dust
    10938: ((5, 15), (1, 10), "weapons"),    # Lesser Magic Essence
    11082: ((26, 30), (21, 25), "weapons"),  # Greater Astral Essence
    11135: ((36, 40), (31, 35), "weapons"),  # Greater Mystic Essence
}
DE_NAMES = {10940: "Strange Dust", 11083: "Soul Dust", 11137: "Vision Dust", 11176: "Dream Dust",
            16204: "Illusion Dust", 10938: "Lesser Magic Essence", 11082: "Greater Astral Essence",
            11135: "Greater Mystic Essence"}
DE_NAME_TO_ID = {v: k for k, v in DE_NAMES.items()}


def disenchant_note(item, count, why):
    (il, ih), (rl, rh), kind = DISENCHANT[item]
    other = ("weapons give mostly essence instead" if kind == "armor" else "armor gives mostly dust instead")
    return (f"What to disenchant: about {count} {DE_NAMES[item]} {why}. Disenchant green (uncommon) {kind} that "
            f"{'needs' if kind == 'armor' else 'need'} level {rl}-{rh} (item level {il}-{ih}); {other}, and blue items give a shard. "
            f"Disenchant is in your Professions tab (K). Buying it at the auction house works too. This table is "
            f"as in Classic; not confirmed for Forever.")


def add_disenchant_steps(files):
    """Before each stage of the Enchanting (1-300) guide that uses a new disenchanted material, an optional
    GATHER (no map position; done when the bags hold it) for about what the stage takes (one skill point a craft, so a little more in practice), which
    ticks off when it's in your bags or the stage's skill is reached. Counts come from the guide's own
    reagent notes ("Each craft uses N X") and skill spans."""
    for guides in files.values():
        for g, steps in guides:
            if g["id"] != "professions_crafting_enchanting":
                continue
            out, skill, seen = [], 1, set()
            targets = [s for s in steps if s.get("action") == "SKILL_TARGET"]
            last = {}            # a recipe's stages split by a trainer visit count as one
            for s in targets:
                last[s["recipeId"]] = s["skillTarget"]
            done = set()
            for s in steps:
                if s.get("action") == "SKILL_TARGET":
                    if s["recipeId"] in done:
                        skill = max(skill, s["skillTarget"])
                        out.append(s)
                        continue
                    done.add(s["recipeId"])
                    end = last[s["recipeId"]]
                    span = end - skill
                    m = re.search(r"Each craft uses ([^.]*)\.", s.get("note") or "")
                    for part in (m.group(1).split(", ") if m else []):
                        q = re.match(r"(\d+) (.+)$", part.strip())
                        item = q and DE_NAME_TO_ID.get(q.group(2))
                        if item and span > 0:
                            out.append({"action": "GATHER", "skillName": "Enchanting",
                                        "stageTarget": end, "itemId": item,
                                        "count": int(q.group(1)) * span, "optional": True,
                                        "note": disenchant_note(item, int(q.group(1)) * span,
                                                                f"for skill {skill} to {end}")})
                            seen.add(item)
                    skill = max(skill, s["skillTarget"])
                elif s.get("action") == "CRAFT" and "To make one, use" in (s.get("note") or ""):
                    m = re.search(r"To make one, use ([^.]*)\.", s["note"])
                    for part in re.split(r", | and ", m.group(1)):
                        q = re.match(r"(\d+) (.+)$", part.strip())
                        item = q and DE_NAME_TO_ID.get(q.group(2))
                        if item and item not in seen:
                            out.append({"action": "GATHER", "skillName": "Enchanting",
                                        "stageTarget": s.get("stageTarget"), "itemId": item,
                                        "count": int(q.group(1)), "optional": True,
                                        "note": disenchant_note(item, int(q.group(1)), "for the rod")})
                out.append(s)
            steps[:] = [{k: s[k] for k in C.STEP_ORDER if k in s} for s in out]
