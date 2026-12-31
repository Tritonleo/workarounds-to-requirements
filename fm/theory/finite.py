"""Exhaustive checks of small finite models, independent of any subject implementation.
No external dependencies. All counts are model configurations, not software cases.
"""

import json
from functools import cache
from itertools import combinations, product
from pathlib import Path


def sub(x):
    y = x
    while True:
        yield y
        if not y:
            return
        y = (y - 1) & x


def bits(x):
    while x:
        yield x & -x
        x &= x - 1


def posets(n):
    pairs = list(combinations(range(n), 2))
    for order in product((-1, 0, 1), repeat=len(pairs)):
        lo = [1 << i for i in range(n)]
        for (x, y), d in zip(pairs, order):
            if d == 1:
                lo[y] |= 1 << x
            if d == -1:
                lo[x] |= 1 << y
        if all(
            lo[x] & ~lo[y] == 0 for x in range(n) for y in range(n) if lo[y] >> x & 1
        ):
            yield lo


def check_posets():
    by_n = []
    count = 0
    for n in range(1, 5):
        full = (1 << n) - 1
        orders = 0
        for down in posets(n):
            orders += 1
            ideals = [
                d
                for d in sub(full)
                if all(not down[i] & ~d for i in range(n) if d >> i & 1)
            ]
            for p in sub(full):
                m = sum(1 << i for i in range(n) if p & down[i] == 1 << i)
                for k in sub(full):
                    rows = {(d & k, bool(d & p)) for d in ideals}
                    decodable = len(rows) == len({s for s, _ in rows})
                    direct = all(bool(d & k & p) == bool(d & p) for d in ideals)
                    assert decodable == direct == (k & m == m), (n, down, p, k)
                    count += 1
        by_n.append(orders)
    assert by_n == [1, 3, 19, 219]
    return {"labelled_posets": by_n, "checks_order_policy_mask": count}


def check_cuts(n):
    # An implementation is a bit pattern on n tests. A future protection set is P.
    full = (1 << n) - 1
    cases = 0
    for bset in range(1, 1 << (full + 1)):
        models = [x for x in range(full + 1) if bset >> x & 1]
        for p in sub(full):
            cuts = [
                d ^ e for d, e in combinations(models, 2) if bool(d & p) != bool(e & p)
            ]
            for k in sub(full):
                yes = {d & k for d in models if d & p}
                no = {d & k for d in models if not d & p}
                assert yes.isdisjoint(no) == all(bool(k & c) for c in cuts)
                cases += 1
    return cases


def partition(x):
    # All nontrivial yes/no user questions on remaining possible policies.
    for a in sub(x):
        if a and a < x and a & (x & -x):
            yield a, x ^ a


def chains(ns):
    n = sum(ns)
    full = (1 << n) - 1
    blocks = []
    off = 0
    for r in ns:
        blocks.append(((1 << r) - 1) << off)
        off += r
    # Each possible concrete implementation is encoded by its observed failure set.
    worlds = tuple(
        sorted(
            sum(((1 << v) - 1) << sum(ns[:i]) for i, v in enumerate(values))
            for values in product(*(range(v + 1) for v in ns))
        )
    )
    # Policy j protects the suffix starting at point j in its own chain.
    ps = [(b & -x) for b in blocks for x in bits(b)]
    truth = {w: sum(1 << j for j, p in enumerate(ps) if w & p) for w in worlds}

    @cache
    def can_run(ws, hs, k, q, b):
        # Every still possible policy must be answerable at the leaf.
        if len({truth[w] & hs for w in ws}) == 1:
            return True
        if not b or not k:
            return False
        if q and any(
            can_run(ws, A, k, q - 1, b) and can_run(ws, B, k, q - 1, b)
            for A, B in partition(hs)
        ):
            return True
        for x in bits(k):
            yes = tuple(w for w in ws if w & x)
            if not yes or len(yes) == len(ws):
                continue
            no = tuple(w for w in ws if not w & x)
            if can_run(yes, hs, k ^ x, q, b - 1) and can_run(no, hs, k ^ x, q, b - 1):
                return True
        return False

    @cache
    def budget(hs, pre, k, q, b):
        if pre and any(
            budget(A, pre - 1, k, q, b) and budget(B, pre - 1, k, q, b)
            for A, B in partition(hs)
        ):
            return True
        return any(
            can_run(worlds, hs, testset, q, b)
            for testset in sub(full)
            if testset.bit_count() <= k
        )

    @cache
    def formula(hs, pre, k, q, b):
        if pre and any(
            formula(A, pre - 1, k, q, b) and formula(B, pre - 1, k, q, b)
            for A, B in partition(hs)
        ):
            return True
        if hs.bit_count() > k:
            return False
        if len(ns) == 1:
            return hs.bit_count() <= (1 << q) * ((1 << b) - 1)
        assert q == 0
        return sum((hs & c).bit_count().bit_length() for c in blocks) <= b

    counter = 0
    for pre, q, k, b in product(
        range(3), range(3 if len(ns) == 1 else 1), range(n + 1), range(4)
    ):
        expected = formula(full, pre, k, q, b)
        got = budget(full, pre, k, q, b)
        assert got == expected, (ns, pre, q, k, b, expected, got)
        if len(ns) == 1:
            assert got == (n <= min((1 << pre) * k, (1 << (pre + q)) * ((1 << b) - 1)))
        counter += 1
    if ns == (2, 4):
        assert not budget(full, 1, 3, 0, 2) and budget(full, 1, 3, 0, 3)
    return counter


def check_policies():
    cases = families = separations = 0
    for n in range(1, 4):
        full = (1 << n) - 1
        for down in posets(n):
            ideals = [
                d
                for d in sub(full)
                if all(not down[i] & ~d for i in range(n) if d >> i & 1)
            ]

            def minima(a):
                return sum(1 << i for i in range(n) if a & down[i] == 1 << i)

            for family in range(1, 1 << (full + 1)):
                policies = [p for p in sub(full) if family >> p & 1]
                cones = {sum(1 << i for i in range(n) if p & down[i]) for p in policies}
                first = 0
                terminal = 0
                late = 0
                for a in cones:
                    first |= a
                    late |= minima(a)
                    if not any(t != a and t & a == t for t in cones):
                        terminal |= minima(a)
                robust = minima(first) | terminal
                assert robust & ~late == 0
                separations += int(robust != late)
                families += 1
                vectors = {d: tuple(bool(d & p) for p in policies) for d in ideals}
                three = {d: (any(v), all(v)) for d, v in vectors.items()}
                for k in sub(full):
                    for answers, needed in [(vectors, late), (three, robust)]:
                        outputs = {(d & k, answers[d]) for d in ideals}
                        exact = len(outputs) == len({d & k for d in ideals})
                        assert exact == (needed & k == needed), (
                            n,
                            down,
                            policies,
                            k,
                            needed,
                        )
                    cases += 1
    return dict(
        order_families=families, mask_checks=cases, different_minima=separations
    )


if __name__ == "__main__":
    ans = check_posets()
    ans["policies"] = check_policies()
    ans["distinguishability_checks"] = sum(check_cuts(n) for n in range(1, 4))
    ans["one_chain_games"] = sum(chains((n,)) for n in range(1, 7))
    ans["two_chain_games"] = sum(
        chains((n, m)) for n in range(1, 5) for m in range(n, 6) if m + n <= 6
    )
    ans["counts_2_4"] = {"pre": 1, "k": 3, "b2": False, "b3": True}
    print(ans)
    Path(__file__).with_name("finite.json").write_text(json.dumps(ans, indent=2) + "\n")
