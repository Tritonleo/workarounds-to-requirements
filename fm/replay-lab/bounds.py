"""Offline lower bounds and exact sensitivity to a common ordering of tied tests."""

import sys
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations
from math import factorial

from oracle import observed
from policy import Problem, simulate
from spec import QUESTIONS, TESTS, verdict, worlds
from verify import check_tree, read, write


def min_certificate(k, row, front):
    # With arbitrary tests available, a question subset must separate
    # oppositely labelled policies at x (mix) or at every x (front).
    n = len(TESTS[k])
    rivals = {
        r[n:]
        for r in worlds(k)
        if (front or r[:n] == row[:n]) and verdict(k, r) != verdict(k, r[:n] + row[n:])
    }
    for size in range(len(QUESTIONS[k]) + 1):
        for subset in combinations(range(len(QUESTIONS[k])), size):
            if all(any(r[i] != row[n + i] for i in subset) for r in rivals):
                return size
    raise AssertionError(k)


def audit_orders(record):
    if not __debug__:
        raise ValueError("Run without -O")
    raw = read("raw")
    answers = read("answers")
    certs, stats, summary = [], [], []
    fees = (4, 8, 20)
    sums = {f: Counter({0: 1}) for f in fees}
    for k in TESTS:
        row = observed(k, raw[k]["early"]["raw"], answers[k])
        certs.append(
            {
                "case": k,
                "mix": min_certificate(k, row, False),
                "front": min_certificate(k, row, True),
            }
        )
        counts = {f: Counter() for f in fees}
        for order in permutations(TESTS[k]):
            cost = {}
            for mode in ["mix", "front"]:
                p = Problem(k, mode, "now", priority=order)
                for fee in fees:
                    tr = p.solve(fee)
                    check_tree(p, tr, fee, 16)
                    _, trace = simulate(k, tr, row)
                    q = sum(t.startswith("Q:") for t, v in trace)
                    assert q >= certs[-1][mode]
                    cost[mode, fee] = len(trace) - q + q * (fee // 4)
                p.expand.cache_clear()
            for f in fees:
                counts[f][cost["mix", f] - cost["front", f]] += 1
        for f, c in counts.items():
            assert sum(c.values()) == factorial(len(TESTS[k]))
            stats.extend(
                {"case": k, "price": f // 4, "delta": d, "orders": v}
                for d, v in sorted(c.items())
            )
            nxt = Counter()
            for so, n in sums[f].items():
                for d, m in c.items():
                    nxt[so + d] += n * m
            sums[f] = nxt
    for f, c in sums.items():
        total = sum(c.values())
        summary.append(
            {
                "price": f // 4,
                "combinations": total,
                "min_delta": min(c),
                "max_delta": max(c),
                "mean_delta": str(Fraction(sum(d * n for d, n in c.items()), total)),
                "wins": sum(n for d, n in c.items() if d < 0),
                "ties": c[0],
                "losses": sum(n for d, n in c.items() if d > 0),
            }
        )
    print(certs, summary)
    write("minimum_questions", certs, record)
    write("orders", stats, record)
    write("ties", summary, record)


if __name__ == "__main__":
    audit_orders("--record" in sys.argv)
