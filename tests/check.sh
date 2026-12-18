#!/usr/bin/env bash
# Checks that every Lua file compiles, every file a TOC lists exists,
# and every Lua file is listed in some TOC.
# Usage: tests/check.sh [LUAC]   (default: luac5.1)
set -u
LUAC="${1:-luac5.1}"
cd "$(dirname "$0")/.."
fail=0

while IFS= read -r f; do
  if ! "$LUAC" -p "$f"; then fail=1; fi
done < <(git ls-files '*.lua')

listed=""
while IFS= read -r toc; do
  dir="$(dirname "$toc")"
  while IFS= read -r line; do
    line="${line%$'\r'}"
    [[ -z "$line" || "$line" == \#* ]] && continue
    path="$dir/$line"; path="${path#./}"
    if [[ ! -f "$path" ]]; then
      echo "MISSING: $toc lists $line, which doesn't exist"; fail=1
    fi
    listed+="$path"$'\n'
  done < "$toc"
done < <(git ls-files '*.toc')

while IFS= read -r f; do
  if ! grep -qxF "$f" <<< "$listed"; then
    echo "UNLISTED: $f isn't in any TOC, so WoW won't load it"; fail=1
  fi
done < <(git ls-files '*.lua' | grep -v '^tests/\|^tools/')

# Route files (the campaign and the speed, alt and hardcore-safe routes) must stop
# quietly on an engine they don't fit, like the campaign files do.
while IFS= read -r f; do
  if grep -q "RegisterGuide[(:]\|RegisterGuide(" "$f" && ! grep -q "AetherGuide.API_VERSION ~= 1 then return end" "$f"; then
    echo "NO GUARD: $f registers guides without checking AetherGuide.API_VERSION"; fail=1
  fi
done < <(git ls-files '*.lua' | grep -v '^tests/\|^tools/')

# The campaign is AetherGuide_Campaign (the repo root: EngineCheck.lua and the
# Manifest.lua catalog, nothing else) plus one load-on-demand add-on per route
# family, AetherGuide_Campaign_<Family>/ (tools/layout.py writes their TOCs and
# Manifest.lua). Every guide in a family's files must be in that family's
# Manifest list and nowhere else, or the add-on can't find it to load it.
root_files="$(grep -v '^#' AetherGuide_Campaign.toc | tr -d '\r' | sed '/^[[:space:]]*$/d' | tr '\n' ' ')"
if [[ "$root_files" != "EngineCheck.lua Manifest.lua Group.lua ShortSessions.lua RouteData.lua GuideChecks.lua " ]]; then
  echo "LAYOUT: AetherGuide_Campaign.toc should load EngineCheck.lua, Manifest.lua, Group.lua, ShortSessions.lua, RouteData.lua and GuideChecks.lua only (found: $root_files)"; fail=1
fi
root_version="$(sed -n 's/^## Version:[[:space:]]*\([^[:space:]]*\).*/\1/p' AetherGuide_Campaign.toc | tr -d '\r')"
manifest_ids=0
# 4.1 routes-41b families: duo hardcoreduo healer pvp quiet
# 4.1 routes-41a families: runs nogrind gather
for fam in campaign speed alt hardcore dungeon duo hardcoreduo healer pvp quiet runs nogrind gather; do
  dir="AetherGuide_Campaign_${fam^}"
  toc="$dir/$dir.toc"
  if [[ ! -f "$toc" ]]; then echo "LAYOUT: $toc is missing"; fail=1; continue; fi
  for need in "## X-AetherGuide-Family: $fam" "## Dependencies: AetherGuide, AetherGuide_Campaign" \
              "## LoadOnDemand: 1" "## X-Part-Of: AetherGuide" "## Interface: 16001" "## Version: $root_version"; do
    if ! tr -d '\r' < "$toc" | grep -qxF "$need"; then echo "LAYOUT: $toc needs '$need'"; fail=1; fi
  done
  list="$(grep -E "^[[:space:]]*$fam=\{" Manifest.lua)"
  if [[ -z "$list" ]]; then echo "LAYOUT: Manifest.lua has no $fam family"; fail=1; continue; fi
  ids="$(cat "$dir"/*.lua | sed -n 's/^AetherGuide:RegisterGuide({$//;/^    id = "/s/^    id = "\([^"]*\)".*/\1/p')"
  n=0
  while IFS= read -r id; do
    [[ -z "$id" ]] && continue
    n=$((n + 1))
    if [[ "$list" != *"\"$id\""* ]]; then echo "LAYOUT: $id ($dir) isn't in Manifest.lua's $fam list"; fail=1; fi
  done <<< "$ids"
  listed="$(grep -o '"[^"]*"' <<< "$list" | wc -l | tr -d ' ')"
  if [[ "$listed" != "$n" ]]; then
    echo "LAYOUT: Manifest.lua lists $listed $fam guides, $dir has $n (run python3 tools/layout.py)"; fail=1
  fi
  manifest_ids=$((manifest_ids + n))
done
if [[ $manifest_ids -eq 0 ]]; then echo "LAYOUT: no campaign guides found"; fail=1; fi

# Load the catalog and each family add-on's TOC files in Lua: every family
# registers exactly the guides the catalog lists for it, and EngineCheck asks
# older engines to update.
LUA="${LUA:-lua5.1}"
if command -v "$LUA" >/dev/null 2>&1; then
  if ! "$LUA" tests/manifest_test.lua; then fail=1; fi
else
  echo "(skipped tests/manifest_test.lua: no $LUA)"
fi

# Class quest walkthroughs (tools/class_walkthroughs.py) are applied to every route file.
if command -v python3 >/dev/null 2>&1; then
  if ! python3 tools/class_walkthroughs.py --check; then
    echo "WALKTHROUGHS: run python3 tools/class_walkthroughs.py"; fail=1
  fi
  # DEV14.132: objective counts and the owner's reviewed edits (tools/route_overlay.py,
  # docs/DEV14-CONTENT-REVIEW.md) are on every route file, and none has gone stale.
  if ! python3 tools/objective_counts.py --check > /dev/null; then
    echo "COUNTS: run python3 tools/objective_counts.py"; fail=1
  fi
  if ! python3 tools/route_overlay.py --check; then
    echo "OVERLAY: run python3 tools/route_overlay.py (stale edits: see docs/DEV14-CONTENT-REVIEW.md)"; fail=1
  fi
  if ! python3 tests/route_overlay_test.py > /dev/null 2>&1; then
    echo "OVERLAY: python3 tests/route_overlay_test.py fails"; fail=1
  fi
  # Guide sections (place names) and chapter descriptions (tools/section_names.py).
  if ! python3 tools/section_names.py --check > /dev/null; then
    echo "SECTIONS: run python3 tools/section_names.py"; fail=1
  fi
  if ! python3 tests/section_names_test.py > /dev/null 2>&1; then
    echo "SECTIONS: python3 tests/section_names_test.py fails"; fail=1
  fi
  # The starter routes' turn-ins, whatever order a step's fields are in.
  if ! python3 tests/starter_dir_test.py > /dev/null 2>&1; then
    echo "STARTER: python3 tests/starter_dir_test.py fails"; fail=1
  fi
fi

# The checks against the data (set ENGINE to the engine repo and QUESTIEDB to a
# QuestieDB checkout; ATT, an AllTheThings checkout, is optional). CI has no
# QuestieDB, so these run locally: see tools/README.md, "Checks against the data".
# Quest names for every route and pack quest, in the engine repo.
if [[ -n "${ENGINE:-}" && -n "${QUESTIEDB:-}" ]]; then
  if ! python3 tools/quest_names.py --questiedb "$QUESTIEDB" --engine "$ENGINE" --check; then fail=1; fi
  # Grinding spots, quest chains and picture keys (tools/route_data.py).
  if ! python3 tools/route_data.py --questiedb "$QUESTIEDB" --check; then fail=1; fi
  # Every route family against QuestieDB: quests exist, prerequisites come first,
  # givers stand where the steps say (tools/verify.py --questiedb).
  if ! python3 tools/verify.py --questiedb "$QUESTIEDB" --starter "$ENGINE" > /tmp/ag_verify_$$.txt 2>&1; then
    grep '^FAIL' /tmp/ag_verify_$$.txt | head -40; tail -1 /tmp/ag_verify_$$.txt; fail=1
  fi
  rm -f /tmp/ag_verify_$$.txt
  # The Dungeons and classes pack against QuestieDB and the starter routes.
  if ! python3 tools/packs/verify_dungeons_classes.py --questiedb "$QUESTIEDB" --starter "$ENGINE" > /dev/null 2>&1; then
    echo "DUNGEONS AND CLASSES: python3 tools/packs/verify_dungeons_classes.py --questiedb ... --starter ... fails"; fail=1
  fi
  # Every pack and the dungeon quest guides against QuestieDB (and AllTheThings
  # when ATT is set too).
  vp=(--questiedb "$QUESTIEDB" --att-world tools/data/att_world.json)
  [[ -n "${ATT:-}" ]] && vp+=(--att "$ATT")
  if ! python3 tools/packs/verify_packs.py "${vp[@]}" > /dev/null 2>&1; then
    echo "PACKS: python3 tools/packs/verify_packs.py ${vp[*]} fails"; fail=1
  fi
  # Every dungeon and raid: boss steps, spots, ways and loot (tools/audit/DUNGEONS.md, 5.0 #71-#73).
  if [[ -n "${ATT:-}" ]] && ! python3 tools/dungeon_coverage.py --att "$ATT" --check > /dev/null; then
    echo "DUNGEONS: python3 tools/dungeon_coverage.py --att ... --check fails"; fail=1
  fi
  # Every guide, step by step (tools/audit_guides.py; tools/audit/REPORT.md).
  if ! python3 tools/audit_guides.py --questiedb "$QUESTIEDB" --engine "$ENGINE" \
      --fail-on name,objective,class,race,stray,orphan,level,zone,dupe,text,after,excl,reqlevel,vague; then fail=1; fi
  # 9.0 (9022, 9023): notes say what to do; no legal walk saving left between nearby objectives.
  if ! python3 tools/note_clarity.py --questiedb "$QUESTIEDB" --check > /dev/null; then
    echo "NOTES: run python3 tools/note_clarity.py --questiedb ..."; fail=1
  fi
  if ! python3 tools/cluster_pass.py --questiedb "$QUESTIEDB" --check > /dev/null; then
    echo "CLUSTERS: run python3 tools/cluster_pass.py --questiedb ..."; fail=1
  fi
fi

# 9.0 (9021, 9024): the whole library run as the game runs it, every registered
# guide audited; every removed mount route reviewed.
if command -v python3 >/dev/null 2>&1 && command -v lua5.1 >/dev/null 2>&1; then
  if ! python3 tools/library_audit.py --check > /dev/null; then
    echo "LIBRARY: python3 tools/library_audit.py --check fails"; fail=1
  fi
  for t in library_audit removed_mounts note_clarity cluster_pass; do
    if ! QUESTIEDB="${QUESTIEDB:-}" python3 "tests/${t}_test.py" >/dev/null 2>&1; then
      echo "9.0: python3 tests/${t}_test.py fails"; fail=1
    fi
  done
fi

# AetherGuide_Content (tools/build_content.py): the parts the download service
# stitches into each buyer's folder build, and stitched zips are whole.
if command -v python3 >/dev/null 2>&1; then
  if ! python3 tests/content_test.py; then fail=1; fi
  # The content build gives the same bytes every time (5.0 #145).
  if ! python3 tests/reproducible_build_test.py >/dev/null; then
    echo "BUILD: python3 tests/reproducible_build_test.py fails (two builds differ)"; fail=1
  fi
  # Every crafting profession's checked stages run 1 to 300 (5.0 #51).
  if ! python3 tests/profession_ledger_test.py >/dev/null; then
    echo "PROFESSIONS: python3 tests/profession_ledger_test.py fails"; fail=1
  fi
  # Boss spots and ways, walkthrough boss steps and class advice (5.0 #71, #72, #91, #92).
  if ! python3 tests/dungeon_routes_test.py >/dev/null; then
    echo "DUNGEON ROUTES: python3 tests/dungeon_routes_test.py fails"; fail=1
  fi
  # Talent builds for the class guides fit the talent trees (tools/packs/talent_builds.py).
  if ! python3 tests/talent_builds_test.py >/dev/null; then
    echo "TALENTS: python3 tests/talent_builds_test.py fails"; fail=1
  fi
fi

# The 8.0 content tools (tools/studio.py, tools/refdb.py), and every reference
# override has its source and its line in the change log.
if command -v python3 >/dev/null 2>&1; then
  if ! python3 tests/content_tools_test.py >/dev/null 2>&1; then
    echo "CONTENT TOOLS: python3 tests/content_tools_test.py fails"; fail=1
  fi
  if ! python3 tools/refdb.py check; then fail=1; fi
fi

# 9.0 content release engineering (tools/content_release.py, build_content.py's
# lock and licences, refdb.py's approvals).
if command -v python3 >/dev/null 2>&1; then
  for t in guide_manifest release_changes minimal_guide content_licenses approval_log pinned_build; do
    if ! python3 "tests/${t}_test.py" >/dev/null 2>&1; then
      echo "RELEASE: python3 tests/${t}_test.py fails"; fail=1
    fi
  done
fi

# The 4.1 route variants' rules (duo, hardcore duo, healer, PvP realm, quiet; the speed route's gear names).
if command -v python3 >/dev/null 2>&1; then
  if ! python3 tests/route_variants_41_test.py >/dev/null; then
    echo "VARIANTS: python3 tests/route_variants_41_test.py fails"; fail=1
  fi
  # Quest experience for the engine's leveling lab (route_data.py quest_xp).
  if ! python3 tests/route_data_xp_test.py >/dev/null; then
    echo "QUEST XP: python3 tests/route_data_xp_test.py fails"; fail=1
  fi
fi

# Zone travel and the pass that moves short zone visits (zone_travel.py, zone_regroup.py).
if command -v python3 >/dev/null 2>&1; then
  if ! python3 tests/zone_regroup_test.py >/dev/null; then
    echo "ZONE REGROUP: python3 tests/zone_regroup_test.py fails"; fail=1
  fi
fi

# Guide drafts (tools/draft_guides.py): the tool works, and a generated, unreviewed
# guide never reaches a shipped file (drafts live in tools/drafts/, outside git and every TOC).
if command -v python3 >/dev/null 2>&1; then
  if ! python3 tests/draft_guides_test.py >/dev/null; then
    echo "DRAFTS: python3 tests/draft_guides_test.py fails"; fail=1
  fi
fi
while IFS= read -r f; do
  if grep -q "^[[:space:]]*generated = {" "$f"; then
    echo "DRAFT: $f holds a generated draft guide; review it and move it into a generator instead"; fail=1
  fi
done < <(git ls-files '*.lua' | grep -v '^tests/\|^tools/')
if [[ -n "$(git ls-files 'tools/drafts/*')" ]]; then
  echo "DRAFT: tools/drafts/ is for local drafts only; don't commit it"; fail=1
fi

# Nearby objectives done together (objective_group.py).
if command -v python3 >/dev/null 2>&1; then
  if ! python3 tests/objective_group_test.py >/dev/null; then
    echo "OBJECTIVE GROUP: python3 tests/objective_group_test.py fails"; fail=1
  fi
fi

# The reference data report (reference_report.py): conflicts, missing, coverage, history.
if command -v python3 >/dev/null 2>&1; then
  if ! python3 tests/reference_report_test.py >/dev/null; then
    echo "REFERENCE REPORT: python3 tests/reference_report_test.py fails"; fail=1
  fi
fi

# 10.0 (10-802): no merge-conflict markers in any tracked file, and the hooks
# that refuse them (tools/hooks/: git config core.hooksPath tools/hooks).
if ! bash tools/check_conflict_markers.sh; then fail=1; fi
if command -v python3 >/dev/null 2>&1; then
  if ! python3 tests/conflict_markers_test.py >/dev/null 2>&1; then
    echo "MARKERS: python3 tests/conflict_markers_test.py fails"; fail=1
  fi
  # 10.0 (10-801): the release dry run sets up the same tools as the release.
  if ! python3 tools/workflow_tools.py >/dev/null; then python3 tools/workflow_tools.py; fail=1; fi
  if ! python3 tests/workflow_tools_test.py >/dev/null 2>&1; then
    echo "DRY RUN: python3 tests/workflow_tools_test.py fails"; fail=1
  fi
  # 10.0 (10-804, 10-102): the engine's starter routes are the one copy; planning
  # again keeps their text and section names (with ENGINE and QUESTIEDB set,
  # tools/starter_routes.py --check runs against the engine's files).
  if ! ENGINE="${ENGINE:-}" QUESTIEDB="${QUESTIEDB:-}" python3 tests/starter_keep_test.py > /tmp/ag_sk_$$.txt 2>&1; then
    grep FAIL /tmp/ag_sk_$$.txt; echo "STARTER: python3 tests/starter_keep_test.py fails"; fail=1
  fi
  rm -f /tmp/ag_sk_$$.txt
  if [[ -n "${ENGINE:-}" && -n "${ATT:-}" ]] && ! python3 tools/starter_zephras.py --att "$ATT" \
      --out "$ENGINE/AetherGuide_Starter/Skyborne_ZephrasIsle.lua" --check > /dev/null; then
    echo "STARTER: python3 tools/starter_zephras.py --att ... --out ... --check fails"; fail=1
  fi
fi
# 10.0 (10-805): every shipped guide passes the engine's own guide-format check
# (ENGINE: a checkout of the engine's matching branch; CI clones it).
if [[ -n "${ENGINE:-}" ]] && command -v lua5.1 >/dev/null 2>&1; then
  if ! lua5.1 tools/guide_format.lua > /tmp/ag_gf_$$.txt; then
    grep -v "^Guide format" /tmp/ag_gf_$$.txt | head -30; echo "GUIDE FORMAT: lua5.1 tools/guide_format.lua fails"; fail=1
  fi
  rm -f /tmp/ag_gf_$$.txt
  if ! python3 tests/guide_format_test.py > /dev/null 2>&1; then
    echo "GUIDE FORMAT: python3 tests/guide_format_test.py fails"; fail=1
  fi
fi

if [[ $fail -eq 0 ]]; then echo "All checks passed."; fi
exit $fail
