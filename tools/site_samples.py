"""Samples for the website's Try a route page (site/try.html in the engine repo).

For the campaign and each guide pack: one guide (Alliance), its longest run of
steps in one zone among the first 200, up to 10 steps (action, x, y, note).
Prints the JSON that try.html's SAMPLES holds.

    python3 tools/site_samples.py > samples.json
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))
from lupa import LuaRuntime  # noqa: E402
import routes  # noqa: E402

NAMES = {**routes.ZONE_NAMES, 2521: "Zephras Isle"}
PICKS = [("campaign", "The 12-60 campaign", "AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua", "campaign_alliance_westfall_12_20"),
         ("group", "The campaign with friends", "AetherGuide_Campaign_Group/Group_Alliance.lua", "group_alliance_duskwood_20_30"),
         ("professions", "Professions", "packs/AetherGuide_Professions/GatheringRoutes.lua", None),
         ("gold", "Gold maker", "packs/AetherGuide_Gold/Gold_Alliance.lua", "gold_alliance_10_20"),
         ("battlegrounds", "Battlegrounds", "packs/AetherGuide_Battlegrounds/Battlegrounds_Alliance.lua", "bg_alliance_gear_29"),
         ("mounts_pets", "Mounts and pets", "packs/AetherGuide_MountsPets/MountsPets_Alliance.lua", "pets_alliance"),
         ("explorer", "Explorer and achievements", "packs/AetherGuide_Explorer/Explorer_Alliance.lua", None),
         ("treasure", "Treasure and rare hunter", "packs/AetherGuide_Treasure/Treasure_Alliance.lua", "treasure_alliance_ek_high"),
         ("world_events", "World events", "packs/AetherGuide_WorldEvents/WorldEvents_Alliance.lua", "events_alliance_lunar_festival"),
         ("endgame", "Endgame", "packs/AetherGuide_Endgame/Alliance_Endgame.lua", None),
         ("dungeons_classes", "Dungeons and classes", "packs/AetherGuide_DungeonsAndClasses/Class_Druid.lua", None),
         ]


def load(path):
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('guides={} AetherGuide={API_VERSION=1} function AetherGuide:RegisterGuide(g) table.insert(guides,g) end '
                'setmetatable(AetherGuide,{__index=function(_,k) if type(k)=="string" and k:match("^Register") then '
                'return function() end end end})')
    lua.execute(path.read_text())
    return lua.globals().guides


def main():
    out = []
    for key, title, f, gid in PICKS:
        p = ROOT / f
        files = [p] if p.is_file() else [x for x in sorted(p.glob("*.lua"))
                                         if x.name != "Pack.lua" and "Horde" not in x.name]
        # The first file that registers the guide (some pack files only hold data).
        g = next(gg for x in files for gg in load(x).values() if gid is None or gg.id == gid)
        steps = [s for s in g.steps.values() if s.zoneMapId and not (s.action == "TRAVEL" and s.optional and s.radius == 60)]
        best, cur = [], []
        for s in steps[:200]:
            if cur and s.zoneMapId != cur[-1].zoneMapId:
                best, cur = (cur if len(cur) > len(best) else best), []
            cur.append(s)
        best = cur if len(cur) > len(best) else best
        run = best[:10]
        out.append({"key": key, "title": title, "guide": g.title, "zone": NAMES.get(run[0].zoneMapId, "Azeroth"),
                    "steps": [{"a": s.action, "x": float(s.x), "y": float(s.y), "n": re.sub(r"\s+", " ", s.note)} for s in run]})
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
