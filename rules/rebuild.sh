#!/usr/bin/env bash
# Run in rules/ in an isolated Linux environment. The first argument must be a fresh path.
set -euo pipefail
work=${1:?provide an empty work directory}
mkdir -p "$work"
work=$(cd "$work" && pwd)
out="$work/out"
mkdir "$out"
cp results/*-uploads.json results/*-drafts.json "$out/"
cp -r results/traces "$out/"
python3 -B - "$work" <<'PY'
from pathlib import Path
import subprocess as sp,sys
from core import APPS,read
w=Path(sys.argv[1])
for name,slug in [*((a,z[0]) for a,z in APPS.items()),("cmark","commonmark/cmark"),("md4c","mity/md4c")]:
    sp.run(["git","clone","-q","--no-checkout","https://github.com/"+slug+".git",w/name],check=True)
    frozen=w/"out"/(name+"-drafts.json")
    if frozen.is_file():
        for item in read(frozen):
            git=["git","-C",w/name]
            s=item["head"]
            if sp.run(git+["cat-file","-e",s]).returncode:
                sp.run(git+["fetch","-q","--no-tags","origin","refs/pull/"+str(item["pr"])+"/head"],check=False)
            if sp.run(git+["cat-file","-e",s]).returncode:
                sp.run(git+["fetch","-q","--no-tags","origin",s],check=True)
PY
git -C "$work/cmark" checkout -q --detach a8da5a2f252b96eca60ae8bada1a9ba059a38401
cmake -S "$work/cmark" -B "$work/build" -DCMARK_TESTS=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/build" --parallel 3
python3 -B - "$work" <<'PY'
from pathlib import Path
import sys
from oracle import MD
from builds import build
assert build(Path(sys.argv[1]),"md4c",MD)
PY
python3 -E -S ../tools/dependency_sandbox.py install --python python3 \
  --target "$work/deps" --requirement ../semantic/requirements.txt --no-deps
cp ../semantic/package*.json "$work/"
(
    cd "$work"
    curl -fsSL --retry 3 https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.37.0/ecj-3.37.0.jar -o ecj.jar
    echo 'cde026ff966b48b5e5f148b6f041ceff3cf4f85cf75155f4ec0f40e4ee14b545  ecj.jar' | sha256sum -c -
    npm ci --cache "$work/cache" --ignore-scripts --no-audit --no-fund
    curl -fsSL --retry 3 https://registry.npmjs.org/unicode-7.0.0/-/unicode-7.0.0-0.1.5.tgz -o unicode.tgz
    echo '8d99cf73b6840ec51f825c330150e9c33ea27967bda1d673358a4c6b19eb41e1  unicode.tgz' | sha256sum -c -
    mkdir -p node_modules/unicode-7.0.0
    tar xzf unicode.tgz --strip-components=1 -C node_modules/unicode-7.0.0 package/categories/P/regex.js
)
python3 -B oracle.py "$work" "$out"
python3 -B records.py "$work" "$out"
python3 -B scan_rules.py "$work" "$out"
python3 -B releases.py "$work" "$out"
python3 -B drafts.py "$work" "$out" marko markdown-it-py commonmark-java markdown
python3 -B supplemental.py "$work" "$out"
python3 -B sample.py "$work" "$out"
python3 -B evaluate_rules.py collect "$work" "$out"
python3 -B audit_rules.py collect "$out" "$work"
python3 -B sensitivity.py collect "$out" "$work"
python3 -B evaluate_rules.py write "$out"
python3 -B audit_rules.py write "$out"
python3 -B sensitivity.py write "$out"
diff -qr results "$out" --exclude=NOTICE.md --exclude='*-LICENSE.txt'
