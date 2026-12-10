"""What each class quest rewards, for the class guides' pickup notes (Dungeons and classes pack, 4.5).

    Rewards(db, att_root).text(quest id) -> "Rewards listed: Staff of X (staff), Y (mail chest)." or ""

Items come from QuestieDB (items whose questRewards name the quest); a quest with
none there (Forever's own class quests) takes the items AllTheThings lists under the
quest (i(...) in its q(...) block). Names and what kind of item each is (slot, armor
or weapon type) come from the client's Item and ItemSearchName tables (AllTheThings'
copy). Neither source says which rewards are a choice and which you always get, so
the note says "listed" and the game's quest window has the final word.
"""
import csv
import pathlib

import att_loot

WAGO = pathlib.Path(".contrib") / ".db" / "forever" / ".config" / ".wago"
SLOTS = {1: "head", 2: "neck", 3: "shoulders", 5: "chest", 6: "waist", 7: "legs", 8: "feet", 9: "wrists",
         10: "hands", 11: "ring", 12: "trinket", 14: "shield", 16: "cloak", 18: "bag", 20: "chest", 23: "off-hand"}
ARMOR = {1: "cloth", 2: "leather", 3: "mail", 4: "plate"}
WEAPON = {0: "axe", 1: "two-hand axe", 2: "bow", 3: "gun", 4: "mace", 5: "two-hand mace", 6: "polearm",
          7: "sword", 8: "two-hand sword", 10: "staff", 13: "fist weapon", 15: "dagger", 16: "thrown",
          18: "crossbow", 19: "wand"}
RELICS = {7: "libram", 8: "idol", 9: "totem"}


class Rewards:
    def __init__(self, db, att_root):
        self.db = db
        self.att_root = pathlib.Path(att_root) if att_root else None
        self.by_quest = {}
        for iid, it in db.items.items():
            for q in it.get("questRewards") or []:
                self.by_quest.setdefault(q, []).append(iid)
        self._att = None
        self.records, self.names = {}, {}
        if self.att_root:
            wago = self.att_root / WAGO
            with sorted(wago.glob("Item.[0-9]*.csv"))[-1].open(encoding="utf-8", errors="replace") as fh:
                for row in csv.DictReader(fh):
                    self.records[int(row["ID"])] = (int(row["ClassID"]), int(row["SubclassID"]), int(row["InventoryType"]))
            with sorted(wago.glob("ItemSearchName.[0-9]*.csv"))[-1].open(encoding="utf-8", errors="replace") as fh:
                for row in csv.DictReader(fh):
                    self.names[int(row["ID"])] = row["Display_lang"]

    def att_rewards(self):
        """{quest: [items]} from AllTheThings' Forever files (read as text, never run)."""
        if self._att is None:
            self._att = {}
            if self.att_root:
                for f in sorted((self.att_root / ".contrib" / ".db" / "forever").rglob("*.lua")):
                    if ".config" in f.parts:
                        continue
                    text = f.read_text(encoding="utf-8", errors="replace")
                    if "q(" not in text:
                        continue
                    for n in att_loot.walk(text):
                        if n.fn == "q" and n.arg.isdigit() and n.items:
                            lst = self._att.setdefault(int(n.arg), [])
                            lst += [i for i, _ in n.items if i not in lst]
        return self._att

    def items(self, qid):
        got = sorted(self.by_quest.get(qid, []))
        if not got:
            got = list(self.att_rewards().get(qid, []))
        return got

    def kind(self, iid):
        rec = self.records.get(iid)
        if not rec:
            return None
        cls, sub, inv = rec
        if cls == 2:
            return WEAPON.get(sub)
        if cls == 4:
            if sub in RELICS:
                return RELICS[sub]
            slot = SLOTS.get(inv)
            if not slot:
                return None
            return f"{ARMOR[sub]} {slot}" if sub in ARMOR and slot not in ("cloak", "shield", "ring", "neck",
                                                                           "trinket", "off-hand") else slot
        if cls == 1:
            return "bag"
        return None

    def name(self, iid):
        it = self.db.items.get(iid) or {}
        return it.get("name") or self.names.get(iid)

    def text(self, qid):
        parts = []
        for iid in self.items(qid):
            n = self.name(iid)
            if not n:
                continue
            k = self.kind(iid)
            parts.append(f"{n} ({k})" if k else n)
        if not parts:
            return ""
        return "Rewards listed: " + ", ".join(parts) + "."
