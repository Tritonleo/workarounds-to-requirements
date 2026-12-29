"""Compile only the core libraries at pinned first-parent source changes."""

import io
import json
import os
import re
import subprocess as sp
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import run as sandbox_run

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "results"
REPOS = {
    "md4c": (
        "mity/md4c",
        "f1a63f1ca8a7e88f9bef55013033b1b9391108e0",
        "f9e5eb232b95b737373ae706648cb75bd259ed1a",
        ["md4c/*.c", "md4c/*.h", "md2html/render_html.*", "src/md4c*"],
    ),
    "goldmark": (
        "yuin/goldmark",
        "ad605c0a32b07b1cb1f273cd8f82e4cc0030c8ad",
        "379bf24a47e6ef07f34d7536aead86d8792ac300",
        [],
    ),
    "commonmark-java": (
        "commonmark/commonmark-java",
        "66523a4926cf0d8fa31df5d7a53bbe3ef05a2c4e",
        "5f0760f6c85f8c5e80245d66069cdb4bed5df7ce",
        ["commonmark/src/main"],
    ),
    "gomarkdown": (
        "gomarkdown/markdown",
        "d1d0edeb5d8598895150da44907ccacaff7f08bc",
        "4321bebd6f5d4cbba4a4a2090244057e3d155dea",
        [],
    ),
}
EXTRA = {
    "showdown": (
        "showdownjs/showdown",
        "612c8ce661a3cbf8322cde608342f5d9ed8e837a",
        "d1a8d16344b855ea2f37677ee8a9e0cc2c597ea4",
        ["dist/showdown.js"],
    ),
    "marked": (
        "markedjs/marked",
        "df8640cd366e67525ffb45b5552f50d8078d909c",
        "9e8d83a58c75d7ad1fa471ca65e2746bbf0c4842",
        ["lib/marked.js", "src/*.js"],
    ),
    "markdown2": (
        "trentm/python-markdown2",
        "b70c40bb944f64b48a713926b91dc0b40c215c6c",
        "34964e3b9fab721cea90b6748ca85ba137db1583",
        ["lib/markdown2.py"],
    ),
}
REPOS.update(EXTRA)
GO = [
    "*.go",
    ":!*_test.go",
    ":!extension/*",
    ":(exclude)_*",
    ":!cmd/*",
    ":!testutil/*",
    ":!examples/*",
    ":!fuzz/*",
]


def save(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n")


def load(name):
    return json.loads((DATA / (name + ".json")).read_bytes())


def git(repo, *args):
    return sp.check_output(["git", "-C", repo, *args])


def history(work, app):
    _, lo, hi, paths = REPOS[app]
    allrevs = (
        git(
            work / app,
            "log",
            "--first-parent",
            "--reverse",
            "--format=%H %P",
            lo + ".." + hi,
        )
        .decode()
        .splitlines()
    )
    edges = {line.split()[0]: line.split()[1] for line in allrevs}
    assert next(iter(edges.values())) == lo
    refs = (
        git(
            work / app,
            "log",
            "--first-parent",
            "--reverse",
            "--format=%H %cs %s",
            lo + ".." + hi,
            "--",
            *(paths or GO),
        )
        .decode()
        .splitlines()
    )
    out = []
    for line in refs:
        sha, date, title = line.split(" ", 2)
        omit = bool(
            re.search(
                r"security|denial.of.service|\bdos\b|infinite (loop|recursion)|malicious|overflow|\bCVE[- ]|crash|XSS|unsafe|out.of.bounds|hang\b|pathological|stack exhaustion|quadratic|fuzz|segfault|memory leak",
                title,
                re.I,
            )
        )
        out.append(dict(b=sha, o=edges[sha], date=date, omit=omit))
    return out


def path(work, app, sha):
    return work / "bin" / app / sha


def cmd(work, app, sha):
    out = path(work, app, sha)
    if app == "markdown2":
        return [sys.executable, "-B", "-I", ROOT / "extended.py", out / "markdown2.py"]
    if app in EXTRA:
        entry = out / ("showdown.js" if app == "showdown" else "marked.js")
        extra = []
        if app == "showdown":
            old = b"jsdom').jsdom" in entry.read_bytes()
            modules = (work / "legacy" if old else work) / "node_modules"
            if old and not (out / "node_modules").is_symlink():
                (out / "node_modules").symlink_to(modules)
            extra = ["--allow-fs-read=" + str(modules)]
        return [
            "node",
            "--permission",
            *extra,
            "--allow-fs-read=" + str(out),
            "--allow-fs-read=" + str(ROOT / "extended.cjs"),
            ROOT / "extended.cjs",
            entry,
            app,
        ]
    if app == "commonmark-java":
        return [
            "java",
            "-XX:ActiveProcessorCount=1",
            "-XX:TieredStopAtLevel=1",
            "-Xmx160m",
            "-cp",
            out,
            "Render",
        ]
    return [out]


def env(work):
    return dict(
        PATH=os.environ["PATH"],
        HOME=str(work),
        GOPATH=str(work / "gp"),
        GOTOOLCHAIN="local",
        GOPROXY="off",
        GOSUMDB="off",
        CGO_ENABLED="0",
        GOMAXPROCS="2",
        LANG="C.UTF-8",
    )


def build(work, app, sha):
    out = path(work, app, sha)
    if out.exists():
        return True
    out.parent.mkdir(exist_ok=True, parents=True)
    if app in EXTRA:
        repo = work / app
        src = git(repo, "ls-tree", "--name-only", "-r", sha).decode().splitlines()
        if app == "marked":
            files = (
                [x for x in src if x.startswith("src/") and x.endswith(".js")]
                if "src/marked.js" in src
                else ["lib/marked.js"]
            )
        else:
            files = REPOS[app][3]
        if any(x not in src for x in files):
            return False
        out.mkdir()
        for x in files:
            dest = out / Path(x).name
            dest.write_bytes(git(repo, "show", sha + ":" + x))
        return True
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        d = Path(tmp)
        archive = git(work / app, "archive", sha)
        with tarfile.open(fileobj=io.BytesIO(archive)) as arc:
            for m in arc:
                if not m.isfile():
                    continue
                if app == "commonmark-java":
                    if not m.name.startswith("commonmark/src/main/") or m.name.endswith(
                        "module-info.java"
                    ):
                        continue
                elif app == "md4c":
                    if not m.name.endswith((".h", ".c")):
                        continue
                elif not m.name.endswith(".go") or m.name.endswith("_test.go"):
                    continue
                arc.extract(m, d, filter="data")
        if app == "md4c":
            src = next(d.rglob("md4c.c")).parent
            rend = next(iter(d.rglob("md4c-html.c")), None) or next(
                d.rglob("render_html.c")
            )
            c = (ROOT / "worker.c").read_text()
            if rend.name == "render_html.c":
                c = c.replace("md4c-html.h", "render_html.h").replace(
                    "md_html(", "md_render_html("
                )
            (d / "worker.c").write_text(c)
            args = [
                "gcc",
                "-w",
                "-I",
                src,
                "-I",
                rend.parent,
                "worker.c",
                src / "md4c.c",
                rend,
                rend.parent / "entity.c",
                "-o",
                "built",
            ]
        elif app == "commonmark-java":
            src = d / "commonmark/src/main"
            worker = (ROOT / "Render.java").read_text()
            if (src / "java/org/commonmark/html/HtmlRenderer.java").exists():
                worker = worker.replace(".renderer.html.", ".html.")
            (d / "Render.java").write_text(worker)
            args = [
                "java",
                "-XX:ActiveProcessorCount=1",
                "-Xmx200m",
                "-jar",
                work / "ecj.jar",
                "-17",
                "-nowarn",
                "-proc:none",
                "-encoding",
                "UTF-8",
                "-d",
                src / "resources",
                src / "java",
                "Render.java",
            ]
        else:
            (d / "go.mod").write_text(
                "module github.com/" + REPOS[app][0] + "\n\ngo 1.23\n"
            )
            if (
                app == "gomarkdown"
                and (d / "parser/commonmark.go").exists()
                and b"github.com/yuin/goldmark"
                in (d / "parser/commonmark.go").read_bytes()
            ):
                assert b"github.com/yuin/goldmark v1.8.6" in git(
                    work / app, "show", sha + ":go.mod"
                )
                upstream = git(
                    work / "goldmark",
                    "archive",
                    "e3e8a533aa19da2f296fcdb97b7674ae7d1d93a4",
                )
                with tarfile.open(fileobj=io.BytesIO(upstream)) as files:
                    for f in files:
                        if f.isfile() and (
                            f.name.endswith(".go") or f.name == "go.mod"
                        ):
                            files.extract(f, d / "gmlib", filter="data")
                with (d / "go.mod").open("a") as mod:
                    mod.write(
                        "require github.com/yuin/goldmark v1.8.6\nreplace github.com/yuin/goldmark => ./gmlib\n"
                    )
            (d / "probe").mkdir()
            worker = (ROOT / "worker.go").read_text()
            if app == "gomarkdown":
                worker = worker.replace(
                    '"github.com/yuin/goldmark/renderer/html"', ""
                ).replace(
                    '"github.com/yuin/goldmark"', '"github.com/gomarkdown/markdown"'
                )
                worker = worker.replace(
                    "md := goldmark.New(goldmark.WithRendererOptions(html.WithUnsafe()))",
                    "",
                ).replace(
                    "check(md.Convert(line, &buf))",
                    "buf.Write(markdown.ToHTML(line, nil, nil))",
                )
            (d / "probe/main.go").write_text(worker)
            args = [
                "go",
                "build",
                "-buildvcs=false",
                "-ldflags=-s -w",
                "-o",
                "built",
                "./probe",
            ]
        build_env = dict(env(work), GOPATH="/tmp/gopath", GOCACHE="/tmp/go-cache")
        readable = [work / "ecj.jar"] if app == "commonmark-java" else []
        result = sandbox_run(
            args, cwd=d, env=build_env, stderr=sp.STDOUT, stdout=sp.PIPE, timeout=120,
            readable=readable, writable=[d]
        )
        if result.returncode:
            (out.parent / (sha + ".err")).write_bytes(result.stdout)
            return False
        (src / "resources" if app == "commonmark-java" else d / "built").rename(out)
    return True


def revisions(hist):
    return list(dict.fromkeys(s[k] for s in hist if not s["omit"] for k in ("o", "b")))


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    jobs = []
    for a in sys.argv[2:] or REPOS:
        h = history(w, a)
        print(a, len(h), len(revisions(h)), flush=True)
        jobs.extend((a, r) for r in revisions(h))
    with ThreadPoolExecutor(3) as pool:
        for i, ok in enumerate(pool.map(lambda j: build(w, *j), jobs), 1):
            if i % 50 == 0 or not ok:
                print(i, jobs[i - 1], ok, flush=True)
