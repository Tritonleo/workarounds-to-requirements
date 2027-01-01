#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean --version
for mod in Evidence Budget Scope Shared Shapes Attain Obstruction; do
  lean -DwarningAsError=true -o "$tmp/$mod.olean" "$mod.lean"
done
lean -DwarningAsError=true Audit.lean > "$tmp/audit"
cat "$tmp/audit"
if grep -q 'sorryAx' "$tmp/audit"; then exit 1; fi
test "$(grep -c 'Evidence\.' "$tmp/audit")" -eq 22
