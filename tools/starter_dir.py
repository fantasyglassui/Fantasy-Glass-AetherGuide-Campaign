"""Where the free starter routes are, for every tool that takes --starter.

The campaign counts every quest the starter routes (the engine repo's
AetherGuide_Starter/) hand in as done. Given a folder with no starter route
files in it (the engine repo itself, say), the tools used to carry on as if the
starter routes handed nothing in: the generators planned the starter quests
again and verify.py reported their follow-ups (Westfall, the Barrens) as taken
before their prerequisites. So --starter takes the AetherGuide_Starter folder or
the engine repo that holds it, and stops when neither has starter routes.

quest_ids() reads which quests a route file hands in (or takes) whatever order
a step's fields are in: the engine's starter routes put `section` right after
`action` (engine 65878f1), and a reader that wanted `action = "TURNIN",
questId = N` side by side missed those turn-ins (verify.py then reported the
Barrens' Ak'Zeloth, 809, as taken before Neeru Fireblade, 829).
"""
import argparse
import pathlib
import re

FOLDER = "AetherGuide_Starter"


def resolve(path):
    """The AetherGuide_Starter folder for `path` (that folder, or the engine repo holding it)."""
    p = pathlib.Path(path)
    for cand in (p, p / FOLDER):
        if (cand / f"{FOLDER}.toc").is_file() and any(cand.glob("Alliance_*.lua")) and any(cand.glob("Horde_*.lua")):
            return cand
    raise argparse.ArgumentTypeError(
        f"{path}: no starter routes there (AetherGuide_Starter.toc, Alliance_*.lua and Horde_*.lua); pass the engine repo's {FOLDER} folder")


def quest_ids(text, actions=("TURNIN",)):
    """The questIds of the steps with one of `actions`, one step a line, any field order."""
    want = "|".join(re.escape(a) for a in actions)
    return {int(m) for m in re.findall(r'\{ action = "(?:' + want + r')",[^\n]*?\bquestId = (\d+)', text)}
