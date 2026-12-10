"""Generate the 12-60 campaign route files.

Usage:
    python3 tools/generate.py --questiedb PATH/TO/QuestieDB --starter PATH/TO/AetherGuide_Starter

Writes Alliance_Campaign_12_60.lua and Horde_Campaign_12_60.lua into the
AetherGuide_Campaign_Campaign folder (tools/layout.py), rewrites the campaign's
catalog (Manifest.lua and the family TOCs), and prints a summary of each guide. Each guide continues from the
previous one: quests already turned in are skipped and the simulated level
carries over.
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import att_dungeons  # noqa: E402
import forever_class_quests  # noqa: E402
import build_new_zones as bnz  # noqa: E402
import build_route as br  # noqa: E402
import corrections  # noqa: E402
import drop_notes as dn  # noqa: E402
import layout  # noqa: E402
import questdata as qd  # noqa: E402
import vendors as vd  # noqa: E402

CITIES = {"Alliance": [1519, 1537, 1657], "Horde": [1637, 1638, 1497]}

# Zones are area IDs from QuestieDB (uiMapIdToAreaId). `visits` is an itinerary:
# (zone, highest quest level to start there on this visit), in play order.
# Guides with `new_zone` route one of Forever's new zones from AllTheThings'
# data (tools/data/new_zones.json); see build_new_zones.py.
#
# Level placement follows the Forever dungeon and zone ranges published by
# Mobalytics, Icy Veins and Warcraft Tavern: Gnomeregan 29-38, Scarlet
# Monastery 30-46, Uldaman 41-51, Maraudon 46-55, Sunken Temple 50-60, Dire
# Maul 54+; Riverglades about 35-45; Mount Hyjal from 54 (AllTheThings).
ENDGAME_PART1 = [(357, 50), (405, 51), (440, 51), (47, 53), (490, 54), (361, 55), (16, 55), (8, 55), (618, 56)]
# Alliance has fewer quests in these zones than Horde and ran out at 53, with
# 3-4 hours of level-up stops: each zone takes quests one level higher.
ENDGAME_PART1_ALLIANCE = [(357, 51), (405, 52), (440, 52), (47, 54), (490, 55), (361, 56), (16, 56), (8, 56),
                          (618, 57)]
# A second way through 48-55, east of the Kalimdor default: the Hinterlands, then
# the Searing Gorge, Burning Steppes and Blasted Lands.
ENDGAME_CHOICE = dict(group="48-55", text="Where to level from 48 to 55", options=[
    dict(id="kalimdor", text="Feralas, Tanaris, Un'Goro, Felwood and Winterspring"),
    dict(id="eastern", text="The Hinterlands, Searing Gorge, Burning Steppes and Blasted Lands",
         visits=[(47, 50), (51, 52), (46, 54), (4, 56)], extra=[3, 8, 16, 357, 440]),
])
FINISH = [(28, 60), (139, 60), (361, 60), (618, 60), (440, 60), (357, 60)]
FINISH_EXTRA = [51, 46, 16, 4, 1377, 493, 8]
# Forever's new dungeons (AllTheThings' data, see att_dungeons.py) go in the part
# of the route at their level, listed per guide as `dungeons`; `include` forces
# QuestieDB quests in (the Shadowforge Key chain, whose giver has no position).
SHADOWFORGE_KEY = [3801, 3802]
# The 30-37 Hillsbrad alternatives have far fewer quests than the default
# (Alliance 35 against 70, Horde 55 against 81, not counting class quests) and
# leave more levels to grind; the path picker says so.
THIN = " (fewer quests, more grinding)"
GUIDES = {
    "Alliance": [
        # Westfall and Redridge, then the boat from Menethil to Auberdine: Darkshore's
        # quests take the character to 21-22, and Ashenvale (the next part) is next door.
        dict(id="campaign_alliance_westfall_12_20", title="Westfall, Redridge & Darkshore (12-20)",
             visits=[(40, 99), (44, 99), (148, 99)], levels=(12, 20), extra=[12], carry_in=[109],
             dungeons=["The Hall of Thanes"],
             choices=dict(group="12-20", text="Where to level from 12 to 20", options=[
                 dict(id="westfall", text="Westfall, Redridge and Darkshore"),
                 dict(id="darkshore", text="Darkshore only", areas=[148], extra=[141, 331]),
                 dict(id="lochmodan", text="Loch Modan and the Wetlands", visits=[(38, 20), (11, 22)],
                      extra=[1, 12]),
             ])),
        # Ashenvale first: most of Duskwood's quests are 25-30. Ashenvale's later
        # quests (24-32) wait for a second visit at the end, back through the Wetlands
        # (the Menethil boat), which keeps more quests than one pass through each zone.
        dict(id="campaign_alliance_duskwood_20_30", title="Ashenvale, Wetlands & Duskwood (20-30)",
             visits=[(331, 99), (11, 99), (10, 99), (11, 99), (331, 99)], levels=(20, 30),
             extra=[44, 40, 12, 38, 148],
             dungeons=["Excavation Site: Wetlands"]),
        dict(id="campaign_alliance_stv_30_37", title="Gnomeregan, Desolace, Stranglethorn & Arathi (30-37)",
             visits=[(1, 34), (405, 36), (33, 38), (45, 39)],
             levels=(30, 37), extra=[400, 267, 36, 11, 38], dungeon_only=[130],
             dungeons=["City of Dalaran", "The Drowned City"],
             choices=dict(group="30-37", text="Where to level from 30 to 37", options=[
                 dict(id="stranglethorn", text="Gnomeregan, Desolace, Stranglethorn and Arathi"),
                 dict(id="hillsbrad", text="Thousand Needles, Hillsbrad, Alterac and Arathi" + THIN,
                      visits=[(400, 34), (267, 35), (36, 37), (45, 39)]),
             ])),
        # Shen'dralas' quests are all level 35 and up (AllTheThings): right after the
        # 30-37 part, before the Riverglades. At 48 they were grey.
        dict(id="campaign_alliance_shendralas_48", title="Shen'dralas (37)",
             new_zone="Shen'dralas", levels=(36, 38), rep_quests=True,
             entry="Ride to southern Desolace and take the Valley of Bones south into Shen'dralas."),
        dict(id="campaign_alliance_riverglades_37_42", title="The Riverglades (36-42)",
             new_zone="Riverglades", levels=(36, 42), dungeons=["Krol'dok Stronghold"],
             entry="Ride north through Redridge and take the new fork east before the Burning Steppes "
                   "into the Riverglades."),
        dict(id="campaign_alliance_scarlet_42_48", title="Scarlet Monastery, Badlands, Stranglethorn & Dustwallow (42-48)",
             visits=[(85, 45), (3, 47), (8, 47), (33, 47), (15, 48), (440, 47), (357, 47)],
             levels=(42, 48), class_levels=(37, 48), extra=[267, 130, 36, 45, 38, 400]),
        dict(id="campaign_alliance_endgame_48_55", title="Feralas, Maraudon, Tanaris, Sunken Temple & Winterspring (48-55)",
             visits=ENDGAME_PART1_ALLIANCE, levels=(48, 55), extra=[51, 46, 16, 4], dungeon_only=[15, 36],
             dungeons=["Alcaz Prison", "Blackmaw Hold"], include=SHADOWFORGE_KEY,
             choices=ENDGAME_CHOICE),
        dict(id="campaign_alliance_hyjal_55_60", title="Mount Hyjal (54-60)",
             new_zone="Mount Hyjal", levels=(54, 60),
             entry="From Winterspring, go through Darkwhisper Gorge up to Mount Hyjal."),
        dict(id="campaign_alliance_finish_60", title="Plaguelands, Dire Maul & Silithus (60)",
             visits=FINISH, levels=(55, 60), extra=FINISH_EXTRA, dungeon_only=[490],
             dungeons=["The Shaper's Terrace", "Blackmaw Hold"]),
    ],
    "Horde": [
        dict(id="campaign_horde_barrens_12_20", title="The Barrens (12-20)",
             areas=[17], levels=(12, 20), extra=[14, 215]),
        dict(id="campaign_horde_silverpine_12_20", title="Silverpine Forest (12-20)",
             areas=[130], levels=(12, 20), extra=[85], branch=True, dungeons=["Ruins of Lordaeron"]),
        dict(id="campaign_horde_stonetalon_20_30", title="Barrens, Stonetalon, Hillsbrad & Ashenvale (20-30)",
             areas=[17, 406, 267, 331, 400], levels=(20, 30), extra=[130, 85], dungeon_only=[36]),
        dict(id="campaign_horde_stv_30_37", title="Needles, Stonetalon, Desolace, Stranglethorn, Arathi & Gnomeregan (30-37)",
             visits=[(400, 34), (406, 35), (405, 36), (33, 38), (45, 39), (1, 37)],
             levels=(30, 37), extra=[17, 267, 36, 11, 331], dungeon_only=[130],
             dungeons=["City of Dalaran", "The Drowned City", "Excavation Site: Wetlands"],
             choices=dict(group="30-37", text="Where to level from 30 to 37", options=[
                 dict(id="stranglethorn", text="Needles, Stonetalon, Desolace, Stranglethorn and Arathi"),
                 dict(id="hillsbrad", text="Hillsbrad, Alterac, Arathi and Dustwallow" + THIN,
                      visits=[(267, 34), (36, 36), (45, 38), (15, 39)]),
             ])),
        # Shen'dralas' quests are all level 35 and up (AllTheThings): right after the
        # 30-37 part, before the Riverglades. At 48 they were grey.
        dict(id="campaign_horde_shendralas_48", title="Shen'dralas (37)",
             new_zone="Shen'dralas", levels=(36, 38), rep_quests=True,
             entry="Ride to southern Desolace and take the Valley of Bones south into Shen'dralas."),
        dict(id="campaign_horde_riverglades_37_42", title="The Riverglades (36-42)",
             new_zone="Riverglades", levels=(36, 42), dungeons=["Krol'dok Stronghold"],
             entry="Take the new road east off northern Redridge, or the ship from Tanaris to Powderfuse "
                   "Port, into the Riverglades."),
        dict(id="campaign_horde_scarlet_42_48", title="Scarlet Monastery, Badlands, Swamp, Stranglethorn & Dustwallow (42-48)",
             visits=[(85, 45), (3, 47), (8, 47), (33, 47), (15, 48), (440, 47), (357, 47)],
             levels=(42, 48), class_levels=(37, 48), extra=[267, 130, 36, 45, 17, 400]),
        dict(id="campaign_horde_endgame_48_55", title="Feralas, Maraudon, Tanaris, Sunken Temple & Winterspring (48-55)",
             visits=ENDGAME_PART1, levels=(48, 55), extra=[51, 46, 16, 4], dungeon_only=[15, 215],
             dungeons=["Alcaz Prison", "Blackmaw Hold"], include=SHADOWFORGE_KEY,
             choices=ENDGAME_CHOICE),
        dict(id="campaign_horde_hyjal_55_60", title="Mount Hyjal (54-60)",
             new_zone="Mount Hyjal", levels=(54, 60),
             entry="From Winterspring, go through Darkwhisper Gorge up to Mount Hyjal."),
        dict(id="campaign_horde_finish_60", title="Plaguelands, Dire Maul & Silithus (60)",
             visits=FINISH, levels=(55, 60), extra=FINISH_EXTRA, dungeon_only=[490, 215],
             dungeons=["The Shaper's Terrace", "Blackmaw Hold"]),
    ],
}

AREA_NAMES = {1: "Dun Morogh, for Gnomeregan", 85: "Tirisfal Glades, for the Scarlet Monastery", 3: "the Badlands", 8: "the Swamp of Sorrows", 40: "Westfall", 44: "Redridge Mountains", 10: "Duskwood", 11: "the Wetlands", 331: "Ashenvale",
              405: "Desolace", 33: "Stranglethorn Vale", 45: "the Arathi Highlands", 15: "Dustwallow Marsh",
              357: "Feralas", 440: "Tanaris", 47: "the Hinterlands", 490: "Un'Goro Crater", 361: "Felwood",
              618: "Winterspring", 28: "the Western Plaguelands", 139: "the Eastern Plaguelands",
              17: "The Barrens", 130: "Silverpine Forest", 406: "the Stonetalon Mountains",
              267: "Hillsbrad Foothills", 400: "Thousand Needles", 148: "Darkshore", 38: "Loch Modan",
              51: "the Searing Gorge", 46: "the Burning Steppes", 4: "the Blasted Lands", 16: "Azshara",
              36: "the Alterac Mountains", 141: "Teldrassil"}


def starter_turnins(starter_dir, faction):
    pattern = "Alliance_*.lua" if faction == "Alliance" else "Horde_*.lua"
    done = set()
    for f in pathlib.Path(starter_dir).glob(pattern):
        done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', f.read_text())}
    # Skyborne routes are shared by both factions' files.
    for f in pathlib.Path(starter_dir).glob("Skyborne_*.lua"):
        done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', f.read_text())}
    return done


def add_requirements(db, faction, steps, new_zone_quests):
    """Write each pickup's requirements on its ACCEPT step, so the add-on can tell
    a quest you can still get from one you can't: pre (prerequisites) with preNeed
    (how many; 1 = any one), excl (quests that close it off) and minLevel."""
    for s in steps:
        if s.get("action") != "ACCEPT" or not s.get("questId"):
            continue
        qid = s["questId"]
        nz = new_zone_quests.get(qid)
        if nz is not None:
            pre = [p for p in (nz.get("pre") or []) if isinstance(p, int)]
            if pre:
                s["pre"] = pre
                s["preNeed"] = nz.get("preNeeded") or len(pre)
            if (nz.get("minLevel") or 0) > 1:
                s["minLevel"] = nz["minLevel"]
            continue
        q = db.quest(qid)
        if not q:
            continue
        group = [p for p in (q["preQuestGroup"] or []) if db.quest(p) and db.faction_ok(p, faction)]
        single = [p for p in (q["preQuestSingle"] or []) if db.quest(p) and db.faction_ok(p, faction)]
        if group:
            s["pre"], s["preNeed"] = group, len(group)
        elif single:
            s["pre"], s["preNeed"] = single, 1
        excl = [e for e in (q["exclusiveTo"] or []) if db.quest(e) and db.faction_ok(e, faction)]
        if excl:
            s["excl"] = excl
        if (q["requiredLevel"] or 0) > 1:
            s["minLevel"] = q["requiredLevel"]


def db_zone_name(db, map_id):
    area = db.map_to_area.get(map_id)
    return AREA_NAMES.get(area)


NEW_ZONE_QUESTS = {q["id"]: q for z in corrections.load_new_zones()["zones"].values()
                   for q in z["quests"]}


# Reputation-gated quests in the new zones (AllTheThings' minReputation names).
REP_FACTIONS = {"FACTION_GELKIS_CLAN_CENTAUR": (92, "Gelkis"), "FACTION_MAGRAM_CLAN_CENTAUR": (93, "Magram")}
STANDINGS = {"HATED": 1, "HOSTILE": 2, "UNFRIENDLY": 3, "NEUTRAL": 4, "FRIENDLY": 5, "HONORED": 6,
             "REVERED": 7, "EXALTED": 8}
STANDING_WORDS = {5: "Friendly", 6: "Honored", 7: "Revered", 8: "Exalted"}


class Hooks:
    """What a route variant (tools/packs/routes.py: speed, alt, hardcore-safe) can
    change about how the route is planned. These defaults are the campaign itself."""
    category = "Complete Campaign (12-60)"
    title_prefix = ""
    planner_cls = br.Planner
    zone_cls = bnz.ZoneRoute

    def __init__(self, db):
        self.db = db

    def guides(self, faction):
        """The guide list (GUIDES), with this variant's ids and zones."""
        return GUIDES[faction]

    def planner_db(self):
        return self.db

    def new_zone(self, name, data):
        """The new-zone data the router sees."""
        return data

    def new_zone_quests(self):
        """Quest facts written on new-zone ACCEPT steps (pre, minLevel)."""
        return NEW_ZONE_QUESTS

    def planner_kwargs(self, g):
        return {}

    def grind_note(self, level):
        return (f"Reach level {level} before the next part: kill monsters "
                f"near here, or run a dungeon at your level.")

    def after_guide(self, faction, g, steps, planner):
        """Change one part's (or one route choice's) steps after planning, before class quests go in."""
        return steps

    def class_quests(self, faction, steps, added):
        """Change the steps after class quests went in."""
        return steps

    def after_route(self, faction, parts):
        """Change the whole faction route: parts is [(guide, steps)]. The campaign
        flies between zones once it knows both flight paths, and hearths back to an
        inn the route returns to (packs/routes.py: tighten_travel), along each path
        through the route choices."""
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "packs"))
        import routes  # noqa: E402 (packs/routes.py imports this file)
        import route_polish  # noqa: E402
        parts, _ = route_polish.polish(self.db, parts)
        return routes.per_path(parts, lambda sub: routes.tighten_travel(self.db, sub))

    def drop_note_ok(self, qid, level):
        """Whether a quest that starts from a rare drop is worth a note (drop_notes.py) for a
        character of this level. drop_notes.py has already checked faction, level and prerequisites."""
        return True


def plan_classic(db, faction, g, start_done, start_level, last_zone, class_done, exclude=(), hooks=None):
    """Plan one part (or one route choice) through classic zones.
    Returns (steps, planner, class quests added)."""
    notes = {("TRAVEL", a): f"Head to {AREA_NAMES.get(a, 'the next zone')}."
             for a in (g.get("areas") or [v[0] for v in g["visits"]])}
    areas = g.get("areas") or list(dict.fromkeys(a for a, _ in g["visits"]))
    hooks = hooks or Hooks(db)
    p = hooks.planner_cls(db, faction, areas=areas, visits=g.get("visits"), level_range=g["levels"], done=start_done,
                   start_level=max(start_level or g["levels"][0], g["levels"][0]),
                   extra_areas=g.get("extra", []) + CITIES[faction],
                   carry_in=g.get("carry_in", []), include=g.get("carry_in", []) + g.get("include", []),
                   dungeon_only=g.get("dungeon_only", []),
                   exclude=set(exclude) | (db.att_quests - att_dungeons.quests_of(db.att_data, g.get("dungeons", []))),
                   notes=notes, **hooks.planner_kwargs(g))
    steps = p.plan()
    p.keyed = br.add_key_steps(steps)
    # Each part starts where the last one ended; if its first step is in another
    # zone, open with a travel step so the guide says where to go.
    if steps and last_zone and not g.get("branch") and steps[0]["zoneMapId"] != last_zone:
        first = steps[0]
        area = db.map_to_area.get(first["zoneMapId"])
        name = AREA_NAMES.get(area) or db_zone_name(db, first["zoneMapId"])
        steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                         "radius": 60, "optional": True,
                         "note": f"Head to {name} for this part of the route." if name else
                                 "Head to the first stop of this part of the route."})
    top = g.get("grind_to", g["levels"][1])
    if p.level < top and steps:
        last = steps[-1]
        steps.append({"action": "GRIND", "zoneMapId": last["zoneMapId"], "x": last["x"], "y": last["y"],
                      "level": top, "_level": p.level, "note": hooks.grind_note(top)})
        p.level = top
    steps = hooks.after_guide(faction, g, steps, p)
    # A branch (Silverpine) runs alongside its sibling, so it gets its own class quests.
    steps, added, _ = br.insert_class_quests(
        db, faction, steps, g.get("class_levels", g["levels"]), start_done, set() if g.get("branch") else class_done)
    steps = hooks.class_quests(faction, steps, added)
    return steps, p, added


def open_quests(steps):
    """Quests a list of steps picks up but never hands in."""
    accepted = {s["questId"] for s in steps if s["action"] == "ACCEPT"}
    turned = {s["questId"] for s in steps if s["action"] == "TURNIN"}
    return accepted - turned


def plan_alternative(db, faction, g, opt, start_done, start_level, last_zone, class_done, later, hooks=None):
    """Plan one alternative route choice. Each option has to stand on its own:

    - a quest it picks up is handed in within the option, so nothing is left in
      the quest log for a guide that doesn't know about it;
    - it leaves alone every quest a later part of the route does (`later`). The
      add-on treats a finished quest as "you've been through here", so doing one
      early would make it skip the later part up to that quest.

    Quests that break either rule are dropped (with whatever follows them) and the
    option is planned again."""
    og = {k: v for k, v in g.items() if k not in ("areas", "visits", "choices", "carry_in")}
    og.update({k: v for k, v in opt.items() if k not in ("id", "text")})
    exclude = set(later)
    for _ in range(8):
        steps, p, added = plan_classic(db, faction, og, start_done, start_level, last_zone,
                                       set(class_done) | set(later), exclude, hooks)
        dangling = open_quests(steps)
        if not dangling:
            return steps, p, added
        exclude |= dangling
    raise SystemExit(f"{g['id']} / {opt['id']}: quests still left open after re-planning: {sorted(dangling)}")


def rep_sections(zone, data, faction, level, done, outside_done, zone_cls=bnz.ZoneRoute):
    """Extra sections for players with a clan's favour: one per reputation, every
    step marked with `rep`, after the main route through the zone. Prerequisites
    outside the zone (the Desolace chains that earn the reputation) are assumed done
    for planning; the ACCEPT steps keep them as `pre`, so the add-on only offers a
    pickup to players who really did them."""
    by_rep = {}
    for q in data["quests"]:
        r = q.get("minReputation")
        if r and r[0] in REP_FACTIONS:
            by_rep.setdefault(r[0], []).append(q)
    out = []
    inside = {q["id"] for q in data["quests"]}
    for rep_name, quests in sorted(by_rep.items(), key=lambda kv: REP_FACTIONS[kv[0]][0]):
        fid, clan = REP_FACTIONS[rep_name]
        standing = max(STANDINGS[q["minReputation"][1]] for q in quests)
        ids = {q["id"] for q in quests}
        assumed = {p for q in quests for p in q["pre"] if isinstance(p, int) and p not in inside} - set(outside_done)
        z = zone_cls(zone, data, faction, level, set(done) | set(outside_done) | assumed, include_rep=True)
        # Only this clan's quests: everything else in the zone is done or for another clan.
        z.quests = {qid: q for qid, q in z.quests.items() if qid in ids}
        z.followers = {}
        for q in z.quests.values():
            for p in q["pre"]:
                z.followers.setdefault(p, []).append(q)
        word = STANDING_WORDS.get(standing, "")
        steps = z.plan(f"Only if you're {word} with the {clan} clan centaurs: their quests in and around "
                       f"{zone}.")
        if not any(s.get("questId") for s in steps):
            continue
        for s in steps:
            s["rep"] = {"factionId": fid, "standing": standing}
        out.append((clan, steps, z.done - set(done) - set(outside_done) - assumed))
    return out


def build_parts(db, faction, starter_dir, new_zones, hooks=None):
    """Plan one faction's route: ([(guide, steps)], summary lines). `hooks` is a
    route variant's Hooks (the campaign's own by default)."""
    hooks = hooks or Hooks(db)
    db = hooks.planner_db()
    guides = hooks.guides(faction)
    base_done = starter_turnins(starter_dir, faction)
    vendors = vd.VendorIndex(db, faction)
    out, summary = [], []
    done, level = set(base_done), None
    last_zone = None
    class_done = set()
    new_done = set()
    pending = []                       # guides with route choices still to plan
    route_quests = []                  # (guide index, branch?, quest ids) along the default route
    for i, g in enumerate(guides):
        nxt = None
        for later in guides[i + 1:]:
            if not later.get("branch"):
                nxt = later["id"]
                # Level up only as far as the next part starts: its own quests
                # level you faster than killing monsters.
                if not g.get("branch"):
                    g = dict(g, grind_to=min(g["levels"][1], later["levels"][0]))
                break
        if g.get("branch"):
            start_done, start_level = set(base_done), g["levels"][0]
        else:
            start_done, start_level = done, level
        guide = {"id": g["id"], "title": hooks.title_prefix + g["title"], "category": hooks.category,
                 "faction": faction, "minLevel": g["levels"][0], "maxLevel": g["levels"][1],
                 "nextGuideId": nxt, "protected": True}
        if g.get("new_zone"):
            zdata = hooks.new_zone(g["new_zone"], new_zones["zones"][g["new_zone"]])
            extra_q = []
            for dname in g.get("dungeons", []):
                area = att_dungeons.load()["dungeons"][dname]["areaId"]
                z_, x_, y_ = db.dungeons[area][3][0]
                extra_q += bnz.dungeon_quests(db.att_data, dname, (db.area_to_map[z_], x_, y_), zdata["uiMapId"])
            z = hooks.zone_cls(g["new_zone"], zdata, faction,
                              max(start_level or g["levels"][0], g["levels"][0]), new_done,
                              dungeon_quests=extra_q)
            new_done_before = set(new_done)
            steps = z.plan(g["entry"])
            new_done |= z.done
            extra = []
            if g.get("rep_quests"):
                for clan, rsteps, rdone in rep_sections(g["new_zone"], zdata, faction, z.level, new_done, done,
                                                          hooks.zone_cls):
                    steps += rsteps
                    extra.append(f"{clan}: {len({s['questId'] for s in rsteps if s.get('questId')})}")
            add_requirements(db, faction, steps, hooks.new_zone_quests())
            steps = hooks.after_guide(faction, g, steps, z)
            tagged = vd.tag_vendors(vendors, steps)
            route_quests.append((len(out), False, {s["questId"] for s in steps if s.get("questId")}))
            out.append((guide, steps))
            nd = {s_["questId"] for s_ in steps if s_.get("dungeon") and s_.get("questId")}
            summary.append(f"{g['id']}: {len(steps)} steps, {len(z.done) - len(new_done_before)} quests (new zone), "
                           + (f"reputation quests {', '.join(extra)}, " if extra else "")
                           + f"{tagged} shopping stops, ends at level {z.level}"
                           + (f", {len(nd)} new-dungeon quests" if nd else ""))
            level = z.level
            main_steps = [s for s in steps if not s.get("rep")]
            last_zone = main_steps[-1]["zoneMapId"] if main_steps else last_zone
            continue
        steps, p, added = plan_classic(db, faction, g, start_done, start_level, last_zone, class_done, hooks=hooks)
        if g.get("choices"):
            c = g["choices"]
            for s in steps:
                s["choice"] = c["options"][0]["id"]
            guide["choices"] = [{"group": c["group"], "text": c["text"],
                                 "options": [{"id": o["id"], "text": o["text"]} for o in c["options"]]}]
            # The other options are planned once the whole route is known (below).
            pending.append(dict(index=len(out), g=g, guide=guide, steps=steps, start_done=set(start_done),
                                start_level=start_level, class_done=set(class_done),
                                from_zone=last_zone or (steps[0]["zoneMapId"] if steps else None),
                                summary_at=len(summary) + 1))
        if not g.get("branch"):
            class_done |= added
        add_requirements(db, faction, steps, hooks.new_zone_quests())
        default_id = g["choices"]["options"][0]["id"] if g.get("choices") else None
        main_steps = [s for s in steps if s.get("choice") in (None, default_id)]
        tagged = vd.tag_vendors(vendors, main_steps)
        route_quests.append((len(out), bool(g.get("branch")), {s["questId"] for s in steps if s.get("questId")}))
        out.append((guide, steps))
        quests = {s["questId"] for s in main_steps if s.get("questId")}
        summary.append(f"{g['id']}: {len(main_steps)} steps, {len(quests)} quests ({len(added)} class), "
                       f"{sum(1 for s in main_steps if s['action'] == 'GRIND')} level-up stops, "
                       f"{tagged} shopping stops, ends at level {p.level}"
                       + (f", {len(quests & db.att_quests)} new-dungeon quests" if quests & db.att_quests else "")
                       + (f", keys: {', '.join(p.keyed)}" if p.keyed else ""))
        if not g.get("branch"):
            # The next part follows on from the first (default) option.
            done, level = p.done_after, p.level
            last_zone = main_steps[-1]["zoneMapId"] if main_steps else last_zone
    # Alternative route choices, now that every later part of the route is known.
    for pend in reversed(pending):
        g, steps = pend["g"], pend["steps"]
        later = set().union(*[q for idx, branch, q in route_quests if idx > pend["index"] and not branch])
        lines = []
        for opt in g["choices"]["options"][1:]:
            osteps, op, oadded = plan_alternative(db, faction, g, opt, pend["start_done"], pend["start_level"],
                                                  pend["from_zone"], pend["class_done"], later, hooks)
            for s in osteps:
                s["choice"] = opt["id"]
            quests = {s["questId"] for s in osteps if s.get("questId")}
            lines.append(f"    or {opt['id']}: {len(osteps)} steps, {len(quests)} quests ({len(oadded)} class), "
                         f"{sum(1 for s in osteps if s['action'] == 'GRIND')} level-up stops, "
                         f"{vd.tag_vendors(vendors, osteps)} shopping stops, ends at level {op.level}")
            steps = steps + osteps
        add_requirements(db, faction, steps, hooks.new_zone_quests())
        out[pend["index"]] = (pend["guide"], steps)
        summary[pend["summary_at"]:pend["summary_at"]] = lines
    parts = hooks.after_route(faction, out)
    parts, notes = dn.add_drop_notes(db, faction, parts, base_done, hooks.drop_note_ok)
    summary.append(f"rare-drop notes: {len(notes)} ({len({(n[1], n[2]) for n in notes})} quests)")
    hooks.drop_notes = notes
    return parts, summary


def build_faction(db, faction, starter_dir, new_zones):
    parts, summary = build_parts(db, faction, starter_dir, new_zones)
    header = layout.header(f"{faction}_Campaign_12_60.lua", "tools/generate.py")
    return header + "\n\n".join(br.to_lua(m, st) for m, st in parts) + "\n", summary


def main():
    ap = argparse.ArgumentParser()
    import starter_dir
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--starter", type=starter_dir.resolve, required=True)
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    db = qd.DB(args.questiedb)
    db.att_data = att_dungeons.load()
    att_dungeons.inject(db, db.att_data)
    forever_class_quests.inject(db)
    new_zones = corrections.load_new_zones()
    for faction in ("Alliance", "Horde"):
        text, summary = build_faction(db, faction, args.starter, new_zones)
        path = layout.write_route(f"{faction}_Campaign_12_60.lua", text, args.out)
        print(f"{faction}: wrote {path.parent.name}/{path.name}")
        for line in summary:
            print("  " + line)
    layout.write_catalog(args.out)


if __name__ == "__main__":
    main()
