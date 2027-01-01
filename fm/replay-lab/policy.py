"""Exact deterministic policy trees for finite contracts. No observations read here."""

from dataclasses import dataclass
from functools import lru_cache

from spec import QUESTIONS, TESTS, verdict, worlds

MODES = ("mix", "front", "only", "all")
OBJECTIVES = ("worst", "mean")


@dataclass(frozen=True)
class Tree:
    peak: int
    total: int  # unnormalised sum over equally weighted compatible worlds
    action: str
    children: dict


class Problem:
    def __init__(self, k, mode, deadline, reverse=False, priority=None):
        self.priority = (
            priority
            if priority is not None
            else (tuple(reversed(TESTS[k])) if reverse else TESTS[k])
        )
        assert sorted(self.priority) == sorted(TESTS[k])
        assert mode in MODES and deadline in ("now", "defer")
        self.k, self.mode, self.deadline = k, mode, deadline
        self.n = n = len(TESTS[k])
        self.rows = worlds(k)
        self.order = TESTS[k] + QUESTIONS[k]
        self.root = (tuple(range(len(self.rows))), "open")
        truth = tuple("accept" if verdict(k, row) else "reject" for row in self.rows)
        if mode == "only" and deadline == "now":
            # The strongest safe answer if we could inspect every test.
            groups = {}
            for i, row in enumerate(self.rows):
                groups.setdefault(row[:n], set()).add(truth[i])
            truth = tuple(
                v if len(groups[row[:n]]) == 1 else "unknown"
                for row, v in zip(self.rows, truth, strict=True)
            )
        self.labels = truth
        self.expand = lru_cache(None)(self._expand)

    def _expand(self, state):
        ids, phase = state
        label = self.labels[ids[0]]
        if all(self.labels[i] == label for i in ids):
            return label, ()
        edges = []
        pending = []
        for j, name in enumerate(self.order):
            query = j >= self.n
            if query and (self.mode == "only" or phase != "open"):
                continue
            groups = {}
            for i in ids:
                groups.setdefault(self.rows[i][j], []).append(i)
            if len(groups) == 1:
                continue
            nxt = (
                "locked"
                if not query and self.mode == "front" and phase == "open"
                else phase
            )
            tag = "Q" if query else "L" if phase == "late" else "T"
            edge = (tag + ":" + name, {x: (tuple(g), nxt) for x, g in groups.items()})
            edges.append(edge)
            if query:
                pending.append(edge)
        edges = (
            sorted(
                (e for e in edges if e[0][0] != "Q"),
                key=lambda e: self.priority.index(e[0].split(":")[1]),
            )
            + pending
        )
        if self.mode == "all" and pending:
            return None, pending[:1]
        if self.deadline == "defer" and phase != "late":
            groups = {}
            for i in ids:
                groups.setdefault(self.rows[i][self.n :], []).append(i)
            edges.append(("W", {x: (tuple(g), "late") for x, g in groups.items()}))
        return None, edges

    def solve(self, fee=4, late=16, objective="worst", prices=None):
        """Default tick = 1/4 test. Optional prices map test names to (early,late)."""
        assert min(fee, late) >= 0 and objective in OBJECTIVES

        def cost(action):
            if action == "W":
                return 0
            tag, name = action.split(":")
            if tag == "Q":
                return fee
            if prices is not None:
                return prices[name][int(tag == "L")]
            return late if tag == "L" else 4

        @lru_cache(None)
        def minimax(state):
            label, edges = self.expand(state)
            if label:
                return 0
            return min(
                (
                    cost(a) + max(minimax(s) for s in parts.values())
                    for a, parts in edges
                ),
                default=float("inf"),
            )

        @lru_cache(None)
        def refine(state, cap):
            # Slack is passed down every branch. Local lexicographic ties
            # alone would miss a cheaper mean below a non-binding branch.
            label, edges = self.expand(state)
            if label:
                return Tree(0, 0, label, {})
            size = len(state[0])
            best = None
            for action, parts in edges:
                c = cost(action)
                if any(
                    minimax(s) == float("inf")
                    or (cap is not None and c + minimax(s) > cap)
                    for s in parts.values()
                ):
                    continue
                children = {
                    v: refine(s, None if cap is None else cap - c)
                    for v, s in parts.items()
                }
                peak = c + max(t.peak for t in children.values())
                total = c * size + sum(t.total for t in children.values())
                if best is None or (total, peak) < (best.total, best.peak):
                    best = Tree(peak, total, action, children)
            assert best is not None
            return best

        cap = minimax(self.root) if objective == "worst" else None
        tree = refine(self.root, cap)
        if cap is not None:
            assert cap == tree.peak
        minimax.cache_clear()
        refine.cache_clear()
        return tree


def follow(k, tree, observe):
    """observe(action) is called only when the tree requests that observation."""
    trace = []
    while tree.children:
        value = observe(tree.action)
        trace.append((tree.action, value))
        tree = tree.children[value]
    return tree.action, trace


def simulate(k, tree, row):
    names = TESTS[k] + QUESTIONS[k]
    return follow(
        k,
        tree,
        lambda action: (
            row[len(TESTS[k]) :]
            if action == "W"
            else row[names.index(action.split(":")[1])]
        ),
    )
