"""Read only public build timestamps, coverage summary and Git identifiers."""

import json
import re
import sys
import subprocess as sp
from pathlib import Path
from datetime import datetime
from urllib.parse import quote
from core import APPS, seq, save, read


def fetch(path):
    return sp.check_output(
        [
            "curl",
            "-fsSL",
            "--retry",
            "2",
            "--max-time",
            "30",
            "https://coveralls.io/" + path,
        ]
    )


def public(a):
    for page in range(1, 300):
        v = json.loads(fetch("github/" + APPS[a][0] + ".json?page=" + str(page)))
        yield from v["builds"]
        if page == v["pages"]:
            break


def index(work, a, source):
    loc = {s: i for i, s in enumerate(seq(work, a))}
    found = {}
    for x in source:
        sha = x["commit_sha"]
        if (
            sha not in loc
            or not x["created_at"]
            or not x["calculated_at"]
            or not x.get("covered_percent")
        ):
            continue
        end = max(
            datetime.fromisoformat(x[k]).timestamp()
            for k in ("created_at", "calculated_at")
        )
        if sha not in found or end < found[sha]["end"]:
            found[sha] = dict(
                sha=sha,
                build=x["id"],
                index=loc[sha],
                created_at=x["created_at"],
                calculated_at=x["calculated_at"],
                percent=x["covered_percent"],
                end=end,
            )
    return sorted(found.values(), key=lambda x: x["index"])


def measure(r, files):
    base = "builds/" + str(r["build"]) + "/"
    v = json.loads(fetch(base + "source_files.json"))
    full = {}
    for pg in range(1, v["total_pages"] + 1):
        if pg > 1:
            v = json.loads(fetch(base + "source_files.json?page=" + str(pg)))
        rows = v["source_files"]
        for f in json.loads(rows) if isinstance(rows, str) else rows:
            fp = f["name"]
            if fp not in files:
                continue
            doc = fetch(base + "source?filename=" + quote(fp, safe=""))
            hits = [
                [int(n), int(k == b"missed")]
                for k, n in re.findall(
                    rb"<tr class='(covered|missed)' id='L(\d+)'", doc
                )
            ]
            if sum(not v for _, v in hits) == f["covered_line_count"]:
                full[fp] = hits
    return full


if __name__ == "__main__":
    work, out = map(Path, sys.argv[1:3])
    for a in sys.argv[3:]:
        cache = work / (a + "-cov.json")
        rows = index(work, a, read(cache) if cache.exists() else public(a))
        save(out / (a + "-uploads.json"), rows)
        print(a, len(rows))
