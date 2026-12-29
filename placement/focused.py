"""After inspecting PR 1503: keep its default-mode text task separate."""

from pathlib import Path
import sys
from bridge_local import RULES
from core import read, save, normal
from sweep import run, changes
from reference import call


def past():
    d = RULES / "results"
    row = next(v for v in read(d / "markdown-drafts.json") if v["pr"] == 1503)
    h = [dict(x, cutoff=row["cutoff"], index=row["index"]) for x in row["h"]]
    vals = read(d / "markdown-log.json")["values"] | read(d / "markdown-branch.json")
    fixtures = read(d / "panel.json")
    before, after = changes(h, vals, len(fixtures))
    return h, [fixtures[i]["text"] for i in before["down"] if i in after["up"]]


def texts():
    _, guards = past()
    goals = [
        prefix + "<?" + body + "?>" + end + "\n"
        for prefix, end in [("a ", " b"), ("a", "b"), ("# a ", ""), ("- a ", " b")]
        for body in ["x", "pi test", "x *y*", "foo **bar**", "p a=b"]
    ]
    return goals, guards


def collect(work, out):
    from execute import alt

    h, guards = past()
    goals, _ = texts()
    xs = goals + guards
    docs = [
        dict(text=x, section=219, id="html" + str(i), want=y, alt=z)
        for i, (x, y, z) in enumerate(
            zip(xs, call(work, xs), alt(work, xs), strict=True)
        )
    ]
    obs = [
        run(work, "markdown", s, "markdown", xs)
        for s in (h[0]["o"], h[0]["b"], h[1]["o"], h[1]["b"])
    ]
    save(out / "focused.json", dict(docs=docs, obs=obs))


def choose(out):
    h, guards = past()
    goals, _ = texts()
    r = read(out / "focused.json")
    assert [v["text"] for v in r["docs"]] == goals + guards
    yes = []
    no = []
    for i, row in enumerate(r["docs"]):
        xs = [r["obs"][j][i] for j in range(4)]
        if None in xs or normal(row["want"]) != normal(row["alt"]):
            continue
        match = "".join(str(int(normal(y) == normal(row["want"]))) for y in xs)
        literal = "".join(str(int(y.strip() == row["want"].strip())) for y in xs)
        if i < len(goals) and match == literal == "0111":
            yes.append(row)
        if i >= len(goals) and match == "1001":
            no.append(row)
    if not yes or not no:
        return None
    e = dict(
        group="markdown",
        project="markdown",
        pr=1503,
        kind="focused",
        **h[0],
        f0=h[1]["o"],
        f=h[1]["b"],
    )
    return e, yes[0], no[0], len(yes), len(no)


if __name__ == "__main__":
    out = Path(sys.argv[2])
    collect(Path(sys.argv[1]).resolve(), out)
    res = choose(out)
    print("focus", res[-2:] if res else None)
