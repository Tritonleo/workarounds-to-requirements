"""Ancestral test membership and suite-level coverage, independent of the screen."""

import re
import json
import sys
import subprocess as sp
from datetime import datetime
from pathlib import Path
from core import APPS, seq, git, read, save, normal, authors
from uploads import get


def eligible(r, change):
    times = r["uploads"]
    return (
        r["ci_passed"] is True
        and 0 < len(times) == r["sessions"]
        and r["index"] < change["index"]
        and r.get("mode") == change["runtime"]
        and bool(r.get("passed"))
        and all(
            v["provider"] == "github-actions"
            and v["state"] == "processed"
            and v["updated"]
            for v in times
        )
        and max(
            datetime.fromisoformat(v[k]).timestamp()
            for v in times
            for k in ("created", "updated")
        )
        == r.get("end")
        and max(r["end"], datetime.fromisoformat(r["commit_time"]).timestamp())
        < change["cutoff"]
    )


def specmd(text):
    return [
        dict(example=n, markdown=x.replace("→", "\t"), html=y.replace("→", "\t"))
        for n, (x, y) in enumerate(
            re.findall(
                r"^`{32} example[^\n]*\n(.*?)^\.\n(.*?)^`{32}$", text, re.M | re.S
            ),
            1,
        )
    ]


def membership(repo, a, s):
    files = set(
        git(repo, "ls-tree", "-r", "--name-only", s, "tests", ".github/workflows")
        .decode()
        .splitlines()
    )
    blobs = {}

    def source(p):
        blobs[p] = git(repo, "rev-parse", s + ":" + p).decode().strip()
        return git(repo, "show", s + ":" + p).decode()

    workflows = [
        p
        for p in sorted(files)
        if re.match(r"^.github/workflows/(tests|python|ci)\.ya?ml$", p)
    ]
    if not any(
        "pytest" in (v := source(p)) and "codecov" in v and "--cov" in v
        for p in workflows
    ):
        return dict(reason="workflow")
    mode = a
    exclude = set()
    if a == "mistune":
        test = source("tests/test_commonmark.py")
        if (
            "commonmark.json" not in test
            or "skip" in test
            or "xfail" in test
            or "startswith(" in test
        ):
            return dict(reason="runner")
        cases = json.loads(source("tests/fixtures/commonmark.json"))
        exclude.update(map(int, re.findall(r'_(\d{3})["\x27]', test)))
        for lo, hi in re.findall(r"range\((\d+), (\d+)\)", test):
            exclude.update(range(int(lo), int(hi)))
        if "self.markdown(text)" in test:
            mode = "mistune-core"
        if "def load_fixtures" not in source("tests/__init__.py"):
            return dict(reason="loader")
    elif a == "marko":
        test = source("tests/test_spec.py")
        if 'TestCommonMark.load_spec("commonmark")' in test:
            head = test.split("TestCommonMark.load_spec")[0]
            if "ignore_case" in head or "def load_spec" not in source(
                "tests/__init__.py"
            ):
                return dict(reason="loader")
        elif 'parse_examples("commonmark")' not in test:
            return dict(reason="runner")
        if "pytest.skip" in test or "xfail" in test:
            return dict(reason="exceptions")
        cases = specmd(source("tests/spec/commonmark.txt"))
    else:
        test = source("tests/test_cmark_spec/test_spec.py")
        if (
            "test_spec(" not in test
            or "commonmark.json" not in test
            or "pytest.skip" in test
            or "xfail" in test
        ):
            return dict(reason="runner")
        exclude.update(
            int(i)
            for line in test.splitlines()
            if "example" in line
            for i in re.findall(r"\d+", line)
        )
        cases = json.loads(source("tests/test_cmark_spec/commonmark.json"))
    index = {x["text"]: (i, x) for i, x in enumerate(authors())}
    passes = {}
    for x in cases:
        if x["example"] in exclude or x["markdown"] not in index:
            continue
        i, ref = index[x["markdown"]]
        if normal(ref["want"]) == normal(x["html"]):
            passes[str(i)] = x["example"]
    return dict(blobs=blobs, mode=mode, passed=passes)


def build(work, out, a):
    commits = seq(work, a)
    ledger = []
    for r in read(out / (a + "-uploads.json")):
        assert commits[r["index"]] == r["sha"]
        if "end" not in r or len(r["uploads"]) != r["sessions"]:
            continue
        ledger.append(dict(**r, **membership(work / a, a, r["sha"])))
    return ledger


def line_report(a, s, file):
    obj = get(a, "file_report/" + file + "?sha=" + s)
    assert obj["commit_sha"] == s and obj["name"] == file
    z = obj["line_coverage"]
    assert all(k in (0, 1, 2) and i >= 1 for i, k in z)
    assert len(set(i for i, k in z)) == len(z)
    assert all(
        sum(k == c for _, k in z) == obj["totals"][n]
        for c, n in enumerate(("hits", "misses", "partials"))
    )
    return z


def report(work, a, r, files):
    s = r["sha"]
    tree = set(git(work / a, "ls-tree", "-r", "--name-only", s).decode().splitlines())
    lines = {}
    for path in files:
        if path not in tree:
            continue
        try:
            lines[path] = line_report(a, s, path)
        except (sp.CalledProcessError, ValueError, KeyError, AssertionError):
            continue
    return lines


if __name__ == "__main__":
    work, out = map(Path, sys.argv[1:3])
    for a in APPS:
        ledger = build(work, out, a)
        print(
            a,
            len(ledger),
            [(r["sha"][:6], r.get("reason", len(r.get("passed", {})))) for r in ledger][
                :12
            ],
        )
        save(out / (a + "-bank.json"), ledger)
