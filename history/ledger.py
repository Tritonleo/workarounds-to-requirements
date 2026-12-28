"""Build a time-indexed ledger from published reports, never by replay."""

import json
import re
import sys
from pathlib import Path
from bridge import authors, save, git, read, normal
from joblog import REPOS, ordered, sample


def ledger(work, folder, a):
    repo = work / a
    seq = ordered(work, a)
    ids = {v["sha"]: i for i, v in enumerate(seq)}
    if a == "dart":
        path = "tool/common_mark_stats.json"
        shas = set(
            git(repo, "log", "--first-parent", "--format=%H", REPOS[a][2], "--", path)
            .decode()
            .split()
        )
        records = [v for v in seq if v["sha"] in shas]
    else:
        ci = read(folder / (a + "-ci.json"))
        assert [
            dict(sha=r["sha"], authored=r["authored"], committed=r["committed"])
            for r in ci
        ] == list(sample(work, a))
        records = [v for v in ci if v["jobs"]]
    index = {x["text"]: (i, normal(x["want"])) for i, x in enumerate(authors())}
    rows = []
    for r in records:
        sha = r["sha"]
        blobs = {}

        def field(p):
            blobs[p] = git(repo, "rev-parse", sha + ":" + p).decode().strip()
            return git(repo, "show", sha + ":" + p).decode()

        record = None
        end = r["committed"]
        mode = a
        if a == "dart":
            stats = json.loads(field(path))
            cases = json.loads(field("tool/common_mark_tests.json"))

            def passed(c):
                v = stats.get(c["section"], {}).get(str(c["example"]))
                return v is True or v == "strict"
        else:
            workflow = field(".github/workflows/tests.yml")
            job = r["jobs"][0]
            assert job["status"] == "success" and job["end"] >= end
            record = job["url"]
            end = job["end"]
            if a == "marked":
                assert job["job"].startswith("UnitTests (")
                unit = workflow.split("  UnitTests:", 1)[1].split("  OtherTests:", 1)[0]
                assert (
                    "run: npm run test:specs" in unit
                    and "continue-on-error" not in unit
                )
                assert (
                    "test/run-spec-tests.js"
                    in json.loads(field("package.json"))["scripts"]["test:specs"]
                )
                runner = field("test/run-spec-tests.js")
                assert (
                    "./specs/commonmark" in runner
                    and "tests: commonMarkTests" in runner
                    and "gfm: false, pedantic: false" in runner
                )
                cases = json.loads(
                    field("test/specs/commonmark/commonmark.0.31.2.json")
                )
                assert not any(c.get("only") for c in cases)

                def passed(c):
                    return not any(
                        c.get(k)
                        for k in (
                            "shouldFail",
                            "skip",
                            "only",
                            "disabled",
                            "options",
                            "todo",
                        )
                    )
            else:
                kind = job["job"].split()[0]
                step = workflow.split("  " + kind + ":", 1)[1]
                assert re.search(r"run: .*?pytest", step)
                assert "def load_fixtures" in field("tests/__init__.py")
                runner = field("tests/test_commonmark.py")
                assert (
                    'load_fixtures("commonmark.json")' in runner
                    and "skip" not in runner
                )
                excluded = {int(x) for x in re.findall(r'_(\d{3})["\x27]', runner)}
                for lo, hi in re.findall(r"range\((\d+), (\d+)\)", runner):
                    excluded.update(range(int(lo), int(hi)))
                mode = (
                    "mistune-core"
                    if "self.markdown(text)" in runner
                    else "mistune-main"
                )
                cases = json.loads(field("tests/fixtures/commonmark.json"))

                def passed(c):
                    return c["example"] not in excluded

        hits = {}
        for c in cases:
            x = c["markdown"]
            if x in index and passed(c):
                i, y = index[x]
                if normal(c["html"]) == y:
                    hits[str(i)] = c["example"]
        rows.append(
            dict(
                sha=sha,
                index=ids[sha],
                published=end,
                mode=mode,
                job=record,
                blobs=blobs,
                hits=hits,
            )
        )
    return rows


def eligible(bank, e):
    return [
        r
        for r in bank
        if r["index"] < e["index"]
        and r["published"] < e["cutoff"]
        and r["mode"] == e["runtime"]
        and r["hits"]
    ]


def latest(bank, e):
    return (eligible(bank, e) or [None])[-1]


if __name__ == "__main__":
    work, out = map(Path, sys.argv[1:3])
    for a in REPOS:
        rows = ledger(work, out, a)
        print(
            a,
            len(rows),
            min(len(r["hits"]) for r in rows),
            max(len(r["hits"]) for r in rows),
        )
        save(out / (a + "-passes.json"), rows)
