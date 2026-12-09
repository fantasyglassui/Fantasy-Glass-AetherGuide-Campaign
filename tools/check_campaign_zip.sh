#!/usr/bin/env bash
# Check a packaged campaign zip (AetherGuide_Campaign-<tag>-forever.zip from the
# BigWigs packager, see .pkgmeta): it must hold exactly the seven add-on folders,
# AetherGuide_Campaign and the five load-on-demand route families
# (tools/layout.py), each with its own TOC, so it unzips straight into
# Interface/AddOns. Prints the zip's top-level folders.
#
# Usage: tools/check_campaign_zip.sh ZIP
# Used by .github/workflows/release.yml and check.yml after the packager runs.
set -euo pipefail
zip="${1:?usage: tools/check_campaign_zip.sh ZIP}"
want="AetherGuide_Campaign AetherGuide_Campaign_Alt AetherGuide_Campaign_Campaign AetherGuide_Campaign_Dungeon AetherGuide_Campaign_Group AetherGuide_Campaign_Hardcore AetherGuide_Campaign_Speed"
# 4.1 routes-41b families (sorted in with the rest).
want="$(tr ' ' '\n' <<< "$want AetherGuide_Campaign_Caster AetherGuide_Campaign_Duo AetherGuide_Campaign_Hardcoreduo AetherGuide_Campaign_Healer AetherGuide_Campaign_Melee AetherGuide_Campaign_Pvp AetherGuide_Campaign_Quiet AetherGuide_Campaign_Runs AetherGuide_Campaign_Nogrind AetherGuide_Campaign_Gather" | LC_ALL=C sort -u | tr '\n' ' ' | sed 's/ $//')"
entries="$(unzip -Z1 "$zip")"
top="$(sed 's|/.*||' <<< "$entries" | LC_ALL=C sort -u | tr '\n' ' ' | sed 's/ $//')"
echo "$(basename "$zip"): $top"
fail=0
if [[ "$top" != "$want" ]]; then
  echo "ERROR: expected top-level folders: $want" >&2; fail=1
fi
for d in $want; do
  if ! grep -qxF "$d/$d.toc" <<< "$entries"; then
    echo "ERROR: $d/$d.toc is missing from the zip" >&2; fail=1
  fi
done
# The catalog folder carries no route files; each family folder carries its own.
if grep -qE '^AetherGuide_Campaign/[^/]+_(12_60|Alliance|Horde|Quests)\.lua$' <<< "$entries"; then
  echo "ERROR: route files in AetherGuide_Campaign/ (they belong in the family folders)" >&2; fail=1
fi
for f in Manifest.lua EngineCheck.lua; do
  if ! grep -qxF "AetherGuide_Campaign/$f" <<< "$entries"; then
    echo "ERROR: AetherGuide_Campaign/$f is missing from the zip" >&2; fail=1
  fi
done
if grep -qE '^AetherGuide_Campaign/(tools|tests|packs)/' <<< "$entries"; then
  echo "ERROR: tools/, tests/ or packs/ got into the zip (.pkgmeta ignore)" >&2; fail=1
fi
exit $fail
