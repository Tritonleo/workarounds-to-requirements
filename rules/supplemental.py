"""Separate post-hoc check on Python-Markdown inline parsing, with a frozen syntax grid."""

import sys
import ast
import itertools
import subprocess as sp
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import check_output as sandbox_output

from core import normal, cmark, read, save, git
from oracle import MD
import scan_rules as scan
from sample import bank
from records import eligible


def changes(work, out):
    a = "markdown"
    b = bank(out, a)
    return [
        {k: v for k, v in r.items() if k not in ("up", "down", "compared")}
        for r in read(out / "markdown-log.json")["history"]
        if not r["omit"]
        and any(eligible(z, r) for z in b)
        and "markdown/inlinepatterns.py"
        in git(work / a, "diff", "--name-only", r["o"], r["b"]).decode().splitlines()
    ]


def panel(work, out, h):
    ref = cmark(work)
    base = read(out / "panel.json")
    old = {v["text"]: v for v in base}
    additions = {}
    official = []
    for p, topic in [("emphasis", 350), ("code", 328)]:
        path = "tests/test_syntax/inline/test_" + p + ".py"
        for r in h:
            s = r["b"]
            if not git(work / "markdown", "ls-tree", s, path):
                continue

            def examples(sha):
                if not git(work / "markdown", "ls-tree", sha, path):
                    return {}
                doc = git(work / "markdown", "show", sha + ":" + path).decode()
                d = {}
                for c in ast.walk(ast.parse(doc)):
                    if (
                        isinstance(c, ast.Call)
                        and getattr(c.func, "attr", "") == "assertMarkdownRenders"
                        and len(c.args) == 2
                        and not c.keywords
                        and all(
                            isinstance(x, ast.Constant) and isinstance(x.value, str)
                            for x in c.args
                        )
                    ):
                        x, y = (z.value for z in c.args)
                        if (
                            len(x) <= 96
                            and x.strip()
                            and "<" not in x
                            and normal(y) == normal(ref(x))
                        ):
                            d[x] = c.lineno
                return d

            existing = examples(r["o"])
            for x, n in examples(s).items():
                if x in existing:
                    continue
                official.append(dict(f=s, path=path, line=n, text=x))
                if x not in old:
                    additions[x] = topic
    for symbol in ("*", "_", "`"):
        for n in (2, 3, 4):
            for counts in itertools.product(range(1, 6), repeat=n):
                for prefix, mid, suffix in [
                    ("", "a", ""),
                    ("a", "a", ""),
                    ("", "a", "b"),
                    ("a", "a", "b"),
                    ("", "a ", ""),
                    ("", " a", ""),
                    ("", "a!", "b"),
                    ("a", "!b", ""),
                    ("", "a b", ""),
                    ("", "a\nb", ""),
                ]:
                    x = prefix + mid.join(symbol * k for k in counts) + suffix + "\n"
                    if x not in old:
                        additions.setdefault(x, 328 if symbol == "`" else 350)
    raw = (
        sandbox_output(
            [work / "bin" / "md4c" / MD], input=("\0".join(additions) + "\0").encode(),
            readable=[work / "bin" / "md4c" / MD], timeout=30
        )
        .decode()
        .split("\0")
    )
    assert raw.pop() == ""
    for i, ((x, topic), y) in enumerate(zip(additions.items(), raw, strict=True)):
        if normal(y) == normal(ref(x)):
            base.append(
                dict(
                    id="d" + str(i),
                    text=x,
                    want=ref(x),
                    independent=y,
                    section=topic,
                    source="inline",
                )
            )
    return base, official


def run(work, out):
    a = "markdown"
    h = changes(work, out)
    f, v = panel(work, out, h)
    folder = out / "inline"
    folder.mkdir(exist_ok=True)
    save(folder / "add.json", dict(rows=f[len(read(out / "panel.json")) :], official=v))
    print("Panel", len(f), len(v), len(h), flush=True)
    scan.WORK, scan.APP = work, a
    scan.DOCS = [x["text"] for x in f]
    scan.GOLD = [normal(x["want"]) for x in f]
    vs = {}
    for key in scan.snapshots(h):
        vs["/".join(key)] = scan.observe(key)
    save(folder / "log.json", dict(history=scan.changes(h, vs, len(f)), values=vs))


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
