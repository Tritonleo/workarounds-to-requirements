"""Time two test groups on the disputed Astropy support boundary.
Run from the same prepared workspace as bench.py. NumPy wheels are preinstalled."""

import csv
import hashlib
import os
import random
import subprocess
import sys
import tempfile
from itertools import product
from pathlib import Path

from bench import time_one

VERSIONS = ["2.0.0", "2.0.2", "2.1.0"]


def run(dest):
    with tempfile.TemporaryDirectory() as tmp, open(dest, "x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "revision",
                "numpy",
                "block",
                "group",
                "seconds",
                "size",
                "skipped",
                "ids_status_digest",
            ]
        )
        for v in VERSIONS:
            target = str(Path(tmp) / v)
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "install",
                    "--no-deps",
                    "--only-binary=:all:",
                    "--target",
                    target,
                    "-q",
                    "numpy==" + v,
                ],
                check=True,
            )
            for r in ["base", "head"]:
                root = Path("20223" + r).resolve()
                env = dict(os.environ, PYTHONPATH=target + os.pathsep + str(root))
                validate = f"import numpy,astropy; assert numpy.__version__=='{v}' and astropy.__file__.startswith({str(root)!r})"
                subprocess.run(
                    [sys.executable, "-c", validate], cwd=root, env=env, check=True
                )
                time_one(20223, r, "ABC", target)
        rng = random.Random(20223)
        for block in range(1, 4):
            pairs = list(product(("base", "head"), VERSIONS, ("A", "BC", "ABC")))
            rng.shuffle(pairs)
            sets = {}
            for r, v, g in pairs:
                elapsed, rows = time_one(20223, r, g, str(Path(tmp) / v))
                sets[r, v, g] = rows
                digest = hashlib.sha256(repr(sorted(rows)).encode()).hexdigest()
                writer.writerow(
                    [
                        r,
                        v,
                        block,
                        g,
                        elapsed,
                        len(rows),
                        sum(x[-1] for x in rows),
                        digest,
                    ]
                )
                f.flush()
            for r, v in product(("base", "head"), VERSIONS):
                assert sorted(sets[r, v, "A"] + sets[r, v, "BC"]) == sorted(
                    sets[r, v, "ABC"]
                )
            print(block, "OK", flush=True)


if __name__ == "__main__":
    run(sys.argv[1])
