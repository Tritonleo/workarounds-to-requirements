"""Execute only the probes requested by the two-approximation on each PR snapshot."""

import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from audit import ROOT, get, make

# isort: split
from oracle import outcome
from probes import invoke, prepare
from sources import check, module_dir
from spec import QUESTIONS, TESTS


def run(k, stage, price):
    check(k, stage)
    c = make(k, price)
    r = c.minimum_slack()
    policy = c.plan(c.reserve(), r)
    sys.path.insert(0, str(module_dir(k, stage)))
    events = []
    with tempfile.TemporaryDirectory() as td:
        os.chdir(td)
        fn = prepare(k, Path(td))

        def observe(i):
            if i < c.n:
                t = TESTS[k][i]
                v = outcome(k, t, invoke(fn, t))
                events.append(f"T:{t}={v}")
            else:
                t = QUESTIONS[k][i - c.n]
                v = get("answers")[k][i - c.n]
                events.append(f"Q:{t}={v}")
            return v

        label, path = policy.run(observe)
        assert len(events) == len(path)
    return {
        "case": k,
        "stage": stage,
        "price": price,
        "tail": str(c.reserve()),
        "slack": str(r),
        "result": str(int(label)),
        "path": " ".join(events),
    }


def main():
    if len(sys.argv) > 1:
        print(json.dumps(run(*sys.argv[1:])))
        return
    with (ROOT / "results/paths.csv").open() as stream:
        refs = list(csv.DictReader(stream))
    script = Path(__file__).resolve()
    for k in TESTS:
        for stage in ("early", "base", "final"):
            for price in ("unit", "early_ns"):
                report = json.loads(
                    subprocess.check_output(
                        [sys.executable, "-B", str(script), k, stage, price],
                        env={
                            "PATH": os.environ["PATH"],
                            "LANG": "C.UTF-8",
                            "TZ": "UTC",
                            "PYTHONNOUSERSITE": "1",
                            "PYTHONHASHSEED": "0",
                        },
                        timeout=45,
                    )
                )
                if not any(all(r[a] == b for a, b in report.items()) for r in refs):
                    raise ValueError(report)
        print(k, "6 matching executions", flush=True)


if __name__ == "__main__":
    main()
