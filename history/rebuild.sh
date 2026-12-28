#!/usr/bin/env bash
# Run from history/ with a new work directory on Linux x86-64.
set -euo pipefail
work=${1:?specify a work directory}
mkdir -p "$work"
work=$(cd "$work" && pwd)
if [[ -n "${2:-}" ]]; then cache=$(cd "$2" && pwd); fi
mkdir "$work/out"
cp results/*-ci.json "$work/out/"
cp downloads.sha256 "$work/"
python3 -B - "$work" <<'PY'
from pathlib import Path
import sys,subprocess
from joblog import REPOS
for name,slug in [*((k,r[0]) for k,r in REPOS.items()),("cmark","commonmark/cmark")]:
    subprocess.run(["git","clone","-q","--no-checkout","https://github.com/"+slug+".git",Path(sys.argv[1])/name],check=True)
PY
git -C "$work/cmark" checkout -q --detach a8da5a2f252b96eca60ae8bada1a9ba059a38401
cmake -S "$work/cmark" -B "$work/build" -DCMARK_TESTS=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/build" --parallel 3
(
  cd "$work"
  fetch_file() {
    if [[ -n "${cache:-}" ]]; then cp "$cache/$1" "$1"
    else curl -fsSL --retry 3 "$2" -o "$1"; fi
  }
  for v in 1.24.3 2.19.6 3.6.2; do
    mkdir "$v"
    fetch_file "$v/sdk.zip" "https://storage.googleapis.com/dart-archive/channels/stable/release/$v/sdk/dartsdk-linux-x64-release.zip"
  done
  for p in charcode-1.1.3 charcode-1.3.1 meta-1.9.1; do
    mkdir "$p"
    fetch_file "$p/pub.tar.gz" "https://pub.dev/api/archives/$p.tar.gz"
  done
  sha256sum -c downloads.sha256
  for v in 1.24.3 2.19.6 3.6.2; do unzip -q "$v/sdk.zip" -d "$v"; done
  for p in charcode-1.1.3 charcode-1.3.1 meta-1.9.1; do tar xzf "$p/pub.tar.gz" -C "$p" lib; done
)
python3 -B ledger.py "$work" "$work/out"
python3 -B census.py "$work" "$work/out"
python3 -B runstudy.py "$work" "$work/out" "$work"
python3 -B analyze.py "$work/out"
python3 -B diagnostics_history.py "$work/out"
python3 -B corroborate.py "$work" "$work/out"
diff -qr results "$work/out" --exclude=NOTICE.md
