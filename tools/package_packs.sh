#!/usr/bin/env bash
# Zip each guide pack as its own add-on: packs/<AddonFolder>/ becomes
# <OUT>/<AddonFolder>-v<Version>.zip, with <AddonFolder>/ at the top of the zip
# (so it unzips straight into Interface/AddOns) and <Version> read from the
# pack's own TOC. The download service (worker/src/products.js in the public
# repo) finds each pack on the releases by that name.
#
# Usage: tools/package_packs.sh [OUT]   (default: .release-packs)
# Used by .github/workflows/release.yml; check.yml runs it too, so a pack with
# a bad TOC fails before release day. Prints one line per zip.
#
# The campaign's own add-ons (AetherGuide_Campaign and its route families
# AetherGuide_Campaign_<Family>/ at the repo root, tools/layout.py) are not
# packs: they ship together in the one AetherGuide_Campaign zip the BigWigs
# packager builds (.pkgmeta move-folders), which the download service finds as
# AetherGuide_Campaign-*.zip. A pack folder must not use those names.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${1:-.release-packs}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
fail=0
count=0
for dir in packs/*/; do
  name="$(basename "$dir")"
  if [[ "$name" == AetherGuide_Campaign || "$name" == AetherGuide_Campaign_* ]]; then
    echo "ERROR: packs/$name: AetherGuide_Campaign* names belong to the campaign zip, not a pack" >&2; fail=1; continue
  fi
  toc="$dir$name.toc"
  if [[ ! -f "$toc" ]]; then
    echo "ERROR: $dir has no $name.toc" >&2; fail=1; continue
  fi
  version="$(sed -n 's/^## Version:[[:space:]]*\([^[:space:]]*\).*/\1/p' "$toc" | tr -d '\r' | head -n 1)"
  if [[ ! "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "ERROR: $toc needs a '## Version: 1.2.3' line (found '${version}')" >&2; fail=1; continue
  fi
  zipname="$name-v$version.zip"
  rm -f "$OUT/$zipname"
  # Only what the add-on needs: its TOC, the Lua files and text files (the
  # third-party notices). No dotfiles or editor leftovers.
  ( cd packs && find "$name" -type f \( -name '*.toc' -o -name '*.lua' -o -name '*.txt' \) ! -name '.*' \
      | LC_ALL=C sort | zip -q -X "$OUT/$zipname" -@ )
  echo "$OUT/$zipname ($(unzip -Z1 "$OUT/$zipname" | wc -l | tr -d ' ') files)"
  count=$((count + 1))
done
if [[ $count -eq 0 ]]; then
  echo "ERROR: no packs found under packs/" >&2; fail=1
fi
exit $fail
