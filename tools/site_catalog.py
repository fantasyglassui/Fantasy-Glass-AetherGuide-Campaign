"""The website's guide catalog (site/guides.json in the engine repo).

Every guide AetherGuide ships, free and paid: its name, where it comes from (the
free add-on, a campaign route family or a guide pack), faction, levels, how many
steps, quests and zones, a few tags, and two badges:

  reference  every step was checked against QuestieDB and AllTheThings
             (tools/audit_guides.py) and nothing was found
  gameplay   someone played the guide through in game (tools/data/played.json,
             kept by hand: {"guide_id": {"date": "2026-12-10", "by": "DustyMouse"}})

Only names and counts leave the repo: no step text, positions or notes.

    python3 tools/site_catalog.py --questiedb ../Questie --engine ../Fantasy-Glass-AetherGuide \
        --out ../Fantasy-Glass-AetherGuide/site/guides.json
"""
import argparse
import collections
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))
import audit_guides  # noqa: E402
import layout  # noqa: E402
import questdata as qd  # noqa: E402
import routes  # noqa: E402
import verify  # noqa: E402
import verify_packs  # noqa: E402

FAMILY_TITLES = {fam: title.replace(" routes", "") for fam, title, _ in layout.FAMILIES}
FAMILY_TITLES["campaign"] = "Campaign"
FAMILY_TITLES["dungeon"] = "Dungeon quests"
PACK_TITLES = {
    "AetherGuide_Battlegrounds": "Battlegrounds", "AetherGuide_DungeonsAndClasses": "Dungeons and classes",
    "AetherGuide_Endgame": "Endgame", "AetherGuide_Explorer": "Explorer and achievements",
    "AetherGuide_ForeverExtras": "Forever extras", "AetherGuide_Gold": "Gold maker",
    "AetherGuide_MountsPets": "Mounts and pets", "AetherGuide_Professions": "Professions",
    "AetherGuide_Treasure": "Treasure and rare hunter", "AetherGuide_WorldEvents": "World events",
}
ZONES = {**routes.ZONE_NAMES, 2521: "Zephras Isle"}
GROUP_FAMILIES = {"group", "duo", "hardcoreduo"}
HARDCORE_FAMILIES = {"hardcore", "hardcoreduo"}
SHORT_STEPS = 60


def summary(g, source, product, family=None):
    steps = g["steps"]
    quests = {s["questId"] for s in steps if s.get("questId")}
    zones = []
    for s in steps:
        z = ZONES.get(s.get("zoneMapId"))
        if z and z not in zones:
            zones.append(z)
    tags = []
    if family in GROUP_FAMILIES or re.search(r"\b(group|duo|raid|premade)\b", g["title"], re.I):
        tags.append("group")
    else:
        tags.append("solo")
    if family in HARDCORE_FAMILIES:
        tags.append("hardcore")
    if len(steps) <= SHORT_STEPS:
        tags.append("short")
    lo, hi = g.get("minLevel"), g.get("maxLevel")
    return {"id": g["id"], "title": g["title"], "source": source, "product": product,
            "faction": g.get("faction") or "Both", "levels": [lo, hi] if lo and hi else None,
            "steps": len(steps), "quests": len(quests), "zones": zones[:6], "moreZones": max(0, len(zones) - 6),
            "tags": tags}


def collect(engine):
    out = []
    for path in layout.files():
        fam = layout.FAMILY_OF[path.name]
        for g in verify.load_guides(path):
            out.append(summary(g, "campaign", FAMILY_TITLES[fam], fam))
    for path in sorted(p for p in (ROOT / "packs").glob("*/*.lua") if p.name != "Pack.lua"):
        guides, _ = verify_packs.load([path])
        for g in guides:
            out.append(summary(g, "pack", PACK_TITLES[path.parent.name]))
    if engine:
        for path in sorted((engine / "AetherGuide_Starter").glob("*.lua")):
            for g in verify.load_guides(path):
                out.append(summary(g, "free", "Free starting zones"))
    seen, unique = set(), []
    for g in out:                          # a guide registered by two files counts once
        if g["id"] not in seen:
            seen.add(g["id"])
            unique.append(g)
    return unique


def audited(questiedb, engine):
    """Guide ids the audit looked at, and those it found something in."""
    db = qd.DB(questiedb)
    a = audit_guides.Audit(db, engine)
    starter_done = set()
    if engine:
        for p in (engine / "AetherGuide_Starter").glob("*.lua"):
            starter_done |= {int(m) for m in re.findall(r'action = "(?:TURNIN|ACCEPT)", questId = (\d+)', p.read_text())}
    a.campaign_done = set()
    for p in (ROOT / "AetherGuide_Campaign_Campaign").glob("*.lua"):
        a.campaign_done |= {int(m) for m in re.findall(r'action = "TURNIN", questId = (\d+)', p.read_text())}
    a.run(starter_done)
    flagged = set()
    for items in a.findings.values():
        for _kind, where, _text in items:
            flagged.add(str(where).split(" ")[0])
    return flagged


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questiedb", required=True)
    ap.add_argument("--engine", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    engine = pathlib.Path(args.engine)
    guides = collect(engine)
    flagged = audited(args.questiedb, engine)
    played_path = ROOT / "tools" / "data" / "played.json"
    played = json.loads(played_path.read_text()) if played_path.is_file() else {}
    for g in guides:
        g["badges"] = []
        if g["id"] not in flagged:
            g["badges"].append("reference")
        if g["id"] in played:
            g["badges"].append("gameplay")
            g["played"] = played[g["id"]].get("date")
    # The add-on shows the same badges (5.0 #30): GuideChecks.lua in the campaign
    # (campaign and pack guides) and in the engine's starter routes (free guides).
    def checks_lua(ids, played_map):
        def q(x):
            return '"' + str(x).replace('\\', '\\\\').replace('"', '\\"') + '"'
        lines = ["-- Which guides passed the quest data check and which were played through.",
                 "-- Built by the campaign repo's tools/site_catalog.py; don't edit.",
                 "if not (AetherGuide and AetherGuide.RegisterGuideChecks) then return end",
                 "AetherGuide:RegisterGuideChecks({"]
        lines += [f"    {q(i)}," for i in sorted(ids)]
        lines.append("}, {")
        lines += [f"    [{q(i)}] = {q(d)}," for i, d in sorted(played_map.items())]
        lines.append("})")
        return "\n".join(lines) + "\n"
    paid = [g for g in guides if g["source"] != "free"]
    free = [g for g in guides if g["source"] == "free"]
    (ROOT / "GuideChecks.lua").write_text(checks_lua([g["id"] for g in paid if "reference" in g["badges"]],
        {g["id"]: g["played"] for g in paid if g.get("played")}), encoding="utf-8")
    (engine / "AetherGuide_Starter" / "GuideChecks.lua").write_text(checks_lua([g["id"] for g in free if "reference" in g["badges"]],
        {g["id"]: g["played"] for g in free if g.get("played")}), encoding="utf-8")
    order = {"free": 0, "campaign": 1, "pack": 2}
    guides.sort(key=lambda g: (order[g["source"]], g["product"], (g["levels"] or [0])[0], g["title"]))
    counts = collections.Counter(g["source"] for g in guides)
    doc = {"built": datetime.date.today().isoformat(), "total": len(guides), "counts": dict(counts),
           "guides": guides}
    pathlib.Path(args.out).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(guides)} guides ({dict(counts)}), {sum('reference' in g['badges'] for g in guides)} reference-verified, "
          f"{sum('gameplay' in g['badges'] for g in guides)} gameplay-verified")


if __name__ == "__main__":
    main()
