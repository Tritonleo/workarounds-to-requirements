"""Boundary checks against independent fixed-budget search, and price sensitivity."""

import csv
from collections import Counter
from functools import cache
from itertools import product
from statistics import median

from cases import CASES, SCOPES, load_builds, make
from game import ROOT, Model, charges, save


def depth(labels):
    @cache
    def d(s):
        if len(set(s)) == 1:
            return 0
        return 1 + min(
            max(
                d(tuple(y for i, y in enumerate(s) if (i >> j) & 1 == b))
                for b in (0, 1)
            )
            for j in range(len(s).bit_length() - 1)
        )

    return d(labels)


def validate_group():
    # R(f) comes from a separate one-test instance without the shared graph.
    totals = Counter()
    for m in [1, 2, 3]:
        for rule in product((0, 1), repeat=1 << m):
            if len(set(rule)) == 1:
                continue
            d = depth(rule)
            only = Model(rule, (0, 1))
            r = next(j for j in range(m + 1) if only.solve(j))
            for style, edges in [("fork", (0, 1, 1)), ("chain", (0, 1, 2))]:
                g = Model(
                    tuple(7 if a else 1 for a in rule),
                    charges((1, 10, 12), (1, 3, 7, 4)),
                    edges,
                )
                line = g.curve()
                L = g.exact_unlimited()
                U = g.cost[-1] - g.cost[1]
                assert [p and p.peak for p in line] == [
                    None if j < r else U if j < d else L for j in range(m + 1)
                ]
                totals[m, style, r, d, L, U] += 1
    save(
        "groups",
        [
            {
                "m": m,
                "shape": s,
                "minimum": r,
                "depth": d,
                "last": l,
                "middle": u,
                "rules": n,
            }
            for (m, s, r, d, l, u), n in sorted(totals.items())
        ],
    )
    print("Verified", sum(totals.values()), "price curves")


def observed():
    logs = load_builds()
    rows = []
    for case in CASES:
        project = case["project"]
        for stage in ["base", "new"]:
            for rep, (fees, _) in enumerate(logs[project, stage][0], 1):
                for scope in SCOPES:
                    g = make(fees, scope)
                    ps = g.curve()
                    L = g.exact_unlimited()
                    assert ps[-1].peak == L
                    rows.append(
                        {
                            "project": project,
                            "stage": stage,
                            "rep": rep,
                            "scope": scope,
                            "r_min": next(j for j, p in enumerate(ps) if p),
                            "r_2x": next(
                                j for j, p in enumerate(ps) if p and p.peak <= 2 * L
                            ),
                            "r_opt": next(
                                j for j, p in enumerate(ps) if p and p.peak == L
                            ),
                            "at_one": ps[1].peak,
                            "free": L,
                        }
                    )
    save("sensitivity", rows)
    print("Checked", len(rows), "price settings")


def online_summary():
    with (ROOT / "results" / "paired.csv").open() as stream:
        data = list(csv.DictReader(stream))
    rows = []
    for project in ("all", *(t["project"] for t in CASES)):
        for b in ("all", "0", "1", "2", "3"):
            d = [
                row
                for row in data
                if project in ("all", row["project"]) and b in ("all", row["b"])
            ]
            old = [int(row["old_us"]) for row in d]
            new = [int(row["safe_us"]) for row in d]
            rows.append(
                {
                    "project": project,
                    "b": b,
                    "pairs": len(d),
                    "wins": sum(a > c for a, c in zip(old, new, strict=True)),
                    "old_median": median(old),
                    "safe_median": median(new),
                    "old_total": sum(old),
                    "safe_total": sum(new),
                    "reduction_pct": round(100 * (1 - sum(new) / sum(old)), 2),
                }
            )
    save("paired_summary", rows)


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    online_summary()
    observed()
    validate_group()
