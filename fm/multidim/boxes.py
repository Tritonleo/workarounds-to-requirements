"""Check the unlimited-retention full-slice corollary by geometric interval DP.
Only tests the early splitting step. The late slice lemma is an input here.
"""

import json
from functools import cache
from itertools import product

from grid import OUT


def test(sizes, radii):
    @cache
    def dp(box, q):
        t = min(
            min(n, b + d) - max(0, a - d) for (a, b), n, d in zip(box, sizes, radii)
        )
        if q:
            for i, (a, b) in enumerate(box):
                for m in range(a + 1, b):
                    left = box[:i] + ((a, m),) + box[i + 1 :]
                    right = box[:i] + ((m, b),) + box[i + 1 :]
                    t = min(t, max(dp(left, q - 1), dp(right, q - 1)))
        return t

    full = tuple((0, n) for n in sizes)
    for q in range(4):
        got = dp(full, q)
        predicted = next(
            c
            for c in range(1, min(sizes) + 1)
            if any(
                n <= c + ((1 << q) - 1) * max(c - 2 * d, 0)
                for n, d in zip(sizes, radii)
            )
        )
        assert got == predicted, (sizes, radii, q, got, predicted)
    dp.cache_clear()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError()
    counts = {}
    for dims, hi in [(2, 7), (3, 4), (4, 3)]:
        count = 0
        for ns in product(range(2, hi + 1), repeat=dims):
            for ds in product(*(range(min(n, 3)) for n in ns)):
                test(ns, ds)
                count += 4
        counts[dims] = count
    print(counts)
    (OUT / "boxes.json").write_text(json.dumps(counts, indent=2) + "\n")
