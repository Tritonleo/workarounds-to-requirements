"""Regenerate public evidence from pinned sources in a separate directory."""

import csv
import hashlib
import json
import re
import sys
import time
import tomllib
from pathlib import Path
from urllib.request import urlopen

DATA = Path(__file__).resolve().parent / "data"
PROJECTS = json.loads((DATA / "sources.json").read_text())
VERSIONS = ("2.0.0", "2.0.2", "2.1.0", "2.2.6", "2.3.3", "2.4.3", "2.5.1", "2.5.2")
CACHE = Path(sys.argv[2]) if len(sys.argv) > 2 else None


def get(url, name):
    if CACHE and (CACHE / name).is_file():
        return (CACHE / name).read_bytes()
    for attempt in range(3):
        try:
            with urlopen(url, timeout=60) as r:
                return r.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3)


def dumps(path, obj):
    path.write_text(
        json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )


def write(path, header, values):
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(values)


def snapshot(c, rev):
    n = str(c["pr"])
    file = "setup.py" if n == "38483" else "pyproject.toml"
    url = f"https://raw.githubusercontent.com/{c['repo']}/{c[rev]}/"
    src = get(url + file, n + rev + file)
    wf = get(url + c["path"], n + rev + ".yml")
    text = src.decode()
    if file == "setup.py":
        requires = re.search(r"python_requires='([^']+)'", text)[1]
        numpy = [re.search(r"'(numpy>=[^']+)'", text)[1]]
        classifiers = text
    else:
        info = tomllib.loads(text)["project"]
        requires = info["requires-python"]
        numpy = [s for s in info["dependencies"] if s.startswith("numpy")]
        classifiers = "\n".join(info["classifiers"])
    classifiers = re.findall(r"Python :: 3\.(\d+)", classifiers)
    marker = {
        "72320": r"^ +environment: \[py3",
        "20223": r"linux: py\d+-test-oldestdeps",
        "38483": r'^ +python: \["3\.1[12]", "3.14"\]',
        "68435": r"^    (# )?if: false$|python-version: '3.15-dev'",
    }[n]
    lines = [
        (i, l.strip())
        for i, l in enumerate(wf.decode().splitlines(), 1)
        if re.search(marker, l)
    ]
    assert lines and classifiers and numpy
    return dict(
        file=file,
        file_hash=hashlib.sha256(src).hexdigest(),
        requires=requires,
        numpy=numpy,
        classifiers=list(map(int, classifiers)),
        workflow_hash=hashlib.sha256(wf).hexdigest(),
        workflow_lines=lines,
    )


def extract(dest):
    job_rows, actions, meta = [], [], {}
    runs = []
    for c in PROJECTS:
        n = str(c["pr"])
        meta[n] = {r: snapshot(c, r) for r in ["base", "head", "merge"]}
        root = "https://api.github.com/repos/" + c["repo"] + "/actions/runs/"
        for run in c["previous"] + [c["run"]]:
            target = run == c["run"]
            # Retrieve the exact workflow, not the current default branch.
            if CACHE and not target:
                r = next(
                    d
                    for d in json.loads((CACHE / (n + "prev")).read_bytes())[
                        "workflow_runs"
                    ]
                    if d["id"] == run
                )
            else:
                r = json.loads(
                    get(root + str(run), n + ("correctrun" if n == "38483" else "run"))
                )
            assert r["id"] == run and r["path"] == c["path"] and r["run_attempt"] == 1
            assert r["conclusion"] == "success"
            if target:
                assert r["head_sha"] == c["head"] and r["event"] == "pull_request"
            else:
                assert (
                    r["created_at"][:10] < c["opened"][:10]
                    and r["event"] == "push"
                    and r["head_branch"] == "main"
                )
            runs.append([n, run, r["head_sha"], r["event"], r["created_at"]])
            key = n + "jobs" + ("" if target else str(run))
            if n == "38483" and target:
                key = "j" + str(run)
            payload = json.loads(get(root + str(run) + "/jobs?per_page=100", key))
            assert len(payload["jobs"]) == payload["total_count"]
            for j in sorted(payload["jobs"], key=lambda x: x["id"]):
                assert j["head_sha"] == r["head_sha"] and j["run_attempt"] == 1
                job_rows.append(
                    [
                        run,
                        j["id"],
                        j["name"],
                        j["conclusion"],
                        j["started_at"],
                        j["completed_at"],
                    ]
                )
                for s in j["steps"]:
                    if (
                        s["name"]
                        in [
                            "Test (not single_cpu)",
                            "Test (single_cpu)",
                            "Build pandas",
                        ]
                        and s["conclusion"] == "success"
                    ):
                        actions.append(
                            [
                                run,
                                j["id"],
                                s["name"],
                                s["started_at"],
                                s["completed_at"],
                            ]
                        )
    dumps(dest / "policies.json", meta)
    write(dest / "runs.csv", "pr run commit event created", runs)
    write(dest / "jobs.csv", "run job label result start end", job_rows)
    write(dest / "steps.csv", "run job step start end", actions)
    wheels = []
    for v in VERSIONS:
        p = json.loads(get(f"https://pypi.org/pypi/numpy/{v}/json", "np" + v))
        for e in sorted(p["urls"], key=lambda x: x["filename"]):
            m = re.fullmatch(
                r"numpy-.*-cp3(1[1-5])-cp3\1-manylinux.*x86_64.whl", e["filename"]
            )
            if m:
                wheels.append(
                    [
                        v,
                        m[1],
                        e["upload_time_iso_8601"],
                        e["filename"],
                        e["digests"]["sha256"],
                    ]
                )
    write(dest / "wheels.csv", "numpy minor uploaded filename sha256", wheels)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    extract(out)
