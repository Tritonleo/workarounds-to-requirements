"""Interval solver and policy replay. Zero-based rows. Cut k asks target < k."""

from dataclasses import dataclass
from functools import cache


@dataclass(frozen=True)
class Prices:
    early: tuple[int, ...]
    late: tuple[int, ...]
    fees: tuple[int, ...]

    @property
    def n(self):
        return len(self.early)

    def __post_init__(self):
        if len(self.late) != self.n or len(self.fees) != max(0, self.n - 1):
            raise ValueError("expected n early, n late and n-1 cut prices")
        if any(type(x) is not int or x < 0 for x in self.early + self.late + self.fees):
            raise ValueError("scale prices to nonnegative integers")


def blocks(q, T=1, separator=0, fee=0):
    """The equal-block witness at an intended budget q."""
    k = 2**q
    t = ((T,) * k + (separator,)) * k
    n = len(t) - 1
    return Prices(t[:-1], ((q + 1) * T + 1,) * n, (fee,) * (n - 1))


def blank(n):
    return [[0] * (n + 1) for _ in range(n + 1)]


class Solver:
    """Keep all layers for strategy reconstruction."""

    def __init__(self, c, budget):
        if type(budget) is not int or budget < 0:
            raise ValueError("invalid question budget")
        self.c = c
        self.limit = budget
        self.first = []
        self.mix = []
        n = c.n
        b = (0,) + c.fees
        t = c.early
        P = blank(n)
        for l in range(n):
            for u in range(l + 1, n + 1):
                P[l][u] = max(P[l][u - 1], c.late[u - 1])
        for q in range(min(budget, max(0, n - 1)) + 1):
            F, A = blank(n), blank(n)
            if q:
                G, B = self.first[-1], self.mix[-1]
            for l in range(n - 1, -1, -1):
                for u in range(l + 1, n + 1):
                    v = P[l][u]
                    if q:
                        # F must close questioning after the first test.
                        f = self.first[0][l][u]
                        for k in range(l + 1, u):
                            f = min(f, b[k] + max(G[l][k], G[k][u]))
                            v = min(v, b[k] + max(B[l][k], B[k][u]))
                    for k in range(l, u):
                        v = min(v, t[k] + max(A[l][k], A[k + 1][u]))
                    A[l][u] = v
                    F[l][u] = f if q else v
            self.first.append(F)
            self.mix.append(A)

    def layer(self, q):
        if type(q) is not int or not 0 <= q <= self.limit:
            raise ValueError("unsolved budget")
        return min(q, len(self.first) - 1)

    def values(self, q):
        h = self.layer(q)
        return self.first[h][0][self.c.n], self.mix[h][0][self.c.n]

    def policy(self, q, mixed):
        c = self.c
        table = self.mix if mixed else self.first

        @cache
        def rec(l, u, h):
            v = table[h][l][u]
            if max(c.late[l:u], default=0) <= v:
                return ("reveal",)
            for k in range(l, u):
                left = h if mixed else 0
                D = table[left]
                if c.early[k] + max(D[l][k], D[k + 1][u]) == v:
                    return ("test", k, rec(l, k, left), rec(k + 1, u, left))
            if h:
                D = table[h - 1]
                for k in range(l + 1, u):
                    if c.fees[k - 1] + max(D[l][k], D[k][u]) == v:
                        return ("ask", k, rec(l, k, h - 1), rec(k, u, h - 1))
            raise AssertionError((l, u, h, v))

        return rec(0, c.n, self.layer(q))


def replay(c, q, mixed, plan, optimum):
    """Check the tree independently for each hidden prefix and policy.
    Keep bounds on the possible prefix, independent of target answers.
    """
    worst = 0
    used = 0
    over = 0
    paths = 0
    for j in range(c.n + 1):
        for r in range(c.n):
            low, high = 0, c.n
            node = plan
            tested = False
            count = spent = 0
            while node[0] != "reveal":
                kind, k, L, R = node
                if kind == "test":
                    assert 0 <= k < c.n
                    tested = True
                    spent += c.early[k]
                    if j <= k:
                        high = min(high, k)
                        node = L
                    else:
                        low = max(low, k + 1)
                        node = R
                else:
                    assert kind == "ask" and (mixed or not tested) and 0 < k < c.n
                    count += 1
                    assert count <= q
                    spent += c.fees[k - 1]
                    node = L if r < k else R
            assert low <= j <= high
            if r < low:
                answer = True
            elif r >= high:
                answer = False
            else:
                spent += c.late[r]
                answer = r < j
                over += 1
            assert answer == (r < j) and spent <= optimum
            worst = max(worst, spent)
            used = max(used, count)
            paths += 1
    assert worst == optimum
    return paths, used, over
