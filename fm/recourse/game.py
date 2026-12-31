"""Fully observed finite version spaces. All actions have deterministic outcomes.
A row's value is its number of rejected columns. Indexing starts at zero.
"""

from dataclasses import dataclass
from functools import cache
from itertools import combinations_with_replacement, product
from math import inf


def bits(mask):
    while mask:
        x = mask & -mask
        yield x.bit_length() - 1
        mask ^= x


def subsets(mask):
    s = mask
    while True:
        yield s
        if not s:
            break
        s = (s - 1) & mask


def take(vals, k):
    return sum(vals[i] for i in bits(k))


def choose(current, cost, plan):
    return (cost, plan) if current is None or current[0] > cost else current


@dataclass(frozen=True)
class Case:
    r: tuple
    t: tuple
    warm: tuple
    cold: tuple
    cols: int = 1
    q: int = 0
    fee: int = 0
    cap: int | None = None
    first_q: int = 0
    drift: int = 0
    setup: int = 0
    storage: int = 0
    family: str = "chain"

    def __post_init__(self):
        assert self.n and self.cols > 0 and self.family in ("chain", "free")
        assert all(
            len(a) == self.n and min(a) >= 0
            for a in (self.r, self.t, self.warm, self.cold)
        )
        assert all(a <= b for a, b in zip(self.warm, self.cold))
        assert (
            min(
                self.q,
                self.fee,
                self.k,
                self.first_q,
                self.drift,
                self.setup,
                self.storage,
            )
            >= 0
        )

    @property
    def n(self):
        return len(self.r)

    @property
    def k(self):
        return self.n if self.cap is None else self.cap

    @property
    def all(self):
        return (1 << self.n) - 1

    def R(self, K):
        return (self.storage if K else 0) + take(self.r, K)

    def T(self, E):
        return (self.setup if E else 0) + take(self.t, E)

    def late(self, K, i):
        return (self.warm if K >> i & 1 else self.cold)[i]

    def worlds(self):
        ran = range(self.cols + 1)
        if self.family == "free":
            return tuple(product(ran, repeat=self.n))
        return tuple(
            tuple(reversed(x)) for x in combinations_with_replacement(ran, self.n)
        )

    def expanded(self, X):
        return sum(
            1 << i
            for i in range(self.n)
            if any(abs(i - j) <= self.drift for j in bits(X))
        )


def cuts(X):
    # Threshold j asks "is the row strictly below j?"
    for j in list(bits(X))[1:]:
        left = X & ((1 << j) - 1)
        yield j, left, X ^ left


def solve(c, mode="mix", hard=False, onlyK=None):
    """Solve the full game by minimax. No product-order theorem used.
    'fixed' commits to a batch, 'first' may adapt reads after all questions.
    'mix' can interleave. Post-reveal tests may target ANY row in every mode.
    """
    assert mode in ("fixed", "first", "mix")
    worlds = c.worlds()
    start = (1 << len(worlds)) - 1
    vals = tuple(range(c.cols + 1))
    masks = [
        [sum(1 << a for a, w in enumerate(worlds) if w[i] == v) for v in vals]
        for i in range(c.n)
    ]
    yes = [[sum(masks[i][b + 1 :]) for b in range(c.cols)] for i in range(c.n)]

    @cache
    def parts(W, i):
        return [(v, W & z) for v, z in enumerate(masks[i]) if W & z]

    @cache
    def post(K, W, i, b):
        if not W & yes[i][b] or W & yes[i][b] == W:
            return (0, ["output", int(bool(W & yes[i][b]))])
        if hard:
            return inf, None
        best = None
        for j in [i] + [j for j in range(c.n) if j != i]:
            z = parts(W, j)
            if len(z) < 2 or (best and best[0] <= c.late(K, j)):
                continue
            sub = [(v, post(K, B, i, b)) for v, B in z]
            best = choose(
                best,
                c.late(K, j) + max(a for _, (a, _) in sub),
                ["buy", j, [[v, t] for v, (_, t) in sub]],
            )
        return best

    @cache
    def terminal(K, W, X):
        choices = [(i, b, post(K, W, i, b)) for i in bits(X) for b in range(c.cols)]
        return max(a for _, _, (a, _) in choices), [
            "reveal",
            [[i, b, t] for i, b, (_, t) in choices],
        ]

    @cache
    def commit(K, W, X, E):
        # Same E on all outcomes. Partition worlds by the joint observation.
        d = {}
        for h in bits(W):
            key = tuple(worlds[h][i] for i in bits(E))
            d[key] = d.get(key, 0) | (1 << h)
        subs = [(key, terminal(K, B, X)) for key, B in d.items()]
        return c.T(E) + max(a for _, (a, _) in subs), [
            "batch",
            list(bits(E)),
            [[list(k), p] for k, (_, p) in subs],
        ]

    @cache
    def turn(K, W, X, q, P):
        price, leaf = terminal(K, W, X)
        best = (c.T(P) + price, leaf)
        if q:
            for j, L, H in cuts(X):
                a, l = turn(K, W, L, q - 1, P)
                b, h = turn(K, W, H, q - 1, P)
                best = choose(best, c.fee + max(a, b), ["ask", j, l, h])
        if mode == "fixed":
            for E in subsets(K):
                if c.T(E) < best[0]:
                    best = choose(best, *commit(K, W, X, E))
        else:
            for j in bits(K & ~P):
                z = parts(W, j)
                if len(z) < 2:
                    continue
                new = P | (1 << j)
                if c.T(new) >= best[0]:
                    continue
                sub = [(v, turn(K, B, X, q if mode == "mix" else 0, new)) for v, B in z]
                best = choose(
                    best,
                    max(a for _, (a, _) in sub),
                    ["test", j, [[v, p] for v, (_, p) in sub]],
                )
        return best

    @cache
    def before(U, q):
        X = c.expanded(U)
        best = None
        for K in subsets(c.all) if onlyK is None else [onlyK]:
            if K.bit_count() <= c.k:
                v, t = turn(K, start, X, c.q, 0)
                best = choose(best, c.R(K) + v, ["keep", list(bits(K)), t])
        if q:
            for j, L, H in cuts(U):
                a, l = before(L, q - 1)
                b, h = before(H, q - 1)
                best = choose(best, c.fee + max(a, b), ["early", j, l, h])
        return best

    ans = before(c.all, c.first_q)
    for f in (parts, post, terminal, commit, turn, before):
        f.cache_clear()
    return ans


def replay(c, mode, value, plan, hard=False):
    """Independent trace check against every world, provisional row and final cell."""
    worst = -1
    trials = 0
    for world, u, i, b in product(c.worlds(), range(c.n), range(c.n), range(c.cols)):
        if abs(u - i) > c.drift:
            continue
        p = plan
        cost = 0
        q0 = c.first_q
        q = c.q
        E = K = 0
        while p[0] == "early":
            q0 -= 1
            assert q0 >= 0
            cost += c.fee
            p = p[2 if u < p[1] else 3]
        assert p[0] == "keep"
        K = sum(1 << x for x in p[1])
        assert K.bit_count() <= c.k
        cost += c.R(K)
        p = p[2]
        while p[0] != "reveal":
            if p[0] == "ask":
                assert (not E or mode == "mix") and q
                q -= 1
                cost += c.fee
                p = p[2 if i < p[1] else 3]
            elif p[0] == "test":
                assert mode != "fixed"
                E |= 1 << p[1]
                p = dict(p[2])[world[p[1]]]
            else:
                assert p[0] == "batch" and mode == "fixed" and not E
                E = sum(1 << x for x in p[1])
                key = [world[x] for x in p[1]]
                p = next(t for a, t in p[2] if a == key)
                assert p[0] == "reveal"
        assert not E & ~K
        cost += c.T(E)
        p = next(t for x, y, t in p[1] if (x, y) == (i, b))
        while p[0] == "buy":
            assert not hard
            cost += c.late(K, p[1])
            p = dict(p[2])[world[p[1]]]
        assert p == ["output", int(world[i] > b)]
        worst = max(worst, cost)
        trials += 1
    assert worst == value, (worst, value)
    return trials
