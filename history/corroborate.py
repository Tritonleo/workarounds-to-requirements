"""Extract upstream recovery reports after evaluation. Not an input to selection."""

import json
import sys
from pathlib import Path
from bridge import git, normal
from runstudy import panels
from measure import put


def collect(work, folder):
    repo = work / "dart"
    rows = []
    for _, items in panels(folder):
        for key, group, e, target, w, past in items:
            if group != "direct":
                continue
            first = min(
                int(ts)
                for row in git(
                    repo, "log", "--format=%at %ct", e["o"] + ".." + e["b"]
                ).splitlines()
                for ts in row.split()
            )
            assert past["published"] < first
            for k, sha in [("prior", past["sha"]), ("f0", e["f0"]), ("f", e["f"])]:
                path = "tool/common_mark_stats.json"
                blob = git(repo, "rev-parse", sha + ":" + path).decode().strip()
                stats = json.loads(git(repo, "show", sha + ":" + path))
                tests = json.loads(
                    git(repo, "show", sha + ":tool/common_mark_tests.json")
                )
                updated = (
                    git(
                        repo,
                        "log",
                        "-1",
                        "--first-parent",
                        "--format=%H",
                        sha,
                        "--",
                        path,
                    )
                    .decode()
                    .strip()
                )
                for role, item in [("target", target), ("witness", w)]:
                    hits = [
                        r
                        for r in tests
                        if r["markdown"] == item["text"]
                        and normal(r["html"]) == normal(item["want"])
                    ]
                    assert len(hits) <= 1
                    n = hits[0]["example"] if hits else ""
                    status = stats[hits[0]["section"]][str(n)] if hits else "absent"
                    rows.append(
                        dict(
                            chain=key,
                            first_authored_or_committed=first,
                            point=k,
                            commit=sha,
                            stats_last_update=updated,
                            stats_blob=blob,
                            role=role,
                            fixture=item["id"],
                            number=n,
                            status=status,
                        )
                    )
    put(folder, "upstream", rows, False)


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:3]))
