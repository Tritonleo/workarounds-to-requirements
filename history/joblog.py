"""Retrieve only final status, time and public URL of successful historical CI jobs."""

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from bridge import git, save

REPOS = {
    "dart": (
        "dart-lang/markdown",
        "157b8403ef065d25012b50c81311d9c262484c6d",
        "62f78c64d963ba6f73bd70ed65630dc934a264e6",
        "lib/*.dart",
    ),
    "marked": (
        "markedjs/marked",
        "a05d722cb5e14b7b53577078b208517cd274d5ba",
        "67e4f08ef0b40258a38a79777a3bd5afe86a6537",
        "src/*.ts",
    ),
    "mistune": (
        "lepture/mistune",
        "df23edd60b43b639d2e6760ef9dd3d618aa11c21",
        "f7ec702edfc1ad5579a76f881238841af266d93c",
        "src/mistune/*.py",
    ),
}


def ordered(work, a):
    slug, lo, hi, _ = REPOS[a]
    out = (
        git(work / a, "log", "--first-parent", "--format=%H %at %ct", hi)
        .decode()
        .splitlines()
    )
    seq = []
    for row in out:
        sha, at, ct = row.split()
        seq.append(dict(sha=sha, authored=int(at), committed=int(ct)))
        if sha == lo:
            break
    assert seq[-1]["sha"] == lo
    return seq[::-1]


def sample(work, a):
    weeks = set()
    for r in ordered(work, a):
        day = dt.datetime.fromtimestamp(r["committed"], dt.timezone.utc)
        key = day.isocalendar()[:2]
        if key not in weeks:
            yield r
            weeks.add(key)


def collect(work, out):
    out.mkdir(exist_ok=True, parents=True)
    for a in ("marked", "mistune"):
        rows = []
        for r in sample(work, a):
            url = (
                "https://api.github.com/repos/"
                + REPOS[a][0]
                + "/commits/"
                + r["sha"]
                + "/check-runs"
            )
            raw = subprocess.check_output(
                ["curl", "-fsSL", "--retry", "2", "--max-time", "24", url]
            )
            jobs = []
            for q in json.loads(raw)["check_runs"]:
                if not q["name"].startswith(
                    ("UnitTests (",) if a == "marked" else ("build (", "test (")
                ):
                    continue
                if (
                    q["head_sha"] != r["sha"]
                    or q["app"]["slug"] != "github-actions"
                    or q["conclusion"] != "success"
                ):
                    continue
                jobs.append(
                    dict(
                        job=q["name"],
                        id=q["id"],
                        end=int(
                            dt.datetime.fromisoformat(
                                q["completed_at"].replace("Z", "+00:00")
                            ).timestamp()
                        ),
                        url=q["html_url"],
                        status=q["conclusion"],
                    )
                )
            rows.append(dict(**r, jobs=sorted(jobs, key=lambda x: (x["end"], x["id"]))))
        save(out / (a + "-ci.json"), rows)
        print(a, len(rows), sum(bool(x["jobs"]) for x in rows), flush=True)


if __name__ == "__main__":
    collect(Path(sys.argv[1]), Path(sys.argv[2]))
