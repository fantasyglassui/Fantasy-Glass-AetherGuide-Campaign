"""Talent trees and leveling builds for the class guides (Dungeons and classes pack).

TREES are Classic 1.12 talent trees: class file name -> tree name (as the game's
talent window names it) -> (talent, tier, max rank, required talent). The
required talent has to be at its max rank before the first point goes in.

BUILDS are leveling builds, 2-3 per class: 51 points, one per level from 10 to
60, each written "<Tree>: <Talent>". The engine (TalentOrder.lua) matches them to
the client's own talent data by name, so a talent Forever renamed or removed is
skipped and reported, never guessed at. validate() checks each build against the
tree rules: 5 points in a tree per tier, ranks, required talents.

The trees were read from the Classic Era talent data (same trees as 1.12).
Run it to check every build: python3 tools/packs/talent_builds.py
"""
import sys

CLASS_ORDER = ("WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID")

TREES = {
    "WARRIOR": {
        "Arms": [
            ("Improved Heroic Strike", 1, 3, None),
            ("Deflection", 1, 5, None),
            ("Improved Rend", 1, 3, None),
            ("Improved Charge", 2, 2, None),
            ("Tactical Mastery", 2, 5, None),
            ("Improved Thunder Clap", 2, 3, None),
            ("Improved Overpower", 3, 2, None),
            ("Anger Management", 3, 1, "Tactical Mastery"),
            ("Deep Wounds", 3, 3, "Improved Rend"),
            ("Two-Handed Weapon Specialization", 4, 5, None),
            ("Impale", 4, 2, "Deep Wounds"),
            ("Axe Specialization", 5, 5, None),
            ("Sweeping Strikes", 5, 1, None),
            ("Mace Specialization", 5, 5, None),
            ("Sword Specialization", 5, 5, None),
            ("Polearm Specialization", 6, 5, None),
            ("Improved Hamstring", 6, 3, None),
            ("Mortal Strike", 7, 1, "Sweeping Strikes"),
        ],
        "Fury": [
            ("Booming Voice", 1, 5, None),
            ("Cruelty", 1, 5, None),
            ("Improved Demoralizing Shout", 2, 5, None),
            ("Unbridled Wrath", 2, 5, None),
            ("Improved Cleave", 3, 3, None),
            ("Piercing Howl", 3, 1, None),
            ("Blood Craze", 3, 3, None),
            ("Improved Battle Shout", 3, 5, None),
            ("Dual Wield Specialization", 4, 5, None),
            ("Improved Execute", 4, 2, None),
            ("Enrage", 4, 5, None),
            ("Improved Slam", 5, 5, None),
            ("Death Wish", 5, 1, None),
            ("Improved Intercept", 5, 2, None),
            ("Improved Berserker Rage", 6, 2, None),
            ("Flurry", 6, 5, "Enrage"),
            ("Bloodthirst", 7, 1, "Death Wish"),
        ],
        "Protection": [
            ("Shield Specialization", 1, 5, None),
            ("Anticipation", 1, 5, None),
            ("Improved Bloodrage", 2, 2, None),
            ("Toughness", 2, 5, None),
            ("Iron Will", 2, 5, None),
            ("Last Stand", 3, 1, "Improved Bloodrage"),
            ("Improved Shield Block", 3, 3, "Shield Specialization"),
            ("Improved Revenge", 3, 3, None),
            ("Defiance", 3, 5, None),
            ("Improved Sunder Armor", 4, 3, None),
            ("Improved Disarm", 4, 3, None),
            ("Improved Taunt", 4, 2, None),
            ("Improved Shield Wall", 5, 2, None),
            ("Concussion Blow", 5, 1, None),
            ("Improved Shield Bash", 5, 2, None),
            ("One-Handed Weapon Specialization", 6, 5, None),
            ("Shield Slam", 7, 1, "Concussion Blow"),
        ],
    },
    "PALADIN": {
        "Holy": [
            ("Divine Strength", 1, 5, None),
            ("Divine Intellect", 1, 5, None),
            ("Spiritual Focus", 2, 5, None),
            ("Improved Seal of Righteousness", 2, 5, None),
            ("Healing Light", 3, 3, None),
            ("Consecration", 3, 1, None),
            ("Improved Lay on Hands", 3, 2, None),
            ("Unyielding Faith", 3, 2, None),
            ("Illumination", 4, 5, None),
            ("Improved Blessing of Wisdom", 4, 2, None),
            ("Divine Favor", 5, 1, "Illumination"),
            ("Lasting Judgement", 5, 3, None),
            ("Holy Power", 6, 5, None),
            ("Holy Shock", 7, 1, "Divine Favor"),
        ],
        "Protection": [
            ("Improved Devotion Aura", 1, 5, None),
            ("Redoubt", 1, 5, None),
            ("Precision", 2, 3, None),
            ("Guardian's Favor", 2, 2, None),
            ("Toughness", 2, 5, None),
            ("Blessing of Kings", 3, 1, None),
            ("Improved Righteous Fury", 3, 3, None),
            ("Shield Specialization", 3, 3, "Redoubt"),
            ("Anticipation", 3, 5, None),
            ("Improved Hammer of Justice", 4, 3, None),
            ("Improved Concentration Aura", 4, 3, None),
            ("Blessing of Sanctuary", 5, 1, None),
            ("Reckoning", 5, 5, None),
            ("One-Handed Weapon Specialization", 6, 5, None),
            ("Holy Shield", 7, 1, "Blessing of Sanctuary"),
        ],
        "Retribution": [
            ("Improved Blessing of Might", 1, 5, None),
            ("Benediction", 1, 5, None),
            ("Improved Judgement", 2, 2, None),
            ("Improved Seal of the Crusader", 2, 3, None),
            ("Deflection", 2, 5, None),
            ("Vindication", 3, 3, None),
            ("Conviction", 3, 5, None),
            ("Seal of Command", 3, 1, None),
            ("Pursuit of Justice", 3, 2, None),
            ("Eye for an Eye", 4, 2, None),
            ("Improved Retribution Aura", 4, 2, None),
            ("Two-Handed Weapon Specialization", 5, 3, None),
            ("Sanctity Aura", 5, 1, None),
            ("Vengeance", 6, 5, "Conviction"),
            ("Repentance", 7, 1, None),
        ],
    },
    "HUNTER": {
        "Beast Mastery": [
            ("Improved Aspect of the Hawk", 1, 5, None),
            ("Endurance Training", 1, 5, None),
            ("Improved Eyes of the Beast", 2, 2, None),
            ("Improved Aspect of the Monkey", 2, 5, None),
            ("Thick Hide", 2, 3, None),
            ("Improved Revive Pet", 2, 2, None),
            ("Pathfinding", 3, 2, None),
            ("Bestial Swiftness", 3, 1, None),
            ("Unleashed Fury", 3, 5, None),
            ("Improved Mend Pet", 4, 2, None),
            ("Ferocity", 4, 5, None),
            ("Spirit Bond", 5, 2, None),
            ("Intimidation", 5, 1, None),
            ("Bestial Discipline", 5, 2, None),
            ("Frenzy", 6, 5, "Ferocity"),
            ("Bestial Wrath", 7, 1, "Intimidation"),
        ],
        "Marksmanship": [
            ("Improved Concussive Shot", 1, 5, None),
            ("Efficiency", 1, 5, None),
            ("Improved Hunter's Mark", 2, 5, None),
            ("Lethal Shots", 2, 5, None),
            ("Aimed Shot", 3, 1, None),
            ("Improved Arcane Shot", 3, 5, None),
            ("Hawk Eye", 3, 3, None),
            ("Improved Serpent Sting", 4, 5, None),
            ("Mortal Shots", 4, 5, "Lethal Shots"),
            ("Scatter Shot", 5, 1, None),
            ("Barrage", 5, 3, None),
            ("Improved Scorpid Sting", 5, 3, None),
            ("Ranged Weapon Specialization", 6, 5, None),
            ("Trueshot Aura", 7, 1, "Barrage"),
        ],
        "Survival": [
            ("Monster Slaying", 1, 3, None),
            ("Humanoid Slaying", 1, 3, None),
            ("Deflection", 1, 5, None),
            ("Entrapment", 2, 5, None),
            ("Savage Strikes", 2, 2, None),
            ("Improved Wing Clip", 2, 5, None),
            ("Clever Traps", 3, 2, None),
            ("Survivalist", 3, 5, None),
            ("Deterrence", 3, 1, None),
            ("Trap Mastery", 4, 2, None),
            ("Surefooted", 4, 3, None),
            ("Improved Feign Death", 4, 2, None),
            ("Killer Instinct", 5, 3, None),
            ("Counterattack", 5, 1, "Deterrence"),
            ("Lightning Reflexes", 6, 5, None),
            ("Wyvern Sting", 7, 1, "Killer Instinct"),
        ],
    },
    "ROGUE": {
        "Assassination": [
            ("Improved Eviscerate", 1, 3, None),
            ("Remorseless Attacks", 1, 2, None),
            ("Malice", 1, 5, None),
            ("Ruthlessness", 2, 3, None),
            ("Murder", 2, 2, None),
            ("Improved Slice and Dice", 2, 3, None),
            ("Relentless Strikes", 3, 1, None),
            ("Improved Expose Armor", 3, 2, None),
            ("Lethality", 3, 5, "Malice"),
            ("Vile Poisons", 4, 5, None),
            ("Improved Poisons", 4, 5, None),
            ("Cold Blood", 5, 1, None),
            ("Improved Kidney Shot", 5, 3, None),
            ("Seal Fate", 6, 5, "Cold Blood"),
            ("Vigor", 7, 1, None),
        ],
        "Combat": [
            ("Improved Gouge", 1, 3, None),
            ("Improved Sinister Strike", 1, 2, None),
            ("Lightning Reflexes", 1, 5, None),
            ("Improved Backstab", 2, 3, None),
            ("Deflection", 2, 5, None),
            ("Precision", 2, 5, None),
            ("Endurance", 3, 2, None),
            ("Riposte", 3, 1, "Deflection"),
            ("Improved Sprint", 3, 2, None),
            ("Improved Kick", 4, 2, None),
            ("Dagger Specialization", 4, 5, None),
            ("Dual Wield Specialization", 4, 5, "Precision"),
            ("Mace Specialization", 5, 5, None),
            ("Blade Flurry", 5, 1, None),
            ("Sword Specialization", 5, 5, None),
            ("Fist Weapon Specialization", 5, 5, None),
            ("Weapon Expertise", 6, 2, "Blade Flurry"),
            ("Aggression", 6, 3, None),
            ("Adrenaline Rush", 7, 1, None),
        ],
        "Subtlety": [
            ("Master of Deception", 1, 5, None),
            ("Opportunity", 1, 5, None),
            ("Sleight of Hand", 2, 2, None),
            ("Elusiveness", 2, 2, None),
            ("Camouflage", 2, 5, None),
            ("Initiative", 3, 3, None),
            ("Ghostly Strike", 3, 1, None),
            ("Improved Ambush", 3, 3, None),
            ("Setup", 4, 3, None),
            ("Improved Sap", 4, 3, None),
            ("Serrated Blades", 4, 3, None),
            ("Heightened Senses", 5, 2, None),
            ("Preparation", 5, 1, None),
            ("Dirty Deeds", 5, 2, None),
            ("Hemorrhage", 5, 1, "Serrated Blades"),
            ("Deadliness", 6, 5, None),
            ("Premeditation", 7, 1, "Preparation"),
        ],
    },
    "PRIEST": {
        "Discipline": [
            ("Unbreakable Will", 1, 5, None),
            ("Wand Specialization", 1, 5, None),
            ("Silent Resolve", 2, 5, None),
            ("Improved Power Word: Fortitude", 2, 2, None),
            ("Improved Power Word: Shield", 2, 3, None),
            ("Martyrdom", 2, 2, None),
            ("Inner Focus", 3, 1, None),
            ("Meditation", 3, 3, None),
            ("Improved Inner Fire", 4, 3, None),
            ("Mental Agility", 4, 5, None),
            ("Improved Mana Burn", 4, 2, None),
            ("Mental Strength", 5, 5, None),
            ("Divine Spirit", 5, 1, "Meditation"),
            ("Force of Will", 6, 5, None),
            ("Power Infusion", 7, 1, "Mental Strength"),
        ],
        "Holy": [
            ("Healing Focus", 1, 2, None),
            ("Improved Renew", 1, 3, None),
            ("Holy Specialization", 1, 5, None),
            ("Spell Warding", 2, 5, None),
            ("Divine Fury", 2, 5, None),
            ("Holy Nova", 3, 1, None),
            ("Blessed Recovery", 3, 3, None),
            ("Inspiration", 3, 3, None),
            ("Holy Reach", 4, 2, None),
            ("Improved Healing", 4, 3, None),
            ("Searing Light", 4, 2, "Divine Fury"),
            ("Improved Prayer of Healing", 5, 2, None),
            ("Spirit of Redemption", 5, 1, None),
            ("Spiritual Guidance", 5, 5, None),
            ("Spiritual Healing", 6, 5, None),
            ("Lightwell", 7, 1, "Spirit of Redemption"),
        ],
        "Shadow": [
            ("Spirit Tap", 1, 5, None),
            ("Blackout", 1, 5, None),
            ("Shadow Affinity", 2, 3, None),
            ("Improved Shadow Word: Pain", 2, 2, None),
            ("Shadow Focus", 2, 5, None),
            ("Improved Psychic Scream", 3, 2, None),
            ("Improved Mind Blast", 3, 5, None),
            ("Mind Flay", 3, 1, None),
            ("Improved Fade", 4, 2, None),
            ("Shadow Reach", 4, 3, None),
            ("Shadow Weaving", 4, 5, None),
            ("Silence", 5, 1, "Improved Psychic Scream"),
            ("Vampiric Embrace", 5, 1, None),
            ("Improved Vampiric Embrace", 5, 2, "Vampiric Embrace"),
            ("Darkness", 6, 5, None),
            ("Shadowform", 7, 1, "Vampiric Embrace"),
        ],
    },
    "SHAMAN": {
        "Elemental": [
            ("Convection", 1, 5, None),
            ("Concussion", 1, 5, None),
            ("Earth's Grasp", 2, 2, None),
            ("Elemental Warding", 2, 3, None),
            ("Call of Flame", 2, 3, None),
            ("Elemental Focus", 3, 1, None),
            ("Reverberation", 3, 5, None),
            ("Call of Thunder", 3, 5, None),
            ("Improved Fire Totems", 4, 2, None),
            ("Eye of the Storm", 4, 3, None),
            ("Elemental Devastation", 4, 3, None),
            ("Storm Reach", 5, 2, None),
            ("Elemental Fury", 5, 1, None),
            ("Lightning Mastery", 6, 5, "Call of Thunder"),
            ("Elemental Mastery", 7, 1, "Elemental Fury"),
        ],
        "Enhancement": [
            ("Ancestral Knowledge", 1, 5, None),
            ("Shield Specialization", 1, 5, None),
            ("Guardian Totems", 2, 2, None),
            ("Thundering Strikes", 2, 5, None),
            ("Improved Ghost Wolf", 2, 2, None),
            ("Improved Lightning Shield", 2, 3, None),
            ("Enhancing Totems", 3, 2, None),
            ("Two-Handed Axes and Maces", 3, 1, None),
            ("Anticipation", 3, 5, None),
            ("Flurry", 4, 5, "Thundering Strikes"),
            ("Toughness", 4, 5, None),
            ("Improved Weapon Totems", 5, 2, None),
            ("Elemental Weapons", 5, 3, None),
            ("Parry", 5, 1, None),
            ("Weapon Mastery", 6, 5, None),
            ("Stormstrike", 7, 1, "Elemental Weapons"),
        ],
        "Restoration": [
            ("Improved Healing Wave", 1, 5, None),
            ("Tidal Focus", 1, 5, None),
            ("Improved Reincarnation", 2, 2, None),
            ("Ancestral Healing", 2, 3, None),
            ("Totemic Focus", 2, 5, None),
            ("Nature's Guidance", 3, 3, None),
            ("Healing Focus", 3, 5, None),
            ("Totemic Mastery", 3, 1, None),
            ("Healing Grace", 3, 3, None),
            ("Restorative Totems", 4, 5, None),
            ("Tidal Mastery", 4, 5, None),
            ("Healing Way", 5, 3, None),
            ("Nature's Swiftness", 5, 1, None),
            ("Purification", 6, 5, None),
            ("Mana Tide Totem", 7, 1, "Restorative Totems"),
        ],
    },
    "MAGE": {
        "Arcane": [
            ("Arcane Subtlety", 1, 2, None),
            ("Arcane Focus", 1, 5, None),
            ("Improved Arcane Missiles", 1, 5, None),
            ("Wand Specialization", 2, 2, None),
            ("Magic Absorption", 2, 5, None),
            ("Arcane Concentration", 2, 5, None),
            ("Magic Attunement", 3, 2, None),
            ("Improved Arcane Explosion", 3, 3, None),
            ("Arcane Resilience", 3, 1, None),
            ("Improved Mana Shield", 4, 2, None),
            ("Improved Counterspell", 4, 2, None),
            ("Arcane Meditation", 4, 3, None),
            ("Presence of Mind", 5, 1, None),
            ("Arcane Mind", 5, 5, "Arcane Resilience"),
            ("Arcane Instability", 6, 3, "Presence of Mind"),
            ("Arcane Power", 7, 1, "Arcane Instability"),
        ],
        "Fire": [
            ("Improved Fireball", 1, 5, None),
            ("Impact", 1, 5, None),
            ("Ignite", 2, 5, None),
            ("Flame Throwing", 2, 2, None),
            ("Improved Fire Blast", 2, 3, None),
            ("Incinerate", 3, 2, None),
            ("Improved Flamestrike", 3, 3, None),
            ("Pyroblast", 3, 1, None),
            ("Burning Soul", 3, 2, None),
            ("Improved Scorch", 4, 3, None),
            ("Improved Fire Ward", 4, 2, None),
            ("Master of Elements", 4, 3, None),
            ("Critical Mass", 5, 3, None),
            ("Blast Wave", 5, 1, "Pyroblast"),
            ("Fire Power", 6, 5, None),
            ("Combustion", 7, 1, "Critical Mass"),
        ],
        "Frost": [
            ("Frost Warding", 1, 2, None),
            ("Improved Frostbolt", 1, 5, None),
            ("Elemental Precision", 1, 3, None),
            ("Ice Shards", 2, 5, None),
            ("Frostbite", 2, 3, None),
            ("Improved Frost Nova", 2, 2, None),
            ("Permafrost", 2, 3, None),
            ("Piercing Ice", 3, 3, None),
            ("Cold Snap", 3, 1, None),
            ("Improved Blizzard", 3, 3, None),
            ("Arctic Reach", 4, 2, None),
            ("Frost Channeling", 4, 3, None),
            ("Shatter", 4, 5, "Improved Frost Nova"),
            ("Ice Block", 5, 1, None),
            ("Improved Cone of Cold", 5, 3, None),
            ("Winter's Chill", 6, 5, None),
            ("Ice Barrier", 7, 1, "Ice Block"),
        ],
    },
    "WARLOCK": {
        "Affliction": [
            ("Suppression", 1, 5, None),
            ("Improved Corruption", 1, 5, None),
            ("Improved Curse of Weakness", 2, 3, None),
            ("Improved Drain Soul", 2, 2, None),
            ("Improved Life Tap", 2, 2, None),
            ("Improved Drain Life", 2, 5, None),
            ("Improved Curse of Agony", 3, 3, None),
            ("Fel Concentration", 3, 5, None),
            ("Amplify Curse", 3, 1, None),
            ("Grim Reach", 4, 2, None),
            ("Nightfall", 4, 2, None),
            ("Improved Drain Mana", 4, 2, None),
            ("Siphon Life", 5, 1, None),
            ("Curse of Exhaustion", 5, 1, "Amplify Curse"),
            ("Improved Curse of Exhaustion", 5, 4, "Curse of Exhaustion"),
            ("Shadow Mastery", 6, 5, "Siphon Life"),
            ("Dark Pact", 7, 1, None),
        ],
        "Demonology": [
            ("Improved Healthstone", 1, 2, None),
            ("Improved Imp", 1, 3, None),
            ("Demonic Embrace", 1, 5, None),
            ("Improved Health Funnel", 2, 2, None),
            ("Improved Voidwalker", 2, 3, None),
            ("Fel Intellect", 2, 5, None),
            ("Improved Succubus", 3, 3, None),
            ("Fel Domination", 3, 1, None),
            ("Fel Stamina", 3, 5, None),
            ("Master Summoner", 4, 2, "Fel Domination"),
            ("Unholy Power", 4, 5, None),
            ("Improved Enslave Demon", 5, 5, None),
            ("Demonic Sacrifice", 5, 1, None),
            ("Improved Firestone", 5, 2, None),
            ("Master Demonologist", 6, 5, "Unholy Power"),
            ("Soul Link", 7, 1, "Demonic Sacrifice"),
            ("Improved Spellstone", 7, 2, None),
        ],
        "Destruction": [
            ("Improved Shadow Bolt", 1, 5, None),
            ("Cataclysm", 1, 5, None),
            ("Bane", 2, 5, None),
            ("Aftermath", 2, 5, None),
            ("Improved Firebolt", 3, 2, None),
            ("Improved Lash of Pain", 3, 2, None),
            ("Devastation", 3, 5, None),
            ("Shadowburn", 3, 1, None),
            ("Intensity", 4, 2, None),
            ("Destructive Reach", 4, 2, None),
            ("Improved Searing Pain", 4, 5, None),
            ("Pyroclasm", 5, 2, "Intensity"),
            ("Improved Immolate", 5, 5, None),
            ("Ruin", 5, 1, "Devastation"),
            ("Emberstorm", 6, 5, None),
            ("Conflagrate", 7, 1, "Improved Immolate"),
        ],
    },
    "DRUID": {
        "Balance": [
            ("Improved Wrath", 1, 5, None),
            ("Nature's Grasp", 1, 1, None),
            ("Improved Nature's Grasp", 1, 4, "Nature's Grasp"),
            ("Improved Entangling Roots", 2, 3, None),
            ("Improved Moonfire", 2, 5, None),
            ("Natural Weapons", 2, 5, None),
            ("Natural Shapeshifter", 2, 3, None),
            ("Improved Thorns", 3, 3, None),
            ("Omen of Clarity", 3, 1, "Natural Weapons"),
            ("Nature's Reach", 3, 2, None),
            ("Vengeance", 4, 5, "Improved Moonfire"),
            ("Improved Starfire", 4, 5, None),
            ("Nature's Grace", 5, 1, None),
            ("Moonglow", 5, 3, None),
            ("Moonfury", 6, 5, "Nature's Grace"),
            ("Moonkin Form", 7, 1, None),
        ],
        "Feral Combat": [
            ("Ferocity", 1, 5, None),
            ("Feral Aggression", 1, 5, None),
            ("Feral Instinct", 2, 5, None),
            ("Brutal Impact", 2, 2, None),
            ("Thick Hide", 2, 5, None),
            ("Feline Swiftness", 3, 2, None),
            ("Feral Charge", 3, 1, None),
            ("Sharpened Claws", 3, 3, None),
            ("Improved Shred", 4, 2, None),
            ("Predatory Strikes", 4, 3, None),
            ("Blood Frenzy", 4, 2, "Sharpened Claws"),
            ("Primal Fury", 4, 2, "Sharpened Claws"),
            ("Savage Fury", 5, 2, None),
            ("Faerie Fire (Feral)", 5, 1, None),
            ("Heart of the Wild", 6, 5, "Predatory Strikes"),
            ("Leader of the Pack", 7, 1, None),
        ],
        "Restoration": [
            ("Improved Mark of the Wild", 1, 5, None),
            ("Furor", 1, 5, None),
            ("Improved Healing Touch", 2, 5, None),
            ("Nature's Focus", 2, 5, None),
            ("Improved Enrage", 2, 2, None),
            ("Reflection", 3, 3, None),
            ("Insect Swarm", 3, 1, None),
            ("Subtlety", 3, 5, None),
            ("Tranquil Spirit", 4, 5, None),
            ("Improved Rejuvenation", 4, 3, None),
            ("Nature's Swiftness", 5, 1, "Improved Healing Touch"),
            ("Gift of Nature", 5, 5, "Insect Swarm"),
            ("Improved Tranquility", 5, 2, None),
            ("Improved Regrowth", 6, 5, None),
            ("Swiftmend", 7, 1, "Tranquil Spirit"),
        ],
    },
}


def _picks(*parts):
    """("Tree", "Talent", points), ... in the order they're spent -> one pick per point."""
    out = []
    for tree, talent, n in parts:
        out += [f"{tree}: {talent}"] * n
    return out


def _build(id_, name, default, *parts):
    return {"id": id_, "name": name, "default": default, "picks": _picks(*parts)}


A, F, P = "Arms", "Fury", "Protection"
HO, PR, RE = "Holy", "Protection", "Retribution"
BM, MM, SV = "Beast Mastery", "Marksmanship", "Survival"
AS, CO, SU = "Assassination", "Combat", "Subtlety"
DI, HL, SH = "Discipline", "Holy", "Shadow"
EL, EN, RS = "Elemental", "Enhancement", "Restoration"
AR, FI, FR = "Arcane", "Fire", "Frost"
AF, DE, DS = "Affliction", "Demonology", "Destruction"
BA, FE, RD = "Balance", "Feral Combat", "Restoration"

# Shared secondary trees (the last 20 points).
_FURY_20 = ((F, "Cruelty", 5), (F, "Unbridled Wrath", 5), (F, "Improved Battle Shout", 5), (F, "Enrage", 5))
_ARMS_20 = ((A, "Improved Heroic Strike", 3), (A, "Improved Rend", 3), (A, "Tactical Mastery", 5),
            (A, "Anger Management", 1), (A, "Deep Wounds", 3), (A, "Improved Overpower", 2), (A, "Impale", 2),
            (A, "Improved Charge", 1))
_RET_20 = ((RE, "Benediction", 5), (RE, "Improved Judgement", 2), (RE, "Improved Seal of the Crusader", 3),
           (RE, "Conviction", 5), (RE, "Seal of Command", 1), (RE, "Pursuit of Justice", 2),
           (RE, "Eye for an Eye", 2))
_MM_20 = ((MM, "Efficiency", 5), (MM, "Lethal Shots", 5), (MM, "Aimed Shot", 1), (MM, "Improved Arcane Shot", 4),
          (MM, "Mortal Shots", 5))
_BM_20 = ((BM, "Improved Aspect of the Hawk", 5), (BM, "Endurance Training", 5), (BM, "Unleashed Fury", 5),
          (BM, "Ferocity", 5))
_COMBAT_20 = ((CO, "Improved Sinister Strike", 2), (CO, "Lightning Reflexes", 3), (CO, "Precision", 5),
              (CO, "Deflection", 5), (CO, "Dual Wield Specialization", 5))
_RESTO_SHAMAN_20 = ((RS, "Tidal Focus", 5), (RS, "Totemic Focus", 5), (RS, "Nature's Guidance", 3),
                    (RS, "Healing Grace", 2), (RS, "Tidal Mastery", 5))
_AFF_20 = ((AF, "Improved Corruption", 5), (AF, "Improved Life Tap", 2), (AF, "Improved Drain Life", 3),
           (AF, "Fel Concentration", 5), (AF, "Nightfall", 2), (AF, "Grim Reach", 2), (AF, "Amplify Curse", 1))

BUILDS = {
    "WARRIOR": [
        _build("arms", "Arms", True,
               (A, "Improved Heroic Strike", 3), (A, "Improved Rend", 2), (A, "Tactical Mastery", 5),
               (A, "Improved Rend", 1), (A, "Improved Charge", 2), (A, "Deep Wounds", 3), (A, "Anger Management", 1),
               (A, "Improved Overpower", 2), (A, "Two-Handed Weapon Specialization", 5), (A, "Impale", 2),
               (A, "Sweeping Strikes", 1), (A, "Improved Hamstring", 3), (A, "Mortal Strike", 1), *_FURY_20),
        _build("fury", "Fury", False,
               (F, "Cruelty", 5), (F, "Unbridled Wrath", 5), (F, "Improved Battle Shout", 5), (F, "Enrage", 5),
               (F, "Death Wish", 1), (F, "Dual Wield Specialization", 4), (F, "Flurry", 5), (F, "Bloodthirst", 1),
               (F, "Dual Wield Specialization", 1), (F, "Improved Berserker Rage", 2),
               (A, "Improved Heroic Strike", 3), (A, "Improved Rend", 3), (A, "Tactical Mastery", 5),
               (A, "Anger Management", 1), (A, "Deep Wounds", 3), (A, "Impale", 2)),
        _build("protection", "Protection", False,
               (P, "Shield Specialization", 5), (P, "Toughness", 5), (P, "Improved Bloodrage", 2),
               (P, "Last Stand", 1), (P, "Improved Revenge", 3), (P, "Defiance", 5), (P, "Improved Sunder Armor", 3),
               (P, "Concussion Blow", 1), (P, "Improved Shield Block", 3), (P, "One-Handed Weapon Specialization", 2),
               (P, "Shield Slam", 1), *_ARMS_20),
    ],
    "PALADIN": [
        _build("retribution", "Retribution", True,
               (RE, "Benediction", 5), (RE, "Improved Judgement", 2), (RE, "Improved Seal of the Crusader", 3),
               (RE, "Seal of Command", 1), (RE, "Conviction", 5), (RE, "Vindication", 3),
               (RE, "Pursuit of Justice", 2), (RE, "Two-Handed Weapon Specialization", 3), (RE, "Sanctity Aura", 1),
               (RE, "Vengeance", 5), (RE, "Repentance", 1),
               (HO, "Divine Strength", 5), (HO, "Improved Seal of Righteousness", 5), (HO, "Consecration", 1),
               (HO, "Divine Intellect", 5), (HO, "Healing Light", 3), (HO, "Unyielding Faith", 1)),
        _build("protection", "Protection", False,
               (PR, "Redoubt", 5), (PR, "Precision", 3), (PR, "Toughness", 2), (PR, "Blessing of Kings", 1),
               (PR, "Improved Righteous Fury", 3), (PR, "Shield Specialization", 3),
               (PR, "Improved Hammer of Justice", 3), (PR, "Blessing of Sanctuary", 1), (PR, "Reckoning", 5),
               (PR, "One-Handed Weapon Specialization", 4), (PR, "Holy Shield", 1), *_RET_20),
        _build("holy", "Holy", False,
               (HO, "Divine Strength", 5), (HO, "Divine Intellect", 5), (HO, "Consecration", 1),
               (HO, "Spiritual Focus", 5), (HO, "Healing Light", 3), (HO, "Illumination", 5),
               (HO, "Divine Favor", 1), (HO, "Holy Power", 5), (HO, "Holy Shock", 1), *_RET_20),
    ],
    "HUNTER": [
        _build("beast_mastery", "Beast Mastery", True,
               (BM, "Improved Aspect of the Hawk", 5), (BM, "Endurance Training", 5), (BM, "Unleashed Fury", 5),
               (BM, "Ferocity", 5), (BM, "Intimidation", 1), (BM, "Bestial Discipline", 2), (BM, "Spirit Bond", 2),
               (BM, "Frenzy", 5), (BM, "Bestial Wrath", 1), *_MM_20),
        _build("marksmanship", "Marksmanship", False,
               (MM, "Efficiency", 5), (MM, "Lethal Shots", 5), (MM, "Aimed Shot", 1), (MM, "Hawk Eye", 3),
               (MM, "Improved Arcane Shot", 1), (MM, "Mortal Shots", 5), (MM, "Barrage", 3), (MM, "Scatter Shot", 1),
               (MM, "Improved Arcane Shot", 1), (MM, "Ranged Weapon Specialization", 5), (MM, "Trueshot Aura", 1),
               *_BM_20),
        _build("survival", "Survival", False,
               (SV, "Monster Slaying", 3), (SV, "Humanoid Slaying", 3), (SV, "Savage Strikes", 2),
               (SV, "Entrapment", 2), (SV, "Deterrence", 1), (SV, "Survivalist", 5), (SV, "Surefooted", 3),
               (SV, "Trap Mastery", 1), (SV, "Killer Instinct", 3), (SV, "Counterattack", 1),
               (SV, "Clever Traps", 1), (SV, "Lightning Reflexes", 5), (SV, "Wyvern Sting", 1), *_MM_20),
    ],
    "ROGUE": [
        _build("combat", "Combat", True,
               (CO, "Improved Sinister Strike", 2), (CO, "Lightning Reflexes", 3), (CO, "Precision", 5),
               (CO, "Endurance", 2), (CO, "Deflection", 3), (CO, "Dual Wield Specialization", 5),
               (CO, "Blade Flurry", 1), (CO, "Sword Specialization", 5), (CO, "Weapon Expertise", 2),
               (CO, "Aggression", 2), (CO, "Adrenaline Rush", 1),
               (AS, "Improved Eviscerate", 3), (AS, "Malice", 5), (AS, "Ruthlessness", 3), (AS, "Murder", 2),
               (AS, "Relentless Strikes", 1), (AS, "Lethality", 5), (AS, "Improved Slice and Dice", 1)),
        _build("assassination", "Assassination", False,
               (AS, "Malice", 5), (AS, "Improved Eviscerate", 3), (AS, "Remorseless Attacks", 2),
               (AS, "Ruthlessness", 3), (AS, "Murder", 2), (AS, "Relentless Strikes", 1), (AS, "Lethality", 5),
               (AS, "Cold Blood", 1), (AS, "Vile Poisons", 3), (AS, "Seal Fate", 5), (AS, "Vigor", 1),
               *_COMBAT_20),
        _build("subtlety", "Subtlety", False,
               (SU, "Opportunity", 5), (SU, "Camouflage", 5), (SU, "Ghostly Strike", 1), (SU, "Initiative", 3),
               (SU, "Improved Ambush", 1), (SU, "Serrated Blades", 3), (SU, "Setup", 2), (SU, "Hemorrhage", 1),
               (SU, "Preparation", 1), (SU, "Heightened Senses", 2), (SU, "Dirty Deeds", 1), (SU, "Deadliness", 5),
               (SU, "Premeditation", 1), *_COMBAT_20),
    ],
    "PRIEST": [
        _build("shadow", "Shadow", True,
               (SH, "Spirit Tap", 5), (DI, "Wand Specialization", 5), (SH, "Improved Shadow Word: Pain", 2),
               (SH, "Shadow Focus", 3), (SH, "Mind Flay", 1), (SH, "Improved Mind Blast", 5),
               (SH, "Shadow Reach", 3), (SH, "Shadow Focus", 1), (SH, "Vampiric Embrace", 1),
               (SH, "Improved Vampiric Embrace", 2), (SH, "Shadow Focus", 1), (SH, "Improved Fade", 1),
               (SH, "Darkness", 5), (SH, "Shadowform", 1),
               (DI, "Improved Power Word: Fortitude", 2), (DI, "Improved Power Word: Shield", 3),
               (DI, "Inner Focus", 1), (DI, "Meditation", 3), (DI, "Martyrdom", 1), (DI, "Mental Agility", 5)),
        _build("holy", "Holy", False,
               (HL, "Holy Specialization", 5), (DI, "Wand Specialization", 5), (HL, "Divine Fury", 5),
               (HL, "Holy Nova", 1), (HL, "Inspiration", 3), (HL, "Improved Renew", 1), (HL, "Searing Light", 2),
               (HL, "Improved Healing", 3), (HL, "Spirit of Redemption", 1), (HL, "Spiritual Guidance", 4),
               (HL, "Spiritual Healing", 5), (HL, "Lightwell", 1),
               (DI, "Improved Power Word: Fortitude", 2), (DI, "Improved Power Word: Shield", 3),
               (DI, "Inner Focus", 1), (DI, "Meditation", 3), (DI, "Martyrdom", 1), (DI, "Mental Agility", 5)),
        _build("discipline", "Discipline", False,
               (SH, "Spirit Tap", 5), (DI, "Wand Specialization", 5), (DI, "Improved Power Word: Shield", 3),
               (DI, "Improved Power Word: Fortitude", 2), (DI, "Meditation", 3), (DI, "Inner Focus", 1),
               (DI, "Martyrdom", 1), (DI, "Mental Agility", 5), (DI, "Mental Strength", 5),
               (DI, "Divine Spirit", 1), (DI, "Force of Will", 4), (DI, "Power Infusion", 1),
               (SH, "Improved Shadow Word: Pain", 2), (SH, "Shadow Focus", 3), (SH, "Mind Flay", 1),
               (SH, "Improved Mind Blast", 5), (SH, "Shadow Reach", 3), (SH, "Improved Fade", 1)),
    ],
    "SHAMAN": [
        _build("enhancement", "Enhancement", True,
               (EN, "Ancestral Knowledge", 5), (EN, "Thundering Strikes", 5), (EN, "Two-Handed Axes and Maces", 1),
               (EN, "Improved Ghost Wolf", 2), (EN, "Enhancing Totems", 2), (EN, "Flurry", 5), (EN, "Parry", 1),
               (EN, "Elemental Weapons", 3), (EN, "Improved Weapon Totems", 1), (EN, "Weapon Mastery", 5),
               (EN, "Stormstrike", 1), *_RESTO_SHAMAN_20),
        _build("elemental", "Elemental", False,
               (EL, "Convection", 5), (EL, "Concussion", 5), (EL, "Call of Thunder", 5), (EL, "Elemental Focus", 1),
               (EL, "Call of Flame", 3), (EL, "Reverberation", 1), (EL, "Elemental Fury", 1), (EL, "Storm Reach", 2),
               (EL, "Reverberation", 2), (EL, "Lightning Mastery", 5), (EL, "Elemental Mastery", 1),
               *_RESTO_SHAMAN_20),
        _build("restoration", "Restoration", False,
               (RS, "Tidal Focus", 5), (RS, "Totemic Focus", 5), (RS, "Nature's Guidance", 3),
               (RS, "Totemic Mastery", 1), (RS, "Healing Grace", 1), (RS, "Tidal Mastery", 5),
               (RS, "Nature's Swiftness", 1), (RS, "Restorative Totems", 5), (RS, "Purification", 4),
               (RS, "Mana Tide Totem", 1),
               (EN, "Ancestral Knowledge", 5), (EN, "Thundering Strikes", 5), (EN, "Two-Handed Axes and Maces", 1),
               (EN, "Anticipation", 4), (EN, "Flurry", 5)),
    ],
    "MAGE": [
        _build("frost", "Frost", True,
               (FR, "Improved Frostbolt", 5), (FR, "Ice Shards", 5), (FR, "Piercing Ice", 3), (FR, "Cold Snap", 1),
               (FR, "Improved Blizzard", 3), (FR, "Frost Channeling", 3), (FR, "Ice Block", 1),
               (FR, "Improved Cone of Cold", 3), (FR, "Improved Frost Nova", 2), (FR, "Frostbite", 3),
               (FR, "Elemental Precision", 1), (FR, "Ice Barrier", 1),
               (AR, "Arcane Focus", 5), (AR, "Arcane Concentration", 5), (AR, "Improved Arcane Explosion", 3),
               (AR, "Arcane Subtlety", 2), (AR, "Arcane Meditation", 3), (FR, "Shatter", 2)),
        _build("fire", "Fire", False,
               (FI, "Improved Fireball", 5), (FI, "Ignite", 5), (FI, "Pyroblast", 1), (FI, "Improved Fire Blast", 3),
               (FI, "Incinerate", 1), (FI, "Master of Elements", 3), (FI, "Improved Scorch", 2),
               (FI, "Critical Mass", 3), (FI, "Blast Wave", 1), (FI, "Impact", 1), (FI, "Fire Power", 5),
               (FI, "Combustion", 1),
               (FR, "Elemental Precision", 3), (FR, "Improved Frostbolt", 2), (FR, "Improved Frost Nova", 2),
               (FR, "Permafrost", 3), (FR, "Piercing Ice", 3), (FR, "Cold Snap", 1), (FR, "Improved Blizzard", 1),
               (FR, "Frost Channeling", 3), (FR, "Shatter", 2)),
        _build("arcane", "Arcane", False,
               (AR, "Arcane Subtlety", 2), (AR, "Arcane Focus", 3), (AR, "Arcane Concentration", 5),
               (AR, "Improved Arcane Explosion", 3), (AR, "Arcane Resilience", 1), (AR, "Magic Attunement", 1),
               (AR, "Arcane Meditation", 3), (AR, "Improved Mana Shield", 2), (AR, "Presence of Mind", 1),
               (AR, "Arcane Mind", 4), (AR, "Arcane Instability", 3), (AR, "Arcane Mind", 1),
               (AR, "Improved Arcane Missiles", 1), (AR, "Arcane Power", 1),
               (FR, "Improved Frostbolt", 5), (FR, "Ice Shards", 5), (FR, "Piercing Ice", 3),
               (FR, "Improved Blizzard", 2), (FR, "Frost Channeling", 3), (FR, "Improved Frost Nova", 2)),
    ],
    "WARLOCK": [
        _build("affliction", "Affliction", True,
               (AF, "Improved Corruption", 5), (AF, "Improved Life Tap", 2), (AF, "Improved Drain Life", 3),
               (AF, "Fel Concentration", 5), (AF, "Nightfall", 2), (AF, "Grim Reach", 2), (AF, "Amplify Curse", 1),
               (AF, "Siphon Life", 1), (AF, "Improved Curse of Agony", 3), (AF, "Curse of Exhaustion", 1),
               (AF, "Shadow Mastery", 5), (AF, "Dark Pact", 1),
               (DE, "Demonic Embrace", 5), (DE, "Improved Voidwalker", 3), (DE, "Improved Health Funnel", 2),
               (DE, "Fel Domination", 1), (DE, "Fel Stamina", 5), (DE, "Unholy Power", 4)),
        _build("demonology", "Demonology", False,
               (DE, "Demonic Embrace", 5), (DE, "Improved Voidwalker", 3), (DE, "Improved Health Funnel", 2),
               (DE, "Fel Domination", 1), (DE, "Fel Stamina", 5), (DE, "Unholy Power", 5),
               (DE, "Master Summoner", 2), (DE, "Demonic Sacrifice", 1), (DE, "Improved Succubus", 1),
               (DE, "Master Demonologist", 5), (DE, "Soul Link", 1), *_AFF_20),
        _build("destruction", "Destruction", False,
               (DS, "Improved Shadow Bolt", 5), (DS, "Bane", 5), (DS, "Devastation", 5), (DS, "Shadowburn", 1),
               (DS, "Destructive Reach", 2), (DS, "Intensity", 2), (DS, "Ruin", 1), (DS, "Improved Immolate", 5),
               (DS, "Emberstorm", 4), (DS, "Conflagrate", 1), *_AFF_20),
    ],
    "DRUID": [
        _build("feral", "Feral", True,
               (FE, "Ferocity", 5), (FE, "Thick Hide", 5), (FE, "Feline Swiftness", 2), (FE, "Sharpened Claws", 3),
               (FE, "Predatory Strikes", 3), (FE, "Blood Frenzy", 2), (FE, "Primal Fury", 2), (FE, "Savage Fury", 2),
               (FE, "Faerie Fire (Feral)", 1), (FE, "Heart of the Wild", 5), (FE, "Leader of the Pack", 1),
               (RD, "Furor", 5), (RD, "Improved Mark of the Wild", 5), (RD, "Improved Enrage", 2), (RD, "Reflection", 3),
               (FE, "Feral Instinct", 5)),
        _build("balance", "Balance", False,
               (BA, "Improved Wrath", 5), (BA, "Nature's Grasp", 1), (BA, "Improved Moonfire", 5),
               (BA, "Nature's Reach", 2), (BA, "Improved Nature's Grasp", 2), (BA, "Improved Starfire", 5),
               (BA, "Nature's Grace", 1), (BA, "Vengeance", 5), (BA, "Moonfury", 4), (BA, "Moonkin Form", 1),
               (RD, "Furor", 5), (RD, "Improved Healing Touch", 5), (RD, "Insect Swarm", 1), (RD, "Reflection", 3),
               (RD, "Subtlety", 1), (RD, "Improved Rejuvenation", 3), (RD, "Nature's Focus", 2)),
        _build("restoration", "Restoration", False,
               (RD, "Furor", 5), (RD, "Improved Healing Touch", 5), (RD, "Insect Swarm", 1), (RD, "Reflection", 3),
               (RD, "Nature's Focus", 1), (RD, "Improved Rejuvenation", 3), (RD, "Tranquil Spirit", 5),
               (RD, "Nature's Swiftness", 1), (RD, "Gift of Nature", 1), (RD, "Improved Regrowth", 5),
               (RD, "Swiftmend", 1),
               (BA, "Improved Wrath", 5), (BA, "Improved Moonfire", 5), (BA, "Nature's Reach", 2),
               (BA, "Natural Shapeshifter", 3), (BA, "Improved Starfire", 5)),
    ],
}

# What each spec is for, shown where you pick it (the dashboard's Your build
# card and the spec picker): its role ("tank", "healer", "damage"; "tank/damage"
# for one that does both) and one plain line about how it plays. Kept to what
# the spec's own talents do, never numbers.
SPEC_INFO = {
    "WARRIOR": {
        "arms": ("damage", "Big two-handed hits, Deep Wounds and Mortal Strike. The easy way to level."),
        "fury": ("damage", "Two weapons, Flurry and Bloodthirst. Fast hits that grow with your gear."),
        "protection": ("tank", "Shield, Defiance and Shield Slam to hold enemies on you in dungeons."),
    },
    "PALADIN": {
        "retribution": ("damage", "A two-handed weapon, Seal of Command and Repentance. Steady and safe to level."),
        "protection": ("tank", "Blessing of Sanctuary and Holy Shield to hold groups of enemies."),
        "holy": ("healer", "Stronger heals, Illumination and Holy Shock. Slower alone, wanted in groups."),
    },
    "HUNTER": {
        "beast_mastery": ("damage", "A stronger pet does much of the fighting, with Bestial Wrath. The easy way to level."),
        "marksmanship": ("damage", "Aimed Shot, Barrage and Trueshot Aura: more damage from your bow or gun."),
        "survival": ("damage", "Traps, Deterrence, Counterattack and Wyvern Sting: hard to pin down up close."),
    },
    "ROGUE": {
        "combat": ("damage", "Swords, Blade Flurry and Adrenaline Rush. Steady hits; the easy way to level."),
        "assassination": ("damage", "Bigger finishers, Cold Blood and Seal Fate for more combo points."),
        "subtlety": ("damage", "Stealth, Ghostly Strike, Hemorrhage and Preparation: openers and tricks."),
    },
    "PRIEST": {
        "shadow": ("damage", "Shadow Word: Pain, Mind Flay and Shadowform. The way to level a priest."),
        "holy": ("healer", "Stronger heals, Holy Nova and Spirit of Redemption for groups."),
        "discipline": ("healer", "Stronger shields and Power Word: Fortitude, Divine Spirit and Power Infusion."),
    },
    "SHAMAN": {
        "enhancement": ("damage", "A two-handed weapon, Flurry and Stormstrike. The easy way to level."),
        "elemental": ("damage", "Lightning and fire from range, with Elemental Mastery."),
        "restoration": ("healer", "Stronger heals and totems, Nature's Swiftness and Mana Tide Totem."),
    },
    "MAGE": {
        "frost": ("damage", "Slows and freezes keep enemies off you, with Ice Barrier. The safest way to level."),
        "fire": ("damage", "Pyroblast, Ignite, Blast Wave and Combustion: big fire spells."),
        "arcane": ("damage", "More mana, Presence of Mind and Arcane Power, then frost to slow enemies."),
    },
    "WARLOCK": {
        "affliction": ("damage", "Corruption, curses and Siphon Life wear enemies down while you drain them."),
        "demonology": ("damage", "Stronger demons, Demonic Sacrifice and Soul Link keep you alive."),
        "destruction": ("damage", "Bigger Shadow Bolts and fire: Shadowburn, Ruin and Conflagrate."),
    },
    "DRUID": {
        "feral": ("tank/damage", "Bear and cat forms: tank in dungeons in bear form, or fight in cat form."),
        "balance": ("damage", "Wrath, Moonfire and Starfire from range, then Moonkin Form."),
        "restoration": ("healer", "Stronger heals, Nature's Swiftness and Swiftmend for groups."),
    },
}

for _cls, _builds in BUILDS.items():
    for _b in _builds:
        _role, _desc = SPEC_INFO[_cls][_b["id"]]
        # After name and default, before the long picks list.
        _picks_list = _b.pop("picks")
        _b["role"], _b["desc"], _b["picks"] = _role, _desc, _picks_list

POINTS = 51          # one per level, 10 to 60
FIRST_LEVEL = 10


def validate(cls, build):
    """Problems with a build (empty when it fits the class's trees), walking the picks in order."""
    trees = TREES.get(cls)
    if not trees:
        return [f"{cls}: no talent trees"]
    problems = []
    picks = build.get("picks") or []
    if len(picks) != POINTS:
        problems.append(f"{len(picks)} picks; a build needs {POINTS} (levels {FIRST_LEVEL}-{FIRST_LEVEL + POINTS - 1})")
    info = {(tree, t[0]): t for tree, talents in trees.items() for t in talents}
    spent, rank = {}, {}
    for n, pick in enumerate(picks):
        level = FIRST_LEVEL + n
        tree, _, talent = pick.partition(": ")
        if (tree, talent) not in info:
            problems.append(f"level {level}: {pick!r} isn't a {cls} talent")
            continue
        _, tier, max_rank, requires = info[(tree, talent)]
        have = rank.get(pick, 0)
        if have >= max_rank:
            problems.append(f"level {level}: {pick} past its max rank {max_rank}")
        if spent.get(tree, 0) < 5 * (tier - 1):
            problems.append(f"level {level}: {pick} is tier {tier}, needs {5 * (tier - 1)} points in {tree}, "
                            f"has {spent.get(tree, 0)}")
        if requires and have == 0:
            need = info[(tree, requires)][2]
            if rank.get(f"{tree}: {requires}", 0) < need:
                problems.append(f"level {level}: {pick} needs {requires} at rank {need} first")
        rank[pick] = have + 1
        spent[tree] = spent.get(tree, 0) + 1
    return problems


def main():
    bad = 0
    for cls in CLASS_ORDER:
        for b in BUILDS[cls]:
            p = validate(cls, b)
            split = {}
            for pick in b["picks"]:
                t = pick.split(": ")[0]
                split[t] = split.get(t, 0) + 1
            print(f"{cls:8} {b['id']:14} {'default ' if b['default'] else '        '}"
                  + "/".join(str(split.get(t, 0)) for t in TREES[cls]) + ("" if not p else "  PROBLEMS"))
            for x in p:
                print("    " + x)
            bad += bool(p)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
