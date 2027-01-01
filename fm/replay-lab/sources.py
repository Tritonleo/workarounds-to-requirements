"""Download only pinned GitHub snapshots. Verify import trees, never run project installers."""

import hashlib
import json
import shutil
import tarfile
import tempfile
import time
import urllib.request
from importlib.metadata import distribution
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".sources"
HISTORY = json.loads((ROOT / "data/history.json").read_text())
STAGES = ("base", "early", "final")


def module_dir(k, stage):
    repo = HISTORY[k]["repo"]
    return (
        CACHE
        / HISTORY[k][stage]
        / ("src" if repo in ("python-attrs/attrs", "pallets/jinja") else ".")
    )


def digest(root):
    h = hashlib.sha256()
    for path in sorted(root.rglob("*.py")):
        h.update(path.relative_to(root).as_posix().encode() + b"\0")
        h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def fetch(k, stage):
    c = HISTORY[k]
    sha = c[stage]
    top = CACHE / sha
    if top.exists():
        return
    url = f"https://codeload.github.com/{c['repo']}/tar.gz/{sha}"
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        src = Path(tmp) / "src"
        for retry in range(3):
            try:
                urllib.request.urlretrieve(url, Path(tmp) / "snapshot.tar.gz")
                break
            except OSError:
                if retry == 2:
                    raise
                time.sleep(2)
        with tarfile.open(Path(tmp) / "snapshot.tar.gz") as archive:
            for member in archive:
                p = PurePosixPath(member.name)
                if p.is_absolute() or ".." in p.parts:
                    raise ValueError(member.name)
                if not member.isfile() or p.suffix != ".py":
                    continue
                rel = p.parts[1:]
                if rel[0] not in ("src", "babel", "more_itertools"):
                    continue
                dest = src.joinpath(*rel)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(archive.extractfile(member).read())
        src.rename(top)


def check(k, stage):
    expected = json.loads((ROOT / "data/trees.json").read_text())
    sha = HISTORY[k][stage]
    if digest(CACHE / sha) != expected[sha]:
        raise ValueError(f"Source mismatch: {k} {stage}")


def locale_data(k, stage):
    # Git does not contain the compiled CLDR tables. Only the PO header
    # formatter needs these three package files, never the wheel's code.
    if k == "1105":
        wheel = distribution("Babel")
        if wheel.version != "2.15.0":
            raise RuntimeError("Install requirements.txt")
        for rel in ("global.dat", "locale-data/root.dat", "locale-data/en.dat"):
            dest = module_dir(k, stage) / "babel" / rel
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(wheel.locate_file("babel/" + rel), dest)


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    for k in HISTORY:
        for stage in STAGES:
            fetch(k, stage)
            check(k, stage)
            locale_data(k, stage)
        print("verified", k)
