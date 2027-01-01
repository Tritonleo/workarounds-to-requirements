"""Online planning with a bounded number of deferred tests.

No prior-world table is used to choose the next action. The input is a
contract table and observations requested sequentially through an oracle.
"""

from dataclasses import dataclass
from functools import cache
from itertools import product


def bits(m):
    return tuple(product((0, 1), repeat=m))


@cache
def certificates(labels):
    """Minimum coordinate certificates of a Boolean function on a full cube."""
    n = len(labels)
    m = n.bit_length() - 1
    assert n == 1 << m
    if len(set(labels)) == 1:
        return (0,) * n
    sizes = [m] * n

    @cache
    def visit(group, depth):
        if len({labels[i] for i in group}) == 1:
            for i in group:
                sizes[i] = min(sizes[i], depth)
            return
        for j in range(m):
            lo = tuple(i for i in group if not (i >> j) & 1)
            if len(lo) and len(lo) < len(group):
                visit(lo, depth + 1)
                visit(tuple(i for i in group if (i >> j) & 1), depth + 1)

    visit(tuple(range(n)), 0)
    visit.cache_clear()
    return tuple(sizes)


@cache
def regret(labels):
    """Exact extra question count in one fixed test class."""
    cert = certificates(labels)
    n = len(labels)
    m = n.bit_length() - 1

    @cache
    def rec(group):
        if len({labels[i] for i in group}) == 1:
            return -min(cert[i] for i in group)
        best = m + 1
        for j in range(m):
            left = tuple(i for i in group if not (i >> j) & 1)
            if left and len(left) < len(group):
                best = min(
                    best,
                    1 + max(rec(left), rec(tuple(i for i in group if (i >> j) & 1))),
                )
        return best

    ans = rec(tuple(range(n)))
    rec.cache_clear()
    return ans


@dataclass
class Contract:
    domain: tuple
    policies: tuple  # Rows in bits(m) order. Each test is unconstrained (None) or has one target value.
    fees: tuple

    def __post_init__(self):
        self.n = len(self.domain)
        self.m = len(self.policies).bit_length() - 1
        self.b = bits(self.m)
        assert self.n == len(self.fees) and all(c > 0 for c in self.fees)
        assert len(self.policies) == len(self.b)
        assert all(len(d) >= 2 and len(set(d)) == len(d) for d in self.domain)
        for row in self.policies:
            assert len(row) == self.n and all(
                v is None or v in self.domain[i] for i, v in enumerate(row)
            )
        self.order = tuple(sorted(range(self.n), key=lambda i: (self.fees[i], i)))
        self.sums = tuple(
            sum(c for c, v in zip(self.fees, row, strict=True) if v is not None)
            for row in self.policies
        )

    def update(self, fail, i, v):
        """Cheapest violation so far, zero if none. All prices positive."""
        cost = self.fees[i]
        return tuple(
            (min(c, cost) if c else cost) if row[i] is not None and row[i] != v else c
            for c, row in zip(fail, self.policies, strict=True)
        )

    def signatures(self):
        """Distinct feasible acceptance sets without enumerating the test product."""
        full = (1 << len(self.policies)) - 1
        states = {full}
        for i, domain in enumerate(self.domain):
            passing = [
                sum(
                    1 << j for j, row in enumerate(self.policies) if row[i] in (None, v)
                )
                for v in domain
            ]
            states = {s & p for s in states for p in passing}
        return sorted(
            tuple(bool(s >> j & 1) for j in range(len(self.policies))) for s in states
        )

    def minimum_slack(self):
        return max(map(regret, self.signatures()))

    def lower(self):
        # Change the last required test on a passing path to a failing value.
        return max(
            s
            - max((self.fees[i] for i, v in enumerate(row) if v is not None), default=0)
            for s, row in zip(self.sums, self.policies, strict=True)
        )

    def reserve(self, numerator=1, denominator=1):
        """Largest cheap prefix whose fee is at most (numerator/denominator) L."""
        if numerator < 0 or denominator <= 0:
            raise ValueError("invalid tolerance")
        cap = self.lower() * numerator
        total = 0
        for j, i in enumerate(self.order):
            total += self.fees[i]
            if total * denominator > cap:
                return self.n - j
        return 0

    def plan(self, k, r):
        if not (0 <= k <= self.n and r >= 0):
            raise ValueError((k, r))
        return Planner(self, k, r)


@dataclass
class Node:
    action: int  # test j, question n+j, or -1 for return
    value: object
    peak: int
    total_tests: int
    total_asks: int


class Planner:
    def __init__(self, c, k, r):
        self.c = c
        self.r = r
        self.cheap = c.order[: c.n - k]
        self.tail = c.order[c.n - k :]
        self.B = sum(c.fees[i] for i in self.cheap)
        self.states = 0
        self.trees = {}  # optional repeated-request cache, keyed only by cheap observations

    def solve_tail(self, fail):
        c = self.c
        actions = self.tail + tuple(range(c.n, c.n + c.m))
        width = len(self.tail)
        weights = tuple(c.fees[i] for i in self.tail)
        samples = []
        # Each completion of the deferred tests has its own policy truth table.
        for z in product(*(c.domain[i] for i in self.tail)):
            f = fail
            for j, v in zip(self.tail, z, strict=True):
                f = c.update(f, j, v)
            labels = tuple(not x for x in f)
            sizes = certificates(labels)
            for j, b in enumerate(c.b):
                samples.append((z + b, labels[j], sizes[j] + self.r, f[j] or c.sums[j]))

        @cache
        def opt(ids, seen):
            self.states += 1
            asks = (seen >> width).bit_count()
            if any(asks > samples[i][2] for i in ids):
                return None
            label = samples[ids[0]][1]
            if all(samples[i][1] == label for i in ids):
                cost = self.B + sum(v for j, v in enumerate(weights) if (seen >> j) & 1)
                return Node(
                    -1,
                    label,
                    cost - min(samples[i][3] for i in ids),
                    cost * len(ids),
                    asks * len(ids),
                )
            best = None
            for j, act in enumerate(actions):
                if (seen >> j) & 1:
                    continue
                groups = {}
                for i in ids:
                    groups.setdefault(samples[i][0][j], []).append(i)
                if len(groups) < 2:
                    continue
                children = {
                    v: opt(tuple(g), seen | (1 << j)) for v, g in groups.items()
                }
                if any(t is None for t in children.values()):
                    continue
                key = (
                    max(t.peak for t in children.values()),
                    sum(t.total_tests for t in children.values()),
                    sum(t.total_asks for t in children.values()),
                )
                if best is None or key < (best.peak, best.total_tests, best.total_asks):
                    best = Node(act, children, *key)
            return best

        tree = opt(tuple(range(len(samples))), 0)
        opt.cache_clear()
        if tree is None:
            raise ValueError("Question allowance infeasible for this observation")
        return tree

    def run(self, observe):
        """observe(i) executes a test if i<n, otherwise asks question i-n."""
        c = self.c
        fail = (0,) * len(c.policies)
        path = []
        for i in self.cheap:
            if all(fail):
                return False, path
            v = observe(i)
            if v not in c.domain[i]:
                raise ValueError((i, v))
            path.append(i)
            fail = c.update(fail, i, v)
        if all(fail):
            return False, path
        if fail not in self.trees:
            self.trees[fail] = self.solve_tail(fail)
        node = self.trees[fail]
        while node.action != -1:
            path.append(node.action)
            node = node.value[observe(node.action)]
        return node.value, path
