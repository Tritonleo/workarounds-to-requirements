"""Compare a geometry proof with a solver given only outcomes, answers and prices."""

import csv
import json
from functools import cache
from itertools import combinations_with_replacement, product
from math import inf
from pathlib import Path

from solver import audit, early, oracle

OUT = Path(__file__).resolve().parent / "results"


def ideals(r, c):
    return [tuple(reversed(v)) for v in combinations_with_replacement(range(c + 1), r)]


def masks_grid(states, c):
    return [sum(((1 << h) - 1) << (c * i) for i, h in enumerate(w)) for w in states]


def cuts(r, c):
    row = [(1 << (c * i)) - 1 for i in range(1, r)]
    col = [sum(((1 << j) - 1) << (c * i) for i in range(r)) for j in range(1, c)]
    return row, col


def balls(r, c, dx, dy):
    pts = list(product(range(r), range(c)))
    return [
        sum(
            1 << p
            for p, (a, b) in enumerate(pts)
            if abs(i - a) <= dx and abs(j - b) <= dy
        )
        for i, j in pts
    ]


def actions(states, c, kind):
    r = len(states[0])
    rows = [tuple(w[i] for w in states) for i in range(r)]
    cols = [tuple(sum(h > j for h in w) for w in states) for j in range(c)]
    if kind == "row":
        return [(1 << i, t) for i, t in enumerate(rows)], [1] * r
    if kind == "both":
        return [(1 << i, t) for i, t in enumerate(rows + cols)], [1] * (r + c)
    if kind == "setup":
        # Global setup 5, row families {0,1},{2,3},... cost 3 each, incremental cost 1.
        families = (r + 1) // 2
        return [
            (1 | (2 << (i // 2)) | (2 << (families + i)), t) for i, t in enumerate(rows)
        ], [5] + [3] * families + [1] * r
    if kind == "flat":
        return [(1 << i, t) for i, t in enumerate(rows)], [9] * r
    raise ValueError(kind)


def measured():
    rows = list(csv.DictReader((OUT / "shapes.csv").open()))
    for r in rows:
        assert r["eslint8"] == r["pixel6"] == r["pixel72_off"] == "0000"
        assert r["eslint9"] == r["pixel7"] == r["pixel72"] == r["shape"]
    states = [tuple(map(int, row["eslint9"])) for row in rows]
    assert sorted(states) == sorted(ideals(4, 4))
    return states


def experiment():
    states = measured()
    full = (1 << 16) - 1
    rows, cols = cuts(4, 4)
    plans = {}
    with (OUT / "policies.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["actions", "dx", "dy", "q0", "q1", "k", "worst"])
        for kind in ["row", "both", "setup", "flat"]:
            acts, prices = actions(states, 4, kind)
            questions = rows + cols if kind == "both" else rows
            choose, verify = oracle(masks_grid(states, 4), acts, questions, prices)
            for d in [0, 1, 2]:
                reach = balls(4, 4, d, d)
                plan = early(choose, questions, reach)
                for q0, q1, k in product(range(2), range(2), range(1, 5)):
                    b, t = plan(full, k, q0, q1)
                    if b < inf:
                        assert b == audit(t, full, questions, reach, k, q0, q1, verify)
                    writer.writerow([kind, d, d, q0, q1, k, b])
                    if k == 4 and kind in ("row", "setup") and b < inf:
                        plans[f"{kind}/{d}/{q0}/{q1}"] = [b, t]
    (OUT / "trees.json").write_text(json.dumps(plans, separators=(",", ":")) + "\n")


def predicted(r, c, k, q0, q1, dx, dy):
    # Rectangles. Both row and column observations cost 1; retention counts actions.
    @cache
    def cost(i, z, j, w, q):
        a = min(r, z + dx) - max(0, i - dx)
        b = min(c, w + dy) - max(0, j - dy)
        volume = min(a, b)
        best = (volume + (1 << q1) - 1) // (1 << q1) if volume <= k else inf
        if q:
            for u in range(i + 1, z):
                best = min(best, max(cost(i, u, j, w, q - 1), cost(u, z, j, w, q - 1)))
            for v in range(j + 1, w):
                best = min(best, max(cost(i, z, j, v, q - 1), cost(i, z, v, w, q - 1)))
        return best

    return cost(0, r, 0, c, q0)


def validate():
    tests = {"both": 0, "row": 0, "thin": 0, "thin_strict": 0}
    # Brute force on indecomposable and thin cases as well as squares.
    for r, c in product(range(1, 5), range(1, 5)):
        states = ideals(r, c)
        labels = masks_grid(states, c)
        row, col = cuts(r, c)
        full = (1 << (r * c)) - 1
        for kind in ("both", "row"):
            questions = row + col if kind == "both" else row
            acts, prices = actions(states, c, kind)
            choose, _ = oracle(labels, acts, questions, prices)
            for dx, dy in product(
                range(min(r, 2)), range(min(c, 2) if kind == "both" else 1)
            ):
                reach = balls(r, c, dx, dy)
                plan = early(choose, questions, reach)
                for k, q0, q1 in product(
                    range(0, (min(r, c) if kind == "both" else r) + 1),
                    range(3),
                    range(2),
                ):
                    got, _ = plan(full, k, q0, q1)
                    if kind == "both":
                        want = predicted(r, c, k, q0, q1, dx, dy)
                    else:
                        a = next(
                            u
                            for u in range(r + 1)
                            if r <= u + ((1 << q0) - 1) * max(u - 2 * dx, 0)
                        )
                        want = (a + (1 << q1) - 1) // (1 << q1) if a <= k else inf
                        if r > 2 * c:
                            tests["thin"] += 1
                            tests["thin_strict"] += int(got < want)
                            assert got <= want
                            continue
                    assert got == want, (kind, r, c, k, q0, q1, dx, dy, got, want)
                    tests[kind] += 1
    return tests


def point_frontiers():
    # Paid per cell + a row start cost on first use; no post-questions.
    results = []
    for r, c in product(range(1, 5), repeat=2):
        states = ideals(r, c)
        labels = masks_grid(states, c)
        for setup in [0, 3]:
            opts = [
                ((1 << (j // c)) | (1 << (r + j)), [v >> j & 1 for v in labels])
                for j in range(r * c)
            ]
            choose, _ = oracle(labels, opts, [], [setup] * r + [1] * (r * c))
            b, _ = choose((1 << (r * c)) - 1, r * c, 0)
            low = setup * min(r, 2 * c) + min(2 * r, 2 * c, r + c - 1)
            high = setup * r + r + c - 1
            assert low <= b <= high
            results.append((r, c, setup, low, b, high))
    with (OUT / "frontier.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["rows", "columns", "row_start", "lower", "observed", "upper"])
        w.writerows(results)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    experiment()
    print("policy trees replayed", flush=True)
    counts = validate()
    print(counts, flush=True)
    (OUT / "counts.json").write_text(json.dumps(counts, indent=2) + "\n")
    point_frontiers()
