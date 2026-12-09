# Class guides: talents and class quests — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Class guides carry only class quests and talents; each character picks a spec, and the game's talent window marks the next talent to take, in order.

**Architecture:** Talent builds are data in the campaign repo (`tools/packs/talent_builds.py`), checked by a validator, and written into each class guide as `guide.talentBuilds`. The free engine gets `TalentOrder.lua`: it reads the builds from the loaded class guide, matches talents to the client by name, works out the next pick from the ranks you have, stores the chosen spec per character, and draws marks on the talent window. Talents.lua and AdaptiveProgress.lua use it instead of the old text plans.

**Tech Stack:** Lua 5.1 (WoW Classic API), Python 3 generators, tests: `tests/harness.lua` + `tests/uistub.lua` (engine), `tests/content_test.py` and pytest-style plain asserts (campaign).

**Spec:** `docs/superpowers/specs/2026-12-05-class-guides-talents-design.md` (campaign repo)

**Repos:** engine `/home/claude/wt/2.1` (branch `dev/4.0`), campaign `/home/claude/wt/packs-3.0` (branch `dev/4.0-packs`). Commits without attribution lines.

## Global Constraints

- Class guides keep class quests and talents only: no "train at level X" CHECKLIST steps and no GRIND waits that exist only for training.
- Title: `"<Class>: talents and class quests"` (was "training, talents and class quests").
- 2–3 leveling builds per class; a build is exactly 51 points, point k (1-based) spent at level k + 9.
- Talents are matched to the client by name; a build talent the client doesn't have is skipped and reported (`/ag talents`), never guessed at.
- Points already spent off-build are left alone: no warnings about them.
- The add-on never spends points.
- The leveling campaign's own trainer stops stay.
- New player-facing strings go into the enUS "4.0, waiting for translation" block (`/home/claude/tools40/add_strings.py File.lua`).
- UI.lua is at Lua's 200-local limit: new UI code lives in its own file.
- Gold trim look: marks use `Art/RoundEdge` tinted with the theme edge colour (`Engine:HexRGB(Engine:EdgeHex())`).

## Review Focus

- A character whose class has no class guide loaded (pack not owned): the talent window looks exactly as before, `/ag spec` says the Dungeons and classes pack has the builds.
- A build talent missing in the client (Forever change): that pick is skipped, the next valid one is marked, and `/ag talents` names the missing talents once.
- Points spent off-build so the next build pick's tier isn't reachable yet: mark the next pick anyway (the player may respec); no error.
- Talent window opened before the class guide pack finished loading, or Blizzard_TalentUI loads after the engine: marks appear the next time the window updates.
- A spec chosen on one character doesn't change another character's spec.

---

### Task 1: Talent builds as data, with a validator

**Files:**
- Create: `tools/packs/talent_builds.py` (campaign)
- Test: `tests/talent_builds_test.py` (campaign)

**Interfaces:**
- Produces:
  - `TREES: dict[str, dict[str, list[tuple[str, int, int, str | None]]]]` — class file name → tree name → list of `(talent, tier, maxRank, requires)`; `requires` is the name of a talent that must be maxed first, or None. Classic 1.12 trees.
  - `BUILDS: dict[str, list[dict]]` — class file name → list of `{"id": str, "name": str, "default": bool, "picks": list[str]}`; `picks` has 51 entries, each `"<Tree>: <Talent>"`, one per point.
  - `validate(cls: str, build: dict) -> list[str]` — problems (empty when fine).
  - Builds: WARRIOR arms (default), fury, protection; PALADIN retribution (default), protection, holy; HUNTER beast_mastery (default), marksmanship, survival; ROGUE combat (default), assassination, subtlety; PRIEST shadow (default), holy, discipline; SHAMAN enhancement (default), elemental, restoration; MAGE frost (default), fire, arcane; WARLOCK affliction (default), demonology, destruction; DRUID feral (default), balance, restoration. Names in sentence case ("Beast Mastery", "Feral").

- [ ] **Step 1: Write the failing tests**

```python
from talent_builds import TREES, BUILDS, validate

def test_every_class_has_builds_and_one_default():
    for cls in ("WARRIOR","PALADIN","HUNTER","ROGUE","PRIEST","SHAMAN","MAGE","WARLOCK","DRUID"):
        assert 2 <= len(BUILDS[cls]) <= 3
        assert sum(b["default"] for b in BUILDS[cls]) == 1

def test_every_build_is_valid():
    for cls, builds in BUILDS.items():
        for b in builds:
            assert validate(cls, b) == [], (cls, b["id"], validate(cls, b))

def test_validate_catches_tier_rank_and_count():
    good = BUILDS["MAGE"][0]
    assert any("51" in p for p in validate("MAGE", dict(good, picks=good["picks"][:50])))
    over = dict(good, picks=["Frost: Improved Frostbolt"] * 6 + good["picks"][6:])
    assert any("rank" in p for p in validate("MAGE", over))
    early = dict(good, picks=["Frost: Ice Barrier"] + good["picks"][1:])
    assert any("tier" in p for p in validate("MAGE", early))
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd /home/claude/wt/packs-3.0 && PYTHONPATH=tools/packs python3 -m pytest tests/talent_builds_test.py -q`
Expected: FAIL, `No module named 'talent_builds'`.

- [ ] **Step 3: Implement `TREES`, `BUILDS`, `validate` in `tools/packs/talent_builds.py`**

`validate` checks, walking picks in order: count is 51; tree and talent exist; a talent's rank never passes its maxRank; tier t (1-based) needs 5·(t−1) points already in that tree; `requires` is maxed before its first point. Builds follow common Classic leveling builds; each spends early points in its leveling tree.

- [ ] **Step 4: Run to verify it passes** — same command, Expected: `3 passed`.

- [ ] **Step 5: Commit** — `git add tools/packs/talent_builds.py tests/talent_builds_test.py && git commit -m "Talent builds for every class, with a validator"`

---

### Task 2: Class guides: no training, builds inside, new title

**Files:**
- Modify: `tools/packs/dungeons_classes.py:760-800` (the per-level loop in `build`), `:907-909`, `:923` (toc notes)
- Modify: `tools/packs/dungeons_classes_classes.py` (drop `TRAIN_LINE` and the `talents` text lists; keep `abilities`)
- Regenerate: `packs/AetherGuide_DungeonsAndClasses/Class_*.lua`
- Test: `tests/content_test.py` (campaign)

**Interfaces:**
- Consumes: `BUILDS`, `validate` (Task 1).
- Produces: each class guide table has `talentBuilds = { { id = "arms", name = "Arms", default = true, picks = { "Arms: Improved Heroic Strike", ... } }, ... }` and no `talents` field; the guide's first step is an optional CHECKLIST: `"Pick your spec on your talent window (N) or with /ag spec. The next talent to take is marked there."`; ability notes ride on the class quest steps' level blocks only when a quest exists at that level (otherwise dropped).

- [ ] **Step 1: Write the failing test** in `tests/content_test.py`:

```python
def test_class_guides_have_no_training_and_carry_builds():
    for f in glob.glob("packs/AetherGuide_DungeonsAndClasses/Class_*.lua"):
        s = open(f).read()
        assert "train with" not in s and 'action = "GRIND"' not in s, f
        assert "talents and class quests" in s and "talentBuilds = {" in s, f
        assert "training, talents" not in s, f
```

- [ ] **Step 2: Run to verify it fails** — `python3 tests/content_test.py` → FAIL on the first class file.
- [ ] **Step 3: Change `build()`**: remove the 2..60 training loop's GRIND and CHECKLIST steps; keep quest steps in level-block order; add the spec CHECKLIST first; set `title=f"{self.who}: talents and class quests"`, replace `talents=[...]` with `talentBuilds=BUILDS[cls]` (raise if `validate` reports anything); `guide_lua(..., extra=("talentBuilds",))`.
- [ ] **Step 4: Regenerate** with the README's Dungeons and classes command, then run `python3 tests/content_test.py`, `PYTHONPATH=tools/packs python3 tools/packs/verify_dungeons_classes.py --questiedb /home/claude/qdb` and the simulator on `packs/AetherGuide_DungeonsAndClasses/Class_*.lua` → all pass, 0 stuck.
- [ ] **Step 5: Commit** — "Class guides: talents and class quests only, with spec builds".

---

### Task 3: TalentOrder in the engine (no UI)

**Files:**
- Create: `TalentOrder.lua` (engine; add to `AetherGuide.toc` after `Talents.lua`)
- Modify: `PerCharacter.lua:25-29` (add `"talentSpec"`)
- Test: `tests/talent_order_test.lua`

**Interfaces:**
- Consumes: a loaded class guide with `kind == "class"`, `class == <file>`, `talentBuilds`; catalog entries with `addon` for on-demand loading via `Engine:LoadAdaptivePack(addon)`.
- Produces (`Engine.TalentOrder`):
  - `TO:Builds() -> table|nil` — builds for the player's class from the class guide (loads its pack on demand); nil if not owned.
  - `TO:Spec() -> build|nil` — chosen (`AetherGuideDB.talentSpec`, per character) or the default build.
  - `TO:SetSpec(id) -> boolean`.
  - `TO:Locate() -> { ["<Tree>: <Talent>"] = { tab, index, tier, column, maxRank } }`, `missing = { names }` — from `GetNumTalentTabs`, `GetTalentTabInfo(tab)` (name first), `GetNumTalents(tab)`, `GetTalentInfo(tab, i)` (name, icon, tier, column, rank, maxRank).
  - `TO:Upcoming(n) -> { { key, tab, index, rank, maxRank, order } }` — the next n build picks not yet satisfied: walk picks, count how many points of each talent the build wants so far, compare with current rank; skip missing talents.
  - `TO:NextText() -> string|nil` — `"next: Improved Frostbolt (rank 2/5)"`.
- Slash: `/ag spec` lists builds (chosen one marked), `/ag spec <id or name>` sets it.

- [ ] **Step 1: Write the failing tests** (stub talent API with a 2-tree fake class):

```lua
test("next pick follows the build and the ranks you have", ...)      -- ranks {A1=2} with picks A1,A1,A1,A2 → next is A1 rank 3/3, then A2 1/1
test("off-build points are ignored", ...)                             -- B1 rank 3 spent; next is still the first unmet build pick
test("a talent missing in the client is skipped and reported", ...)   -- picks include "Fire: Gone"; Locate().missing == {"Fire: Gone"}; Upcoming skips it
test("spec is per character and defaults to the default build", ...) -- SetSpec("fire") on char A; char B's Spec().id == default
test("no class guide: Builds() is nil and /ag spec names the pack", ...)
```

- [ ] **Step 2: Run** `lua5.1 tests/talent_order_test.lua` → fails (`TalentOrder` nil).
- [ ] **Step 3: Implement `TalentOrder.lua`** with the interfaces above; strings through `L[...]`, add them with `add_strings.py`.
- [ ] **Step 4: Run** the test, `bash tests/run_all.sh`, `bash tests/check.sh` → all pass.
- [ ] **Step 5: Commit** — "TalentOrder: builds, next pick and spec per character".

---

### Task 4: Marks on the talent window

**Files:**
- Create: `TalentMarks.lua` (engine; toc after `TalentOrder.lua`)
- Test: `tests/talent_marks_test.lua`

**Interfaces:**
- Consumes: `TO:Upcoming(5)`, `TO:NextText()`, `TO:Builds()`, `TO:SetSpec`.
- Produces: `Engine.TalentMarks:Refresh()`; hooks `PlayerTalentFrame_Update` (via `hooksecurefunc`, once `Blizzard_TalentUI` is loaded: on `ADDON_LOADED` or immediately if already loaded); talent buttons are `_G["PlayerTalentFrameTalent"..i]` with `:GetID()` = talent index; the shown tree is `PanelTemplates_GetSelectedTab(PlayerTalentFrame)`.
- Draws: a gold ring (RoundEdge, theme edge colour) on the next pick's button; small gold numbers 2–5 on the following picks in the shown tree; above the tree a line `next: <talent> (rank r/m)` and a rounded `Spec: <name>` button that cycles builds (`TO:SetSpec`) then refreshes. Setting `talentMarks` (section "quests", default true, label "Mark the next talent").

- [ ] **Step 1: Failing tests** with stub buttons and a stub `PlayerTalentFrame`:

```lua
test("the next pick's button gets the ring, the following ones numbers", ...)
test("switching trees shows only that tree's marks", ...)
test("Spec button cycles the build and the marks follow", ...)
test("setting off: no marks", ...)
test("talent UI loading after the engine still gets hooked", ...)
```

- [ ] **Step 2–4:** run → fail; implement; run `tests/talent_marks_test.lua`, `run_all.sh`, `check.sh` → pass.
- [ ] **Step 5: Commit** — "Talent window: the next talent marked, in order, with a spec button".

---

### Task 5: Reminders use the build; class detours drop training

**Files:**
- Modify: `Talents.lua:48-69` (`GuidePlan`/`Suggestion`), `AdaptiveProgress.lua:115-124`
- Test: `tests/talents_test.lua`, `tests/adaptive_progress_test.lua` (or the existing AdaptiveProgress test file)

**Interfaces:**
- Consumes: `TO:NextText()`, `TO:Spec()`.
- Produces: `Talents:Suggestion(level)` returns `TO:NextText()` when a build is available, else the old LEVELING_TREE line; AdaptiveProgress no longer offers class CHECKLIST "training" detours and adds `{ g = g, talent = TO:NextText() }` when there are unspent points.

- [ ] **Step 1: Tests:** replace the `g.talents` text-plan test with "suggestion names the next build talent"; add "no training detour from a class guide".
- [ ] **Step 2–4:** fail → implement → `run_all.sh`, `check.sh` pass.
- [ ] **Step 5: Commit** — "Talent reminders name the next talent from your spec".

---

### Task 6: Missing class quests (levels 10–12, Call of Water)

**Files:**
- Modify: `tools/add_class_quests.py` (campaign; free starter class quests), `tools/build_route.py` (campaign class quests)
- Regenerate: engine `AetherGuide_Starter/*.lua`, campaign `AetherGuide_Campaign_Campaign/*.lua`
- Test: `tests/content_test.py`

**Interfaces:**
- Produces: starter routes include these chains even when their objectives leave the starting zone (travel steps written as usual): the warrior stance chains (The Shade of Elura, Smith Mathiel, Path of Defense, Veteran Uzzek), Call of Fire, The Tome of Divinity (Human and Dwarf paladins), the priest race spells (Desperate Prayer, Touch of Weakness, Hex of Weakness, Returning Home), The Hunter's Path, and The Slaughtered Lamb; the Horde campaign includes the shaman Call of Water chain. Quest IDs come from QuestieDB (`requiredClasses`, level 10-12, and the coverage report in `/home/claude/tools363/class_coverage.py`); the test checks names.

- [ ] **Step 1: Test:**

```python
def test_missing_class_quests_now_routed():
    starter = all_quest_names("/home/claude/wt/2.1/AetherGuide_Starter")
    for name in ("Call of Fire", "The Shade of Elura", "Path of Defense", "The Tome of Divinity",
                 "The Hunter's Path", "The Slaughtered Lamb", "Desperate Prayer"):
        assert name in starter, name
    assert "Call of Water" in all_quest_names("AetherGuide_Campaign_Campaign")
```

- [ ] **Step 2–4:** fail → widen the selection (follow a class chain to its end once it starts in the zone or capital; Call of Water by class at its level) → regenerate → `tests/content_test.py`, `verify_packs.py`, simulator per class with `/home/claude/tools363/classprobe.lua` (SIM_CLASS for SHAMAN, WARRIOR, PALADIN, PRIEST, HUNTER, WARLOCK) → all pass, 0 stuck.
- [ ] **Step 5: Commit** both repos — "Class quests: the level 10-12 chains and Call of Water".

---

### Task 7: Catalog, notes, roadmap

**Files:**
- Modify: engine `AdaptiveCatalog.lua` (class guide titles → "talents and class quests"), `site-src/changelog/notes/dungeons_classes.md` (new version entry), `site-src/roadmap/roadmap.json` (#313 "Spec versions of the class guides" → `almost`), `CHANGELOG.md` 4.0 section; campaign `packs/README.md` class guide section.

- [ ] **Step 1:** Update the five files; run `python3 site-src/roadmap/build.py`, `python3 site-src/changelog/build.py`, `bash tests/check.sh` → pass.
- [ ] **Step 2: Commit** — "Class guides: catalog, notes and roadmap".
