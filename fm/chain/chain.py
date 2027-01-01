"""Exact interval solvers for one optional policy question.
Indices are zero based. A cut k asks whether the final row is below k.
b[k-1] is its intrinsic cost, in addition to the common fee a.
"""

from dataclasses import dataclass
from functools import cache


@dataclass(frozen=True)
class Chain:
    t: tuple[int, ...]
    p: tuple[int, ...]
    b: tuple[int, ...]

    def __post_init__(self):
        if len(self.t) != len(self.p) or len(self.b) != max(0, len(self.t) - 1):
            raise ValueError("expected n early, n late, and n-1 cut prices")
        if any(type(x) is not int or x < 0 for x in self.t + self.p + self.b):
            raise ValueError("scale all prices to nonnegative integers")

    @property
    def n(self):
        return len(self.t)

    def edge(self, a):
        return max(
            [0] + [min(x, y) - z - a for x, y, z in zip(self.t, self.t[1:], self.b)]
        )


class Solver:
    """C and S for all intervals, followed by scalar queries in cubic time."""

    def __init__(self, c):
        self.c = c
        n = c.n
        C, S = ({(i, i): 0 for i in range(n + 1)} for _ in range(2))
        for length in range(1, n + 1):
            for l in range(n + 1 - length):
                u = l + length
                C[l, u] = min(
                    [max(c.p[l:u])]
                    + [c.t[k] + max(C[l, k], C[k + 1, u]) for k in range(l, u)]
                )
                S[l, u] = min(
                    [C[l, u]]
                    + [c.b[k - 1] + max(C[l, k], C[k, u]) for k in range(l + 1, u)]
                )
        self.C, self.S = C, S
        self.peak = C[0, n] - S[0, n]

    def values(self, a):
        if type(a) is not int or a < 0:
            raise ValueError("expected a nonnegative integer fee")
        n = self.c.n
        V = {(i, i): 0 for i in range(n + 1)}
        for length in range(1, n + 1):
            for l in range(n + 1 - length):
                u = l + length
                V[l, u] = min(
                    [self.C[l, u], self.S[l, u] + a]
                    + [self.c.t[k] + max(V[l, k], V[k + 1, u]) for k in range(l, u)]
                )
        return min(self.C[0, n], self.S[0, n] + a), V[0, n]

    def gap(self, a):
        f, v = self.values(a)
        return f - v

    def window(self, d=1):
        """Inclusive integer fee interval with savings at least d, or None."""
        if type(d) is not int or d < 1:
            raise ValueError("requested saving must be positive")
        if self.gap(self.peak) < d:
            return None
        no, yes = -1, self.peak
        while yes - no > 1:
            mid = (no + yes) // 2
            if self.gap(mid) >= d:
                yes = mid
            else:
                no = mid
        start = yes
        no = self.C[0, self.c.n]
        while no - yes > 1:
            mid = (yes + no) // 2
            if self.gap(mid) >= d:
                yes = mid
            else:
                no = mid
        return start, yes

    def profiles(self):
        """Enumerate the nondominated two-cap certificates for small n.
        -1 means that path type does not occur. Missing paths pay no prefix.
        """

        def front(rows):
            ybest = None
            for x, y in sorted(rows):
                if ybest is None or y < ybest:
                    yield x, y
                    ybest = y

        @cache
        def rec(l, u):
            choices = {(self.C[l, u], -1)}
            for k in range(l + 1, u):
                choices.add((-1, self.c.b[k - 1] + max(self.C[l, k], self.C[k, u])))
            for k in range(l, u):
                for L in rec(l, k):
                    for R in rec(k + 1, u):
                        choices.add(
                            tuple(
                                v + self.c.t[k] if v >= 0 else -1
                                for v in map(max, L, R)
                            )
                        )
            return tuple(front(choices))

        return sorted(set((max(0, x), max(0, y)) for x, y in rec(0, self.c.n)))

    def certificate(self, d=1):
        """Use only the two no-feedback reference values and test-frontier profiles."""
        if type(d) is not int or d < 1:
            raise ValueError("requested saving must be positive")
        C, S = self.C[0, self.c.n], self.S[0, self.c.n]
        good = [(x, y) for x, y in self.profiles() if x + d <= C and y + d <= S]
        if not good:
            return None
        return max(0, min(x for x, _ in good) + d - S), C - min(y for _, y in good) - d
