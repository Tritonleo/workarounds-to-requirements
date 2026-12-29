#!/usr/bin/env bash
# Execute from placement/. An existing absolute build path and a new output directory.
set -euo pipefail
work=$(cd "${1:?provide work directory}" && pwd -P)
out=${2:?provide new result directory}
mkdir "$out"
cp -r results/history results/windows.json "$out/"
if [[ ${3:-} == --rescreen ]]; then
  python3 -B challenge.py "$work" "$out"
  python3 -B follow.py "$work" "$out"
else
  cp results/{panel,supplement}.json results/*-screen.json results/*-more.json "$out/"
fi
python3 -B focused.py "$work" "$out"
python3 -B cohort.py "$work" "$out"
python3 -B execute.py "$work" "$out"
python3 -B validate.py "$out" "$work"
python3 -B reach.py "$out" "$work"
python3 -B analyze.py "$out"
diff -qr results "$out" --exclude=NOTICE.md
