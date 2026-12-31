"""Arbitrary product posets: exhaustive 1..3 factors, shared resources and late questions."""

import json
from itertools import combinations, product

from grid import OUT
from solver import bits, oracle


def orders(n):
    pairs = list(combinations(range(n), 2))
    for orientations in product(range(3), repeat=len(pairs)):
        down = [1 << i for i in range(n)]
        for (i, j), x in zip(pairs, orientations):
            if x == 1:
                down[i] |= 1 << j
            elif x == 2:
                down[j] |= 1 << i
        if all(not down[j] & ~down[i] for i in range(n) for j in bits(down[i])):
            yield tuple(down)


def height(A):
    def level(i):
        return 1 + max((level(j) for j in bits(A[i] ^ (1 << i))), default=0)

    return max(map(level, range(len(A))))


def all_states(A, B):
    b = len(B)
    lowers = [sum(col << (b * i) for i in bits(row)) for row in A for col in B]
    return [
        d for d in range(1 << len(lowers)) if all(not lowers[i] & ~d for i in bits(d))
    ]


def partition_cost(row_cost, prices, q):
    """Every row can be assigned one of 2**q labels. Take the best worst bin."""

    def fee(labels):
        bills = [0] * (1 << q)
        for label, resources in zip(labels, row_cost):
            bills[label] |= resources
        return max(sum(prices[j] for j in bits(bill)) for bill in bills)

    return min(fee(labels) for labels in product(range(1 << q), repeat=len(row_cost)))


def validate():
    factors = [a for n in [1, 2, 3] for a in orders(n)]
    counts = dict(
        orders=len(factors),
        products=0,
        inside=0,
        outside=0,
        comparisons=0,
        strict_outside=0,
    )
    assert len(factors) == 23
    for A, B in product(factors, repeat=2):
        n, c = len(A), len(B)
        counts["products"] += 1
        inside = height(A) <= 2 * c
        counts["inside" if inside else "outside"] += 1
        worlds = all_states(A, B)
        all_masks = set(worlds)
        # Directly look for a common state with a one-bit neighbour in every row.
        real = any(
            all(
                any(w ^ (1 << (i * c + j)) in all_masks for j in range(c))
                for i in range(n)
            )
            for w in worlds
        )
        if inside:
            assert real
        row = (1 << c) - 1
        queries = [sum(row << (c * i) for i in bits(m)) for m in range(1, 1 << (n - 1))]
        # All rows share bit 0. An additional setup is shared by consecutive pairs.
        resources = [1 | (2 << (i // 2)) | (8 << i) for i in range(n)]
        obs = [
            (r, [w >> (i * c) & row for w in worlds]) for i, r in enumerate(resources)
        ]
        prices = [5, 3, 2, 1, 2, 1]
        choose, check = oracle(worlds, obs, queries, prices)
        target = (1 << (n * c)) - 1
        assert choose(target, n - 1, 2)[1] is None
        for q in range(3):
            got, tree = choose(target, n, q)
            assert check(tree, target, n, q) == got
            price = partition_cost(resources, prices, q)
            if inside:
                assert price == got
                counts["comparisons"] += 1
            else:
                assert got <= price
                counts["strict_outside"] += int(got < price)
    return counts


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    result = validate()
    print(result)
    (OUT / "products.json").write_text(json.dumps(result, indent=2) + "\n")
