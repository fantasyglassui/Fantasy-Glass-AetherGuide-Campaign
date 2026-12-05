# AetherGuide 3.6.0 dev test2

## Apply to test1

Extract AetherGuide-3.6.0-dev-test1.zip, then copy this ZIP's AetherGuide and AetherGuide_Content folders over the matching test1 folders. Use the resulting two addon folders together. For a source merge, review the 20 changed addon files in this ZIP. DevelopmentChecks contains the offline tests and can stay outside Interface/AddOns.

Both TOCs retain the test1 development version. The package filename identifies the test2 revision.

## Changes

- Dungeon entry satisfies the optional approach to the matching outdoor entrance. This applies even when a quest pickup precedes the entrance step or the client has no usable outdoor distance. An unrelated instance, other travel destinations and a later return to those coordinates retain normal travel behavior.
- A per-character visit marker distinguishes re-entry from duplicate notifications and UI reloads. Re-entering a completed run or a partial run past the existing two-hour timeout resets boss and walkthrough progress. A brief trip outside preserves a partial run. Bosses killed while guide selection is deferred in combat count toward the new run.
- The content addon evaluates its core requirement in Check.lua before any of its 17 modules register. Compatible builds use the existing loader. An older core displays the existing update message and receives no modules from the new content package.

## Run the checks

From the folder containing both merged addon folders and DevelopmentChecks, use Python 3 and an installed Lua interpreter.

```sh
python DevelopmentChecks/verify.py --lua lua
```

Use the full executable path or the installed Lua command for --lua. Add --benchmark to measure the optional quest-hub selector on your machine. The walkthrough test also runs directly from inside AetherGuide:

```sh
lua ../DevelopmentChecks/test2-walkthrough.lua
```

To test a real mixed installation, run that last script from a separate 3.5 core folder. Pass the full path to the patched AetherGuide_Content folder as its first argument.

The tests simulate instance transitions and boss events using the shipping selector and progression code. They also verify guide serialization, recipe stages, dungeon geometry and loot associations. Client FPS and physical navigation need a running game.

## Regenerating the content bundles

The uploaded test1 package contains the generated module files. If you rebuild them from your development repository, preserve the new registration guard in the content module template of tools/build_content.py. Each content module must check AetherGuide.contentCoreCompatible before registering. The test2 compatibility test detects a lost guard after regeneration.
