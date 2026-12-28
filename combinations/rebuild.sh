#!/usr/bin/env bash
# Re-run in a fresh working directory. Invoke from combinations/.
set -euo pipefail
WORK=${1:?pass an empty working directory}
mkdir -p "$WORK"
WORK=$(cd "$WORK" && pwd)
OUT="$WORK/out"
mkdir -p "$OUT" "$WORK/legacy"
export PATH="$WORK/go/bin:$PATH"
python3 -B - "$WORK" <<'PY'
from pathlib import Path
import subprocess,sys
from builds import REPOS
work=Path(sys.argv[1])
for name,(slug,_,_,_) in {**REPOS,'cmark':('commonmark/cmark',None,None,None)}.items():
    subprocess.run(['git','clone','-q','--no-checkout','https://github.com/'+slug+'.git',work/name],check=True)
PY
git -C "$WORK/cmark" checkout -q --detach a8da5a2f252b96eca60ae8bada1a9ba059a38401
cmake -S "$WORK/cmark" -B "$WORK/build" -DCMARK_TESTS=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$WORK/build" --parallel 3
cp package*.json "$WORK/"
cp legacy/package*.json "$WORK/legacy/"
(cd "$WORK" && npm ci --ignore-scripts --no-audit --no-fund)
(cd "$WORK/legacy" && npm ci --ignore-scripts --no-audit --no-fund)
curl -fsSL https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.37.0/ecj-3.37.0.jar -o "$WORK/ecj.jar"
(cd "$WORK" && echo 'cde026ff966b48b5e5f148b6f041ceff3cf4f85cf75155f4ec0f40e4ee14b545  ecj.jar' | sha256sum -c -)
go version
python3 -B builds.py "$WORK"
python3 -B screen.py "$WORK" "$OUT"
python3 -B refilter.py "$WORK" "$OUT"
python3 -B replay.py "$WORK" "$OUT"
python3 -B releases.py "$WORK" "$OUT/releases"
python3 -B releases.py "$WORK" "$OUT/releases" link-md4c link-goldmark link-commonmark-java link-marked link-showdown link-markdown2
python3 -B evaluate.py --data "$OUT"
python3 -B evaluate.py --data "$OUT/releases"
for area in . releases; do
  for table in history cases summary stages stability; do
    diff -u "results/$area/$table.csv" "$OUT/$area/$table.csv" || echo "Inspect $area/$table before drawing conclusions."
  done
done
