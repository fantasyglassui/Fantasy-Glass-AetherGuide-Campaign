"""Skyborne journey pack (3.0): the Skyborne story after Zephras Isle.

Every quest AllTheThings' Forever data limits to the Skyborne (outside Zephras
Isle itself, which the free starter route covers), per faction, in level order
with each chain kept together: arriving in Azeroth (Dalaran for the High Order,
Mulgore for the Skyshapers), meeting your faction's leaders, the road to your
first leveling zone, the Skyborne druid and shaman quests, the Great Windborne
Cat Spirit in Moonglade, and the Supreme Magister's and Call of Air quests at
30. Objectives are named from the quest text; turn-ins go to the next quest's
giver or back to the giver (gameWaypoint, so the game's own marker leads).

    python3 tools/packs/skyborne.py --att ../AllTheThings --att-world tools/data/att_world.json
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402

PACK = {"id": "skyborne", "title": "Skyborne journey", "version": "1.0.0", "kind": "pack",
        "addon": "AetherGuide_Skyborne", "routeSchema": 2, "author": "Fantasy Glass UI"}
FOLDER = "AetherGuide_Skyborne"
CATEGORY = "Skyborne journey"
OUT = pl.ROOT / "packs" / FOLDER
DB = ".contrib/.db/forever"
# The quests that take each faction off Zephras Isle (the starter route ends on them).
ARRIVAL = {"Alliance": [94947, 93963], "Horde": [95350, 93739]}
MOUNT_FILE = "character/mounts.lua"           # the Mounts and pets pack has these
SIDE = {"SKYBORNE_ALLIANCE": "Alliance", "SKYBORNE_HORDE": "Horde"}
CLASS_HINTS = [(re.compile(r"Child of Nature|Moonglade|Cat Spirit|To Darnassus|To Thunder Bluff"), "DRUID"),
               (re.compile(r"Call of (Fire|Air|Earth|Water)"), "SHAMAN")]


def blocks(text):
    out = {}
    for m in re.finditer(r"\bq\((\d+),\s*\{", text):
        i, depth = m.end(), 1
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        out.setdefault(int(m.group(1)), text[m.end():i - 1])
    return out


def objectives(body, uimap):
    out = []
    for m in re.finditer(r"objective\(\d+,\s*\{\s*--\s*([^\n]+)\n(.*?)\}\),", body, re.S):
        c = re.search(r"coord\s*=\s*\{\s*([\d.]+),\s*([\d.]+),\s*MAP\.([A-Z_]+)", m.group(2))
        pt = (uimap[c.group(3)], float(c.group(1)), float(c.group(2))) if c and c.group(3) in uimap else None
        out.append((m.group(1).strip(), pt))
    return out


def say(text):
    m = re.match(r"0/(\d+)\s+(.+?)\s+slain$", text)
    if m:
        return f"kill {m.group(2)}" if m.group(1) == "1" else f"kill {m.group(1)} {m.group(2)}"
    m = re.match(r"0/(\d+)\s+(.+)$", text)
    if m:
        return m.group(2) if m.group(1) == "1" else f"{m.group(1)} {m.group(2)}"
    return text


def build(att_root, aw):
    sys.path.insert(0, str(pl.ROOT / "tools"))
    import att_world
    uimap = att_world.UIMAP
    texts = {}
    report, files = [], []
    for faction in ("Alliance", "Horde"):
        qs = {}
        for q in aw.values():
            races = q["races"] or []
            mine = any(SIDE.get(r) == faction for r in races) and all(
                SIDE.get(r, faction) == faction or not r.startswith("SKYBORNE") for r in races)
            arrival = q["id"] in ARRIVAL[faction]
            if (arrival or (mine and "zephras" not in q["file"])) and q["file"] != MOUNT_FILE:
                if q["points"] and (q["faction"] in (None, faction)):
                    qs[q["id"]] = q
        # Level order, each chain right after what it needs.
        done, order = set(), []

        def place(qid, stack=()):
            if qid in done or qid not in qs or qid in stack:
                return
            for p in qs[qid]["pre"]:
                place(p, stack + (qid,))
            done.add(qid)
            order.append(qid)
        for qid in sorted(qs, key=lambda i: (qs[i]["minLevel"] or 0, i)):
            place(qid)
        followers = {}
        for q in qs.values():
            for p in q["pre"]:
                followers.setdefault(p, []).append(q)
        steps = []
        for qid in order:
            q = qs[qid]
            f = q["file"]
            if f not in texts:
                texts[f] = blocks((pathlib.Path(att_root) / DB / f).read_text())
            objs = objectives(texts[f].get(qid, ""), uimap)
            cls = next((c for rx, c in CLASS_HINTS if rx.search(q["name"])), None)
            extra = {"class": cls} if cls else {}
            g = q["points"][0]
            gname = re.sub(r"\s*<[^>]*>", "", q["giverName"] or "")
            who = f" from {gname}" if gname else ""
            prefix = {"DRUID": "Druid: ", "SHAMAN": "Shaman: "}.get(cls, "")
            steps.append({"action": "ACCEPT", "questId": qid, "zoneMapId": g[0], "x": g[1], "y": g[2], **extra,
                          "note": f"{prefix}Accept {q['name']}{who}."})
            if objs:
                spot = next((p for _, p in objs if p), None) or g
                what = [say(t) for t, _ in objs]
                todo = what[0] if len(what) == 1 else ", ".join(what[:-1]) + " and " + what[-1]
                steps.append({"action": "COMPLETE", "questId": qid, "zoneMapId": spot[0], "x": spot[1], "y": spot[2],
                              **extra, **({} if any(p for _, p in objs) else {"gameWaypoint": True}),
                              "note": f"{prefix}{q['name']}: {todo}."})
            nxt = [x for x in followers.get(qid, []) if x["giverName"]]
            t, to = (nxt[0]["points"][0], nxt[0]["giverName"]) if nxt else (g, None)
            to = re.sub(r"\s*<[^>]*>", "", to or "")
            steps.append({"action": "TURNIN", "questId": qid, "zoneMapId": t[0], "x": t[1], "y": t[2], **extra,
                          "gameWaypoint": True, "note": f"{prefix}Turn in {q['name']}" + (f" to {to}." if to else
                                                                     ": the game's quest marker shows where.")})
        if not steps:
            continue
        first = steps[0]
        side = "High Order" if faction == "Alliance" else "Skyshaper"
        steps.insert(0, {"action": "TRAVEL", "zoneMapId": first["zoneMapId"], "x": first["x"], "y": first["y"],
                         "radius": 60, "optional": True,
                         "note": f"The Skyborne journey ({side}): your story after Zephras Isle, from arriving in "
                                 f"Azeroth to the Skyborne quests at 30. Play it alongside your leveling route: "
                                 f"each quest shows when you reach its level."})
        report.append(f"{faction}: {len(order)} quests, {len(steps)} steps")
        g = {"id": f"skyborne_{faction.lower()}_journey", "title": f"Skyborne journey ({side})", "category": CATEGORY,
             "pack": PACK["id"], "faction": faction, "minLevel": 7, "maxLevel": 60, "protected": True}
        files.append((f"Skyborne_{faction}.lua", [(g, steps)]))
    return files, report


def write_pack(files):
    OUT.mkdir(parents=True, exist_ok=True)
    gen = "tools/packs/skyborne.py"
    ids, names = [], []
    for fname, guides in files:
        body = "\n\n".join(pl.guide_lua(g, s) for g, s in guides)
        (OUT / fname).write_text(pl.file_header(f"{FOLDER}/{fname}", gen) + body + "\n")
        ids += [g["id"] for g, _ in guides]
        names.append(fname)
    (OUT / "Pack.lua").write_text(pl.file_header(f"{FOLDER}/Pack.lua", gen) + pl.pack_lua(PACK, ids) + "\n")
    toc = ["## Interface: 16001", "## Title: AetherGuide - Skyborne journey",
           "## Notes: The Skyborne story after Zephras Isle: arriving in Azeroth, the class and Skyborne quests.",
           "## Author: Jon", f"## Version: {PACK['version']}", "## Dependencies: AetherGuide", "## X-Part-Of: AetherGuide",
           "## X-AetherGuide-MinEngine: 30000", "## LoadOnDemand: 1",
           "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon", "", "## Category: Quests & Leveling", ""]
    (OUT / f"{FOLDER}.toc").write_text("\n".join(toc + names + ["Pack.lua"]) + "\n")
    (OUT / "THIRD_PARTY_NOTICES.txt").write_text(
        "AetherGuide Skyborne journey pack: third-party data\n\n"
        "The Skyborne quests, their givers, positions and objectives come from\n"
        "AllTheThings' Forever data (MIT licence, https://github.com/ATTWoWAddon/AllTheThings).\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--att", required=True)
    ap.add_argument("--att-world", required=True)
    args = ap.parse_args()
    aw = json.loads(pathlib.Path(args.att_world).read_text())["quests"]
    files, report = build(args.att, aw)
    write_pack(files)
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
