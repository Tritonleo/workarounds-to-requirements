"""Run only selected probes on early snapshots. Questions use archived answers."""

import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from oracle import outcome
from policy import MODES, Problem, follow
from probes import invoke, prepare
from sources import ROOT, check, module_dir
from spec import QUESTIONS, TESTS


def run(k, mode, deadline, fee):
    check(k, "early")
    # Solve before loading the package, result table, or archived answers.
    tree = Problem(k, mode, deadline).solve(fee=4 * fee)
    sys.path.insert(0, str(module_dir(k, "early")))
    with tempfile.TemporaryDirectory() as td:
        os.chdir(td)
        fn = prepare(k, Path(td))

        def observe(action):
            if action[0] in "TL":
                name = action.split(":")[1]
                return outcome(k, name, invoke(fn, name))
            bits = json.loads((ROOT / "data/answers.json").read_text())[k]
            if action == "W":
                return tuple(bits)
            return bits[QUESTIONS[k].index(action.split(":")[1])]

        answer, trace = follow(k, tree, observe)
    path = " ".join(
        a + "=" + ("".join(map(str, v)) if a == "W" else str(v)) for a, v in trace
    )
    return {
        "case": k,
        "deadline": deadline,
        "mode": mode,
        "result": answer,
        "path": path,
    }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(json.dumps(run(*sys.argv[1:4], int(sys.argv[4]))))
    else:
        with (ROOT / "results/paths.csv").open() as stream:
            refs = list(csv.DictReader(stream))
        for deadline in ("defer", "now"):
            for mode in MODES:
                for k in TESTS:
                    out = subprocess.check_output(
                        [
                            sys.executable,
                            "-B",
                            str(Path(__file__).resolve()),
                            k,
                            mode,
                            deadline,
                            "1",
                        ],
                        env={
                            "PATH": os.environ["PATH"],
                            "LANG": "C.UTF-8",
                            "TZ": "UTC",
                            "PYTHONHASHSEED": "0",
                            "PYTHONNOUSERSITE": "1",
                        },
                        timeout=45,
                    )
                    row = json.loads(out)
                    if not any(
                        r["stage"] == "early"
                        and float(r["ask_price"]) == 1
                        and r["objective"] == "worst"
                        and all(r[key] == value for key, value in row.items())
                        for r in refs
                    ):
                        raise ValueError(row)
                print("matched", deadline, mode, len(TESTS))
