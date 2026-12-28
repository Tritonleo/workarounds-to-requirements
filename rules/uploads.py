"""Archive successful CI summaries with verifiable, dated line coverage uploads."""

import subprocess as sp
import sys
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from core import APPS, COVERALLS, seq, save


def get(a, path):
    org, project = APPS[a][0].split("/")
    uri = f"https://api.codecov.io/api/v2/github/{org}/repos/{project}/" + path
    return json.loads(
        sp.check_output(["curl", "-fsSL", "--retry", "2", "--max-time", "25", uri])
    )


def pages(a, path):
    for page in range(1, 100):
        v = get(a, path + f"?page_size=100&page={page}")
        yield from v["results"]
        if not v["next"]:
            return
    raise ValueError("unexpected pagination")


def fetch(z):
    a, sha = z
    rows = list(pages(a, "commits/" + sha + "/uploads/"))
    return [
        dict(
            provider=r["provider"],
            state=r["state"],
            created=r["created_at"],
            updated=r["updated_at"],
            flags=r["flags"],
        )
        for r in rows
    ]


def collect(work, out, a):
    pool = {
        v["commitid"]: v
        for v in pages(a, "commits/")
        if v["ci_passed"] is True and v["state"] == "complete" and v["totals"]
    }
    # Sample the first and last complete CI commit of each calendar month.
    d = {}
    for i, s in enumerate(seq(work, a)):
        if s in pool:
            d.setdefault(pool[s]["timestamp"][:7], []).append((i, s))
    rows = []
    for i, s in sorted({x for g in d.values() for x in (g[0], g[-1])}):
        r = pool[s]
        rows.append(
            dict(
                index=i,
                sha=s,
                commit_time=r["timestamp"],
                ci_passed=r["ci_passed"],
                sessions=r["totals"]["sessions"],
            )
        )
    with ThreadPoolExecutor(4) as exe:
        for v, items in zip(
            rows, exe.map(fetch, [(a, r["sha"]) for r in rows]), strict=True
        ):
            v["uploads"] = items
            if items and all(
                r["state"] == "processed"
                and r["provider"] == "github-actions"
                and r["updated"]
                for r in items
            ):
                v["end"] = max(
                    datetime.fromisoformat(r[k]).timestamp()
                    for r in items
                    for k in ("created", "updated")
                )
    save(out / (a + "-uploads.json"), rows)
    valid = [r for r in rows if "end" in r]
    print(
        a, len(rows), len(valid), valid[0]["commit_time"] if valid else "", flush=True
    )


if __name__ == "__main__":
    work, out = map(Path, sys.argv[1:3])
    for a in sys.argv[3:] or [k for k in APPS if k not in COVERALLS]:
        collect(work, out, a)
