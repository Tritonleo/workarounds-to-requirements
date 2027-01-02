"""Cross-check reported aggregates against archived and derived tables."""

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def rows(key):
    with (ROOT / (key + ".csv")).open() as f:
        return list(csv.DictReader(f))


def total(items, col):
    return sum(int(x[col]) for x in items)


def check():
    original = rows("shared-cost/results/small")
    grid = rows("paper/evidence/grid")
    assert len(grid) == len(original) == 44
    for a, b in zip(original, grid, strict=True):
        assert all(a[k] == b[k] for k in ("m", "blocks", "pred"))
        assert a["budgets"] == b["n"]
    assert [
        total(original, k)
        for k in (
            "tables",
            "infeasible",
            "positive",
            "zeros_failed_old",
            "over2_old",
            "over2_old_prefix",
            "exact_revised",
            "forced",
            "tier_stronger",
        )
    ] == [10880, 7840, 18844, 850, 5532, 5444, 20093, 16406, 104]
    assert [
        total(grid, k)
        for k in (
            "n",
            "ordered_exact",
            "prefix_better",
            "equal",
            "prefix_worse",
            "ordered_over_2x",
            "ordered_over_2x_positive",
            "cold_exact",
            "locked_exact",
            "floor_tight",
            "combined_tight",
            "trace_stronger",
        )
    ] == [22112, 21884, 228, 19865, 2019, 84, 12, 13527, 13623, 12842, 19124, 6762]
    assert total(rows("slack/results/small"), "count") == 65812
    for file in ["slack/results/gate", "shared-cost/results/groups"]:
        assert total(rows(file), "rules") == 540
    assert len(rows("slack/results/schedules")) == 106
    assert len(rows("slack/results/threshold")) == 36
    assert len(rows("paper/evidence/gap")) == 64
    for price, count in [("unit", 0), ("early_ns", 5)]:
        data = [x for x in rows("slack/results/frontier") if x["price"] == price]
        assert len(data) == 7
        assert sum(x["minimum"] != x["r_for_exact"] for x in data) == count
    compare = rows("paper/evidence/orders")
    assert len(compare) == 420
    for c, n in [("ordered_skip", 51), ("ordered_no_skip", 51), ("questions_last", 0)]:
        assert sum(x[c] == x["exact"] for x in compare) == n
    cold = [x for x in compare if int(x["cold"])]
    assert len(cold) == 21
    assert all(
        x["order"] == "DFSRM" and x["ordered_no_skip"] == x["exact"] for x in cold
    )
    pricing = rows("shared-cost/results/policies")
    assert len(pricing) == 21
    assert all(x["safe"] == x["exact"] and x["locked"] == x["old"] for x in pricing)
    trace = rows("paper/evidence/trace")
    real = [x for x in trace if x["case"].endswith(("-routes", "-layered", "-bundle"))]
    assert len(real) == 21 and all(x["exact"] == x["lower"] for x in real)
    projects = {x["project"] for x in cold}
    for project in projects:
        pairs = Counter(
            (x["r_min"], x["r_opt"])
            for x in rows("paper/evidence/support")
            if x["project"] == project
        )
        assert pairs == {("0", "1"): 13, ("0", "2"): 8, ("1", "1"): 9}
    scenarios = rows("shared-cost/results/sensitivity")
    assert len(scenarios) == 90 and all(
        int(x["r_min"]) == 1 and int(x["r_opt"]) == 1 + (x["scope"] != "routes")
        for x in scenarios
    )
    paired = rows("shared-cost/results/paired")
    assert len(paired) == 36
    assert sum(int(x["old_us"]) > int(x["safe_us"]) for x in paired) == 32
    assert (total(paired, "old_us"), total(paired, "safe_us")) == (59074697, 34349470)
    assert all(x["old_path"].count("Q") == x["safe_path"].count("Q") for x in paired)
    print("Reported aggregates agree with the evidence tables")


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    check()
