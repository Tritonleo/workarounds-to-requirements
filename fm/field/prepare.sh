#!/usr/bin/env bash
# Run inside an empty, isolated work directory with uv, Python 3.12 and GCC.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
test ! -e .venv
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r "$src/dev-py312.txt"
python - "$src/data/sources.json" <<'PY'
import hashlib,json,sys,tarfile
from pathlib import Path
from urllib.request import urlopen
for c in json.load(open(sys.argv[1])):
    for r,sha in c.get("tar_sha256",{}).items():
        target = Path(str(c["pr"])+r)
        target.mkdir()
        url = f"https://codeload.github.com/{c['repo']}/tar.gz/{c[r]}"
        data = urlopen(url,timeout=180).read()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(url)
        archive=target.with_suffix('.tgz')
        archive.write_bytes(data)
        with tarfile.open(archive) as t:
            def members():
                for item in t:
                    name=item.name.partition('/')[2]
                    if name:
                        yield item.replace(name=name)
            t.extractall(target,members=members(),filter="data")
PY
export CFLAGS=-O0 CXXFLAGS=-O0 SETUPTOOLS_SCM_PRETEND_VERSION=8.1.0.dev0
for dir in 72320head 72320base; do
  (cd "$dir" && python -m pip install . --no-build-isolation --no-deps --target="../$dir-lib" \
      -Ccompile-args=-j3 -Csetup-args=-Dbuildtype=debug)
done
export CC=gcc CXX=g++ LDSHARED='gcc -shared'
for dir in 20223head 20223base; do
  (cd "$dir" && python setup.py build_ext --inplace -j 3)
done
