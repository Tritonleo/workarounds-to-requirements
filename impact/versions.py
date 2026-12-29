"""Extract library-only source snapshots. Never run upstream project install/test commands."""

import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import check_output as sandbox_output, run as sandbox_run

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "results"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args]).decode().strip()


def save(path, obj):
    path.write_text(
        json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")) + "\n"
    )


def load(name):
    return json.loads((DATA / (name + ".json")).read_text())


def build(work, base, app, rev):
    folder = base / (app + "-" + rev)
    if (folder / "worker.cjs").exists():
        return folder
    folder.mkdir(exist_ok=True)
    files = subprocess.check_output(["git", "-C", work / app, "archive", rev])
    with tarfile.open(fileobj=io.BytesIO(files)) as arc:
        for m in arc:
            if (
                m.isfile()
                and m.name.endswith((".js", ".ts", ".json"))
                and (
                    "/" not in m.name
                    or m.name.split("/")[0]
                    in ("lib", "src", "functions", "classes", "internal", "ranges")
                )
            ):
                arc.extract(m, folder, filter="data")
    if app == "minimatch":
        entry = "src/index.ts" if (folder / "src/index.ts").exists() else "minimatch.js"
    elif app == "picomatch":
        entry = (
            "lib/picomatch.js"
            if (folder / "lib/picomatch.js").exists()
            else "picomatch.js"
        )
    else:
        entry = "semver.js" if (folder / "semver.js").exists() else "index.js"
    sandbox_run(
        [
            work / "node_modules/.bin/esbuild",
            entry,
            "--bundle",
            "--platform=node",
            "--format=cjs",
            "--log-level=error",
            "--outfile=app.cjs",
        ],
        cwd=folder,
        check=True,
        readable=[work / "node_modules"],
        writable=[folder],
        timeout=60,
    )
    shutil.copy(ROOT / "worker.cjs", folder)
    return folder


def invoke(folder, app, rows):
    return json.loads(
        sandbox_output(
            ["node", "--permission", "--allow-fs-read=" + str(folder), "worker.cjs"],
            cwd=folder,
            input=json.dumps([app, rows]).encode(),
            timeout=15,
            env={"PATH": os.environ["PATH"], "TZ": "UTC", "HOME": str(folder)},
            readable=[folder],
        )
    )
