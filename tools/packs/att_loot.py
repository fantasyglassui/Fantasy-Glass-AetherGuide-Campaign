"""Who drops what in AllTheThings' Forever dungeon files (read as text, never run).

    drops(path) -> [Drop(item, source, npc, encounter, object, name)]

source is "boss" (an n(<npc id>) or e(<encounter>) header with a creature), "trash"
(n(ZONE_DROPS), with the creatures from the item's own cr/crs), "bosses"
(n(COMMON_BOSS_DROPS)), "group" (another n(<TOKEN>) block, such as THE_FOUR_HORSEMEN;
name is the token) or "object" (o(<object id>), such as a chest). Items in quests,
vendors, factions, achievements and professions are left out: they aren't drops.
"""
import pathlib
import re
from dataclasses import dataclass, field

TOKEN = re.compile(r"""
    (?P<bcomment>--\[(?P<eq>=*)\[.*?\](?P=eq)\])
  | (?P<comment>--[^\n]*)
  | (?P<string>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')
  | (?P<head>\b(?P<fn>[A-Za-z_]\w*)\(\s*(?P<arg>[\w.]+)\s*,\s*\{)
  | (?P<item>\bi\(\s*(?P<iid>\d+)\s*\))
  | (?P<crs>\bcrs\s*=\s*\{)
  | (?P<cr>\b(?:cr|creatureID)\s*=\s*(?P<crid>\d+))
  | (?P<open>\{)
  | (?P<close>\})
  | (?P<num>\b\d+\b)
""", re.S | re.X)

SKIP = {"QUESTS", "VENDORS", "FACTIONS", "ACHIEVEMENTS", "PROFESSIONS", "REWARDS", "COMMON_VENDOR_ITEMS",
        "SPECIAL", "HOLIDAYS"}
SKIP_FN = {"q", "ach", "faction", "prof", "r", "cl", "objective", "title", "achievement", "petbattle"}


@dataclass
class Node:
    fn: str = None
    arg: str = None
    parent: "Node" = None
    name: str = None
    line: int = 0
    creatures: list = field(default_factory=list)
    items: list = field(default_factory=list)   # (item id, own creatures)


@dataclass
class Drop:
    item: int
    source: str
    npc: int = None
    encounter: int = None
    object: int = None
    name: str = None
    creatures: tuple = ()


def walk(text):
    """Every header node with its items, in file order."""
    out = []
    root = Node(fn="root")
    cur = root
    line = 1
    pos = 0
    for m in TOKEN.finditer(text):
        line += text.count("\n", pos, m.start())
        pos = m.start()
        k = m.lastgroup
        if k in ("bcomment", "string", "eq"):
            continue
        if k == "comment":
            if cur.name is None and cur.line == line:
                cur.name = m.group().lstrip("-").strip()
            continue
        if k == "head":
            cur = Node(fn=m.group("fn"), arg=m.group("arg"), parent=cur, line=line)
            out.append(cur)
        elif k == "crs":
            cur = Node(fn="crs", parent=cur, line=line)
        elif k == "open":
            cur = Node(fn="{", parent=cur, line=line)
        elif k == "close":
            done, cur = cur, cur.parent or root
            if done.fn == "crs":
                cur.creatures += done.creatures
            elif done.fn == "i" and done.arg.isdigit():
                owner = _owner(cur)
                owner.items.append((int(done.arg), tuple(done.creatures)))
        elif k == "item":
            _owner(cur).items.append((int(m.group("iid")), ()))
        elif k == "cr":
            _owner(cur).creatures.append(int(m.group("crid")))
        elif k == "num" and cur.fn == "crs":
            cur.creatures.append(int(m.group()))
    return out


def _owner(n):
    while n.fn == "{" and n.parent:
        n = n.parent
    return n


def _boss_above(n):
    n = n.parent
    while n:
        if n.fn == "e" or (n.fn == "n" and n.arg.isdigit()):
            return n
        n = n.parent
    return None


def _skipped(n):
    while n:
        if n.fn in SKIP_FN or (n.fn == "n" and n.arg in SKIP):
            return True
        n = n.parent
    return False


def uncomment(text):
    """A file AllTheThings has switched off as a whole (wrapped in --[[ ... ]], such as the
    raids it hasn't confirmed for WoW: Forever) with the wrapper taken off, else as it is."""
    m = re.match(r"(?:\s*--[^\[\n][^\n]*\n|\s*--\n)*\s*--\[(=*)\[", text)
    if not m:
        return text
    end = text.rfind("]" + m.group(1) + "]")
    return text[m.end():end] if end > m.end() else text[m.end():]


def drops(path, whole=False, commented=False):
    """whole: read a file that's commented out as a whole too (see uncomment).
    commented: read every commented-out block as well (loot AllTheThings keeps but has
    switched off, such as Onyxia's "unclear what the lootable will be")."""
    text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    if whole:
        text = uncomment(text)
    if commented:
        text = re.sub(r"--\[(=*)\[|\](=*)\]", "", text)
    return drops_text(text)


def drops_text(text):
    out = []
    for n in walk(text):
        if not n.items or _skipped(n):
            continue
        name = (n.name or "").split("<")[0].strip() or None
        for item, own in n.items:
            if n.fn == "e":
                npc = n.creatures[0] if n.creatures else None
                out.append(Drop(item, "boss", npc=npc, encounter=int(n.arg) if n.arg.isdigit() else None,
                                name=name, creatures=tuple(n.creatures)))
            elif n.fn == "n" and n.arg.isdigit():
                out.append(Drop(item, "boss", npc=int(n.arg), name=name))
            elif n.fn == "n" and n.arg == "ZONE_DROPS":
                out.append(Drop(item, "trash", creatures=tuple(own)))
            elif n.fn == "n" and n.arg == "COMMON_BOSS_DROPS":
                out.append(Drop(item, "bosses"))
            elif n.fn == "n" and re.match(r"^[A-Z][A-Z0-9_]*$", n.arg):
                # A named shared-loot block; inside a boss (Rajaxx's CAPTAINS), npc is that boss.
                boss = _boss_above(n)
                npc = None
                if boss is not None:
                    npc = int(boss.arg) if boss.fn == "n" else (boss.creatures[0] if boss.creatures else None)
                out.append(Drop(item, "group", npc=npc, name=n.arg))
            elif n.fn == "o" and n.arg.isdigit():
                out.append(Drop(item, "object", object=int(n.arg), name=name))
    return out
