"""Initial questions refer to provisional rank t. Later questions refer to final rank j.
Check the claimed capacity with exhaustive threshold trees on small instances.
"""

import csv
from functools import cache
from itertools import product

from decision import OUT, Game, moby, suffixes


def check(g):
    n = g.n
    assert len(g.policies) == n

    @cache
    def expand(a, b, r):
        # zero-based, half-open provisional interval, possible final ranks
        return sum(
            1 << j for j in range(n) if any(abs(j - t) <= r for t in range(a, b))
        )

    @cache
    def possible(a, b, r, k, budget, pre, post):
        hs = expand(a, b, r)
        score, _ = g.choose(hs, k, budget, post)
        if score == hs.bit_count() * len(g.states):
            return True
        if pre == 0:
            return False
        return any(
            possible(a, c, r, k, budget, pre - 1, post)
            and possible(c, b, r, k, budget, pre - 1, post)
            for c in range(a + 1, b)
        )

    for r, k, b, q0, q1 in product(
        range(n), range(n + 1), range(4), range(4), range(3)
    ):
        observed = possible(0, n, r, k, b, q0, q1)
        capacity = min(k, (1 << q1) * ((1 << b) - 1))
        bound = capacity + ((1 << q0) - 1) * max(capacity - 2 * r, 0)
        assert observed == (n <= bound), (n, r, k, b, q0, q1, observed, bound)
        yield n, r, k, b, q0, q1, int(observed), bound


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    with (OUT / "stability.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["n", "radius", "keep", "tests", "pre", "post", "exact", "max_n"])
        count = 0
        for n in range(1, 7):
            # n=6 takes its distinct states from the measured Go gate.
            g = (
                moby()[0]
                if n == 6
                else Game(
                    "toy", range(n), [(1 << x) - 1 for x in range(n + 1)], suffixes(n)
                )
            )
            rows = list(check(g))
            w.writerows(rows)
            count += len(rows)
        print("checked", count, "combinations,", len(rows), "on the Moby state table")
