"""First-parent screening. Exclude previously used repair tasks and pin both outcomes."""

from concurrent.futures import ProcessPoolExecutor
import json
import re
import sys
import os
import csv
import subprocess as sp
import io
import tempfile
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import run as sandbox_run

from core import APPS, HERE, seq, git, save, read, normal, chains
from screening import snapshots
from sources import EXCLUDE


def prior():
    used = set()
    for p in ["history", "semantic", "combinations"]:
        for r in csv.DictReader(
            (HERE.parent / p / "results/cases.csv").read_text().splitlines()
        ):
            used.update([r["b"][:8], r["f"][:8]])
    for r in csv.DictReader(
        (HERE.parent / "adaptive/results/primary.csv").read_text().splitlines()
    ):
        if r["cohort"] == "commit":
            used.add(r["case"][:8])
    return used


def timeline(work, a):
    repo = work / a
    _, lo, hi, dirs = APPS[a]
    commits = seq(work, a)
    loc = {s: i for i, s in enumerate(commits)}
    suffix = (
        "java"
        if a == "commonmark-java"
        else "js"
        if a in ("remarkable", "markdown-it")
        else "py"
    )
    lines = (
        git(
            repo,
            "log",
            "--first-parent",
            "--format=%H %s",
            "--reverse",
            lo + ".." + hi,
            "--",
            *[d + "/*." + suffix for d in dirs],
            ":!*/plugins/*",
            ":!*/directives/*",
            ":!*/renderers/markdown.py",
            ":!*/renderers/rst.py",
            ":!*/ext/*",
            ":!*/extensions/*",
            ":!*/cli/*",
        )
        .decode()
        .splitlines()
    )
    h = []
    for line in lines:
        sha, title = line.split(" ", 1)
        if a == "mistletoe":
            paths = (
                git(
                    repo,
                    "diff",
                    "--name-only",
                    commits[loc[sha] - 1],
                    sha,
                    "--",
                    "mistletoe",
                )
                .decode()
                .splitlines()
            )
            if not any(
                re.search(
                    r"^mistletoe/(?:__init__|html_renderer|base_renderer|core|token|block[^/]*|span[^/]*|html_token|utils|markdown|inline[^/]*|parse[^/]*)\.py$",
                    p,
                )
                for p in paths
            ):
                continue
        i = loc[sha]
        pre = commits[i - 1]
        cut = min(
            int(t)
            for t in git(repo, "log", "--format=%at %ct", pre + ".." + sha).split()
        )
        title = git(repo, "log", "--format=%s", pre + ".." + sha).decode()
        mode = a
        if a == "mistune" and b"self.markdown(text)" in git(
            repo, "show", sha + ":tests/test_commonmark.py"
        ):
            mode = "mistune-core"
        h.append(
            dict(
                index=i,
                o=pre,
                b=sha,
                cutoff=cut,
                runtime=mode,
                omit=bool(
                    EXCLUDE.search(title)
                    or re.search(
                        r"backtrack|\bperf\b|performance|consumption|linear time|slowdown",
                        title,
                        re.I,
                    )
                ),
            )
        )
    return h


def render(work, a, sha, rt, docs):
    if a in ("remarkable", "markdown-it"):
        from sources import execute

        return execute(work, a, sha, docs, "node")
    if a == "commonmark-java":
        from builds import build, path
        from screen import run

        if not path(work, a, sha).exists():
            build(work, a, sha)
        return run(work, a, sha, docs)
    with tempfile.TemporaryDirectory(dir=work) as d:
        p = Path(d)
        paths = set(git(work / a, "ls-tree", "--name-only", sha).decode().splitlines())
        scope = sorted({k.split("/")[0] for k in APPS[a][3]} & paths)
        assert scope
        ar = git(work / a, "archive", sha, *scope)
        with tarfile.open(fileobj=io.BytesIO(ar)) as tf:
            for f in tf:
                if f.isfile() and f.name.endswith((".py", ".json", ".txt")):
                    tf.extract(f, p, filter="data")
        v = sandbox_run(
            [sys.executable, "-I", "-B", "-S", HERE / "engine.py", rt, work / "deps"],
            cwd=p,
            env=dict(PATH=os.environ["PATH"], HOME=d, LANG="C.UTF-8"),
            input=json.dumps(docs).encode(),
            stdout=sp.PIPE,
            stderr=sp.PIPE,
            timeout=50,
            check=True,
            readable=[p, work / "deps"],
        )
        ys = json.loads(v.stdout)
        assert len(ys) == len(docs)
        return ys


def observe(key):
    rt, sha = key
    try:
        ys = render(WORK, APP, sha, rt, DOCS)
    except (sp.SubprocessError, ValueError, AssertionError) as err:
        print(
            sha[:8],
            type(err).__name__,
            str(getattr(err, "stderr", ""))[-160:],
            flush=True,
        )
        return dict(error=type(err).__name__)
    return dict(
        valid=format(sum(1 << i for i, y in enumerate(ys) if y is not None), "x"),
        passed=format(
            sum(
                1 << i
                for i, y in enumerate(ys)
                if y is not None and normal(y) == GOLD[i]
            ),
            "x",
        ),
    )


def changes(history, values, n):
    # Iterate only the changed bits. Identical to semantic/screening.py.
    def bits(z):
        ids = []
        while z:
            one = z & -z
            ids.append(one.bit_length() - 1)
            z -= one
        return ids

    rows = []
    for x in history:
        r = dict(x)
        rows.append(r)
        if x["omit"]:
            continue
        a, b = (values[x["runtime"] + "/" + x[k]] for k in ("o", "b"))
        if "error" in a or "error" in b:
            continue
        valid = int(a["valid"], 16) & int(b["valid"], 16)
        u, v = int(a["passed"], 16), int(b["passed"], 16)
        assert (
            valid.bit_length() <= n
            and u & ~int(a["valid"], 16) == 0
            and v & ~int(b["valid"], 16) == 0
        )
        r["compared"] = valid.bit_count()
        if valid:
            r["up"] = bits(valid & v & ~u)
            r["down"] = bits(valid & u & ~v)
    return rows


def identify(a, log, f):
    h = log["history"]
    base = [
        {k: v for k, v in x.items() if k not in ("compared", "up", "down")} for x in h
    ]
    assert changes(base, log["values"], len(f)) == h
    assert set(log["values"]) == {m + "/" + s for m, s in snapshots(h)}
    events = []
    skip = prior()
    for i, x in enumerate(h):
        if not x.get("up") or not x.get("down"):
            continue
        for w in x["down"]:
            after = next(
                (
                    j
                    for j in range(i + 1, len(h))
                    if h[j]["runtime"] == x["runtime"] and w in h[j].get("up", ())
                ),
                None,
            )
            if after is None:
                continue
            y = h[after]
            if x["b"][:8] in skip or y["b"][:8] in skip:
                break
            t = x["up"][0]
            events.append(
                dict(
                    project=a,
                    i=i,
                    j=after,
                    o=x["o"],
                    b=x["b"],
                    f0=y["o"],
                    f=y["b"],
                    runtime=x["runtime"],
                    index=x["index"],
                    cutoff=x["cutoff"],
                    t=t,
                    w=w,
                    direct=True,
                    spec=all(
                        f[i]["source"] in ("spec", "archive-spec") for i in (w, t)
                    ),
                )
            )
            break
    return events, dict(
        project=a,
        changes=len(h),
        omit=sum(r["omit"] for r in h),
        tested=sum("up" in r for r in h),
        both=sum(bool(r.get("up") and r.get("down")) for r in h),
        new_events=len(events),
        chains=len(chains(events)),
    )


def collect(work, out, apps):
    global WORK, APP, DOCS, GOLD
    WORK = work
    f = read(out / "panel.json")
    DOCS = [r["text"] for r in f]
    GOLD = [normal(r["want"]) for r in f]
    for APP in apps:
        h = timeline(work, APP)
        keys = snapshots(h)
        print(APP, len(keys), flush=True)
        import multiprocessing as mp

        # Cache only existing observations of identical (runtime, SHA) pairs.
        cache = {}
        if (out / (APP + "-log.json")).exists():
            cache = {
                k: v
                for k, v in read(out / (APP + "-log.json"))["values"].items()
                if "error" not in v
            }
        keys = [key for key in keys if "/".join(key) not in cache]

        with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as pool:
            vs = {
                rt + "/" + sha: v
                for (rt, sha), v in zip(keys, pool.map(observe, keys), strict=True)
            }
        vs = {
            k: v
            for k, v in (cache | vs).items()
            if k in {"/".join(x) for x in snapshots(h)}
        }
        log = dict(history=changes(h, vs, len(f)), values=vs)
        save(out / (APP + "-log.json"), log)


if __name__ == "__main__":
    collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:] or APPS)
