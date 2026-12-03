#!/usr/bin/env bash
# Keep the campaign up with WoW: Forever: update the QuestieDB checkout to its
# latest Forever data, regenerate both route files, check them, and say what
# changed. See "Keeping up with Forever" in tools/README.md.
#
# Usage: tools/refresh.sh QUESTIEDB STARTER [ENGINE]
#   QUESTIEDB  the QuestieDB checkout (made as in tools/README.md)
#   STARTER    the public repo's AetherGuide_Starter folder
#   ENGINE     optional: the public repo (engine) checkout, to play the routes
#              in its simulator as well
# Env: QDB_REF=<commit> to use a given QuestieDB commit instead of the latest.
set -euo pipefail
QDB="$(cd "$1" && pwd)"
STARTER="$(cd "$2" && pwd)"
ENGINE="${3:-}"
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
# Only the files the generator reads (questdata.py); nothing in them is run but data tables.
PATHS=(data/Forever support/Forever/Zones support/Forever/QuestXP/xpDB-classic.lua)

before="$(git -C "$QDB" rev-parse HEAD)"
if [[ -n "${QDB_REF:-}" ]]; then
  target="$QDB_REF"
else
  echo "Fetching the latest QuestieDB..."
  git -C "$QDB" fetch -q --depth 1 origin master
  target="$(git -C "$QDB" rev-parse FETCH_HEAD)"
fi
# Move the checkout to the new commit and update just the data files (the
# checkout only ever has these; the rest of QuestieDB stays out of it).
git -C "$QDB" reset -q --soft "$target"
git -C "$QDB" checkout -q HEAD -- "${PATHS[@]}"
after="$(git -C "$QDB" rev-parse HEAD)"
echo "QuestieDB: ${before:0:7} -> ${after:0:7}"
if [[ "$before" != "$after" ]]; then
  echo "Forever data files changed upstream:"
  git -C "$QDB" diff --stat "$before" "$after" -- "${PATHS[@]}" | sed 's/^/  /' || true
  if [[ -z "$(git -C "$QDB" diff --name-only "$before" "$after" -- "${PATHS[@]}")" ]]; then
    echo "  (none of the files the generator reads)"
  fi
fi

old="$(mktemp -d)"
trap 'rm -rf "$old"' EXIT
cp AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua AetherGuide_Campaign_Campaign/Horde_Campaign_12_60.lua "$old/"

echo
echo "Regenerating the routes..."
python3 tools/generate.py --questiedb "$QDB" --starter "$STARTER"

echo
echo "Checking them..."
python3 tools/verify.py --questiedb "$QDB" --starter "$STARTER"
bash tests/check.sh
if [[ -n "$ENGINE" ]]; then
  ( cd "$ENGINE" && lua5.1 tests/simulate.lua "$ROOT/AetherGuide_Campaign_Campaign/Alliance_Campaign_12_60.lua" "$ROOT/AetherGuide_Campaign_Campaign/Horde_Campaign_12_60.lua" | tail -n 2 )
fi

echo
echo "What changed in the routes:"
python3 tools/route_diff.py "$old" "$ROOT"
echo
echo "Done. Review 'git diff', play the changed parts in game, then commit with the QuestieDB commit (${after:0:7}) in the message."
