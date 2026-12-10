"""Explorer and achievements pack, 4.5 additions (1.3.0).

- Skyborne after the journey (#P2): the Dawn Waker, Forever's secret chain
  that starts on Zephras Isle (AllTheThings' secrets/the dawn waker.lua: every
  spot, item and step), and the Skyborne quests outside the free journey:
  River Ends from a fallen Skyborne in the Western Plaguelands and the
  Galestrider mount quests (AllTheThings' character/mounts.lua).

Positions, item IDs and quest IDs are read from AllTheThings by ID: the
generator stops if one is missing. The notes are our own words for what the
data says; where the data doesn't know (the end of the Dawn Waker, who gives
the epic Galestrider quest) the note says so.

Built by tools/packs/explorer.py.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402

PACK = {"id": "explorer"}
DB = ".contrib/.db/forever"
SKYBORNE = {"race": ["Skyborne"]}


# ---------------------------------------------------------------------------
# Reading AllTheThings by ID
# ---------------------------------------------------------------------------
class ATT:
    def __init__(self, att_root):
        sys.path.insert(0, str(pl.ROOT / "tools"))
        import att_world
        self.root = pathlib.Path(att_root) / DB
        self.uimap = att_world.UIMAP
        self.texts = {}

    def text(self, rel):
        if rel not in self.texts:
            self.texts[rel] = (self.root / rel).read_text()
        return self.texts[rel]

    def block(self, rel, kind, eid):
        """Body of the first `kind(eid, {` in the file (kind: q, o, n, i)."""
        t = self.text(rel)
        m = re.search(r"\b" + kind + r"\(" + str(eid) + r",\s*\{", t)
        if not m:
            raise SystemExit(f"explorer_more: {kind}({eid}) isn't in {rel}")
        i, depth = m.end(), 1
        while depth and i < len(t):
            depth += {"{": 1, "}": -1}.get(t[i], 0)
            i += 1
        return t[m.end():i - 1]

    def points(self, body):
        return [(self.uimap[mp], float(x), float(y)) for x, y, mp in
                re.findall(r"\{\s*([\d.]+),\s*([\d.]+),\s*MAP\.([A-Z_]+)\s*\}", body) if mp in self.uimap]

    def point(self, rel, kind, eid):
        pts = self.points(self.block(rel, kind, eid))
        if not pts:
            raise SystemExit(f"explorer_more: no position for {kind}({eid}) in {rel}")
        return pts[0]


def at(p, **kw):
    s = {"zoneMapId": p[0], "x": round(p[1], 1), "y": round(p[2], 1)}
    s.update(kw)
    return s


def npc_point(db, name):
    for n in db.npcs.values():
        if n["name"] == name:
            for area, pts in (n.get("spawns") or {}).items():
                m = db.area_to_map.get(area)
                if m and pts and pts[0][0] >= 0:
                    return (m, pts[0][0], pts[0][1])
    raise SystemExit(f"explorer_more: no position for {name} in QuestieDB")


def dungeon_entrance(db, name):
    for v in db.dungeons.values():
        if v[0] == name and v[3]:
            z, x, y = v[3][0]
            return (db.area_to_map[z], x, y)
    raise SystemExit(f"explorer_more: no entrance for {name}")


# ---------------------------------------------------------------------------
# P2: Skyborne after the journey
# ---------------------------------------------------------------------------
DAWN = "secrets/the dawn waker.lua"


def dawn_waker(att, db, faction):
    P = lambda kind, eid: att.point(DAWN, kind, eid)  # noqa: E731
    acq = lambda item, p, note, **kw: at(p, action="ACQUIRE", itemId=item, count=1, note=note, **kw)  # noqa: E731
    trav = lambda p, note, **kw: at(p, action="TRAVEL", radius=kw.pop("radius", 15), note=note, **kw)  # noqa: E731
    heirloom = P("o", 676051)
    spirit = P("n", 273642)
    mordent = P("n", 253471)
    steps = [
        trav(heirloom, "The Dawn Waker: a secret chain that starts on Zephras Isle and crosses Kalimdor to "
             "cleanse a befouled water globe. Nobody has found its end yet, so the last steps may change. "
             "Any race can do it.", optional=True, radius=60),
        acq(264908, heirloom, "Ancient Heirloom: Skyborne get it from Coming of Age. Everyone else loots it "
            "here, on the top floor of the building. Keep it: later steps only work while you wear it."),
        acq(272313, P("o", 676059), "Ancient Hilt: in the Ruins of Ban'aethal, use a Night Watchman's Torch "
            "here to uncover it. The hilt starts The Ancient Hilt."),
        acq(276188, P("n", 259012), "Eluvi'ana: bring the hilt to Ealaane Nimbuswalker. Then find the Ancient "
            "Skyborne Blade (it moves between several spots on the island) and bring it to her."),
    ]
    if faction == "Alliance":
        steps.append(acq(279275, P("i", 279275), "Clouded Water Globe: put together 20 Mathystral Amulet "
                         "Fragments from the naga in the Ruins of Mathystra, use the amulet to call Baron "
                         "Marinous and loot the globe from him."))
        steps.append(at(npc_point(db, "Onu"), action="TRAVEL", radius=10,
                        note="Hand the globe to Onu in the Grove of the Ancients, then talk to him again to get "
                             "it back."))
    else:
        steps.append(acq(16782, dungeon_entrance(db, "Blackfathom Deeps"), "Strange Water Globe: it drops from "
                         "Baron Aquanis inside Blackfathom Deeps.", dungeon="Blackfathom Deeps"))
        steps.append(at(npc_point(db, "Je'neu Sancrea"), action="TRAVEL", radius=10,
                        note="Hand the globe to Je'neu Sancrea at Zoram'gar Outpost, then talk to him again to "
                             "get it back."))
    steps += [
        trav(spirit, "Zoram Strand: wear the Ancient Heirloom and carry your water globe here. The Highborne "
             "Spirit appears and sends you to the Tower of Althalaxx."),
        acq(282406, P("n", 3660), "Azsharan Key: kill Athrikus Narassin at the top of the Tower of Althalaxx."),
        acq(282404, P("o", 676349), "Narassin's Tome: open the strongbox behind Narassin with the Azsharan Key."),
        trav(spirit, "Back to the Highborne Spirit on Zoram Strand (wear the heirloom)."),
        trav(mordent, "Mordent Evenshade in Shen'dralas: bring the Ancient Hilt, Eluvi'ana and Narassin's Tome. "
             "He names three things that can cleanse the globe: the Star of Elune, an Abyssal Mote and the "
             "Tears of Anguish.", radius=10),
        acq(282548, P("i", 282548), "Star of Elune: the Shen'dralar Vault on the ground floor of the ogre temple "
            "in southern Feralas, and the four Ancient Switches around it, only show while you wear the Ancient "
            "Heirloom. Four players throw the switches at the same time so a fifth can open the vault.",
            groupSize=5),
        acq(282547, P("i", 282547), "Abyssal Mote: loot it from the Abyssal Chest under the water here. It "
            "only opens once you've finished the chain that ends with Azsharite."),
        acq(282431, P("i", 282431), "Tears of Anguish: they drop from the Highborne ghosts at Lake Kel'theril "
            "after you've spoken with Mordent Evenshade. Not every ghost drops them."),
        acq(282699, P("o", 677445), "Cleansed Water Globe: bring the three items and your globe to the Shrine of "
            "Coalescence, then use the globe from your bags."),
        trav(mordent, "Show the Cleansed Water Globe to Mordent Evenshade. He sends you to Prince Tortheldrin "
             "in Dire Maul.", radius=10),
        trav(dungeon_entrance(db, "Dire Maul"), "Prince Tortheldrin, inside Dire Maul, speaks of two blades, "
             "Eluvi'ana and Eluvi'tor, and only tells more to those Honored in his court. The next step likely "
             "needs Honored with the Shen'dralar; nobody has solved it yet.", optional=True, radius=30,
             dungeon="Dire Maul"),
    ]
    pl.check_coords(steps)
    g = {"id": f"skyborne_dawn_waker_{faction.lower()}", "title": "The Dawn Waker (Skyborne secret chain)",
         "category": "Skyborne", "pack": PACK["id"], "faction": faction, "minLevel": 1, "maxLevel": 60,
         "protected": True}
    return g, steps


def skyborne_more(att, faction):
    mounts = "character/mounts.lua"
    wpl = "zones/eastern kingdoms/western plaguelands.lua"
    river = att.point(wpl, "q", 7790)
    steps = [
        at(river, action="TRAVEL", radius=60, optional=True,
           note="Skyborne after the journey: the Skyborne quests the free Skyborne journey doesn't route. Play the "
                "journey (Starter Zones) for your racial quests up to 30."),
        at(river, action="ACCEPT", questId=7790, minLevel=53,
           note="Accept River Ends from a fallen Skyborne in the Western Plaguelands. It leads into the Eastern "
                "Plaguelands."),
        at(river, action="TURNIN", questId=7790, gameWaypoint=True,
           note="Turn in River Ends: the game's quest marker shows where."),
    ]
    if faction == "Horde":
        genn = att.point(mounts, "q", 96996)
        steps += [
            at(genn, action="ACCEPT", questId=96996, minLevel=40, **SKYBORNE,
               note="Skyborne: accept Your First Riding Galestrider from Genn Fairweather on Zephras Isle. Pick one "
                    "of the three Galestriders beside him."),
            at(genn, action="TURNIN", questId=96996, gameWaypoint=True, **SKYBORNE,
               note="Skyborne: turn in Your First Riding Galestrider."),
        ]
    swift = att.point(mounts, "q", 99216)
    steps.append(at(swift, action="TRAVEL", radius=15, optional=True, **SKYBORNE,
                    note="Skyborne at 60: An Epic Ride gives a swift Galestrider (Empyrean, Stormy or Umber); the "
                         "three stand here on Zephras Isle. The data doesn't say who offers the quest yet."))
    pl.check_coords(steps)
    g = {"id": f"skyborne_more_{faction.lower()}", "title": "Skyborne after the journey", "category": "Skyborne",
         "pack": PACK["id"], "faction": faction, "minLevel": 30, "maxLevel": 60, "protected": True}
    return g, steps


def skyborne_files(att_root, db, report):
    att = ATT(att_root)
    out = []
    for faction in ("Alliance", "Horde"):
        guides = [dawn_waker(att, db, faction), skyborne_more(att, faction)]
        for g, s in guides:
            report.append(f"{faction} {g['title']}: {len(s)} steps")
        out.append((f"Skyborne_{faction}.lua", guides))
    return out


# ---------------------------------------------------------------------------
# P22: lore chains
# ---------------------------------------------------------------------------
def lore_chain_files(db, att_world, report):
    """One guide per chain and faction (tools/data/lore_chains.json): the chain
    in story order (packlib's Router: each quest after the ones it needs), with
    our own story notes on the intro, on some pickups and on the last turn-in."""
    import json
    data = json.loads((pl.ROOT / "tools" / "data" / "lore_chains.json").read_text())
    out = []
    for faction in ("Alliance", "Horde"):
        guides = []
        for c in data["chains"]:
            if faction not in c["factions"]:
                continue
            r = pl.Router(db, faction, att_world=att_world)
            order = r.closure(c["last"])
            if not set(c["last"]) <= set(order):
                raise SystemExit(f"lore chain {c['key']}: {c['last']} can't be routed for {faction}: {r.skipped}")
            steps = r.route(order)
            notes = {int(k): v for k, v in c["notes"].items()}
            for s in steps:
                q = s.get("questId")
                if s["action"] == "ACCEPT" and q in notes:
                    s["note"] = "Story: " + notes[q] + " " + s.get("note", "")
                if s["action"] == "TURNIN" and q in c["last"]:
                    s["note"] = (s.get("note", "") + " Story: " + c["end"]).strip()
            pl.add_requirements(db, faction, steps)
            pl.check_coords(steps)
            first = steps[0]
            steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                             "radius": 60, "optional": True,
                             "note": f"{c['title']}, as a story: {c['intro']} {len(order)} quests, in story order."})
            lo = min(((db.quest(q) or {}).get("requiredLevel") or 1) for q in order)
            hi = max(((db.quest(q) or {}).get("questLevel") or lo) for q in order)
            g = {"id": f"lore_{c['key']}_{faction.lower()}", "title": f"Lore: {c['title']}",
                 "category": "Lore chains", "pack": PACK["id"], "faction": faction, "minLevel": max(1, lo),
                 "maxLevel": min(60, max(lo, hi)), "protected": True}
            guides.append((g, steps))
            report.append(f"{faction} lore chain {c['title']}: {len(order)} quests, {len(steps)} steps")
        out.append((f"Lore_{faction}.lua", guides))
    return out


# ---------------------------------------------------------------------------
# P23: world map secrets
# ---------------------------------------------------------------------------
def file_zone(att, rel):
    m = re.search(r"maproot\((?:MAP\.(?:EASTERN_KINGDOMS|KALIMDOR),\s*)?MAP\.([A-Z_]+)", att.text(rel))
    return att.uimap.get(m.group(1)) if m else None


def secret_point(att, db, s):
    """Where a secret is, from AllTheThings (never guessed)."""
    if s.get("dungeon"):
        return dungeon_entrance(db, s["dungeon"])
    rel, kind, eid = s["ref"]
    if s.get("desc") or s.get("comment"):
        if s.get("comment"):
            m = re.search(r"\b" + kind + r"\(" + str(eid) + r",\s*\{\s*--([^\n]*)", att.text(rel))
            text = m.group(1) if m else ""
        else:
            m = re.search(r'description\s*=\s*"([^"]*)"', att.block(rel, kind, eid))
            text = m.group(1) if m else ""
        pairs = re.findall(r"(\d+\.\d+),\s*(\d+\.\d+)", text)
        n = 1 if s.get("desc") in (True, None) else int(s["desc"])
        zone = file_zone(att, rel)
        if len(pairs) < n or not zone:
            raise SystemExit(f"map secrets: no position in the text of {kind}({eid}) in {rel}")
        return (zone, float(pairs[n - 1][0]), float(pairs[n - 1][1]))
    return att.point(rel, kind, eid)


def load_secrets(att, db):
    import json
    data = json.loads((pl.ROOT / "tools" / "data" / "map_secrets.json").read_text())
    out = []
    for s in data["secrets"]:
        out.append(dict(s, point=secret_point(att, db, s)))
    return out


def secret_guides(att, db, report):
    from explorer import CAPITALS
    secrets = load_secrets(att, db)
    files = []
    for faction in ("Alliance", "Horde"):
        enemy = CAPITALS["Horde" if faction == "Alliance" else "Alliance"]
        steps, group = [], None
        for s in secrets:
            p = s["point"]
            head = f"{s['group']}: " if s["group"] != group else ""
            group = s["group"]
            kw = {"dungeon": s["dungeon"]} if s.get("dungeon") else {}
            if p[0] in enemy:
                kw.update(optional=True, warn="Enemy city: guards will attack you.")
            note = f"{head}{s['name']}. {s['note']}"
            if s.get("item"):
                steps.append(at(p, action="ACQUIRE", itemId=s["item"], count=1, note=note, **kw))
            else:
                steps.append(at(p, action="TRAVEL", radius=10, note=note, **kw))
        pl.check_coords(steps)
        first = steps[0]
        steps.insert(0, at((first["zoneMapId"], first["x"], first["y"]), action="TRAVEL", radius=60, optional=True,
                           note="World secrets: hidden spots the data knows about, a group at a time: the Scarlet "
                                "Banner's four echoes, two keys and what they open, a knife in the Undercity, two "
                                "hidden paths, three unexplained triggers and the Dawn Waker's hidden places. "
                                "They're marked on your world map too."))
        g = {"id": f"secrets_world_{faction.lower()}", "title": "World secrets", "category": "World secrets",
             "pack": PACK["id"], "faction": faction, "minLevel": 1, "maxLevel": 60, "protected": True}
        report.append(f"{faction} World secrets: {len(secrets)} spots")
        files.append((f"Secrets_{faction}.lua", [(g, steps)]))
    return files, secrets


def secrets_lua(secrets):
    """Secrets.lua: the spots as world map pins (engine 4.5 MapSecrets.lua);
    older engines skip the file."""
    by_map = {}
    for s in secrets:
        m, x, y = s["point"]
        by_map.setdefault(m, []).append("{ x = %s, y = %s, name = %s, note = %s }" % (
            round(x, 1), round(y, 1), pl.val(s["name"]), pl.val(s["note"])))
    out = ["if not AetherGuide.RegisterMapSecrets then return end", "", "AetherGuide:RegisterMapSecrets({"]
    for m in sorted(by_map):
        out.append(f"    [{m}] = {{ " + ", ".join(by_map[m]) + " },")
    out.append("})")
    return "\n".join(out)
