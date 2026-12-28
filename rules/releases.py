"""Adjacent stable tags on first parent in the five Codecov windows."""

import sys
import re
from pathlib import Path
from core import APPS, COVERALLS, git, read, save, seq, normal
import scan_rules as scan


def windows(work, out, a, main):
    history = seq(work, a)
    idx = {s: i for i, s in enumerate(history)}
    repo = work / a
    tags = {}
    for row in git(repo, "show-ref", "--tags", "-d").decode().splitlines():
        s, name = row.split()
        tag = name.removeprefix("refs/tags/").removesuffix("^{}")
        if s in idx and re.fullmatch(
            r"(?:v|commonmark-parent-)?\d+\.\d+(?:\.\d+)?", tag
        ):
            tags[s] = tag
    tags = sorted(tags.items(), key=lambda v: idx[v[0]])
    h = []
    used = scan.prior()
    for (o, t1), (b, t2) in zip(tags, tags[1:]):
        z = [r for r in main["history"] if idx[o] < r["index"] <= idx[b]]
        if not z:
            continue
        omit = (
            any(r["omit"] or r["b"][:8] in used for r in z)
            or len({x["runtime"] for x in z}) != 1
        )
        cut = min(
            int(t) for t in git(repo, "log", "--format=%at %ct", o + ".." + b).split()
        )
        h.append(
            dict(
                o=o,
                b=b,
                index=idx[o] + 1,
                cutoff=cut,
                runtime=z[0]["runtime"],
                omit=omit,
                tag1=t1,
                tag2=t2,
            )
        )
    return h


def run(work, out):
    f = read(out / "panel.json")
    scan.DOCS = [v["text"] for v in f]
    scan.GOLD = [normal(v["want"]) for v in f]
    scan.WORK = work
    d = out / "tags"
    d.mkdir(exist_ok=True)
    for a in APPS:
        if a in COVERALLS:
            continue
        scan.APP = a
        main = read(out / (a + "-log.json"))
        h = windows(work, out, a, main)
        keys = scan.snapshots(h)
        vs = {}
        match = {}

        def fingerprint(key):
            rt, s = key
            return rt, git(work / a, "ls-tree", s, *APPS[a][3])

        cache = {}
        for k, v in main["values"].items():
            if "error" not in v:
                cache[fingerprint(k.split("/"))] = k
        for key in keys:
            name = "/".join(key)
            old = cache.get(fingerprint(key))
            if old:
                vs[name] = main["values"][old]
                match[name] = old
            else:
                vs[name] = scan.observe(key)
        entry = dict(history=scan.changes(h, vs, len(f)), values=vs, reuse=match)
        save(d / (a + ".json"), entry)
        print(a, scan.identify(a, entry, f)[1], flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
