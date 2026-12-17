"""Where the campaign's route files live, and the catalog that ties them together.

The campaign ships as seven add-on folders in one zip:

- AetherGuide_Campaign/ (the repo root): EngineCheck.lua and Manifest.lua only,
  so loading it costs next to nothing. Manifest.lua is the catalog: every guide
  id, which family it belongs to and which add-on holds it.
- AetherGuide_Campaign_<Family>/ for each family (campaign, speed, alt,
  hardcore, group, dungeon): that family's route files, load on demand. AetherGuide
  2.0 loads a family when a player picks or resumes one of its guides
  (AetherGuide:EnsureGuideLoaded, AetherGuide:LoadCampaignCatalog); older
  versions load every AetherGuide add-on at login, so the routes still work.

The generators write each route file into its family's folder (route_path) and
then call write_catalog(), which rewrites Manifest.lua and the family TOCs from
the guides in the route files. Run this file on its own to rewrite them, or with
--check to fail when they're out of date (tools/verify.py does that too).
Don't edit Manifest.lua or the family TOCs by hand.
"""
import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ADDON = "AetherGuide_Campaign"

# (family, TOC title, route files), in the catalog's load order.
FAMILIES = [
    ("campaign", "Campaign routes", ["Alliance_Campaign_12_60.lua", "Horde_Campaign_12_60.lua"]),
    ("speed", "Speed routes", ["Speed_Alliance.lua", "Speed_Horde.lua"]),
    ("alt", "Alt routes", ["Alt_Alliance.lua", "Alt_Horde.lua"]),
    ("hardcore", "Hardcore routes", ["Hardcore_Alliance.lua", "Hardcore_Horde.lua"]),
    ("group", "Group routes", ["Group_Alliance.lua", "Group_Horde.lua"]),
    ("dungeon", "Dungeon routes", ["Alliance_Dungeon_Quests.lua", "Horde_Dungeon_Quests.lua"]),
]
# 4.1 route families (routes-41b): duo, hardcore duo, healer, PvP realm, quiet.
FAMILIES += [
    ("duo", "Duo routes", ["Duo_Alliance.lua", "Duo_Horde.lua"]),
    ("hardcoreduo", "Hardcore duo routes", ["HardcoreDuo_Alliance.lua", "HardcoreDuo_Horde.lua"]),
    ("healer", "Healer routes", ["Healer_Alliance.lua", "Healer_Horde.lua"]),
    ("pvp", "PvP realm routes", ["PvP_Alliance.lua", "PvP_Horde.lua"]),
    ("quiet", "Quiet routes", ["Quiet_Alliance.lua", "Quiet_Horde.lua"]),
]
# 4.1 route families (routes-41a): dungeon leveling, no-grind, gathering (Mining or Herbalism).
FAMILIES += [
    ("runs", "Dungeon leveling routes", ["Runs_Alliance.lua", "Runs_Horde.lua"]),
    ("nogrind", "No-grind routes", ["NoGrind_Alliance.lua", "NoGrind_Horde.lua"]),
    ("gather", "Gathering routes", ["Mining_Alliance.lua", "Mining_Horde.lua", "Herbalism_Alliance.lua",
                                    "Herbalism_Horde.lua"]),
]
FAMILY_OF = {name: fam for fam, _, files in FAMILIES for name in files}
# The 12-60 routes (every family but the stand-alone dungeon quest guides).
ROUTE_FAMILIES = ("campaign", "speed", "alt", "hardcore", "group")
ROUTE_FAMILIES += ("duo", "hardcoreduo", "healer", "pvp", "quiet")   # 4.1 routes-41b
ROUTE_FAMILIES += ("runs", "nogrind", "gather")   # 4.1 routes-41a

# The pack's catalog entry, as the engine reads it (AetherGuide.CampaignCatalog,
# RegisterPack). routeSchema is the step-field contract version the routes use. No
# minimumEngine: the engine's version number doesn't say whether it loads families
# on demand, so EngineCheck.lua tests for the functions instead.
# What the campaign's own add-on (the repo root) loads: the engine check, the
# catalog, the "Leveling with friends" setting for the group routes, short sessions
# and the route data (grinding spots, quest chains, pictures; tools/route_data.py).
ROOT_FILES = ["EngineCheck.lua", "Manifest.lua", "Group.lua", "ShortSessions.lua", "RouteData.lua", "GuideChecks.lua"]

PACK_ID = "campaign"
PACK_TITLE = "Complete Campaign (12-60)"
ROUTE_SCHEMA = 1


def addon_of(family):
    """AetherGuide_Campaign_<Family>: the same name the engine builds from the family."""
    return f"{ADDON}_{family[:1].upper()}{family[1:]}"


def folder(family, root=ROOT):
    return pathlib.Path(root) / addon_of(family)


def route_path(name, root=ROOT):
    """Where a route file lives: in its family's add-on folder."""
    if name not in FAMILY_OF:
        raise KeyError(f"{name} isn't a campaign route file (tools/layout.py FAMILIES)")
    return folder(FAMILY_OF[name], root) / name


def files(families=None, root=ROOT):
    """Route file paths, in catalog order, for the given families (default: all)."""
    return [folder(fam, root) / name for fam, _, names in FAMILIES
            if families is None or fam in families for name in names]


def write_route(name, text, root=ROOT):
    """Write a generated route file into its family folder; returns the path.
    The passes that go on top of every generator run (objective counts, the
    level goal and the owner's reviewed DEV14 edits, tools/route_overlay.py;
    then the guide sections and chapter descriptions, tools/section_names.py)
    are applied here, so a regenerated route keeps them."""
    import route_overlay
    import section_names
    text = route_overlay.finish(name, text)
    text = section_names.apply_text(text, FAMILY_OF.get(name))
    path = route_path(name, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def header(name, generator):
    """The first lines of a generated route file."""
    return (f"-- {addon_of(FAMILY_OF[name])}/{name}\n"
            f"-- Generated by {generator} from QuestieDB's Forever data. Edit the generator, not this file.\n"
            "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n")


GUIDE_ID = re.compile(r'RegisterGuide\(\{\s*id\s*=\s*"([^"]+)"')


def guide_ids(path):
    return GUIDE_ID.findall(pathlib.Path(path).read_text())


HEAD_FIELD = re.compile(r'^    (title|shortTitle|description|category|faction)\s*=\s*"((?:[^"\\]|\\.)*)"|^    (minLevel|maxLevel)\s*=\s*(\d+)', re.M)


def guide_info(path):
    """{id: {title, shortTitle, description, category, faction, minLevel, maxLevel}}
    from each guide's header (the lines before its steps), for the menu before a
    family loads. shortTitle and description are the ones tools/section_names.py
    wrote on the guide (the Guides list's name and the detail card's text), copied
    as they are, so an unloaded chapter shows the same as a loaded one."""
    out = {}
    for block in pathlib.Path(path).read_text().split("RegisterGuide({")[1:]:
        m = re.match(r'\s*id\s*=\s*"([^"]+)"', block)
        if not m:
            continue
        head = block.split("\n    steps = {", 1)[0]
        info = {}
        for k1, v1, k2, v2 in HEAD_FIELD.findall(head):
            if k1 and k1 not in info:
                info[k1] = v1
            elif k2 and k2 not in info:
                info[k2] = int(v2)
        out[m.group(1)] = info
    return out


def lua_guide(gid, info):
    parts = []
    for k in ("title", "shortTitle", "description", "category", "faction"):
        if k in info:
            parts.append(f'{k}="{info[k]}"')
    for k in ("minLevel", "maxLevel"):
        if k in info:
            parts.append(f"{k}={info[k]}")
    return f'    ["{gid}"]={{{",".join(parts)}}},'


def version(root=ROOT):
    toc = (pathlib.Path(root) / f"{ADDON}.toc").read_text()
    m = re.search(r"^## Version:\s*(\S+)", toc, re.M)
    if not m:
        raise SystemExit(f"{ADDON}.toc has no '## Version:' line")
    return m.group(1)


def family_toc(family, title, names, ver):
    return (f"## Interface: 16001\n"
            f"## Title: AetherGuide - {title}\n"
            f"## Notes: Part of the AetherGuide campaign. AetherGuide loads it when you pick one of its guides.\n"
            f"## Version: {ver}\n"
            f"## Dependencies: AetherGuide, {ADDON}\n"
            f"## LoadOnDemand: 1\n"
            f"## X-Part-Of: AetherGuide\n"
            f"## X-AetherGuide-Family: {family}\n"
            f"## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon\n"
            f"## Category: Quests & Leveling\n\n"
            + "".join(n + "\n" for n in names))


def manifest(ids_by_family, ver, info=None):
    """Manifest.lua: the catalog the engine reads (same shape as the 2.0 engine
    expects: CampaignCatalog = { families, byId, addons, order } and one
    RegisterPack call listing every guide)."""
    fam_lines = []
    for fam, _, _ in FAMILIES:
        ids = ",".join(f'"{i}"' for i in sorted(ids_by_family[fam]))
        fam_lines.append(f"    {fam}={{{ids}}},")
    order = ",".join(f'"{fam}"' for fam, _, _ in FAMILIES)
    info = info or {}
    guide_lines = [lua_guide(g, info[g]) for fam, _, _ in FAMILIES for g in sorted(ids_by_family[fam]) if g in info]
    return (
        f"-- {ADDON}/Manifest.lua\n"
        "-- Generated by tools/layout.py from the guides in the route files. Edit the generators, not this file.\n"
        "-- The campaign's catalog: which guides there are and which add-on holds each one. No routes load here;\n"
        "-- AetherGuide loads a family's add-on (AetherGuide_Campaign_<Family>) when it needs one of its guides.\n"
        "local E=AetherGuide\n"
        "if not E or E.API_VERSION~=1 then return end\n"
        "local families={\n" + "\n".join(fam_lines) + "\n}\n"
        "-- Each guide's title, short title, description, category, faction and levels: the\n"
        "-- guide menu lists a guide whose family isn't loaded yet, and loads the family when it's picked.\n"
        "local guides={\n" + "\n".join(guide_lines) + "\n}\n"
        "local ids, byId, addons={}, {}, {}\n"
        "for family,list in pairs(families) do\n"
        "    addons[family]=\"AetherGuide_Campaign_\"..family:sub(1,1):upper()..family:sub(2)\n"
        "    for _,id in ipairs(list) do ids[#ids+1]=id; byId[id]=family end\n"
        "end\n"
        "table.sort(ids)\n"
        f"E.CampaignCatalog={{families=families,byId=byId,addons=addons,guides=guides,order={{{order}}}}}\n"
        "if E.RegisterPack then\n"
        f"    E:RegisterPack({{id=\"{PACK_ID}\",addon=\"{ADDON}\",title=\"{PACK_TITLE}\",kind=\"campaign\","
        f"version=\"{ver}\",guides=ids,families=families,routeSchema={ROUTE_SCHEMA}}})\n"
        "end\n")


def expected(root=ROOT):
    """{path: text} for Manifest.lua and every family TOC, from the route files on disk."""
    root = pathlib.Path(root)
    ver = version(root)
    out, ids_by_family, seen, info = {}, {}, {}, {}
    for fam, title, names in FAMILIES:
        ids = []
        for name in names:
            path = folder(fam, root) / name
            if not path.exists():
                raise SystemExit(f"{path.relative_to(root)} is missing: generate it first")
            info.update(guide_info(path))
            for gid in guide_ids(path):
                if gid in seen:
                    raise SystemExit(f"guide id {gid} is in both {seen[gid]} and {name}")
                seen[gid] = name
                ids.append(gid)
        ids_by_family[fam] = ids
        out[folder(fam, root) / f"{addon_of(fam)}.toc"] = family_toc(fam, title, names, ver)
    out[root / "Manifest.lua"] = manifest(ids_by_family, ver, info)
    return out


def write_catalog(root=ROOT, quiet=False):
    """Rewrite Manifest.lua and the family TOCs from the route files. Skipped
    (returns False) when some route file isn't there yet, e.g. when a generator
    writes to a scratch folder."""
    root = pathlib.Path(root)
    if not all(p.exists() for p in files(root=root)) or not (root / f"{ADDON}.toc").exists():
        return False
    for path, text in expected(root).items():
        path.write_text(text)
    if not quiet:
        print(f"wrote Manifest.lua and the {len(FAMILIES)} family TOCs")
    return True


def check(root=ROOT):
    """Problems: Manifest.lua or a family TOC that doesn't match the route files."""
    problems = []
    root = pathlib.Path(root)
    for path, text in expected(root).items():
        if not path.exists():
            problems.append(f"{path.relative_to(root)} is missing (run python3 tools/layout.py)")
        elif path.read_text() != text:
            problems.append(f"{path.relative_to(root)} is out of date (run python3 tools/layout.py)")
    toc = (root / f"{ADDON}.toc").read_text()
    listed = [l.strip() for l in toc.splitlines() if l.strip() and not l.startswith("#")]
    if listed != ROOT_FILES:
        problems.append(f"{ADDON}.toc should load {', '.join(ROOT_FILES)} only (found {listed})")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="only check that they're up to date")
    args = ap.parse_args()
    if args.check:
        problems = check()
        for p in problems:
            print("PROBLEM:", p)
        print("Manifest.lua and the family TOCs are up to date." if not problems else "")
        sys.exit(1 if problems else 0)
    write_catalog()


if __name__ == "__main__":
    main()
