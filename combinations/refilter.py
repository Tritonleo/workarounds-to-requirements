"""Restore the author-only portion where a mixed batch did not finish."""

import subprocess as sp
import sys
from pathlib import Path

from builds import REPOS, save
from common import normal
from replay import read
from screen import chains, identify, run


def recover(work, out, app):
    fixtures = read(out, "fixtures")
    rep = read(out, app)
    passed = rep["passed"]
    n = sum(x["source"] != "prior" for x in fixtures)
    assert all(x["source"] != "prior" for x in fixtures[:n])
    small = {}
    for sha, v in passed.items():
        if v != "unreadable":
            continue
        try:
            values = run(work, app, sha, [x["text"] for x in fixtures[:n]])
        except (sp.CalledProcessError, sp.TimeoutExpired, AssertionError, UnicodeError):
            continue
        bits = sum(
            1 << i
            for i, y in enumerate(values)
            if normal(y) == normal(fixtures[i]["want"])
        )
        small[sha] = format(bits, "x")
    rep["author_only"] = small
    for row in rep["history"]:
        if row["omit"] or "up" in row:
            continue
        first, last = (small.get(row[x], passed[row[x]]) for x in ("o", "b"))
        if {first, last} & {"unbuilt", "unreadable"}:
            continue
        a, b = int(first, 16), int(last, 16)
        row["up"] = [i for i in range(n) if ((b & ~a) >> i) & 1]
        row["down"] = [i for i in range(n) if ((a & ~b) >> i) & 1]
    save(out / (app + ".json"), rep)
    ev = identify(app, rep, fixtures)
    print(
        app, len(small), len(ev), len(chains(ev)), sum(x["direct"] for x in chains(ev))
    )


if __name__ == "__main__":
    work, out = map(Path, sys.argv[1:3])
    for app in sys.argv[3:] or REPOS:
        recover(work.resolve(), out, app)
