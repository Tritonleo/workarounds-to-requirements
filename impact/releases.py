"""Post hoc replication at nearest first-parent stable tags bracketing B and F."""

from pathlib import Path
import re
import sys
import tempfile
from versions import build, invoke, git, load, save
from goals import M, P, S

ENDS = {P: "2677de2", M: "5b83372", S: "9c8692a"}


def bracket(repo, tip, shas):
    chain = git(repo, "rev-list", "--first-parent", tip).splitlines()
    tags = {}
    for row in git(repo, "show-ref", "--tags", "-d").splitlines():
        sha, ref = row.split()
        tag = ref.split("/")[-1].removesuffix("^{}")
        if re.fullmatch(r"v?\d+\.\d+\.\d+", tag):
            tags[sha] = tag
    out = []
    for sha in shas[1::2]:
        i = chain.index(sha)
        for side in (chain[i + 1 :], chain[i::-1]):
            s = next(x for x in side if x in tags)
            out.append((s, tags[s]))
    return out


def check(work, out):
    histories = load("external")
    results = {}
    with tempfile.TemporaryDirectory(dir=work) as directory:
        for c, t in load("tasks").items():
            app = t["project"]
            h = histories[c]
            versions = bracket(work / app, ENDS[app], h["shas"])
            rows = t["rows"]
            requests = [[r["spec"], r["x"], t["options"]] for r in rows.values()]
            requests.append([*h["witness"][:2], t["options"]])
            values = [
                invoke(build(work, Path(directory), app, k), app, requests)
                for k, _ in versions
            ]
            record = dict(
                zip([*rows, "witness"], zip(*values, strict=True), strict=True)
            )
            print(c, record[t["anchor"]], record["witness"], flush=True)
            results[c] = dict(revisions=versions, rows=record)
    save(out / "releases.json", results)


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
