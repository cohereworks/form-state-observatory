#!/usr/bin/env bash
# Append downloaded per-engine evidence to the ledger, rebuild the generated
# findings section, verify, and stage the result under ledger-update/ as a
# patch plus the changed files. Never commits and never needs a token.
#   usage: scripts/ledger_update.sh <dir holding the downloaded browser-evidence-<engine> artifacts>
set -euo pipefail
incoming="${1:?usage: ledger_update.sh <incoming dir>}"
dirs=()
for engine in chromium firefox webkit; do
  dir="$incoming/browser-evidence-$engine/artifacts/$engine"
  [ -f "$dir/evidence.json" ] || dir="$incoming/browser-evidence-$engine/$engine"
  if [ -f "$dir/evidence.json" ]; then dirs+=("$dir"); else echo "::warning::no evidence for $engine in this run"; fi
done
mkdir -p ledger-update
if [ "${#dirs[@]}" -eq 0 ]; then
  echo "no evidence to ledger" | tee ledger-update/README.txt
  exit 0
fi
python3 scripts/ledger.py add "${dirs[@]}"
python3 scripts/ledger.py render
python3 scripts/ledger.py verify
python3 scripts/ledger.py status
git add -A evidence/ledger docs/FINDINGS.md
git diff --cached --binary > ledger-update/ledger-update.patch
git diff --cached --stat | tee ledger-update/README.txt
mkdir -p ledger-update/files
git diff --cached --name-only | while read -r file; do
  mkdir -p "ledger-update/files/$(dirname "$file")"
  cp "$file" "ledger-update/files/$file"
done
