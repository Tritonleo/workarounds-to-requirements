"""Uncompressed state-space check. No interval reduction is assumed."""

from functools import cache


def full(c, budget, interleave):
    # A prefix j fails at i iff j > i. X and W are independent possibilities
    # for the final target and for the length of the failure prefix.
    def partition(xs, k):
        return tuple(x for x in xs if x < k), tuple(x for x in xs if x >= k)

    @cache
    def reads(W):
        rows = []
        for i in range(c.n):
            l, r = partition(W, i + 1)
            if l and r:
                rows.append((i, l, r))
        return rows

    @cache
    def post(i, W):
        if len({j > i for j in W}) == 1:
            return 0
        return min(c.late[k] + max(post(i, l), post(i, r)) for k, l, r in reads(W))

    @cache
    def rec(X, W, q):
        best = max((post(i, W) for i in X), default=0)
        if q:
            for k in range(1, c.n):
                l, r = partition(X, k)
                if l and r:
                    best = min(
                        best, c.fees[k - 1] + max(rec(l, W, q - 1), rec(r, W, q - 1))
                    )
        for k, l, r in reads(W):
            after = q if interleave else 0
            if c.early[k] < best:
                best = min(best, c.early[k] + max(rec(X, l, after), rec(X, r, after)))
        return best

    ans = rec(tuple(range(c.n)), tuple(range(c.n + 1)), budget)
    for f in (rec, reads, post):
        f.cache_clear()
    return ans
