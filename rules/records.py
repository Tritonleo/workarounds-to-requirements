"""Ancestral test membership and suite-level coverage, independent of the screen."""

import re
import json
import sys
import subprocess as sp
from datetime import datetime
from pathlib import Path
from core import COVERALLS, APPS, seq, git, read, save, normal, authors
from uploads import get


def eligible(r, change):
    if r.get("build"):
        return (
            r["index"] < change["index"]
            and bool(r.get("passed"))
            and r["mode"] == change["runtime"]
            and r["end"] < change["cutoff"]
            and r["end"]
            == max(
                datetime.fromisoformat(r[k]).timestamp()
                for k in ("created_at", "calculated_at")
            )
        )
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
    if a == "markdown":
        ci = source(".github/workflows/tox.yml")
        if (
            "codecov" not in ci
            or "tox" not in ci
            or "unittest discover" not in source("tox.ini")
            or "TestBasic(LegacyTestCase)" not in source("tests/test_legacy.py")
        ):
            return dict(reason="workflow")
        cases = []
        for f in sorted(files):
            if f.startswith("tests/basic/") and f.endswith(".txt"):
                x = source(f)
                if 0 < len(x) <= 350 and "<" not in x and f[:-4] + ".html" in files:
                    cases.append(dict(text=x, want=source(f[:-4] + ".html"), file=f))
        return dict(blobs=blobs, mode=a, passed=cases)
    if a == "commonmark-java":
        ci = source(".github/workflows/ci.yml")
        if not (
            "codecov" in ci
            and "coverage" in ci
            and "test" in ci
            and "assertRendering"
            in source("commonmark/src/test/java/org/commonmark/test/SpecCoreTest.java")
        ):
            return dict(reason="runner")
        cases = specmd(source("commonmark-test-util/src/main/resources/spec.txt"))
    elif a in COVERALLS:
        if a in ("markdown-it", "remarkable"):
            ci = source(".travis.yml")
            make = source("Makefile")
            if not (
                ("test-ci" in ci or "after_success" in ci)
                and "coveralls" in make
                and "&&" in make
                and "mocha" in make
                and "good.txt" in source("test/commonmark.js")
            ):
                return dict(reason="runner")
            doc = source("test/fixtures/commonmark/good.txt")
            cases = [
                dict(example=int(num), markdown=x, html=y)
                for num, x, y in re.findall(
                    r"^src line: (\d+)\n+\.\n(.*?)^\.\n(.*?)^\.$", doc, re.M | re.S
                )
            ]
        else:
            gha = ".github/workflows/python-package.yml"
            if gha in files:
                ci = source(gha)
                if not (
                    "coverage run" in ci
                    and "coveralls" in ci
                    and "-m test.specification" in ci
                ):
                    return dict(reason="runner")
                d = "test/specification/"
            else:
                ci = source(".travis.yml")
                if not (
                    "after_success" in ci
                    and "coveralls" in ci
                    and "-m test.commonmark" in ci.split("after_success")[0]
                ):
                    return dict(reason="runner")
                d = "test/commonmark/"
            test = source(d + "commonmark.py")
            if "sys.exit(1)" not in test:
                return dict(reason="exit")
            import ast

            cases = json.loads(source(d + "commonmark.json"))
            for v in ast.parse(test).body:
                if isinstance(v, ast.Assign) and getattr(v.targets[0], "id", "") in (
                    "KNOWN",
                    "SKIPPED_TESTS",
                ):
                    exclude_cases = set(ast.literal_eval(v.value))
                    cases = [x for x in cases if x["example"] not in exclude_cases]
    elif not any(
        "pytest" in (v := source(p)) and "codecov" in v and "--cov" in v
        for p in workflows
    ):
        return dict(reason="workflow")
    mode = a
    exclude = set()
    if a in COVERALLS or a == "commonmark-java":
        pass
    elif a == "mistune":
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
    if a in COVERALLS:
        memo = {}
        for r in read(out / (a + "-uploads.json")):
            assert commits[r["index"]] == r["sha"]
            try:
                hit = membership(work / a, a, r["sha"])
            except (sp.CalledProcessError, ValueError):
                hit = dict(reason="no_fixture")
            # Only record new revisions of the test definitions once.
            if hit.get("passed"):
                signature = tuple(sorted(hit["blobs"].items()))
                if signature in memo:
                    hit = dict(mode=a, link=memo[signature])
                else:
                    memo[signature] = r["sha"]
            ledger.append(dict(**r, **hit))
        return ledger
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
    for a in sys.argv[3:] or APPS:
        ledger = build(work, out, a)
        print(
            a,
            len(ledger),
            [(r["sha"][:6], r.get("reason", len(r.get("passed", {})))) for r in ledger][
                :12
            ],
        )
        save(out / (a + "-bank.json"), ledger)
