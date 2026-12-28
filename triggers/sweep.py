"""Screen fixed first-parent windows for joint fixes and four-snapshot reversals."""

from pathlib import Path
import csv
import io
import json
import re
import subprocess as sp
import sys
import tempfile
import tarfile
import os
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import check_output as sandbox_output, run as sandbox_run

from link import PREV, HERE
from core import APPS, save, read, git, normal, seq, chains
from scan_rules import render, prior, changes, snapshots, EXCLUDE
from sample import bank
from records import eligible
from builds import build, path, cmd

GROUPS = [
    "commonmark-java",
    "marko",
    "markdown-it-py",
    "mistune",
    "markdown",
    "rt-commonmark-java",
    "rt-mistune",
    "rt-marko",
]
RT = {
    "marko": "marko/md_renderer.py",
    "mistune": "src/mistune/renderers/markdown.py",
    "commonmark-java": "commonmark/src/main/java/org/commonmark/renderer/markdown/",
}


def project(g):
    return "markdown-it-py" if g == "typographer" else g.removeprefix("rt-")


def blocked():
    skip = prior()
    with (PREV / "results/cases.csv").open() as fp:
        for x in csv.DictReader(fp):
            skip.update([x["b"][:8], x["f"][:8]])
    skip.add(
        "a198bb39"
    )  # overlapping inline event collapsed into the old Markdown case
    return skip


def versions(work, g):
    a = project(g)
    b = bank(PREV / "results", a)
    repo = work / a
    commits = seq(work, a)
    idx = {s: i for i, s in enumerate(commits)}
    h = []
    if g == a:
        for x in read(PREV / "results" / (a + "-log.json"))["history"]:
            if x["omit"] or not any(eligible(t, x) for t in b):
                continue
            files = (
                git(repo, "diff", "--name-only", x["o"], x["b"], "--", *APPS[a][3])
                .decode()
                .splitlines()
            )
            if not any(
                re.search(
                    r"(?i)(block|inline|parser|rule|list|empha|delimiter|backtick|helper|html|link|quote|span|reference|whitespace|token|util|fence|heading|normaliz|common|pattern|text|escape|render|core|state)",
                    Path(p).name,
                )
                and "md_renderer" not in p
                and "/renderer/markdown/" not in p
                for p in files
            ):
                continue
            h.append(
                {k: v for k, v in x.items() if k not in ("up", "down", "compared")}
            )
    else:
        for s in (
            git(
                repo,
                "log",
                "--first-parent",
                "--reverse",
                "--format=%H",
                commits[0] + ".." + commits[-1],
                "--",
                RT[a],
            )
            .decode()
            .splitlines()
        ):
            i = idx[s]
            o = commits[i - 1]
            title = git(repo, "log", "--format=%s", o + ".." + s).decode()
            if EXCLUDE.search(title) or re.search(
                r"backtrack|\bperf\b|performance|consumption|linear time|slowdown",
                title,
                re.I,
            ):
                continue
            cut = min(
                map(int, git(repo, "log", "--format=%at %ct", o + ".." + s).split())
            )
            x = dict(index=i, o=o, b=s, cutoff=cut, runtime=a, omit=False)
            if any(eligible(t, x) for t in b):
                h.append(x)
    return [r for r in h if r["b"][:8] not in blocked()]


def run(work, g, s, rt, docs):
    a = project(g)
    if g == a:
        return render(work, a, s, rt, docs)
    if a == "commonmark-java":
        p = path(work, a, s)
        if not p.exists():
            assert build(work, a, s)
        aux = work / "round"
        aux.mkdir(exist_ok=True)
        if not (aux / "Round.class").exists():
            sandbox_run(
                [
                    "java",
                    "-jar",
                    work / "ecj.jar",
                    "-17",
                    "-proc:none",
                    "-encoding",
                    "UTF-8",
                    "-cp",
                    p,
                    "-d",
                    aux,
                    HERE / "Round.java",
                ],
                check=True,
                readable=[p, work / "ecj.jar"],
                writable=[aux],
                timeout=120,
            )
        z = cmd(work, a, s)[:-2] + [str(p) + os.pathsep + str(aux), "Round"]
        raw = sandbox_output(
            z, input=("\0".join(docs) + "\0").encode(), timeout=60,
            stderr=sp.PIPE, readable=[p, aux]
        )
        vs = raw.decode().split("\0")
        assert vs.pop() == "" and len(vs) == len(docs)
        return vs
    with tempfile.TemporaryDirectory(dir=work) as d:
        folder = "markdown_it" if g == "typographer" else RT[a].split("/")[0]
        if folder == "src" and not git(work / a, "ls-tree", s, "src"):
            folder = a
        ar = git(work / a, "archive", s, folder)
        with tarfile.open(fileobj=io.BytesIO(ar)) as tf:
            for f in tf:
                if f.isfile() and f.name.endswith((".py", ".json", ".txt")):
                    tf.extract(f, d, filter="data")
        res = sandbox_output(
            [
                sys.executable,
                "-I",
                "-B",
                "-S",
                HERE / "roundtrip.py",
                g if g == "typographer" else a,
                work / "deps",
            ],
            input=json.dumps(docs).encode(),
            timeout=65,
            stderr=sp.PIPE,
            cwd=d,
            env=dict(PATH=os.environ["PATH"], HOME=d, LANG="C.UTF-8"),
            readable=[d, work / "deps"],
        )
        vs = json.loads(res)
        assert len(vs) == len(docs)
        return vs


def observe(key):
    rt, s = key
    try:
        ys = run(WORK, G, s, rt, DOCS)
    except (sp.SubprocessError, AssertionError, ValueError) as e:
        print(
            G,
            s[:9],
            type(e).__name__,
            str(getattr(e, "stderr", b""))[-110:],
            flush=True,
        )
        return dict(error=type(e).__name__)
    return dict(
        valid=format(sum(1 << i for i, v in enumerate(ys) if v is not None), "x"),
        passed=format(
            sum(
                1 << i
                for i, v in enumerate(ys)
                if v is not None and normal(v) == REF[i]
            ),
            "x",
        ),
    )


def collect(work, out, groups):
    global WORK, G, DOCS, REF
    WORK = work
    f = read(out / "panel.json")
    DOCS = [r["text"] for r in f]
    REF = [normal(r["want"]) for r in f]
    for G in groups:
        h = versions(work, G)
        keys = snapshots(h)
        print(G, len(h), len(keys), flush=True)
        dest = out / (G + "-screen.json")
        cache = read(dest)["values"] if dest.exists() else {}
        vs = {k: v for k, v in cache.items() if "error" not in v}
        keys = [key for key in keys if "/".join(key) not in vs]
        if G == "rt-commonmark-java" and keys:
            run(work, G, keys[0][1], keys[0][0], ["x\n"])
        with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as pool:
            vs.update(
                {
                    "/".join(k): v
                    for k, v in zip(keys, pool.map(observe, keys), strict=True)
                }
            )
        save(dest, dict(values=vs, history=changes(h, vs, len(f))))


def identify(out, g):
    f = read(out / "panel.json")
    log = read(out / (g + "-screen.json"))
    h = log["history"]
    assert (
        changes(
            [
                {k: v for k, v in r.items() if k not in ("up", "down", "compared")}
                for r in h
            ],
            log["values"],
            len(f),
        )
        == h
    )
    used = blocked()
    assert all(x["b"][:8] not in used for x in h)
    assert set(log["values"]) == {"/".join(k) for k in snapshots(h)}
    found = []
    for i, x in enumerate(h):
        if not x.get("up") or not x.get("down"):
            continue
        for w in x["down"]:
            j = next(
                (
                    j
                    for j in range(i + 1, len(h))
                    if h[j]["runtime"] == x["runtime"] and w in h[j].get("up", [])
                ),
                None,
            )
            if j is None:
                continue
            t = x["up"][0]
            y = h[j]
            found.append(
                dict(
                    project=project(g),
                    group=g,
                    i=i,
                    j=j,
                    o=x["o"],
                    b=x["b"],
                    f0=y["o"],
                    f=y["b"],
                    t=t,
                    w=w,
                    runtime=x["runtime"],
                    index=x["index"],
                    cutoff=x["cutoff"],
                    direct=True,
                    spec=all(f[k]["id"][0] != "g" for k in (t, w)),
                )
            )
            break
    return dict(
        group=g,
        changes=len(h),
        tested=sum(bool(x.get("compared")) for x in h),
        both=sum(bool(x.get("up") and x.get("down")) for x in h),
        events=len(found),
        chains=len(chains(found)),
    ), chains(found)


if __name__ == "__main__":
    collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:] or GROUPS)
