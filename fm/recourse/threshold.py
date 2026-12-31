"""Independent deterministic optimizer after eliminating the program outcomes."""

from functools import cache
from math import inf

from game import bits, cuts, subsets


def masks(c, X, h):
    keep = sum(1 << i for i in bits(X) if c.cold[i] > h)
    early = sum(1 << i for i in bits(X) if c.warm[i] > h)
    assert not early & ~keep
    return keep, early


def options(c, X):
    for h in sorted({0, *[c.warm[i] for i in bits(X)], *[c.cold[i] for i in bits(X)]}):
        K, E = masks(c, X, h)
        if K.bit_count() <= c.k:
            yield h, K, E, c.T(E) + h


def threshold(c, X=None):
    assert c.q == 0 and c.first_q == 0
    return min(
        (c.R(K) + s, h, K, E) for h, K, E, s in options(c, c.all if X is None else X)
    )


def add_dp(c):
    """Threshold questions, additive marginal storage, one global storage start fee.
    No enumeration of subsets of rows. Candidate post-retention budgets are
    breakpoints of the leaf costs plus query costs on root-to-leaf paths.
    """

    @cache
    def envelope(X):
        return list(options(c, X))

    @cache
    def costs(X, d):
        z = {v for _, _, _, v in envelope(X)}
        if d:
            for _, L, H in cuts(X):
                z.update(c.fee + a for Y in (L, H) for a in costs(Y, d - 1))
        return z

    @cache
    def reserve(X, q, s, k):
        """Minimum marginal retention cost for this branch, at most k rows."""
        if s < 0:
            return inf
        ok = [(h, K) for h, K, E, v in envelope(X) if v <= s and K.bit_count() <= k]
        # Largest feasible h entails the smallest forced retention set.
        best = inf
        if ok:
            _, K = max(ok)
            best = c.R(K) - c.storage if K else 0
        if q:
            for j, L, H in cuts(X):
                for a in range(k + 1):
                    best = min(
                        best,
                        reserve(L, q - 1, s - c.fee, a)
                        + reserve(H, q - 1, s - c.fee, k - a),
                    )
        return best

    @cache
    def before(U, d):
        X = c.expanded(U)
        # If K is empty, no early row is available. Without any information on the
        # worlds, asking cannot improve the worst all-cold fallback cost.
        best = max(c.cold[i] for i in bits(X))
        for s in costs(X, c.q):
            best = min(best, s + c.storage + reserve(X, c.q, s, c.k))
        if d:
            for _, L, H in cuts(U):
                best = min(best, c.fee + max(before(L, d - 1), before(H, d - 1)))
        return best

    return before(c.all, c.first_q)


def fixed_K_leaf(c, K, X):
    return min(v for h, J, E, v in options(c, X) if not J & ~K)


def full_sets(c):
    """Cost under each retention choice. Diagnostic for global ordering claims."""
    assert c.first_q == 0

    @cache
    def rec(K, X, q):
        ans = fixed_K_leaf(c, K, X)
        if q:
            for _, A, B in cuts(X):
                ans = min(ans, c.fee + max(rec(K, Y, q - 1) for Y in (A, B)))
        return ans

    return {
        K: c.R(K) + rec(K, c.all, c.q) for K in subsets(c.all) if K.bit_count() <= c.k
    }
