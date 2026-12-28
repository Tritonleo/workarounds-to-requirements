"""Disjoint reporting unit: adjacent tagged releases, not single patches."""

import re
import sys
from pathlib import Path

from builds import REPOS, build, git, path, save
from common import normal
from replay import collect, read
from screen import chains, identify, run


def tags(work, app):
    repo = work / app
    lo, hi = REPOS[app][1:3]
    chain = [lo] + git(
        repo, "rev-list", "--reverse", "--first-parent", lo + ".." + hi
    ).decode().splitlines()
    refs = (
        git(
            repo,
            "for-each-ref",
            "refs/tags",
            "--format=%(refname:short) %(objectname) %(*objectname)",
        )
        .decode()
        .splitlines()
    )
    tagged = {
        r.split()[-1]: r.split()[0]
        for r in refs
        if re.fullmatch(
            r"(?:commonmark-parent-|release-|v)?[0-9]+(?:\.[0-9]+){2}", r.split()[0]
        )
    }
    return {sha: tagged[sha] for sha in chain if sha in tagged}, chain


def prepare(work, app, sha, chain, known):
    if path(work, app, sha).exists():
        return True
    # Reuse only if the entire source tree used for compilation has the same blobs.
    if app == "commonmark-java":

        def tree(r):
            return git(work / app, "rev-parse", r + ":commonmark/src/main")
    elif app == "goldmark":

        def tree(r):
            return [
                x
                for x in git(work / app, "ls-tree", "-r", r).splitlines()
                if x.endswith(b".go") and not x.endswith(b"_test.go")
            ]
    else:
        return build(work, app, sha)
    nearest = sorted(known, key=lambda k: abs(chain.index(sha) - chain.index(k)))[:4]
    for other in nearest:
        if path(work, app, other).exists() and tree(sha) == tree(other):
            path(work, app, sha).symlink_to(path(work, app, other))
            return True
    return build(work, app, sha)


def scan(work, out, app):
    fixtures = read(out, "fixtures")
    labels, chain = tags(work, app)
    if not labels:
        return
    known = [r for r in chain if path(work, app, r).exists()]
    passed = {}
    for rev in labels:
        if not prepare(work, app, rev, chain, known):
            passed[rev] = "unbuilt"
            continue
        values = run(work, app, rev, [r["text"] for r in fixtures])
        passed[rev] = format(
            sum(
                1 << i
                for i, y in enumerate(values)
                if normal(y) == normal(fixtures[i]["want"])
            ),
            "x",
        )
    report = dict(passed=passed, author_only={}, history=[], labels=labels)
    for a, b in zip(labels, list(labels)[1:]):
        row = dict(o=a, b=b, omit=False)
        if "unbuilt" not in (passed[a], passed[b]):
            x, y = int(passed[a], 16), int(passed[b], 16)
            row["up"] = [i for i in range(len(fixtures)) if ((y & ~x) >> i) & 1]
            row["down"] = [i for i in range(len(fixtures)) if ((x & ~y) >> i) & 1]
        report["history"].append(row)
    save(out / (app + ".json"), report)
    ev = identify(app, report, fixtures)
    print(app, len(labels), len(ev), len(chains(ev)), flush=True)
    collect(work, out, app)


def trace(work, folder, app):
    labels, chain = tags(work, app)
    if not labels:
        return
    src = read(folder.parent, app)["history"]
    out = {}
    for code, d in read(folder, "runs-" + app).items():
        e = d["event"]

        def changes(lo, hi, sign, i):
            return [
                x["b"]
                for x in src
                if chain.index(lo) < chain.index(x["b"]) <= chain.index(hi)
                and i in x.get(sign, [])
            ]

        out[code] = dict(
            target=changes(e["o"], e["b"], "up", e["t"]),
            loss=changes(e["o"], e["b"], "down", e["w"]),
            restored=changes(e["f0"], e["f"], "up", e["w"]),
        )
    save(folder / ("links-" + app + ".json"), out)


if __name__ == "__main__":
    work, out = [Path(x).resolve() for x in sys.argv[1:3]]
    out.mkdir(exist_ok=True, parents=True)
    save(
        out / "fixtures.json",
        [x for x in read(out.parent, "fixtures") if x["source"] != "prior"],
    )
    for a in sys.argv[3:] or REPOS:
        if a.startswith("link-"):
            trace(work, out, a[5:])
        else:
            scan(work, out, a)
