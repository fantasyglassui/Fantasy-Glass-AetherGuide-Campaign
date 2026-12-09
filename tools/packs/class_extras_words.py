"""Our own words for the class extras in the Dungeons and classes pack (tools/packs/class_extras.py).

Facts players act on (quest IDs, NPC and beast positions, which weapon master
teaches what, which beast teaches which pet ability) come from QuestieDB and
AllTheThings in the generator. What's here is advice: when to use an escape,
how to grind as each class, how to raise a weapon skill. Spell IDs are rank 1
of each ability (the engine asks the game whether you know it and whether it's
ready; a spell the game doesn't know is skipped, never guessed at).
"""

# Hardcore escapes, per class: (level, spell ID of rank 1, name, when to use it).
# The order is the order to reach for them in a bad pull (best first).
ESCAPES = {
    "WARRIOR": [
        (22, 5246, "Intimidating Shout", "Fear everything around you, then walk away from the pull or bandage."),
        (20, 20230, "Retaliation", "Many monsters hitting you: they take damage back for every swing. Buys time to finish one."),
        (28, 871, "Shield Wall", "Needs a shield. Halves the damage you take: run back the way you came while it lasts."),
        (8, 1715, "Hamstring", "Slows one chaser so you can outrun it. Use it on a runner before you turn to leave."),
    ],
    "PALADIN": [
        (34, 642, "Divine Shield", "No damage at all for a few seconds: run, or heal yourself to full inside it."),
        (6, 498, "Divine Protection", "The early version of the shield: use it, then run or heal."),
        (10, 633, "Lay on Hands", "Your full heal, once in a long while. Keep it for the moment you'd otherwise die."),
        (8, 853, "Hammer of Justice", "Stuns one monster: stop a runner or a caster's heal, or buy time for a heal."),
        (10, 1022, "Blessing of Protection", "Protects you from physical hits. You can't attack while it lasts; use it to run."),
    ],
    "HUNTER": [
        (30, 5384, "Feign Death", "Drops every monster off you. Then walk away; your pet can be dismissed first."),
        (20, 1499, "Freezing Trap", "Trap one monster before the pull, or drop it and step back over it."),
        (14, 1513, "Scare Beast", "Fears one beast for a while: take the others one at a time."),
        (12, 2974, "Wing Clip", "Slows a monster in melee range so you can get back to shooting range or run."),
        (8, 5116, "Concussive Shot", "Slows a chaser: run while it's slowed."),
        (20, 5118, "Aspect of the Cheetah", "Run faster, but you're dazed if hit: only once you're clear of the monsters."),
    ],
    "ROGUE": [
        (22, 1856, "Vanish", "Drops you out of combat. Walk away in stealth; don't attack again nearby."),
        (8, 5277, "Evasion", "Dodge most melee hits: kill the one in front of you or start running."),
        (10, 2983, "Sprint", "Run much faster. Sprint as soon as you decide to leave, not when you're nearly dead."),
        (34, 2094, "Blind", "Takes one monster out for a while: finish the other, or run."),
        (6, 1776, "Gouge", "Short stop on one monster: enough to bandage or put distance between you."),
        (30, 408, "Kidney Shot", "Stun one monster with your combo points."),
    ],
    "PRIEST": [
        (14, 8122, "Psychic Scream", "Fears everything close to you. Then run, or heal and shield while they're away."),
        (6, 17, "Power Word: Shield", "Absorbs damage. Shield, then run; heals cast behind a shield don't get pushed back."),
        (8, 586, "Fade", "Lowers how much monsters want you. In a group it moves them to someone else."),
    ],
    "SHAMAN": [
        (20, 2645, "Ghost Wolf", "Run faster. Cast it out of reach (it takes a moment), after Frost Shock or Earthbind."),
        (6, 2484, "Earthbind Totem", "Drop it and walk away: everything near it is slowed."),
        (20, 8056, "Frost Shock", "Slows one chaser right away."),
        (8, 5730, "Stoneclaw Totem", "Monsters hit the totem for a few seconds: time to heal or leave."),
    ],
    "MAGE": [
        (10, 122, "Frost Nova", "Roots everything near you. Walk out of reach and Blink, or pick them off."),
        (20, 1953, "Blink", "Teleports you forward and frees you from roots and stuns."),
        (30, 11958, "Ice Block", "Talent (Frost). Nothing can touch you for a while; heal up from food after."),
        (8, 118, "Polymorph", "Turns one monster into a sheep: take the others one at a time."),
        (26, 120, "Cone of Cold", "Slows everything in front of you."),
        (20, 1463, "Mana Shield", "Your mana takes the damage: a last few seconds while you get away."),
    ],
    "WARLOCK": [
        (42, 6789, "Death Coil", "Horrifies one monster and heals you. Instant."),
        (40, 5484, "Howl of Terror", "Fears everything close to you."),
        (8, 5782, "Fear", "Sends one monster running: take the others, or leave."),
    ],
    "DRUID": [
        (8, 339, "Entangling Roots", "Roots one monster outdoors: walk out of reach and heal or leave."),
        (30, 783, "Travel Form", "Run much faster outdoors. Shift out of reach (after Roots)."),
        (26, 1850, "Dash", "Cat Form only: run very fast for a few seconds."),
        (18, 2637, "Hibernate", "Puts one beast or dragonkin to sleep."),
        (10, 5487, "Bear Form", "More health and armor: survive the pull while you finish it or back off."),
    ],
}

# Racial abilities that get you out: (race, level, spell ID, name, when).
RACIAL_ESCAPES = [
    ("Tauren", 1, 20549, "War Stomp", "Stuns everything next to you for a moment: start running or casting."),
    ("Gnome", 1, 20589, "Escape Artist", "Breaks roots and slows: run."),
    ("Scourge", 1, 7744, "Will of the Forsaken", "Breaks fear and charm."),
    ("Dwarf", 1, 20594, "Stoneform", "Removes poisons and bleeds and adds armor for a while."),
]

# Potions anyone can use: (item name, when). Item IDs come from the data by name.
ESCAPE_ITEMS = [
    ("Swiftness Potion", "Run faster for a short while."),
    ("Free Action Potion", "Can't be stunned or slowed for a while: drink it before a risky pull."),
    ("Limited Invulnerability Potion", "Physical hits can't touch you for a few seconds."),
]

ESCAPE_INTRO = ("Escapes for a bad pull. Decide to leave early: at half health with two monsters on you, "
                "not at a tenth. Run back the way you came (that ground is clear), never into new monsters. "
                "Type /ag escape on and AetherGuide names your escapes that are ready when your health drops low.")

# How each class grinds between quests. "aoe": pulls packs (spots with monsters
# close together); "pull": one at a time (spots with plenty of monsters, spread out).
GRIND = {
    "WARRIOR": ("pull", 0, "Pull one at a time and keep rage up; eat between pulls. Bandages (First Aid) save a lot of time."),
    "PALADIN": ("pull", 0, "One at a time with a seal and judgement; heal between pulls instead of eating where you can."),
    "HUNTER": ("pull", 1, "Your pet holds the monster while you shoot: monsters a level over you are fine. Keep your pet fed."),
    "ROGUE": ("pull", 0, "Open from stealth on one monster at a time; Pick Pocket humanoids for extra money."),
    "PRIEST": ("pull", 0, "Shield, then damage over time and wand. Wands make leveling much faster."),
    "SHAMAN": ("pull", 0, "One at a time with a weapon buff and shocks; drop a totem only when it helps that pull."),
    "MAGE": ("aoe", -1, "From level 22 (Blizzard): gather a pack, Frost Nova, step out, Blizzard, then Frost Nova or Cone of Cold "
                        "again. Monsters a level or two under you give the safest pulls. Before 22: Frostbolt them one at a time."),
    "WARLOCK": ("pull", 1, "Damage over time on two or three monsters while your pet tanks; Life Tap and Drain Life keep you going."),
    "DRUID": ("pull", 0, "Cat Form for damage, Bear Form when a second monster joins; heal between pulls."),
}

WEAPON_RAISE = ("Raise a new weapon skill: wear it and fight monsters a level or two under you, so you hit often "
                "and stay safe. Your skill can go up to five times your level. A new skill starts at 1, so keep "
                "your old weapon in your bags until the new one catches up.")

SERVICES = {
    "MAGE": ("Portals and food", "Mage: sell portals and water. Portals need a Rune of Portals each; say where you're "
             "going in the trade channel and wait near the bank. Charge at least what your runes cost."),
    "WARLOCK": ("Summons", "Warlock: Ritual of Summoning needs two helpers clicking the portal and a Soul Shard. "
                "Groups looking for a summon to a dungeon ask in the trade channel; meet them near the bank."),
    "ROGUE": ("Lockpicking", "Rogue: open lockboxes for others (Pick Lock). Your skill must be at least the box's; "
              "players with boxes look for you near the bank. Ask to be put in the trade window's 'will not be traded' slot."),
}
