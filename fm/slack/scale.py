"""One online path per synthetic contract. Times are descriptive, not test fees."""

import csv
import sys
from statistics import median
from time import perf_counter_ns

from enumerate_slack import ROOT, save
from planner import Contract, bits, certificates, regret


def example(n, m):
    # All but the last check have a permanent or an optional owner.
    # One policy enables all checks and the last one is mandatory.
    return Contract(
        ((0, 1),) * n,
        tuple(
            tuple(1 if i == n - 1 or b[i % m] else None for i in range(n))
            for b in bits(m)
        ),
        (1,) * (n - 1) + (n,),
    )


def run(n, m, k):
    certificates.cache_clear()
    regret.cache_clear()
    start = perf_counter_ns()
    c = example(n, m)
    r = c.minimum_slack()
    reserved = c.reserve()
    p = c.plan(reserved if k == "auto" else k, r)
    built = perf_counter_ns()
    label, path = p.run(lambda _i: 1)
    finish = perf_counter_ns()
    assert label and r == m - 1 and reserved == 1 and sum(i < n for i in path) == n
    return {
        "tests": n,
        "questions": m,
        "mode": k,
        "tail": len(p.tail),
        "slack": r,
        "states": p.states,
        "setup_us": (built - start) // 1000,
        "run_us": (finish - built) // 1000,
    }


def main():
    if not __debug__:
        raise ValueError("enable assertions")
    configs = [(n, 3, k) for n in [4, 6, 8] for k in ["auto", n]]
    configs += [(n, 3, "auto") for n in [16, 100, 1000, 10000]]
    configs += [(32, m, "auto") for m in [1, 2, 4, 5, 6]]
    out = []
    for args in configs:
        samples = [run(*args) for _ in range(3)]
        row = samples[0].copy()
        for col in ("setup_us", "run_us"):
            row[col] = median(x[col] for x in samples)
        print(row, flush=True)
        out.append(row)
    if "--record" in sys.argv:
        save("scale", out)
    else:
        with (ROOT / "results/scale.csv").open() as src:
            for fresh, old in zip(out, csv.DictReader(src), strict=True):
                assert all(
                    str(v) == old[k] for k, v in fresh.items() if not k.endswith("_us")
                )


if __name__ == "__main__":
    main()
