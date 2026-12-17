"""Talent trees and leveling builds for the class guides (Dungeons and classes pack).

WoW: Forever only. The data lives in tools/data/forever_talents.json:

TREES: class file name -> tree name (as WoW: Forever's talent window names it)
-> (talent, tier, max rank, required talent). The trees come from the WoW:
Forever talent calculators (timesaver.gg, checked against allthings.how and
warcraft.wiki.gg). The required talent has to be at its max rank before the
first point goes in.

BUILDS: one leveling build per spec, copied from Wowhead's WoW: Forever leveling
guides (the "Talent Order" on each spec's leveling page, level by level from 10).
Each pick is written "<Tree>: <Talent>". A build can stop short of 51 points
where the guide leaves the last points to you (Balance druid). The engine
(TalentOrder.lua) matches the picks to the client's own talent data by name.
validate() checks each build against the tree rules: 5 points in a tree per
tier, ranks, required talents. 9.0 (9025): check_trees() checks the tree data
itself, check_shipped() the builds as the pack ships them, and the data's
"interface" is the client build it was checked for (every TOC must match).

Run it to check every build: python3 tools/packs/talent_builds.py
"""
import sys

CLASS_ORDER = ("WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID")

import json
import pathlib

_DATA = json.loads((pathlib.Path(__file__).resolve().parent.parent / "data" / "forever_talents.json").read_text())

TREES = {cls: {tree: [tuple(t) for t in talents] for tree, talents in c["trees"].items()}
         for cls, c in _DATA["classes"].items()}

# Every build: id, name, default, role, desc, source (the Wowhead page), picks.
BUILDS = {cls: [dict(b) for b in c["builds"]] for cls, c in _DATA["classes"].items()}

SPEC_INFO = {cls: {b["id"]: (b["role"], b["desc"]) for b in bs} for cls, bs in BUILDS.items()}

POINTS = 51          # one per level, 10 to 60
FIRST_LEVEL = 10


def validate(cls, build):
    """Problems with a build (empty when it fits the class's trees), walking the picks in order."""
    trees = TREES.get(cls)
    if not trees:
        return [f"{cls}: no talent trees"]
    problems = []
    picks = build.get("picks") or []
    if len(picks) > POINTS or len(picks) < 30:
        problems.append(f"{len(picks)} picks; a build has at most {POINTS} (levels {FIRST_LEVEL}-{FIRST_LEVEL + POINTS - 1})")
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
            if (tree, requires) not in info:
                # 9.0 (9025): a requirement the tree doesn't have was a KeyError.
                problems.append(f"level {level}: {pick} needs {requires}, which isn't in the {tree} tree")
            else:
                need = info[(tree, requires)][2]
                if rank.get(f"{tree}: {requires}", 0) < need:
                    problems.append(f"level {level}: {pick} needs {requires} at rank {need} first")
        rank[pick] = have + 1
        spent[tree] = spent.get(tree, 0) + 1
    return problems


# 9.0 (9025): the client build the trees and builds were checked for, as the
# add-ons' TOCs give it (## Interface). A new client build means checking them again.
INTERFACE = _DATA.get("interface")
MAX_RANK = 5


def check_trees(cls):
    """Problems with a class's tree data itself: a talent named twice, tiers with a
    gap or not starting at 1, a rank outside 1-5, a required talent that isn't in
    the same tree or sits in a later tier."""
    problems = []
    for tree, talents in (TREES.get(cls) or {}).items():
        names = {}
        for t in talents:
            name, tier, max_rank, requires = t
            if name in names:
                problems.append(f"{cls} {tree}: {name} is listed twice")
            names[name] = t
            if not (isinstance(max_rank, int) and 1 <= max_rank <= MAX_RANK):
                problems.append(f"{cls} {tree}: {name} has max rank {max_rank!r}")
        tiers = sorted({t[1] for t in talents})
        if tiers != list(range(1, len(tiers) + 1)):
            problems.append(f"{cls} {tree}: tiers {tiers} have a gap or don't start at 1")
        for name, tier, _, requires in talents:
            if not requires:
                continue
            if requires not in names:
                problems.append(f"{cls} {tree}: {name} requires {requires}, which isn't in the tree")
            elif names[requires][1] > tier:
                problems.append(f"{cls} {tree}: {name} (tier {tier}) requires {requires} from a later tier")
    return problems


def shipped_builds(pack_dir=None):
    """{class: {build id: (default, picks)}} as the Dungeons and classes pack ships them."""
    import re
    pack_dir = pathlib.Path(pack_dir or pathlib.Path(__file__).resolve().parent.parent.parent
                            / "packs" / "AetherGuide_DungeonsAndClasses")
    out = {}
    for f in sorted(pack_dir.glob("Class_*.lua")):
        cls = f.stem.split("_", 1)[1].upper()
        for m in re.finditer(r'\{ id = "([a-z_]+)", name = "[^"]*", default = (true|false).*?picks = \{([^}]*)\}',
                             f.read_text()):
            picks = re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(3))
            have = out.setdefault(cls, {}).get(m.group(1))
            if have and have != (m.group(2) == "true", picks):
                raise ValueError(f"{f.name}: build {m.group(1)} differs between factions")
            out[cls][m.group(1)] = (m.group(2) == "true", picks)
    return out


def check_shipped(shipped=None):
    """Problems where the shipped builds differ from the data or break the tree rules."""
    shipped = shipped if shipped is not None else shipped_builds()
    problems = []
    for cls in CLASS_ORDER:
        mine = {b["id"]: (bool(b["default"]), list(b["picks"])) for b in BUILDS.get(cls, [])}
        have = shipped.get(cls, {})
        for bid in sorted(set(mine) | set(have)):
            if bid not in have:
                problems.append(f"{cls} {bid}: in the data, not in the pack")
            elif bid not in mine:
                problems.append(f"{cls} {bid}: in the pack, not in the data")
            elif have[bid] != mine[bid]:
                problems.append(f"{cls} {bid}: the pack's picks or default differ from the data")
            else:
                problems += [f"{cls} {bid} (shipped): {p}" for p in validate(cls, {"picks": have[bid][1]})]
    return problems


def toc_interfaces(root=None):
    """{toc path: interface number} for the campaign's add-ons."""
    import re
    root = pathlib.Path(root or pathlib.Path(__file__).resolve().parent.parent.parent)
    out = {}
    for toc in [root / "AetherGuide_Campaign.toc", *root.glob("AetherGuide_Campaign_*/*.toc"), *root.glob("packs/*/*.toc")]:
        m = re.search(r"^## Interface: (\d+)", toc.read_text(), re.M)
        if m:
            out[str(toc.relative_to(root))] = int(m.group(1))
    return out


def main():
    bad = 0
    for cls in CLASS_ORDER:
        for p in check_trees(cls):
            print("TREE " + p)
            bad += 1
    for p in check_shipped():
        print("PACK " + p)
        bad += 1
    wrong = {t: i for t, i in toc_interfaces().items() if i != INTERFACE}
    if wrong:
        print(f"the talent data was checked for interface {INTERFACE}; these add-ons say otherwise: {wrong}")
        bad += 1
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
