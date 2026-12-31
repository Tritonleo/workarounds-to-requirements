"""Exhaustive finite minimax. State and resource sets are arbitrary-size bit masks."""

from functools import cache
from itertools import combinations
from math import inf


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask -= bit


def masks(n, k):
    for items in combinations(range(n), k):
        yield sum(1 << j for j in items)


def split(values):
    groups = {}
    for i, result in enumerate(values):
        groups[result] = groups.get(result, 0) | (1 << i)
    return tuple(groups.values())


def minimum(values):
    return min(values, key=lambda pair: pair[0], default=(inf, None))


def oracle(answers, actions, questions, prices):
    """answers[w]: mask of vetoed policies. actions[a]: (resource mask, outcomes by w).
    Query and action costs are separate. Same pool of actions must serve all branches
    after retention. A question can also be asked after a test.
    """
    groups = [split(x) for _, x in actions]
    initial = (1 << len(answers)) - 1
    assert all(len(x) == len(answers) for _, x in actions)
    assert all(p >= 0 for p in prices)

    # Resources private to one action cannot lower future costs. Once queried,
    # the same action cannot split the remaining worlds a second time.
    seen = shared = 0
    for mask, _ in actions:
        shared |= seen & mask
        seen |= mask

    @cache
    def price(resources):
        return sum(prices[i] for i in bits(resources))

    @cache
    def disagreement(worlds):
        rep = answers[(worlds & -worlds).bit_length() - 1]
        diff = 0
        for w in bits(worlds):
            diff |= answers[w] ^ rep
        return diff

    @cache
    def run(worlds, possible, pool, paid, q):
        if not possible & disagreement(worlds):
            return 0, ("done",)
        best = (inf, None)
        if q:
            for i, mask in enumerate(questions):
                left = possible & mask
                if left and left != possible:
                    a = run(worlds, left, pool, paid, q - 1)
                    b = run(worlds, possible ^ left, pool, paid, q - 1)
                    worst = max(a[0], b[0])
                    if worst < best[0]:
                        best = worst, ("ask", i, a[1], b[1])
        for j in bits(pool):
            cost = price(actions[j][0] & ~paid)
            if cost >= best[0]:
                continue
            parts = [(h, worlds & g) for h, g in enumerate(groups[j]) if worlds & g]
            if len(parts) <= 1:
                continue
            worst = 0
            children = {}
            for h, w in parts:
                b, t = run(w, possible, pool, (paid | actions[j][0]) & shared, q)
                children[h] = t
                worst = max(worst, b)
                if cost + worst >= best[0]:
                    break
            if cost + worst < best[0]:
                best = cost + worst, ("run", j, children)
        return best

    # A repeat has one outcome, hence cannot be useful. pool need not shrink.
    @cache
    def choose(possible, k, q):
        return minimum(
            (b, ("keep", p, t))
            for p in masks(len(actions), min(k, len(actions)))
            for b, t in [run(initial, possible, p, 0, q)]
            if b < inf
        )

    def check(plan, possible, k, q):
        """Replay the returned tree without calling the DP, using raw answers."""
        assert plan[0] == "keep"
        pool = plan[1]
        assert pool.bit_count() <= k
        worst = 0
        labels = {}
        for i in bits(possible):
            for w, answer in enumerate(answers):
                node = plan[2]
                path = []
                paid = asked = 0
                while node[0] != "done":
                    if node[0] == "ask":
                        asked += 1
                        h = int(not (questions[node[1]] >> i & 1))
                        node = node[2 + h]
                    else:
                        assert node[0] == "run"
                        j = node[1]
                        assert pool >> j & 1
                        paid |= actions[j][0]
                        h = next(idx for idx, g in enumerate(groups[j]) if g >> w & 1)
                        node = node[2][h]
                    path.append(h)
                assert asked <= q
                key = i, tuple(path)
                label = answer >> i & 1
                assert labels.setdefault(key, label) == label
                worst = max(worst, price(paid))
        return worst

    return choose, check


def early(choose, questions, reach):
    """reach[t] lists possible final policies. Early answers concern t."""

    @cache
    def plan(provisional, k, q0, q1):
        after = 0
        for t in bits(provisional):
            after |= reach[t]
        b, tree = choose(after, k, q1)
        best = (b, ("leaf", after, tree))
        if q0:
            for i, m in enumerate(questions):
                a = provisional & m
                if a and a != provisional:
                    x = plan(a, k, q0 - 1, q1)
                    y = plan(provisional ^ a, k, q0 - 1, q1)
                    if max(x[0], y[0]) < best[0]:
                        best = max(x[0], y[0]), ("split", i, x[1], y[1])
        return best

    return plan


def audit(tree, provisional, questions, reach, k, q0, q1, check):
    if tree[0] == "leaf":
        after = 0
        for t in bits(provisional):
            after |= reach[t]
        assert after == tree[1]
        return check(tree[2], after, k, q1)
    assert q0 > 0
    left = provisional & questions[tree[1]]
    assert 0 < left < provisional
    return max(
        audit(t, s, questions, reach, k, q0 - 1, q1, check)
        for t, s in zip(tree[2:], (left, provisional ^ left), strict=True)
    )
