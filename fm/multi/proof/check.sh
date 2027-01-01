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
(cd ../../field/proof && compile_module Frontier && compile_module Protocol)
(cd ../../recourse/proof && compile_module Paid)
(cd ../../chain/proof && compile_module Model && compile_module Window && compile_module Bounds)
for mod in Many Raw Join Upper Budget Blocks Uniform Checker Examples Audit; do
  compile_module "$mod"
done
