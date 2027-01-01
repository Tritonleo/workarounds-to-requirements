"""Small full-product gate tables, including empty policies and opposing targets."""

import sys
from itertools import product
from pathlib import Path

from enumerate_slack import save
from planner import Contract, certificates

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "info-bound"))
from cases import common, local_bad


def evaluate(d, policies, fees):
    c = Contract(((0, 1),) * len(fees), policies, fees)
    r = c.minimum_slack()
    rows = []
    labels = []
    tmin = []
    qmin = []
    for x in product(*c.domain):
        errors = [
            [fees[i] for i, v in enumerate(rule) if v is not None and v != x[i]]
            for rule in policies
        ]
        table = tuple(not e for e in errors)
        # Direct enumeration of all certificates without the planner's recurrence.
        for j, b in enumerate(c.b):
            rival = [j ^ i for i, v in enumerate(table) if v != table[j]]
            q = min(
                mask.bit_count()
                for mask in range(1 << c.m)
                if all(mask & z for z in rival)
            )
            assert certificates(table)[j] == q
            qmin.append(q)
            tmin.append(min(errors[j]) if errors[j] else c.sums[j])
            rows.append(x + b)
            labels.append(table[j])
    caps = [q + r for q in qmin]
    assert not local_bad(rows, labels, c.n, caps)
    if r:
        assert local_bad(rows, labels, c.n, [q - 1 for q in caps])
    e = common(rows, labels, fees, caps, tmin)
    assert c.lower() <= e
    k = c.reserve()
    a = c.plan(k, r)
    peak = 0
    for j, w in enumerate(rows):
        label, path = a.run(w.__getitem__)
        assert label == labels[j] and sum(i >= c.n for i in path) <= caps[j]
        peak = max(peak, sum(fees[i] for i in path if i < c.n) - tmin[j])
    assert e <= peak <= e + a.B <= 2 * e
    return {
        "n": c.n,
        "m": c.m,
        "targets": d,
        "slack": r,
        "tail": k,
        "lower": c.lower(),
        "opt": e,
        "peak": peak,
    }


def main():
    if not __debug__:
        raise ValueError("enable assertions")
    empty, b, ab = (None, None), (None, 1), (1, 1)
    tight = evaluate(1, (empty, b, b, ab), (1, 1))
    assert (tight["slack"], tight["tail"], tight["opt"], tight["peak"]) == (1, 1, 1, 2)
    stats = []
    for n, m, d in [(2, 2, 1), (2, 1, 2), (3, 1, 1)]:
        allowed = (None, 1) if d == 1 else (None, 0, 1)
        for fees in [(1,) * n, tuple(3**i for i in range(n))]:
            runs = [
                evaluate(d, r, fees)
                for r in product(product(allowed, repeat=n), repeat=1 << m)
            ]
            positives = [e["peak"] / e["opt"] for e in runs if e["opt"]]
            stats.append(
                {
                    "n": n,
                    "m": m,
                    "targets": d,
                    "fees": "/".join(map(str, fees)),
                    "tables": len(runs),
                    "zero": sum(r["opt"] == 0 for r in runs),
                    "exact": sum(r["opt"] == r["peak"] for r in runs),
                    "worst_ratio": max(positives),
                }
            )
    print(stats)
    save("stress", stats)


if __name__ == "__main__":
    main()
