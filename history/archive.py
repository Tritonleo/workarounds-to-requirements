"""Replay only core formatting at fixed first-parent commits."""

from pathlib import Path
import os
import sys
import subprocess as sp
import io
import tempfile
import tarfile
import json
import re
from bridge import ROOT, git
from joblog import ordered, REPOS
from sources import EXCLUDE

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import run as sandbox_run


def history(work, a):
    _, lo, hi, scope = REPOS[a]
    seq = ordered(work, a)
    idx = {v["sha"]: i for i, v in enumerate(seq)}
    lines = (
        git(
            work / a,
            "log",
            "--first-parent",
            "--reverse",
            "--format=%H %s",
            lo + ".." + hi,
            "--",
            scope,
            ":!*/plugins/*",
            ":!*/directives/*",
            ":!*/renderers/markdown.py",
            ":!*/renderers/rst.py",
        )
        .decode()
        .splitlines()
    )
    out = []
    for row in lines:
        b, title = row.split(" ", 1)
        i = idx[b]
        mode = a
        if a == "mistune":
            mode = (
                "mistune-core"
                if b"self.markdown(text)"
                in git(work / a, "show", b + ":tests/test_commonmark.py")
                else "mistune-main"
            )
        out.append(
            dict(
                o=seq[i - 1]["sha"],
                b=b,
                index=i,
                cutoff=min(seq[i]["authored"], seq[i]["committed"]),
                omit=bool(
                    EXCLUDE.search(title)
                    or re.search(
                        r"performance|perf:|backtrack|resource consumption", title, re.I
                    )
                ),
                runtime=mode,
            )
        )
    return out


def sdk_args(work, p):
    spec = (p / "pubspec.yaml").read_text()
    line = re.search(r"(?m)^\s*sdk:.*?([123])\.(\d+)", spec)
    a, b = map(int, line.groups())
    sdk = "1.24.3" if a == 1 else "2.19.6" if a == 2 else "3.6.2"
    dart = work / sdk / "dart-sdk/bin/dart"
    if a == 1:
        (p / "pkg").write_text(
            "markdown:lib/\ncharcode:" + (work / "charcode-1.1.3/lib").as_uri() + "/\n"
        )
        return [dart, "--packages=pkg", p / "render.dart"]
    lang = "2.9" if a == 2 and b < 12 else "2.19" if a == 2 else "3.6"
    packages = []
    for name, path, ver in [
        ("markdown", p, lang),
        ("charcode", work / "charcode-1.3.1", "2.12"),
        ("meta", work / "meta-1.9.1", "2.12"),
    ]:
        packages.append(
            dict(
                name=name,
                rootUri=path.as_uri() + "/",
                packageUri="lib/",
                languageVersion=ver,
            )
        )
    (p / "cfg.json").write_text(json.dumps(dict(configVersion=2, packages=packages)))
    return [
        dart,
        *(["--no-sound-null-safety"] if a == 2 else []),
        "--packages=cfg.json",
        p / "render.dart",
    ]


def run(work, a, sha, mode, texts):
    with tempfile.TemporaryDirectory(dir=work) as folder:
        p = Path(folder)
        data = git(
            work / a,
            "archive",
            sha,
            *(["lib", "pubspec.yaml"] if a == "dart" else ["src"]),
        )
        with tarfile.open(fileobj=io.BytesIO(data)) as tf:
            for f in tf:
                if f.isfile() and f.name.endswith(
                    (".py", ".ts", ".dart", ".yaml", ".json")
                ):
                    tf.extract(f, p, filter="data")
        stdin = json.dumps(texts).encode()
        if a == "dart":
            (p / "input.json").write_bytes(stdin)
            (p / "render.dart").write_bytes((ROOT / "render.dart").read_bytes())
            args = sdk_args(work, p)
            stdin = None
        elif a == "marked":
            (p / "render.mjs").write_bytes((ROOT / "render.mjs").read_bytes())
            args = [
                "node",
                "--permission",
                "--allow-fs-read=" + folder,
                "--experimental-transform-types",
                p / "render.mjs",
            ]
        else:
            args = [sys.executable, "-I", "-S", "-B", ROOT / "render.py", mode]
        env = dict(
            PATH=os.environ["PATH"],
            HOME=folder,
            LANG="C.UTF-8",
            DART_SUPPRESS_ANALYTICS="true",
        )
        readable = [p]
        if a == "dart":
            readable.append(Path(args[0]).parents[1])
            readable.extend(
                dependency for dependency in
                (work / "charcode-1.1.3", work / "charcode-1.3.1", work / "meta-1.9.1")
                if dependency.exists()
            )
        r = sandbox_run(
            args,
            input=stdin,
            stdout=sp.PIPE,
            stderr=sp.PIPE,
            timeout=15,
            cwd=p,
            env=env,
            check=True,
            readable=readable,
        )
        ys = json.loads(r.stdout)
        assert len(ys) == len(texts) and all(
            y is None or isinstance(y, str) for y in ys
        )
        return ys
