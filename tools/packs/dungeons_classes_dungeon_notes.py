"""Our own words for the dungeon extras of the dungeons and classes pack.

Read by dungeons_classes_dungeon_extras.py. Keyed like dungeons_classes_dungeons.DUNGEONS
(QuestieDB area IDs); bosses by the names in that file (matched to the walkthrough's roster).
Nothing here is a position, a drop rate or a respawn time: those come from the data or the game.

ROLES[area][boss]   = (tank, healer, damage)   one line each: the boss card for that role
TANK[area]          = [lines]                  pull plan and threat tips for learning tanks
SET_NAMES[class]    = the dungeon set's name (the pieces themselves come from AllTheThings)
PAR_MINUTES         = how target clear times are set (see par())
TRIBUTE             = the Dire Maul tribute run's step notes
"""

ROLES = {
    2437: {  # Ragefire Chasm
        "Taragaman the Hungerer": (
            "His uppercut knocks you back: stand with your back to a wall.",
            "His fire nova hits everyone close to him: watch the melee.",
            "Ranged: stay back from the fire nova. Melee: step out if you're low."),
        "Jergosh the Invoker": (
            "Keep him facing away from the group.",
            "He curses and burns the tank: remove the curse if you can.",
            "Interrupt his casts when you can."),
        "Bazzalan": (
            "He poisons his target: ask for cures.",
            "Cure his poison on the tank.",
            "Kill him fast: his poison stacks on the tank."),
    },
    718: {  # Wailing Caverns
        "Lady Anacondra": (
            "She casts from range: pull her around a corner to you.",
            "She can put you to sleep: keep the tank topped up before it lands.",
            "Interrupt her heals and lightning."),
        "Lord Cobrahn": (
            "He turns into a snake later in the fight: keep him facing away.",
            "His poison ticks on the tank: cure it.",
            "Interrupt his heals."),
        "Lord Pythas": (
            "Pull him away from the other druids first.",
            "He can sleep a player: be ready to heal after.",
            "Interrupt his heals."),
        "Lord Serpentis": (
            "Pull him off the ramp so nothing else joins.",
            "He casts lightning on the group: keep everyone up.",
            "Interrupt his heals."),
        "Mutanus the Devourer": (
            "He stuns the tank and puts a player to sleep: keep threat high early.",
            "Expect his sleep: heal ahead.",
            "Spread out a little so his sleep doesn't catch everyone."),
    },
    1581: {  # The Deadmines
        "Sneed's Shredder": (
            "Hold the shredder, then pick up Sneed when he climbs out.",
            "The shredder can fear: be ready after.",
            "Switch to Sneed as soon as he climbs out."),
        "Mr. Smite": (
            "At two thirds and one third health he stuns nearby players and switches weapons, hitting harder: save cooldowns for the end.",
            "He hits harder after each weapon switch: keep the tank high.",
            "He stuns everyone close at each switch: don't panic, keep going."),
        "Captain Greenskin": (
            "His cleave hits everyone in front: face him away.",
            "Steady damage on the tank.",
            "Stand behind him, never in front."),
        "Edwin VanCleef": (
            "He calls in helpers late in the fight: be ready to pick them up.",
            "Mana for the end: his helpers add damage.",
            "Kill or crowd-control his helpers when they come, then finish him."),
    },
    209: {  # Shadowfang Keep
        "Baron Silverlaine": (
            "His curse cuts healing on you: ask for a decurse.",
            "Remove his curse from the tank if you can.",
            "He has little else: burn him."),
        "Commander Springvale": (
            "He stuns you: keep threat steady.",
            "He heals himself: expect a longer fight.",
            "Interrupt his Holy Light."),
        "Fenrus the Devourer": (
            "His bite poisons you.",
            "Cure his poison.",
            "Straightforward: kill him fast."),
        "Archmage Arugal": (
            "He teleports around the platform: follow him and pick him up again.",
            "He turns a player into a worgen that attacks the group: heal through it.",
            "Spread out. A player turned into a worgen attacks you: don't kill them, wait it out."),
    },
    719: {  # Blackfathom Deeps
        "Ghamoo-ra": (
            "He tramples everyone close.",
            "Expect damage on the melee from his trample.",
            "Ranged are safest here."),
        "Twilight Lord Kelris": (
            "He puts players to sleep: don't stand in the group.",
            "He mind blasts: keep everyone up while one is asleep.",
            "Interrupt his casts."),
        "Aku'mai": (
            "She frenzies near the end: save your cooldowns.",
            "Damage on the tank jumps at the end.",
            "Burn her fast at the end, when she frenzies."),
    },
    717: {  # The Stockade
        "Bazil Thredd": (
            "His smoke bomb stuns: keep threat ahead.",
            "Watch for stuns on the group.",
            "Kill him quickly."),
        "Hamhock": (
            "He bloodlusts himself: use cooldowns then.",
            "His chain lightning hits several players.",
            "Spread out so his lightning hits fewer of you."),
    },
    721: {  # Gnomeregan
        "Electrocutioner 6000": (
            "His lightning jumps between players: keep him facing away.",
            "His chain lightning hits several players: spread heals.",
            "Spread out so his lightning hits fewer of you."),
        "Crowd Pummeler 9-60": (
            "He knocks back everyone near him: keep your back to a wall.",
            "Melee take his pummel: watch them.",
            "Ranged are safer; melee stay at his side."),
        "Mekgineer Thermaplugg": (
            "Hold him while the others work the vent buttons.",
            "Bombs hit hard: keep everyone up.",
            "Someone presses the button by each vent as a bomb comes out."),
    },
    491: {  # Razorfen Kraul
        "Death Speaker Jargba": (
            "He takes over a player's mind: hold him while it passes.",
            "A mind-controlled player attacks you: heal through it.",
            "Crowd-control a mind-controlled friend; don't kill them."),
        "Agathelos the Raging": (
            "He enrages: save cooldowns.",
            "Heavy damage on the tank at the end.",
            "Burn him when he enrages."),
        "Charlga Razorflank": (
            "She heals herself: keep her busy.",
            "Steady damage; she has helpers.",
            "Interrupt her heals."),
    },
    796: {  # Scarlet Monastery
        "Arcanist Doan": (
            "When he shields himself at half health, run out of the middle: a big blast follows.",
            "Get out of range when he shields himself, then heal up.",
            "When he shields himself, everyone runs away from him, then comes back."),
        "Herod": (
            "He whirls: keep him away from the group, and expect adds after he dies.",
            "His whirlwind hits all melee: watch them.",
            "Melee: step out during his whirlwind. When he dies, more enemies rush in."),
        "High Inquisitor Fairbanks": (
            "He fears and sleeps players.",
            "Remove his curses and dispel his shield.",
            "Interrupt his heals."),
        "Scarlet Commander Mograine": (
            "Hold him; Whitemane comes in after he falls.",
            "Save mana for the second part.",
            "Save big hits: the fight goes on after he falls."),
        "High Inquisitor Whitemane": (
            "She puts everyone to sleep and raises Mograine: pick him up again.",
            "After her sleep, the tank needs heals fast.",
            "Interrupt her heals; kill her quickly once Mograine is up again."),
    },
    722: {  # Razorfen Downs
        "Mordresh Fire Eye": (
            "He casts fire from range: pull him to you.",
            "His fire nova hits the group.",
            "Interrupt his fireballs."),
        "Glutton": (
            "He enrages near the end.",
            "His disease cloud hurts everyone close.",
            "Burn him at the end."),
        "Amnennar the Coldbringer": (
            "He calls frost images at low health: pick them up.",
            "His frost nova hits everyone near him.",
            "Kill the images when they come, then finish him."),
    },
    1337: {  # Uldaman
        "Ironaya": (
            "She stomps and knocks you back: keep your back to a wall.",
            "Her stomp stuns melee: heal through it.",
            "Ranged are safest; melee stay at her side."),
        "Galgann Firehammer": (
            "He makes fire hit harder on you.",
            "His fire nova hits everyone close.",
            "Interrupt his fire spells."),
        "Archaedas": (
            "Pick up each guardian he wakes.",
            "He stuns everyone with tremors: heal ahead.",
            "Kill the guardians as they wake."),
    },
    1176: {  # Zul'Farrak
        "Witch Doctor Zum'rah": (
            "Zombies rise from the graves when you get close: pull him away.",
            "Lots of adds: be ready.",
            "Kill the wards he drops."),
        "Gahz'rilla": (
            "He freezes and throws players into the air.",
            "Heal through the freezes.",
            "Stay spread out."),
        "Chief Ukorz Sandscalp": (
            "He cleaves: face him away. Ruuzlu fights with him.",
            "Two targets hit hard: watch the tank.",
            "Stay behind them."),
    },
    2100: {  # Maraudon
        "Noxxion": (
            "He splits into slimes: pick them up.",
            "Cure his poison.",
            "Kill the slimes, then him."),
        "Landslide": (
            "He knocks back and stuns: keep your back to a wall.",
            "He calls in elementals.",
            "Kill the elementals he calls."),
        "Princess Theradras": (
            "She knocks you back: tank her with your back to a wall.",
            "Her boulders hit the group.",
            "Spread out for her boulders."),
    },
    1477: {  # The Temple of Atal'Hakkar
        "Jammal'an the Prophet": (
            "He hexes a player who then fights for him: don't panic.",
            "He heals: expect a longer fight.",
            "Crowd-control a hexed friend, don't kill them. Kill his totems."),
        "Avatar of Hakkar": (
            "He takes over a player's mind: hold him while it passes.",
            "He curses the group.",
            "Crowd-control a mind-controlled friend."),
        "Shade of Eranikus": (
            "He puts players to sleep and stomps.",
            "Heal through his sleep.",
            "Stay spread out."),
    },
    1584: {  # Blackrock Depths
        "High Interrogator Gerstahn": (
            "She fears the group.",
            "Keep everyone up through her fears.",
            "Interrupt her casts."),
        "Lord Incendius": (
            "Fire resistance helps you a lot here.",
            "Steady fire damage on everyone.",
            "Ranged stay back."),
        "General Angerforge": (
            "More dwarves join near the end.",
            "Save mana for the end.",
            "Pick up the adds when they come."),
        "Ambassador Flamelash": (
            "Spirits come from the runes around the room.",
            "He hits hard if the spirits reach him.",
            "Kill the spirits before they reach him."),
        "Emperor Dagran Thaurissan": (
            "He stuns and hits hard: save your cooldowns.",
            "Princess Moira heals him.",
            "Interrupt or crowd-control Princess Moira."),
    },
    1583: {  # Blackrock Spire
        "Mother Smolderweb": (
            "She stuns the tank and her bite poisons.",
            "Cure her poison.",
            "Kill her fast."),
        "Overlord Wyrmthalak": (
            "More orcs join at about half health.",
            "Damage jumps when they join.",
            "Pick up or crowd-control the orcs that join."),
        "General Drakkisath": (
            "Two guards fight with him: the group needs a plan for them.",
            "He hits the group with fire.",
            "Kill or hold his guards first."),
    },
    2557: {  # Dire Maul
        "Zevrim Thornhoof": (
            "He sacrifices a player: be ready.",
            "Heal the player he sacrifices quickly.",
            "Burn him."),
        "Hydrospawn": (
            "He throws players up with geysers.",
            "Small water elementals join at low health.",
            "Kill the small elementals."),
        "Immol'thar": (
            "Eyes spawn around him: pick them up if you can.",
            "He bites the tank hard.",
            "Kill the eyes."),
        "King Gordok": (
            "He stomps and hits hard: Cho'Rush fights with him.",
            "Two targets hit the group.",
            "Focus the king."),
    },
    2057: {  # Scholomance
        "Jandice Barov": (
            "She splits into copies: hold the real one.",
            "Her curse hurts the tank.",
            "Area damage on the copies, then find her."),
        "Rattlegore": (
            "He stomps and knocks back.",
            "Steady damage on the tank.",
            "Ranged are safest."),
        "Ras Frostwhisper": (
            "He fears and freezes: tank him away from the group.",
            "Frost damage on everyone.",
            "Interrupt his frostbolts."),
        "Darkmaster Gandling": (
            "He sends players to the side rooms.",
            "A player sent away needs to hold out until the group comes.",
            "If you're sent to a side room, survive until help comes."),
    },
    2017: {  # Stratholme
        "Baroness Anastari": (
            "She takes over a player's body.",
            "She silences: heal ahead.",
            "Crowd-control a mind-controlled friend."),
        "Ramstein the Gorger": (
            "He knocks out the tank: a second tank or a quick switch helps.",
            "Heavy damage on the tank.",
            "Burn him; more guards come after him."),
        "Baron Rivendare": (
            "He raises skeletons that he can use to heal himself.",
            "Heavy damage on the whole group.",
            "Kill the skeletons as they rise."),
        "Balnazzar": (
            "He takes over a player's mind and fears.",
            "Keep everyone up through his fears.",
            "Crowd-control a mind-controlled friend."),
    },
}

TANK = {
    2437: ["Pull one group at a time: the cave is open, and the casters run back.",
           "Kill the Searing Blade casters first; their imps come with them."],
    718: ["Pull druids of the Fang around corners so they come to you.",
          "Deviate raptors and lashers wander: wait for them before pulling."],
    1581: ["Pull the Defias casters around corners.",
           "In the goblin rooms, pull one goblin at a time: they call for help.",
           "On the ship, clear the deck before you go up to VanCleef."],
    209: ["Fight in doorways: the worgen come in groups.",
          "The casters shadow bolt from range: break their line of sight."],
    719: ["Lots of water: pull on land when you can.",
          "Interrupt the satyrs and naga casters, or pull them around corners."],
    717: ["Kill runners quickly: they pull more cells.",
          "Clear one cell block at a time."],
    721: ["Leper gnomes come in crowds: hold them together for area spells.",
          "The robots hit hard: pull them one at a time."],
    491: ["Kill the quilboar mystics first: they heal.",
          "Clear the edges of open caves before going in."],
    796: ["Scarlet casters heal each other: mark one to interrupt.",
          "In the Cathedral, clear the room before you go to Mograine."],
    722: ["Ring the gong only when the group is ready.",
          "Undead casters: pull them around corners."],
    1337: ["Dwarf casters fear and slow: interrupt them.",
           "Clear the troggs in small groups."],
    1176: ["Before the stairs event, place the group at the top of the stairs.",
           "Pull the axe throwers back to you."],
    2100: ["Watch for poison and slows.",
           "In the inner caverns, pull big elementals one at a time."],
    1477: ["The temple loops: pull with care on the balconies.",
           "Watch for patrols on the outer ring."],
    1584: ["Plan the wings you need: it's a long dungeon.",
           "In the Grim Guzzler, don't anger the bar."],
    1583: ["Lots of patrols: wait for them before you pull.",
           "Ogres hit hard: pull them one at a time."],
    2557: ["In the East wing, clear the plants carefully.",
           "In the North wing tribute run, avoid the guards."],
    2057: ["Pull casters around corners.",
           "In the side rooms, clear the adds before the boss."],
    2017: ["Lots of undead come at once: hold them together.",
           "Bring cures for plague and disease."],
}

# General threat tips for learning tanks, shown with every dungeon's notes.
TANK_GENERAL = [
    "Mark the kill order before you pull: skull first, then cross.",
    "Open on the target others will hit first, then tab to the rest.",
    "Pull around corners so casters come to you.",
    "Wait for the healer's mana before the next pull.",
]

SET_NAMES = {
    "WARRIOR": "Battlegear of Valor", "PALADIN": "Lightforge Armor", "HUNTER": "Beaststalker Armor",
    "ROGUE": "Shadowcraft Armor", "PRIEST": "Vestments of the Devout", "SHAMAN": "The Elements",
    "MAGE": "Magister's Regalia", "WARLOCK": "Dreadmist Raiment", "DRUID": "Wildheart Raiment",
}

# Target clear times: our own goals, not data. Minutes per boss on the walkthrough's
# roster for each medal; rounded up to 5 minutes, never under 15.
PAR_MINUTES = {"gold": 4, "silver": 6, "bronze": 8}


def par(bosses):
    out = {}
    for medal, per in PAR_MINUTES.items():
        m = max(15, -(-bosses * per // 5) * 5)
        out[medal] = m * 60
    return out


# The tribute run: our words for each step (facts come from QuestieDB and AllTheThings).
TRIBUTE = {
    "entrance": "Dire Maul: the North wing (Gordok Commons) is the tribute run. Kill only King Gordok: "
                "every other boss in the wing left alive adds to the tribute chest.",
    "trap": "A Broken Trap: fix the frost trap in the courtyard. It freezes Guard Slip'kik so you can walk past him.",
    "suit": "The Gordok Ogre Suit: Knot Thimblejack's suit lets you talk your way past Captain Kromcrush.",
    "knot": "Free Knot!: the Gordok Shackle Key frees Knot, who leaves a cache. Optional.",
    "king": "Kill King Gordok. Leave Guard Mol'dar, Stomper Kreeg, Guard Fengus, Guard Slip'kik and Captain "
            "Kromcrush alive.",
    "chest": "After the king falls, talk to Mizzle the Crafty: he brings out the Gordok Tribute Chest.",
    "tips": ["Don't kill Guard Mol'dar for his key: it ends the full tribute.",
             "Guard Fengus: avoid him; the courtyard key is in his chest.",
             "The inner door needs the Gordok Inner Door Key or an engineer's Seaforium Charge.",
             "Wearing the ogre suit, talk to Captain Kromcrush instead of fighting him."],
}
