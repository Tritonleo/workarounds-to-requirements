"""A posteriori fit to the seven medians. Exact rational certificates, not predictions."""

import csv
import json
import sys
from fractions import Fraction as F
from pathlib import Path
from statistics import median

from bench import SETS

ROOT = Path(__file__).resolve().parent
A = [[int(bool(set(g) & set(res))) for res in SETS] for g in SETS]


def solve(t):
    from scipy.optimize import linprog

    rows = [r + [-1] for r in A] + [[-x for x in r] + [-1] for r in A]
    res = linprog([0] * 7 + [1], rows, list(t) + [-x for x in t], method="highs")
    assert res.success

    # The LP uses integer microseconds. Rationalize and check independently.
    def frac(x):
        return str(F(float(x)).limit_denominator(10000))

    y = res.ineqlin.marginals[:7] - res.ineqlin.marginals[7:]
    return dict(
        weights=list(map(frac, res.x[:7])),
        dual=list(map(frac, y)),
        epsilon=frac(res.x[7]),
    )


def check(t, c):
    w = list(map(F, c["weights"]))
    y = list(map(F, c["dual"]))
    e = F(c["epsilon"])
    assert len(w) == len(y) == 7 and min(w) >= 0 and e >= 0

    def dot(a, b):
        return sum(x * z for x, z in zip(a, b, strict=True))

    assert max(abs(dot(row, w) - v) for row, v in zip(A, t)) == e
    assert sum(map(abs, y)) <= 1 and all(dot(col, y) <= 0 for col in zip(*A))
    assert dot(t, y) == e
    return float(e / 10**6)


def run(make=False):
    path = ROOT / "results" / "certificates.json"
    proofs = {} if make else json.loads(path.read_text())
    with (ROOT / "data" / "local.csv").open() as f:
        local = list(csv.DictReader(f))
    for pr in sorted({x["pr"] for x in local}):
        for r in ("base", "head"):
            k = pr + "-" + r
            values = [
                median(
                    F(x["seconds"]) * 10**6
                    for x in local
                    if (x["pr"], x["revision"], x["group"]) == (pr, r, g)
                )
                for g in SETS
            ]
            t = list(map(int, values))
            assert t == values
            if make:
                proofs[k] = solve(t)
            print(k, "min uniform error (s)", round(check(t, proofs[k]), 6))
    if make:
        path.write_text(json.dumps(proofs, indent=2) + "\n")


if __name__ == "__main__":
    run("--generate" in sys.argv)
