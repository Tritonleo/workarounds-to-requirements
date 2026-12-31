#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'python3 -c "import shutil, sys; shutil.rmtree(sys.argv[1])" "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean --version
for mod in Relative Frontier Protocol Drift Axes Geometry Noise Audit; do
    lean -DwarningAsError=true -o "$tmp/$mod.olean" "$mod.lean"
done
