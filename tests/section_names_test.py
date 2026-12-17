"""Guide sections and chapter descriptions (tools/section_names.py).

The leveling routes' steps carry `section = "<place>"` on the first step of
each section, each chapter a one-sentence `description` and a `shortTitle`
for the Guides page list. Without the pass the route files have none of them,
and a generator run (layout.write_route) would lose them.

Run from the repo root: python3 tests/section_names_test.py
"""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "packs"))

import layout  # noqa: E402
import route_overlay as RO  # noqa: E402
import section_names as SN  # noqa: E402

HEAD = ("-- AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua\n"
        "if not AetherGuide or AetherGuide.API_VERSION ~= 1 then return end\n\n")


def step(action, m, x, y, extra=""):
    return f'{{ action = "{action}", questId = 1, zoneMapId = {m}, x = {x}, y = {y}{extra}, note = "N." }}'


def guide(gid, steps, title="Westfall (12-20)", nxt=None):
    lines = ["AetherGuide:RegisterGuide({", f'    id = "{gid}",', f'    title = "{title}",',
             '    category = "Complete Campaign (12-60)",', '    faction = "Alliance",', "    minLevel = 12,",
             "    maxLevel = 20,"]
    if nxt:
        lines.append(f'    nextGuideId = "{nxt}",')
    lines += ["    steps = {"] + ["        " + s + "," for s in steps] + ["    },", "})"]
    return "\n".join(lines)


def field(g, key):
    return next((RO.lua_parse(l.split(" = ", 1)[1][:-1]) for l in g.lines if l.startswith(f"    {key} = ")), None)


def parsed(text):
    """[(guide, [(Step, section or None)], description)] from route file text."""
    out = []
    for g in RO.split_guides(text):
        if isinstance(g, RO.Guide) and g.id:
            steps = [RO.Step(g.lines[i]) for i in g.step_rows()]
            out.append((g, [(s, s.get("section")) for s in steps], field(g, "description")))
    return out


def main_path(steps):
    return [(i, s, sec) for i, (s, sec) in enumerate(steps) if not any(s.has(k) for k in SN.RESTRICTED)]


class Fixture(unittest.TestCase):
    """A small made-up guide in Westfall and Elwynn, with the real area data."""

    def setUp(self):
        sentinel = [step("ACCEPT", 1436, 56.3, 47.5)] * 6
        moonbrook = [step("COMPLETE", 1436, 43.4, 69.0)] * 6
        goldshire = [step("TURNIN", 1429, 41.7, 65.5)] * 3
        cls = [step("TRAIN", 1453, 77.4, 65.3, ', class = "WARRIOR"')]
        self.text = HEAD + guide("campaign_alliance_t_12_20", sentinel + cls + moonbrook + goldshire,
                                 nxt="campaign_alliance_u_20_30") + "\n" + \
            guide("campaign_alliance_u_20_30", [step("ACCEPT", 1431, 73.6, 46.8)] * 3,
                  title="Duskwood (20-30)") + "\n"
        self.out = SN.apply_text(self.text, "campaign")

    def test_names_from_the_data(self):
        g, steps, desc = parsed(self.out)[0]
        marks = [(i, sec) for i, (s, sec) in enumerate(steps) if sec]
        self.assertEqual(marks, [(0, "Sentinel Hill"), (7, "Moonbrook"), (13, "Goldshire")])
        areas = {r[2] for rows in SN.data()["areas"].values() for r in rows}
        for _, sec in marks:
            self.assertIn(sec, areas)

    def test_class_steps_move_no_boundary(self):
        _, steps, _ = parsed(self.out)[0]
        self.assertIsNone(steps[6][1])     # the warrior's trip to Stormwind stays in its section

    def test_description(self):
        _, _, desc = parsed(self.out)[0]
        self.assertEqual(desc, "Alliance leveling, 12-20: Westfall and Elwynn Forest, then on to Duskwood (20-30).")
        _, _, last = parsed(self.out)[1]
        self.assertEqual(last, "Alliance leveling, 12-20: Duskwood.")

    def test_short_title(self):
        first, second = [field(g, "shortTitle") for g, _, _ in parsed(self.out)]
        self.assertEqual(first, "Westfall campaign")     # the title's first place
        self.assertEqual(second, "Duskwood campaign")
        lines = self.out.split("\n")
        at = next(i for i, l in enumerate(lines) if l.startswith("    shortTitle = "))
        self.assertTrue(lines[at - 1].startswith("    description = "))

    def test_short_title_from_the_title(self):
        d = SN.loaded()
        self.assertEqual(SN.title_places(d, "Westfall, Redridge & Darkshore (12-20)", []),
                         ["Westfall", "Redridge", "Darkshore"])
        self.assertEqual(SN.title_places(d, "Speed: Plaguelands, Dire Maul & Silithus (60)", [])[0], "Plaguelands")
        self.assertEqual(SN.title_places(d, "Dungeons: Questing to 17", []), [])
        # A title with no place: the zone with the most steps.
        text = HEAD + guide("runs_alliance_q_12_17", [step("ACCEPT", 1429, 41.7, 65.5)] * 2
                            + [step("ACCEPT", 1436, 56.3, 47.5)] * 5, title="Dungeons: Questing to 17") + "\n"
        g, _, _ = parsed(SN.apply_text(text, "runs"))[0]
        self.assertEqual(field(g, "shortTitle"), "Westfall dungeon leveling route")
        # "The Barrens" and "Barrens" are one place: the one with a second place adds it.
        out = SN.short_titles("campaign", [("a", "The Barrens (12-20)", ["The Barrens"], None),
                                           ("b", "Barrens, Stonetalon & Ashenvale (20-30)",
                                            ["Barrens", "Stonetalon", "Ashenvale"], None)])
        self.assertEqual(out, {"a": "The Barrens campaign", "b": "Barrens & Stonetalon campaign"})

    def test_short_titles_in_one_file(self):
        guides = [("a", "Speed: Gnomeregan, Desolace, Stranglethorn & Arathi (30-37)",
                   ["Stranglethorn Vale", "Desolace"], None),
                  ("b", "Speed: Badlands, Stranglethorn & Tanaris (42-48)", ["Stranglethorn Vale", "Tanaris"], None),
                  ("c", "Speed: The Barrens (12-20)", ["The Barrens"], None)]
        self.assertEqual(SN.short_titles("speed", guides), {
            "a": "Stranglethorn & Desolace speed route", "b": "Stranglethorn Vale & Tanaris speed route",
            "c": "The Barrens speed route"})
        # Too long with both full names: the title's own spelling, then without "route".
        hc = SN.short_titles("hardcore", guides)
        self.assertEqual(hc["a"], "Stranglethorn & Desolace hardcore-safe")
        self.assertEqual(SN.short_titles("campaign", guides)["c"], "The Barrens campaign")
        # A dungeon chapter of the dungeon leveling route goes by its dungeon.
        runs = SN.short_titles("runs", [("w", "Dungeons: Wailing Caverns (17-22)", ["The Barrens"], "Wailing Caverns"),
                                        ("q", "Dungeons: Questing to 13", ["The Barrens"], None)])
        self.assertEqual(runs, {"w": "Wailing Caverns runs", "q": "The Barrens dungeon leveling route"})

    def test_next_chapter_names_only_new_places(self):
        self.assertEqual(SN.next_chapter("Speed: Barrens, Stonetalon, Hillsbrad & Ashenvale (20-30)", ["The Barrens"]),
                         "Stonetalon, Hillsbrad and Ashenvale (20-30)")
        self.assertEqual(SN.next_chapter("Wailing Caverns (17-17)", []), "Wailing Caverns (17)")
        self.assertIsNone(SN.next_chapter("The Barrens (12-20)", ["The Barrens"]))

    def test_town_errand_and_limit(self):
        def where(m, x, y, n):
            return [step("COMPLETE", m, x, y)] * n
        # Westfall, 5 steps in Stormwind, Westfall again: one section.
        text = HEAD + guide("campaign_alliance_e_12_20", where(1436, 56.3, 47.5, 8) + where(1453, 60, 60, 5)
                            + where(1436, 56.3, 47.5, 8)) + "\n"
        _, steps, _ = parsed(SN.apply_text(text, "campaign"))[0]
        self.assertEqual([sec for _, sec in steps if sec], ["Sentinel Hill"])
        # Twelve zone stays: down to MAX_SECTIONS, no neighbours with one name.
        maps = [1436, 1429, 1433, 1431, 1436, 1429, 1433, 1431, 1436, 1429, 1433, 1431]
        many = sum((where(m, 50, 50, 4 + k) for k, m in enumerate(maps)), [])
        _, steps, _ = parsed(SN.apply_text(HEAD + guide("campaign_alliance_m_12_20", many) + "\n", "campaign"))[0]
        seq = [sec for _, sec in steps if sec]
        self.assertLessEqual(len(seq), SN.MAX_SECTIONS)
        self.assertTrue(all(x != y for x, y in zip(seq, seq[1:])), seq)
        self.assertEqual(seq[-1], "Duskwood")      # the biggest stay keeps its name

    def test_idempotent(self):
        self.assertEqual(SN.apply_text(self.out, "campaign"), self.out)
        self.assertEqual(SN.strip(self.out), self.text)

    def test_other_families_left_alone(self):
        self.assertEqual(SN.apply_text(self.text, "dungeon"), self.text)

    def test_write_route_applies_it(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = layout.write_route("Alliance_Campaign_12_60.lua", self.text, root=d)
            self.assertIn('section = "Sentinel Hill"', path.read_text())


class Shipped(unittest.TestCase):
    """Every leveling route file as shipped."""

    @classmethod
    def setUpClass(cls):
        cls.files = [(p, layout.FAMILY_OF[p.name], p.read_text(encoding="utf-8")) for p in layout.files()]

    def test_up_to_date(self):
        self.assertEqual(SN.run(check=True), [], "run python3 tools/section_names.py")

    def test_idempotent(self):
        for p, fam, text in self.files:
            self.assertEqual(SN.apply_text(text, fam), text, p.name)

    def test_every_leveling_guide(self):
        names = {v for v in SN.data()["zones"].values()}
        names |= {r[2] for rows in SN.data()["areas"].values() for r in rows}
        n = 0
        for p, fam, text in self.files:
            for g, steps, desc in parsed(text):
                if fam not in SN.FAMILIES:
                    self.assertIsNone(desc, g.id)
                    self.assertFalse(any(sec for _, sec in steps), g.id)
                    continue
                n += 1
                main = main_path(steps)
                self.assertTrue(main[0][2], f"{g.id}: the first step everyone sees starts a section")
                for i, s, sec in main:
                    if sec is not None:
                        self.assertIsInstance(sec, str)
                        self.assertTrue(1 <= len(sec) <= 40, (g.id, sec))
                        dungeon = s.get("dungeon") if s.get("action") == "COMPLETE" else None
                        self.assertTrue(sec in names or sec == dungeon or sec in self.dungeons(), (g.id, sec))
                for _, s, sec in [(i, s, sec) for i, (s, sec) in enumerate(steps)]:
                    if any(s.has(k) for k in SN.RESTRICTED):
                        self.assertIsNone(sec, g.id)
                # At most MAX_SECTIONS on the default path; never two neighbours
                # with the same name on any path.
                defaults = SN.first_options(g.lines)
                infos = [SN._step_info(g.lines[i]) for i in g.step_rows()]
                options = sorted({x["choice"] for x in infos if x["choice"] and x["choice"] not in defaults})
                for option in [None] + options:
                    seq = [steps[i][1] for i in SN.path_of(infos, defaults, option) if steps[i][1]]
                    if option is None:
                        self.assertLessEqual(len(seq), SN.MAX_SECTIONS, g.id)
                    for x, y in zip(seq, seq[1:]):
                        self.assertNotEqual(x, y, (g.id, option, seq))
                # Description: one plain sentence.
                self.assertTrue(desc and len(desc) <= 200, g.id)
                self.assertTrue(desc.endswith(".") and desc[0].isupper(), desc)
                self.assertEqual(desc.count(". "), 0, desc)
                for w in SN.BANNED:
                    self.assertNotRegex(desc.lower(), r"(^|\W)" + re.escape(w) + r"(\W|$)", desc)
                self.assertIn(re.search(r'faction = "(\w+)"', "\n".join(g.lines)).group(1), desc)
        self.assertGreater(n, 250)

    def test_short_titles(self):
        """On every leveling chapter, at most 40 characters, no levels, unique in its route file."""
        n = 0
        for p, fam, text in self.files:
            seen = []
            for g, _, _ in parsed(text):
                short = field(g, "shortTitle")
                if fam not in SN.FAMILIES:
                    self.assertIsNone(short, g.id)
                    continue
                n += 1
                self.assertIsInstance(short, str, g.id)
                self.assertTrue(1 <= len(short) <= SN.MAX_NAME, (g.id, short))
                self.assertNotRegex(short, r"\d", (g.id, short))
                self.assertEqual(short, short.strip(), g.id)
                for w in SN.BANNED:
                    self.assertNotRegex(short.lower(), r"(^|\W)" + re.escape(w) + r"(\W|$)", short)
                seen.append(short)
            self.assertEqual(len(seen), len(set(seen)), (p.name, seen))
        self.assertGreater(n, 250)

    _dungeons = None

    def dungeons(self):
        if Shipped._dungeons is None:
            found = set()
            for _, _, text in self.files:
                found |= set(re.findall(r'dungeon = "([^"]+)"', text))
            Shipped._dungeons = found
        return Shipped._dungeons

    def test_review_lists_every_guide(self):
        review = json.loads(SN.DATA.read_text(encoding="utf-8"))["review"]
        ids = {g.id for p, fam, text in self.files if fam in SN.FAMILIES for g, _, _ in parsed(text)}
        self.assertEqual(set(review), ids)
        self.assertTrue(all(r.get("shortTitle") for r in review.values()))


if __name__ == "__main__":
    unittest.main()
