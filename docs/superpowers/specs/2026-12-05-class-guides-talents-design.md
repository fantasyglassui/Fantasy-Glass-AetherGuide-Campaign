# Class guides: talents and class quests (4.0)

## Intent
Class guides should be about two things: the talents to pick and the class
quests to do. Trainer visits are noise there. The talent part should be
visual: the add-on knows your class, and on the game's talent window it shows
which talent to take next, in order, for the spec you chose.

## Goals
- The 16 class guides in the Dungeons and classes pack keep only class quests
  and talent steps. The "train at level X" checklist steps (480) and the
  "reach level X" waits that only exist for them go. Renamed "<Class>: talents
  and class quests".
- Players pick a spec per character: 2-3 leveling builds per class (about 24).
  Picked in the dashboard or at the top of the class guide; changeable any time.
- On the talent window: the next talent to take is marked in gold, the next
  few carry their order number, and a small line says "next: <talent> (rank
  2/5)". Points already spent off-build are left alone (no nagging).
- The talent reminder (Talents.lua) names the next talent from the build
  instead of only the tree.

## Non-goals
- No trainer reminders inside class guides. The leveling campaign's own
  trainer stops (about 60 per faction) stay for now.
- No auto-spending of talent points; the player clicks.
- No endgame/raid builds yet (could follow later).

## Anti-goals
- A wrong or outdated order on the tree is worse than none: builds are matched
  to talents by name from the game's own talent data, and a talent the game
  doesn't have is skipped and reported, never guessed at.

## Approaches
1. Builds as data in the class guides (guide.talentBuilds), drawn by the
   free engine on the game's talent window. Picked: one overlay for every
   class, builds ship with the paid pack, the engine reads talent positions
   from the client so Forever changes show up as mismatches, not wrong marks.
2. Talent steps in the route only (text "take Improved Frostbolt 3/5").
   Simple, but not visual, which is the point.
3. A separate talent window drawing its own trees. Most work, duplicates the
   game's window, and needs tree art.

## Decided by the user
- Class guides: talents and class quests only, no training.
- The guide reads your class and shows the talent order on the talent tree.
- Spec choice: pick a spec (2-3 leveling builds per class).

## Left to the builder
- Which specs per class, and their orders (from common leveling builds;
  checked against the client's talent names).
- Overlay details in the gold trim look; where the spec picker sits in the
  dashboard.
- Also fix with it: the level 10-12 class quests missing between the starter
  and campaign generators (Call of Fire, warrior stance chains, Tome of
  Divinity, priest race spells, The Hunter's Path, The Slaughtered Lamb) and
  the shaman Call of Water chain.
