#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean --version
(
  cd ../../field/proof
  for m in Frontier Protocol; do
    lean -DwarningAsError=true -o "$tmp/$m.olean" "$m.lean"
  done
)
for m in Paid Threshold Uniform Reserve Seven Bridge Depth Audit; do
  lean -DwarningAsError=true -o "$tmp/$m.olean" "$m.lean"
done
