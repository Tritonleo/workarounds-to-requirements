"""Zero-error planning with priced reusable artifacts and visible precedence."""

import csv
import sys
from dataclasses import dataclass
from functools import cache
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def save(name, rows):
    from io import StringIO

    buf = StringIO()
    out = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    target = ROOT / "results" / (name + ".csv")
    if "--record" in sys.argv:
        target.write_text(buf.getvalue())
    elif target.read_text() != buf.getvalue():
        raise ValueError(name)


def indices(s):
    while s:
        yield (s & -s).bit_length() - 1
        s &= s - 1


def union(ms):
    mask = 0
    for m in ms:
        mask |= m
    return mask


def charges(resources, fees):
    """resources[i] is a bitset of all tasks needed for observation i."""
    return tuple(
        sum(fees[j] for j in indices(union(resources[i] for i in indices(s))))
        for s in range(1 << len(resources))
    )


@cache
def shortest(labels):
    return tuple(
        min(
            s.bit_count()
            for s in range(len(labels))
            if all((v ^ b) & s or labels[v] == y for v in range(len(labels)))
        )
        for b, y in enumerate(labels)
    )


@dataclass
class Tree:
    action: int
    children: dict
    peak: int
    total: int
    questions: int


class Model:
    def __init__(self, req, costs, pred=None, valid=None):
        self.n = n = len(costs).bit_length() - 1
        self.m = m = len(req).bit_length() - 1
        assert (
            len(costs) == 1 << n
            and len(req) == 1 << m
            and all(0 <= s < 1 << n for s in req)
        )
        self.req = tuple(req)
        self.cost = tuple(costs)
        assert costs[0] == 0 and all(
            costs[s] >= costs[s ^ (1 << i)] for s in range(1 << n) for i in indices(s)
        )
        self.pred = tuple(pred or [0] * n)
        assert len(self.pred) == n and all(p < 1 << i for i, p in enumerate(self.pred))
        closure = []
        for i, p in enumerate(self.pred):
            closure.append((1 << i) | union(closure[j] for j in indices(p)))
        self.cl = tuple(union(closure[j] for j in indices(s)) for s in range(1 << n))
        self.cold = tuple(costs[x] for x in closure)
        self.order = tuple(sorted(range(n), key=lambda i: (self.cold[i], i)))
        self.xs = tuple(range(1 << n)) if valid is None else tuple(sorted(set(valid)))
        if not self.xs or self.xs[0] < 0 or self.xs[-1] >= (1 << n):
            raise ValueError("invalid support")
        self.rows = list(product(self.xs, range(1 << m)))
        self.y = []
        self.q = []
        self.t = []
        for x in self.xs:
            f = tuple(s & x == s for s in req)
            self.y.extend(f)
            self.q.extend(shortest(f))
            for b, s in enumerate(req):
                if valid is None:
                    self.t.append(
                        costs[self.cl[s]]
                        if f[b]
                        else min(self.cold[i] for i in indices(s & ~x))
                    )
                else:
                    self.t.append(
                        min(
                            costs[z]
                            for z in range(1 << n)
                            if self.cl[z] == z
                            and all(
                                (x ^ v) & z or (v & s == s) == f[b] for v in self.xs
                            )
                        )
                    )
        self.obs = tuple(x | (b << n) for x, b in self.rows)

    def solve(self, r, force=()):
        """Optimize the worst fee above each row's own certificate. Forced tests
        are read in the supplied order, with early stopping at a constant cell."""
        n = self.n
        force = tuple(force)
        assert len(set(force)) == len(force) and set(force) <= set(range(n))

        @cache
        def dp(ids, seen):
            used = seen & ((1 << n) - 1)
            a = (seen >> n).bit_count()
            if any(a > self.q[i] + r for i in ids):
                return None
            y = self.y[ids[0]]
            if all(self.y[i] == y for i in ids):
                c = self.cost[used]
                return Tree(
                    -1 - int(y),
                    {},
                    c - min(self.t[i] for i in ids),
                    c * len(ids),
                    a * len(ids),
                )
            best = None
            actions = (
                (force[used.bit_count()],)
                if used.bit_count() < len(force)
                else range(n + self.m)
            )
            for j in actions:
                if seen >> j & 1 or (j < n and self.pred[j] & ~used):
                    continue
                parts = {}
                for i in ids:
                    parts.setdefault((self.obs[i] >> j) & 1, []).append(i)
                if len(parts) == 1 and j >= n:
                    continue
                children = {v: dp(tuple(g), seen | (1 << j)) for v, g in parts.items()}
                if any(t is None for t in children.values()):
                    continue
                key = (
                    max(t.peak for t in children.values()),
                    sum(t.total for t in children.values()),
                    sum(t.questions for t in children.values()),
                )
                if best is None or key < (best.peak, best.total, best.questions):
                    best = Tree(j, children, *key)
            return best

        tree = dp(tuple(range(len(self.obs))), 0)
        dp.cache_clear()
        return tree

    def path(self, tree, i, r):
        seen = 0
        path = []
        while tree.action >= 0:
            j = tree.action
            assert not seen >> j & 1 and (j >= self.n or not self.pred[j] & ~seen)
            path.append(j)
            seen |= 1 << j
            tree = tree.children[(self.obs[i] >> j) & 1]
        assert (
            tree.action == -1 - int(self.y[i])
            and (seen >> self.n).bit_count() <= self.q[i] + r
        )
        return tuple(path), self.cost[seen % (1 << self.n)]

    def verify(self, tree, r):
        return max(self.path(tree, i, r)[1] - t for i, t in enumerate(self.t))

    def curve(self):
        return [self.solve(r) for r in range(self.m + 1)]

    def exact_unlimited(self):
        """Price tiers, valid on full products with conjunction scopes."""
        if len(self.xs) != 1 << self.n:
            raise ValueError("full product required")
        worst = 0
        for s in self.req:
            z = 0
            for i in self.order:
                if s >> i & 1:
                    z |= self.cl[1 << i]
                    worst = max(worst, self.cost[z] - self.cold[i])
        return worst

    def old_prefix(self):
        limit = max(
            sum(self.cold[i] for i in indices(s))
            - max((self.cold[i] for i in indices(s)), default=0)
            for s in self.req
        )
        prefix = []
        for i in self.order:
            if self.cold[i] > limit:
                break
            limit -= self.cold[i]
            prefix.append(i)
        return tuple(prefix)

    def overhead(self, forced):
        """Worst increment over one already necessary active observation."""
        mask = union(1 << i for i in forced)
        if 0 in self.req:
            return self.cost[mask]
        return max(
            self.cost[mask | self.cl[1 << i]] - self.cold[i]
            for i in indices(union(self.req))
        )

    def safe_prefix(self):
        # Diminishing marginal cost, checked on each square of the subset lattice.
        c = self.cost
        for s in range(len(c)):
            for i in indices(s):
                for j in indices(s & ((1 << i) - 1)):
                    if (
                        c[s] + c[s ^ (1 << i) ^ (1 << j)]
                        > c[s ^ (1 << i)] + c[s ^ (1 << j)]
                    ):
                        raise ValueError("increasing marginal costs")
        bound = self.exact_unlimited()
        prefix = ()
        for i in self.order:
            updated = (*prefix, i)
            if self.overhead(updated) > bound:
                break
            prefix = updated
        return prefix

    def old_plan(self, r):
        """Run the archived additive planner on cold prices, closing dependencies
        before an observation and charging each shared task once at evaluation."""
        sys.path.insert(0, str(ROOT.parent / "slack"))
        try:
            from planner import Contract, bits
        finally:
            sys.path.pop(0)
        req = self.req
        enc = lambda b: sum(v << j for j, v in enumerate(b))
        rows = tuple(
            tuple(1 if req[enc(b)] >> i & 1 else None for i in range(self.n))
            for b in bits(self.m)
        )
        contract = Contract(((0, 1),) * self.n, rows, self.cold)
        plan = contract.plan(contract.reserve(), r)
        assert contract.order[: self.n - contract.reserve()] == self.old_prefix()

        return plan

    def old_solver(self, r):
        plan = self.old_plan(r)

        def trace(j):
            y, actions = plan.run(lambda i: (self.obs[j] >> i) & 1)
            assert y == self.y[j] and sum(i >= self.n for i in actions) <= self.q[j] + r
            seen = 0
            path = []
            for i in actions:
                if i < self.n:
                    z = self.cl[1 << i]
                    path.extend(indices(z & ~seen))
                    seen |= z
                else:
                    path.append(i)
            return tuple(path), self.cost[seen]

        return trace
