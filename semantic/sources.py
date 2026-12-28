"""Locked, first-parent history for the eight new windows. No selection code."""

from shared import HERE, git
import os
import io
import json
import re
import sys
import tarfile
import tempfile
import subprocess as sp
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import run as sandbox_run

REPOS = {
    "markdown": (
        "Python-Markdown/markdown",
        "0d81a0b5272421a8174ea834017b11078b16e5e3",
        "9933a0a4699f3dea91f46528a2bf54863f531c08",
        ["markdown"],
    ),
    "marko": (
        "frostming/marko",
        "648b18f867b6c08be53ab86a2ec5f68f9dea7b6c",
        "c47a78e54856f7bda78c0531875dac1a1132cad3",
        ["marko"],
    ),
    "commonmark.py": (
        "readthedocs/commonmark.py",
        "ae4cb27cd4da4d0b87bff19d2f480eecd96290a1",
        "c9faf447f698c123bf815754f778f8cab044cbaf",
        ["CommonMark", "commonmark"],
    ),
    "markdown-it-py": (
        "executablebooks/markdown-it-py",
        "a0bb026154269d7d073d70a5c831944d0f8b0f26",
        "49043e4445d233598fb893bed6949f7b25ae4e27",
        ["markdown_it"],
    ),
    "remarkable": (
        "jonschlinkert/remarkable",
        "0d6003644485fbd6569633788492185e04e835ce",
        "ae85f6ce35306b1792cebfffaaf349c32068112e",
        ["lib"],
    ),
    "mistune": (
        "lepture/mistune",
        "eb4edac078a43db665c04019749469cf7c77d1c3",
        "3e8d35215120ac82176f300dd5e20c0bea5464ea",
        ["mistune.py", "mistune"],
    ),
    "commonmark.js": (
        "commonmark/commonmark.js",
        "e644c36cea33a384ef2f4a4adec899ee8c6db980",
        "254f9937f5b33eb77aac94b7de61052b827af1db",
        ["lib"],
    ),
    "markdown-it": (
        "markdown-it/markdown-it",
        "ca04a87059211c62c3ca76bcbbbd01fe85ae5c21",
        "589a2b9f0f7f38e5c05d1e45285a912687337eef",
        ["lib"],
    ),
}
EARLY = {"mistune", "commonmark.js", "markdown-it"}
JS = {"commonmark.js", "markdown-it", "remarkable"}
EXCLUDE = re.compile(
    r"secur|denial|\bdos\b|infinite|recursion|malicious|overflow|\bCVE|crash|XSS|unsafe|out.of.bounds|hang\b|pathological|stack exhaustion|quadratic|fuzz|segfault|memory leak|vuln|sanitiz|prototype pollution|exponential|redos|ghsa|looping",
    re.I,
)


def history(work, app):
    slug, lo, hi, dirs = REPOS[app]
    repo = work / app
    interval = lo + ".." + hi
    pairs = (
        git(repo, "log", "--first-parent", "--reverse", "--format=%H %P", interval)
        .decode()
        .splitlines()
    )
    edges = {r.split()[0]: r.split()[1] for r in pairs}
    assert next(iter(edges.values())) == lo
    ext = ".js" if app in JS else ".py"
    paths = [d if d.endswith(ext) else d + "/*" + ext for d in dirs]
    paths += [
        ":!*/tests/*",
        ":!*/test/*",
        ":!*/extensions/*",
        ":!*/plugins/*",
        ":!*/ext/*",
        ":!*/cli/*",
    ]
    lines = (
        git(
            repo,
            "log",
            "--first-parent",
            "--reverse",
            "--format=%H %cs %s",
            interval,
            "--",
            *paths,
        )
        .decode()
        .splitlines()
    )
    out = []
    for line in lines:
        sha, date, subject = line.split(" ", 2)
        out.append(
            dict(
                b=sha,
                o=edges[sha],
                date=date,
                runtime=runtime(app, date),
                omit=bool(EXCLUDE.search(subject)),
            )
        )
    return out


def execute(work, app, sha, xs, runtime):
    with tempfile.TemporaryDirectory(dir=work) as folder:
        p = Path(folder)
        repo = work / app
        dirs = set(
            git(repo, "ls-tree", "--name-only", sha).decode().splitlines()
        ).intersection(REPOS[app][3])
        if not dirs:
            raise ValueError("tree")
        arc = git(repo, "archive", sha, *sorted(dirs))
        with tarfile.open(fileobj=io.BytesIO(arc)) as t:
            for f in t:
                if f.isfile() and f.name.endswith((".py", ".json", ".js", ".txt")):
                    t.extract(f, p, filter="data")
        if app in JS:
            args = [
                "node",
                "--permission",
                "--allow-fs-read=" + folder,
                "--allow-fs-read=" + str(work / "node_modules"),
                "--allow-fs-read=" + str(HERE / "runner.cjs"),
                HERE / "runner.cjs",
                folder,
                app,
            ]
        else:
            args = [
                work / "versions/cpython-3.8.20-linux-x86_64-gnu/bin/python3.8"
                if runtime == "py38"
                else sys.executable,
                "-I",
                "-B",
                "-S",
                HERE / "runner.py",
                folder,
                work / "deps",
                app,
            ]
        mounts = [p]
        if not HERE.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
            mounts.append(HERE)
        for name in ("deps", "versions", "node_modules"):
            candidate = work / name
            if candidate.exists():
                target = candidate.resolve()
                if target not in mounts:
                    mounts.append(target)
        result = sandbox_run(
            args,
            cwd=p,
            env={"PATH": os.environ["PATH"], "LANG": "C.UTF-8", "HOME": folder},
            input=json.dumps(xs).encode(),
            stderr=sp.PIPE,
            stdout=sp.PIPE,
            timeout=12,
            check=True,
            readable=mounts,
        )
        values = json.loads(result.stdout)
        assert len(values) == len(xs) and all(
            x is None or isinstance(x, str) for x in values
        )
        return values


def runtime(app, date):
    if app in JS:
        return "node"
    if app in {"mistune", "commonmark.py"} or (
        app in {"markdown", "marko"} and date < "2023-01-01"
    ):
        return "py38"
    return "py312"
