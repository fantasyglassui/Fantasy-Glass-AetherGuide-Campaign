"""Our own raid and world boss notes for the Endgame pack (4.0).

For each raid (keyed by its QuestieDB area ID): the AllTheThings file its boss
loot comes from, the bosses in the usual order and, for each, where it is and
how to fight it by role. Tactics are the well-known classic fights in our own
words. Nothing here is a position, a drop rate or a timer: positions come from
QuestieDB (or AllTheThings where QuestieDB has none), loot from AllTheThings.

A boss is (name, npc ID, where, tactics, ATT headers). `tactics` has an "all"
line and optional "tank", "healer" and "damage" lines; the engine shows the
line for the role you set with /ag endgame role. `headers` are the names or
header tokens of the AllTheThings blocks that hold the boss's loot (by default
the boss's own name).
"""


def boss(name, npc, where, all_, tank=None, healer=None, damage=None, headers=None):
    t = {"all": all_}
    for k, v in (("tank", tank), ("healer", healer), ("damage", damage)):
        if v:
            t[k] = v
    return {"name": name, "npcId": npc, "where": where, "tactics": t, "headers": headers or [name]}


RAIDS = {
    2159: dict(  # Onyxia's Lair
        att="1.0 - onyxia's lair.lua", size=40,
        bosses=[
            boss("Onyxia", 10184, "at the end of the lair",
                 "Three phases. On the ground, then in the air from 65% health (whelps pour out of the side caves), "
                 "then back down at 40% with fear and lava eruptions.",
                 tank="Hold her sideways to the raid so her breath and tail miss everyone; when she lands, pick her "
                      "up fast. A Fear Ward or Berserker Rage keeps you in place in the last phase.",
                 healer="Stay out of the front and back. In the air phase, watch for Deep Breath and keep the tank "
                        "who picks up whelps alive.",
                 damage="Never stand in front of or behind her. In the air phase, move out of the line of her deep "
                        "breath and kill whelps near you; stop damage when she's about to land so the tank gets her."),
        ],
        tips=[("all", "Bring fire resistance and an Onyxia Scale Cloak if you have one: her breath is fire."),
              ("all", "You need the Drakefire Amulet (Alliance) or the Horde attunement to enter: see the Onyxia's Lair attunement guide."),
              ("all", "One raid member can loot the Head of Onyxia: see the Onyxia and Nefarian heads guide.")]),
    2717: dict(  # Molten Core
        att="1.0 - molten core.lua", size=40,
        bosses=[
            boss("Lucifron", 12118, "in the first big cave, with two Flamewaker Protectors",
                 "Dispel Lucifron's Curse and Impending Doom quickly. His guards mind-control players: kill them first.",
                 tank="Tank the guards apart from Lucifron so his shadow shock hits only you.",
                 healer="Decurse (mages and druids) and dispel magic (priests, paladins) as soon as they land.",
                 damage="Kill the two Flamewaker Protectors first, then Lucifron."),
            boss("Magmadar", 11982, "in the cave past Lucifron, guarded by core hound packs",
                 "He fears the raid and spreads lava bombs on the ground. Hunters' Tranquilizing Shot removes his frenzy.",
                 tank="Use a Fear Ward, Berserker Rage or stance dance for his fear; keep him facing away.",
                 healer="Move out of lava bombs; the fear sends people running, so watch for players taking fire damage.",
                 damage="Hunters, take turns with Tranquilizing Shot. Step out of lava bombs."),
            boss("Gehennas", 12259, "past Magmadar, with two Flamewaker guards",
                 "Like Lucifron: decurse Gehennas' Curse (it cuts the healing you take) and move out of Rain of Fire.",
                 healer="Decurse fast: his curse cuts the healing the raid takes.",
                 damage="Kill the two guards first, then Gehennas. Move out of Rain of Fire."),
            boss("Garr", 12057, "in the corner past Gehennas, with eight Firesworn adds",
                 "Garr's eight Firesworn explode when they die. Banish or tank them, then kill them one at a time away "
                 "from the melee.",
                 tank="Several tanks: one on Garr, the rest each on a Firesworn, spread out.",
                 healer="Spread the healing: each add tank takes steady fire damage.",
                 damage="Warlocks banish adds. Kill Garr or the adds in the order the leader calls; melee step back "
                        "when an add is about to die."),
            boss("Shazzrah", 12264, "on the path past Garr",
                 "He teleports to a random player and blinks around, casting arcane explosions. Decurse the raid "
                 "and dispel his Deaden Magic shield.",
                 tank="When he blinks, run to him fast: he resets threat.",
                 healer="Decurse his curse; heal whoever he blinks to.",
                 damage="Ranged spread out; melee follow him. Mages and druids decurse."),
            boss("Baron Geddon", 12056, "in the cave past Shazzrah",
                 "Living Bomb: the player with it runs away from the raid before it explodes. Inferno around him and "
                 "Ignite Mana drain mana: dispel it.",
                 healer="Dispel Ignite Mana. Heal the Living Bomb player as they run out.",
                 damage="If you get Living Bomb, run away from everyone at once. Melee run out during Inferno."),
            boss("Golemagg the Incinerator", 11988, "in the lava cave, with his two Core Ragers",
                 "Two tanks hold the Core Ragers away from Golemagg. His Magma Splash stacks on melee, so melee rotate "
                 "if it gets high.",
                 tank="Two tanks on the Core Ragers (they can't be killed while he lives); one tank on Golemagg.",
                 damage="Watch your Magma Splash stacks; step out if the leader asks."),
            boss("Sulfuron Harbinger", 12098, "at the far end past Golemagg, with four Flamewaker Priests",
                 "Kill the four Flamewaker Priests first: they heal and buff. Interrupt their Dark Mending.",
                 tank="One tank each on Sulfuron and the four priests, spread apart.",
                 damage="Interrupt the priests' heals and kill them one by one, then Sulfuron."),
            boss("Majordomo Executus", 12018, "summoned after the eight bosses above and the runes are doused",
                 "Douse the runes with Aqual or Eternal Quintessence after each boss to call him. Kill his eight "
                 "elite guards; their shields reflect magic or melee in turns.",
                 tank="Each guard needs a tank; sheep the healers. Majordomo teleports a tank into the fire pit.",
                 damage="Stop attacking a guard while its reflect shield is up (magic or melee). Kill healers first."),
            boss("Ragnaros", 11502, "in the last chamber; Majordomo summons him",
                 "Wrath of Ragnaros knocks the melee back; he submerges and Sons of Flame come out. Fire resistance "
                 "helps everyone.",
                 tank="Two tanks: when Wrath knocks the first back, the second taunts. Fire resistance gear.",
                 healer="Spread out; Lava Burst splashes groups. Keep the tanks topped up through the knockbacks.",
                 damage="Ranged spread out so Lava Burst hits few. Melee step back before Wrath of Ragnaros if told. "
                        "Kill the Sons of Flame fast when he submerges."),
        ],
        tips=[("all", "You need Attunement to the Core to enter (see the Molten Core attunement guide) and Aqual "
                       "Quintessence to call Majordomo."),
              ("all", "Fire resistance and Greater Fire Protection Potions help a lot, above all on Ragnaros."),
              ("healer", "Many curses here: mages and druids should bind a decurse key."),
              ("tank", "Packs of core hounds must die together or they revive.")]),
    2677: dict(  # Blackwing Lair
        att="blackwing lair.lua", size=40,
        bosses=[
            boss("Razorgore the Untamed", 12435, "in the first room, the egg room",
                 "One player mind-controls Razorgore with the Orb of Domination to destroy every egg while the raid "
                 "holds the waves of adds. Then he's tanked.",
                 tank="Hold the add waves at the doors.",
                 damage="Kill adds first. Don't break eggs yourself: only the mind-controlled Razorgore does."),
            boss("Vaelastrasz the Corrupt", 13020, "in the hall past Razorgore",
                 "He gives the raid unlimited mana and rage but hits very hard. Burning Adrenaline makes a player blow "
                 "up after a few seconds: they run away from the raid.",
                 tank="Several tanks queue up: the main tank will get Burning Adrenaline and die, then the next taunts.",
                 healer="Spam heals on the tank; mana is free.",
                 damage="Watch threat closely. If you get Burning Adrenaline, run away from the raid at once."),
            boss("Broodlord Lashlayer", 12017, "past the suppression room",
                 "He knocks the tank away and Mortal Strikes. Clear the suppression room traps on the way.",
                 tank="Two tanks, since his knock away reduces threat.",
                 damage="Rogues can disarm the suppression devices before the room."),
            boss("Firemaw", 11983, "in the next hall",
                 "Shadow Flame and Wing Buffet. Flame Buffet stacks on everyone in sight: hide behind a pillar to drop "
                 "stacks.",
                 tank="Two tanks swap after Wing Buffet. Bring the Onyxia Scale Cloak for Shadow Flame.",
                 damage="Break line of sight when your Flame Buffet stacks get high."),
            boss("Ebonroc", 14601, "past Firemaw",
                 "Shadow of Ebonroc makes him heal from the tank's hits: a second tank taunts while it's on.",
                 tank="Swap when the first tank gets Shadow of Ebonroc. Onyxia Scale Cloak on.",
                 damage="Keep your threat down after the tank swap."),
            boss("Flamegor", 11981, "past Ebonroc",
                 "He frenzies: hunters use Tranquilizing Shot. Fire Nova hits everyone: fire resistance helps.",
                 tank="Two tanks swap after Wing Buffet.",
                 damage="Hunters take turns with Tranquilizing Shot."),
            boss("Chromaggus", 14020, "behind the gate past the three drakes",
                 "Two random breaths each week. His five brood afflictions stack: cure them, and Hourglass Sand cures "
                 "Bronze.",
                 tank="Hide him behind the gate's corner so the raid can avoid his breaths.",
                 healer="Cure every brood affliction you can; Hourglass Sand for Bronze.",
                 damage="Hide behind the pillars when he breathes. Hunters Tranquilizing Shot his frenzy."),
            boss("Nefarian", 11583, "at the top; talk to Lord Victor Nefarius to begin",
                 "First phase: drakonid adds from both sides. Then Nefarian lands; class calls hit each class in turn "
                 "(warriors stuck in berserker stance, mages polymorph, and so on). At 20% the dead rise.",
                 tank="Onyxia Scale Cloak is a must for his Shadow Flame. Hold him facing away from the raid.",
                 healer="Watch for your class call: it changes what you can do for a few seconds.",
                 damage="Kill drakonids fast in the first phase. Onyxia Scale Cloak on. Learn your class call."),
        ],
        tips=[("all", "You need Blackhand's Command to enter (see the Blackwing Lair attunement guide)."),
              ("all", "Everyone needs an Onyxia Scale Cloak for Nefarian and the drakes' Shadow Flame."),
              ("all", "One raid member can loot the Head of Nefarian: see the Onyxia and Nefarian heads guide.")]),
    1977: dict(  # Zul'Gurub
        att="zul'gurub.lua", size=20,
        bosses=[
            boss("High Priestess Jeklik", 14517, "on the bat platform to the left after the entrance",
                 "Bat phase, then troll phase with heals to interrupt and bat riders dropping fire bombs.",
                 tank="Two tanks: one on Jeklik, one for the bats.",
                 damage="Interrupt her Great Heal every time. Move out of fire."),
            boss("High Priest Venoxis", 14507, "in the snake temple to the right",
                 "Kill his four snakes first. In snake form he leaves poison clouds: move out.",
                 healer="Cure poison and dispel Holy Fire.",
                 damage="Interrupt Holy Wrath and his heal. Spread out; stay out of the poison clouds."),
            boss("High Priestess Mar'li", 14510, "in the spider temple",
                 "Kill the spider adds as they hatch. In spider form she webs the melee and drains health.",
                 damage="Kill the young spiders fast before they grow."),
            boss("Bloodlord Mandokir", 11382, "riding his raptor Ohgan, past the spider temple",
                 "When he watches a player (Threatening Gaze), that player stops everything until it ends. Chained "
                 "spirits revive the dead once.",
                 tank="Two tanks: one for Ohgan the raptor (kill him first), one for Mandokir.",
                 damage="If he gazes at you, stop all actions until it ends."),
            boss("Edge of Madness", 15082, "on the island in the river; one of four, and it changes",
                 "Gri'lek, Hazza'rah, Renataki or Wushoolay: summoned with Gurubashi Mojo Madness (Blacksmithing). "
                 "Only one of them is there each reset.",
                 headers=["Gri'lek", "Hazza'rah", "Renataki", "Wushoolay"]),
            boss("High Priest Thekal", 14509, "in the tiger temple",
                 "His two adds and Thekal must die at nearly the same time, or they revive. Then he comes back as a "
                 "tiger.",
                 tank="Three tanks, one per mob, close together.",
                 damage="Bring them down evenly; kill all three within a few seconds."),
            boss("Gahz'ranka", 15114, "fished up with a Mudskunk Lure at the pool",
                 "Optional. Fished up with the Mudskunk Lure. Frost breath and a slam that knocks you up."),
            boss("High Priestess Arlokk", 14515, "in the panther temple; strike the gong",
                 "She vanishes and panthers attack. Her Mark of Arlokk sends panthers at one player.",
                 tank="Pick up the panthers fast.",
                 damage="Kill panthers near the marked player."),
            boss("Jin'do the Hexxer", 11380, "past the panther temple",
                 "Kill his Brain Wash and Healing totems. Hexed players get shades; the cursed must kill their own "
                 "shade.",
                 healer="Do not dispel Delusions of Jin'do: those players must kill their shade first.",
                 damage="Kill totems at once. If you can see the shades, kill them."),
            boss("Hakkar the Soulflayer", 14834, "at the altar at the end",
                 "Corrupted Blood spreads between players: spread out. Kill the four priests first to take away his "
                 "matching powers.",
                 tank="Two tanks; he mind-controls one now and then.",
                 healer="Watch the Corrupted Blood players.",
                 damage="Spread out. Get Poisonous Blood from the Son of Hakkar adds before Blood Siphon."),
        ],
        tips=[("all", "A 20-player raid. Coins, bijous and the class and profession rewards are in the Zandalar "
                       "Tribe guide."),
              ("healer", "Lots of poison and disease: bring cures.")]),
    3429: dict(  # Ruins of Ahn'Qiraj
        att="ruins of ahn'qiraj.lua", size=20,
        bosses=[
            boss("Kurinnaxx", 15348, "at the start, in the sand",
                 "Mortal Wound stacks on the tank: swap tanks. Sand traps appear under players: move.",
                 tank="Two tanks; swap when Mortal Wound stacks high."),
            boss("General Rajaxx", 15341, "after waves of Qiraji with Lieutenant General Andorov",
                 "Waves of Qiraji come one after another; Andorov helps if you keep him alive.",
                 healer="Keep Andorov alive: he gives the raid a buff and sells items afterwards."),
            boss("Moam", 15340, "in the open sand",
                 "He drains mana and turns to stone to summon mana fiends. Kill him fast or banish the fiends.",
                 damage="Hunters and warlocks drain his mana. Warlocks banish the mana fiends."),
            boss("Buru the Gorger", 15370, "at the lake with eggs",
                 "He follows a player: kite him over eggs and break them next to him to hurt him. Below 20% he "
                 "takes full damage.",
                 damage="If he follows you, lead him past eggs."),
            boss("Ayamiss the Hunter", 15369, "in the air, over the hive",
                 "She flies at first: ranged damage only. At 70% she lands. A player gets paralyzed on the altar: kill "
                 "the larva before it reaches them.",
                 damage="Ranged kill her in the air; everyone kills larvae heading for the altar."),
            boss("Ossirian the Unscarred", 15339, "at the end, among the crystals",
                 "He's almost unkillable until you lead him to a crystal: each one makes him weak to one school for a "
                 "short time.",
                 tank="Lead him from crystal to crystal; his War Stomp throws you around."),
        ],
        tips=[("all", "A 20-player raid. Cenarion Circle reputation comes from these bosses; see the Cenarion "
                       "Circle guide.")]),
    3428: dict(  # Temple of Ahn'Qiraj
        att="temple of ahn'qiraj.lua", size=40,
        bosses=[
            boss("The Prophet Skeram", 15263, "on the stairs at the start",
                 "He mind-controls players and splits into copies at 75%, 50% and 25%: kill the real one.",
                 damage="Sheep or stun mind-controlled players; find the real Skeram."),
            boss("Silithid Royalty", 15511, "the three bugs: Lord Kri, Princess Yauj and Vem",
                 "Three bosses: kill them one at a time. The one left alive last decides the loot.",
                 headers=["SILITHID_ROYALTY_SHARED_DROPS", "Lord Kri", "Princess Yauj", "Vem"]),
            boss("Battleguard Sartura", 15516, "in the arena with her guards",
                 "Whirlwinds: she and her guards spin around. Stun the guards and keep them apart.",
                 tank="Tank the guards apart; stun them while they whirl."),
            boss("Fankriss the Unyielding", 15510, "in the worm tunnels",
                 "He summons worms and Spawns of Fankriss: kill them before they enrage.",
                 tank="Two tanks; Mortal Wound stacks."),
            boss("Viscidus", 15299, "optional, in a side cave",
                 "Freeze him with frost damage, then shatter him with melee. Bring frost and nature resistance."),
            boss("Princess Huhuran", 15509, "past Fankriss",
                 "At 30% she starts hitting everyone hard with Wyvern Sting and Noxious Poison: bring nature "
                 "resistance.",
                 healer="Nature resistance gear for the last 30%; heal through it fast.",
                 damage="Save your big cooldowns for the last 30%."),
            boss("Twin Emperors", 15276, "in the Emperors' hall",
                 "Vek'lor takes melee, Vek'nilash takes spells, so melee fight Vek'nilash and casters fight Vek'lor. "
                 "They teleport and swap.",
                 headers=["Emperor Vek'lor", "Emperor Vek'nilash"]),
            boss("Ouro", 15517, "optional, in the sand pit",
                 "He submerges and comes up under players; Sand Blast hits the front. Move out from in front of him."),
            boss("C'Thun", 15727, "at the end of the temple",
                 "First phase: the eye beam jumps between close players, so spread out in a ring. Then the body: kill "
                 "the tentacles inside the stomach to weaken him.",
                 damage="Keep spread out; kill the tentacles inside when you're eaten."),
        ],
        tips=[("all", "Bring nature resistance (Huhuran, Viscidus) and plenty of consumables."),
              ("all", "Brood of Nozdormu reputation and the class tier tokens come from this raid.")]),
    3456: dict(  # Naxxramas
        att="naxxramas.lua", size=40,
        bosses=[
            boss("Anub'Rekhan", 15956, "Arachnid Quarter",
                 "Locust Swarm: kite him around the room. Kill the crypt guards and scarabs."),
            boss("Grand Widow Faerlina", 15953, "Arachnid Quarter",
                 "Priests mind-control her worshippers and sacrifice them to stop her frenzy."),
            boss("Maexxna", 15952, "Arachnid Quarter",
                 "Web Wrap pulls players to the wall: free them. Web Spray stuns everyone: heal the tank up before it."),
            boss("Noth the Plaguebringer", 15954, "Plague Quarter",
                 "Decurse his curse and kill the skeleton adds when he teleports."),
            boss("Heigan the Unclean", 15936, "Plague Quarter",
                 "The safety dance: move from section to section as eruptions sweep the floor."),
            boss("Loatheb", 16011, "Plague Quarter",
                 "Healing is limited: only a few heals every so often. Spores give crit: take them in turns."),
            boss("Instructor Razuvious", 16061, "Military Quarter",
                 "Priests mind-control his Death Knight Understudies to tank him."),
            boss("Gothik the Harvester", 16060, "Military Quarter",
                 "Two sides: living adds on one side, their ghosts on the other. Split the raid."),
            boss("The Four Horsemen", 16064, "Military Quarter",
                 "Four bosses, each in a corner; marks stack, so tanks rotate between them.",
                 headers=["THE_FOUR_HORSEMEN"]),
            boss("Patchwerk", 16028, "Construct Quarter",
                 "Hateful Strike hits the high-health melee: several tanks share it. Pure healing check."),
            boss("Grobbulus", 15931, "Construct Quarter",
                 "Mutating Injection: that player leaves the raid before it bursts into a poison cloud."),
            boss("Gluth", 15932, "Construct Quarter",
                 "Kite the zombies; Decimate drops everyone's health low and he eats zombies to heal."),
            boss("Thaddius", 15928, "Construct Quarter",
                 "Polarity Shift: positive and negative charges; stand with your own charge."),
            boss("Sapphiron", 15989, "Frostwyrm Lair",
                 "Frost resistance needed. In the air phase hide behind the ice blocks."),
            boss("Kel'Thuzad", 15990, "Frostwyrm Lair",
                 "Adds first, then him: interrupt Frostbolt, spread for Frost Blast and Detonate Mana."),
        ],
        tips=[("all", "Frost resistance is needed for Sapphiron and Kel'Thuzad.")]),
}

# Raids whose AllTheThings file for Forever is commented out (not confirmed in game).
# The loot is AllTheThings' classic list; the engine records what you actually see drop.
UNCONFIRMED_NOTE = ("Loot listed here is the classic list from AllTheThings; it isn't confirmed for "
                    "WoW: Forever yet. Drops you see are recorded on your character.")


# -- world bosses --------------------------------------------------------------------------
# (name, npc ID or None, tactics, loot NPC in AllTheThings' world boss file)
WORLD_BOSSES = [
    dict(name="Azuregos", npcs=[6109], zone="Azshara",
         tactics="A 40-player raid boss. Tank him facing away: his breath and cleave hit the front. Mark of Frost "
                 "freezes anyone who died to him if they come back, so don't run back in after a death. He "
                 "teleports everyone near him to his side and casts Manastorm: run out of it. Frost resistance "
                 "helps."),
    dict(name="Lord Kazzak", npcs=[12397], zone="the Blasted Lands",
         tactics="A 40-player raid boss. Mark of Kazzak drains a caster's mana and blows up when it runs out: "
                 "dispel it. Twisted Reflection heals him from a player's hits: dispel that too. Each player he "
                 "kills heals him, and he grows stronger if the fight runs long, so bring enough damage."),
    dict(name="the Emerald Dragons", npcs=[14887, 14888, 14889, 14890], zone="the four Great Trees",
         dragons=True,
         tactics="Ysondre, Lethon, Emeriss and Taerar: 40-player raid bosses at the portals by the four Great "
                 "Trees. All four breathe a stacking Noxious Breath (tanks swap), tail sweep the back and put "
                 "players to sleep; Mark of Nature stops a dead player coming back in. Nature resistance helps. "
                 "At 75%, 50% and 25% each calls something: Ysondre druid spirits, Lethon shades that heal him, "
                 "Emeriss mushrooms from the dead, Taerar copies of himself."),
]
# Where the dragons appear: AllTheThings' classic positions for the four portals
# (its Forever world boss file is commented out, so these aren't confirmed for Forever).
DRAGON_PORTALS = [("Duskwood", 10, 45.4, 39.6), ("the Hinterlands", 47, 63.3, 27.8),
                  ("Feralas", 357, 51.2, 10.9), ("Ashenvale", 331, 94.2, 35.7)]   # (name, QuestieDB area, x, y)
