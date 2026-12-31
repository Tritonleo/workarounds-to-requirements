"""Run from an isolated work directory populated by prepare.sh. Timings are new data."""

import csv
import hashlib
import itertools
import os
import random
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

TESTS = {
    72320: ("pandas/tests/indexes/test_{}.py", ("frozen", "index_new", "numpy_compat")),
    38483: ("tests/{}_test.py", ("api_util", "config", "util")),
    20223: ("astropy/units/tests/test_{}.py", ("aliases", "physical", "logarithmic")),
}
SETS = ["".join(x) for n in range(1, 4) for x in itertools.combinations("ABC", n)]


def time_one(pr, rev, group, extra=None):
    pattern, names = TESTS[pr]
    root = Path(str(pr) + rev + ("-lib" if pr == 72320 else "")).resolve()
    cases = [pattern.format(names["ABC".index(i)]) for i in group]
    env = dict(
        os.environ,
        PYTHONPATH=(extra + os.pathsep if extra else "") + str(root),
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        PYTHONHASHSEED="0",
    )
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "report.xml"
        cmd = [
            sys.executable,
            "-m",
            "pytest",
            "-c",
            "/dev/null",
            "-q",
            "--disable-warnings",
            "--junitxml=" + str(out),
            *cases,
        ]
        start = time.perf_counter_ns()
        res = subprocess.run(
            cmd, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        elapsed = (time.perf_counter_ns() - start) / 1e9
        if res.returncode:
            print(res.stdout.decode()[-2000:])
            raise RuntimeError((pr, rev, group, res.returncode))
        rows = [
            (t.get("classname"), t.get("name"), t.find("skipped") is not None)
            for t in ET.parse(out).iter("testcase")
        ]
        assert rows
        return round(elapsed, 6), rows


def main(dest, projects):
    rng = random.Random(275)
    with open(dest, "x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "pr",
                "revision",
                "block",
                "group",
                "seconds",
                "collected",
                "skipped",
                "ids_status_digest",
            ]
        )
        for pr in projects:
            reference = {}
            for rev in ("base", "head"):
                _, reference[rev] = time_one(pr, rev, "ABC")
            for block in range(1, 4):
                pairs = list(itertools.product(("base", "head"), SETS))
                rng.shuffle(pairs)
                answers = {}
                for rev, g in pairs:
                    sec, rows = time_one(pr, rev, g)
                    answers[rev, g] = rows
                    digest = hashlib.sha256(repr(sorted(rows)).encode()).hexdigest()
                    w.writerow(
                        [
                            pr,
                            rev,
                            block,
                            g,
                            sec,
                            len(rows),
                            sum(t[-1] for t in rows),
                            digest,
                        ]
                    )
                    f.flush()
                for (rev, g), rows in answers.items():
                    assert sorted(rows) == sorted(
                        t for char in g for t in answers[rev, char]
                    ), (pr, rev, g)
                    if g == "ABC":
                        assert sorted(rows) == sorted(reference[rev])
                print(pr, block, "OK", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], list(map(int, sys.argv[2:])) or list(TESTS))
