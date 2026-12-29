#!/usr/bin/env bash
# From scope/, with pinned upstream sources and the placement/ build layout.
set -euo pipefail
work=$(cd "$1" && pwd -P)
out=$2
mkdir "$out"
cp -r results/history results/windows.json "$out/"
if [[ ${3:-} == --rescreen ]]; then
  python3 -B discovery.py "$work" "$out"
else
  cp results/{panel,markdown,markdown-it-py,marko,mistune,rt-marko,rt-mistune}.json "$out/"
fi
python3 -B supplement_scope.py "$work" "$out"
python3 -B release_scope.py "$work" "$out"
python3 -B evidence_scope.py "$work" "$out"
python3 -B replay_scope.py "$work" "$out"
python3 -B score_scope.py "$out"
diff -qr results "$out" --exclude=NOTICE.md
