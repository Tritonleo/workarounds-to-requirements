"""Check necessary price constraints and replay the disputed versions."""

from collections import defaultdict
from itertools import combinations
from statistics import median

from bench import SETS
from harvest import write


def shape(data, out):
    table = []
    for pr in sorted({x["pr"] for x in data}):
        for rev in ["base", "head"]:
            med = {
                g: median(
                    float(x["seconds"])
                    for x in data
                    if (x["pr"], x["revision"], x["group"]) == (pr, rev, g)
                )
                for g in SETS
            }
            med[""] = 0

            def t(s):
                return med["".join(sorted(s))]

            for a, b in combinations(SETS, 2):
                x, y = set(a), set(b)
                if x < y and t(x) > t(y):
                    table.append([pr, rev, "monotonicity", a, b, round(t(x) - t(y), 6)])
                if not x < y and not y < x:
                    gap = t(x | y) + t(x & y) - t(x) - t(y)
                    if gap > 1e-6:
                        table.append([pr, rev, "submodularity", a, b, round(gap, 6)])
    write(out / "violations.csv", "pr revision property left right gap_s", table)


def joint(data, out):
    assert len(data) == 54
    buckets = defaultdict(list)
    for row in data:
        assert row["skipped"] == "0"
        buckets[row["numpy"], row["revision"], row["group"]].append(
            float(row["seconds"])
        )
    assert all(len(x) == 3 for x in buckets.values())
    results = []
    for v in ["2.0.0", "2.0.2", "2.1.0"]:

        def t(rev, g):
            return median(buckets[v, rev, g])

        flat = t("base", "A") + t("base", "BC")

        # Estimate one common preparation price from the OTHER two versions.
        def discount(ver):
            a, b, c = [median(buckets[ver, "base", g]) for g in ("A", "BC", "ABC")]
            return a + b - c

        other = [discount(y) for y in ["2.0.0", "2.0.2", "2.1.0"] if y != v]
        prep = max(0, min(median(other), t("base", "A"), t("base", "BC")))
        results.append(
            [
                v,
                int(v == "2.1.0"),
                1,
                *[
                    round(x, 6)
                    for x in [
                        flat,
                        prep,
                        flat - prep,
                        t("base", "ABC"),
                        t("head", "A") + t("head", "BC"),
                        t("head", "ABC"),
                    ]
                ],
            ]
        )
    write(
        out / "joint.csv",
        "numpy proposal final flat discount shared carry head_separate head_joint",
        results,
    )
    print(
        "Astropy slice, column sums",
        [round(sum(r[i] for r in results), 3) for i in range(3, 9)],
    )
