#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean --version
compile_module() {
  lean -DwarningAsError=true -o "$tmp/$1.olean" "$1.lean"
}
(
  cd ../../info-bound/proof
  for mod in Evidence Shared Budget; do compile_module "$mod"; done
)
for mod in General Prefix Star Counts Boundary Symmetric Threshold Tight Gate Floors; do
  compile_module "$mod"
done
lean -DwarningAsError=true Audit.lean > "$tmp/audit"
cat "$tmp/audit"
if grep -q 'sorryAx' "$tmp/audit"; then exit 1; fi
test "$(grep -c '^#print axioms' Audit.lean)" = "$(grep -c "^'" "$tmp/audit")"
