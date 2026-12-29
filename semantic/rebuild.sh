#!/usr/bin/env bash
# Invoke from semantic/ with an empty directory. Optionally give an existing
# combinations build tree as the second argument to replay development inputs.
set -euo pipefail
work=${1:?pass an empty working directory}
mkdir -p "$work"
work=$(cd "$work" && pwd)
mkdir "$work/out"
python3 -B - "$work" <<'PY'
from pathlib import Path
import sys,subprocess
from sources import REPOS
for name,slug in [*( (name,r[0]) for name,r in REPOS.items()),("cmark","commonmark/cmark")]:
    subprocess.run(['git','clone','-q','--no-checkout','https://github.com/'+slug+'.git',Path(sys.argv[1])/name],check=True)
PY
git -C "$work/cmark" checkout -q --detach a8da5a2f252b96eca60ae8bada1a9ba059a38401
cmake -S "$work/cmark" -B "$work/build" -DCMARK_TESTS=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/build" --parallel 3
UV_CACHE_DIR="$work/uvcache" UV_PYTHON_INSTALL_DIR="$work/versions" uv python install --no-bin 3.8.20
python3 -E -S ../tools/dependency_sandbox.py install --python python3 \
  --target "$work/deps" --requirement requirements.txt --no-deps
cp package*.json "$work"
(cd "$work" && npm ci --cache "$work/cache" --ignore-scripts --no-audit --no-fund)
python3 -B screening.py "$work" "$work/out"
python3 -B capture.py "$work" "$work/out" "$work" test
if [[ -n "${2-}" ]]; then
  python3 -B capture.py "$2" "$work/out" "$work" dev
else
  cp -r results/dev "$work/out/"
fi
python3 -B measure.py "$work/out"
python3 -B diagnostics.py "$work/out"
python3 -B restore.py "$work/out" "$work" "$work"
diff -qr results "$work/out" --exclude=NOTICE.md
