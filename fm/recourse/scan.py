"""Fast exact subgame for a binary chain. Used for counterexample discovery.
Rows l..u-1 remain uncertain. X is the interval of still possible final rows.
"""

from collections import Counter
from functools import cache
from itertools import product
from math import inf


def chain(n, t, L, fee, interleave=True):
    @cache
    def val(l, u, q):
        if l >= u:
            return 0
        # All prefixes remain possible. The unresolved target is [l,u).
        best = max(L[l:u])
        if q:
            for i in range(l + 1, u):
                best = min(best, fee + max(val(l, i, 0), val(i, u, 0)))
        for i in range(l, u):
            d = q if interleave else 0
            best = min(best, t + max(val(l, i, d), val(i + 1, u, d)))
        return best

    return val(0, n, 1)


def search():
    out = []
    for n in range(1, 8):
        counts = Counter()
        for t in (1, 2, 3):
            hard = [chain(n, t, (inf,) * n, 1, m) for m in [False, True]]
            for L in product((t + 1, 4 * t), repeat=n):
                a, b = [chain(n, t, L, 1, m) for m in [False, True]]
                assert a >= b
                counts["total"] += 1
                counts["strict"] += a > b
                counts["created"] += a > b and hard[0] == hard[1]
        out.append([n, *[counts[k] for k in ("total", "strict", "created")]])
    return out


if __name__ == "__main__":
    print(search())
