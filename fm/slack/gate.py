"""One core test and an expensive test switched by an arbitrary nonconstant rule."""

import sys
from collections import Counter
from functools import cache
from itertools import product

from audit import INFO
from enumerate_slack import save, solve

sys.path.insert(0, str(INFO))
from cases import common


def depth(f):
    @cache
    def d(group):
        if len(set(group)) == 1:
            return 0
        return 1 + min(
            max(
                d(tuple(z for i, z in enumerate(group) if (i & mask) == v))
                for v in (0, mask)
            )
            for mask in [1 << j for j in range(len(group).bit_length() - 1)]
        )

    return d(f)


def check(m, bits, M):
    r, _, cert = solve(m, bits)
    f = tuple((bits >> i) & 1 for i in range(1 << m))
    bound = depth(f)
    rows = list(product((0, 1), repeat=m + 2))
    ys = [a and (x or not u) for a, x in product((0, 1), repeat=2) for u in f]
    ts = [
        1 if not a or not u else M + x for a, x in product((0, 1), repeat=2) for u in f
    ]
    qs = [v if a and not x else 0 for a, x in product((0, 1), repeat=2) for v in cert]
    curve = [common(rows, ys, (1, M), [q + j for q in qs], ts) for j in range(m + 1)]
    assert curve == [None if j < r else M if j < bound else 1 for j in range(m + 1)]
    return r, bound, "/".join("inf" if v is None else str(v) for v in curve)


def main():
    if not __debug__:
        raise ValueError("enable assertions")
    hist = []
    for m in range(1, 4):
        for M in (2, 11):
            counts = Counter(check(m, i, M) for i in range(1, (1 << (1 << m)) - 1))
            for (r, d, c), n in sorted(counts.items()):
                hist.append(
                    {
                        "bits": m,
                        "price": M,
                        "minimum": r,
                        "depth": d,
                        "optimal_curve": c,
                        "rules": n,
                    }
                )
    save("gate", hist)
    print(sum(x["rules"] for x in hist), "verified rule/price pairs")


if __name__ == "__main__":
    main()
