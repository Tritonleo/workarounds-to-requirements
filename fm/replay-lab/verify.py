"""Enumerate every compatible world, audit paths, and exactly reproduce the tables."""

import csv
import json
import sys
from collections import Counter, defaultdict
from io import StringIO
from statistics import median

from oracle import checklist, observed
from policy import MODES, OBJECTIVES, Problem, simulate
from sources import HISTORY, ROOT, STAGES
from spec import QUESTIONS, TESTS, verdict

FEES = (0, 1, 2, 4, 8, 20)  # quarter-test ticks
LATE = (4, 8, 16, 64)


def independent(k, row):
    # A second encoding by Boolean implication, not the target-vector builder.
    x, q = row[: len(TESTS[k])], row[len(TESTS[k]) :]
    if k == "1663":
        return bool(x[0] and x[1] == x[2] == 2 - q[0])
    if k == "1457":
        return all(x[:3]) and (all(q) or bool(x[3]))
    if not all(x[:2]):
        return False
    if k == "1040":
        return bool((not q[0] or x[2]) and x[4 - q[1]])
    if k == "1173":
        return all(not b or t for b, t in zip(q, x[2:], strict=True))
    return not q[0] or all(x[2:])


def check_tree(p, tree, fee, late):
    k = p.k
    costs = []
    labels = defaultdict(set)
    for row in p.rows:
        assert independent(k, row) == verdict(k, row)
        labels[row[: p.n]].add(independent(k, row))
    for row in p.rows:
        y, trace = simulate(k, tree, row)
        expected = "accept" if independent(k, row) else "reject"
        if p.deadline == "now" and p.mode == "only" and len(labels[row[: p.n]]) > 1:
            expected = "unknown"
        assert y == expected
        waited, tested, asked = False, set(), set()
        cost = 0
        for a, v in trace:
            if a == "W":
                assert p.deadline == "defer" and not waited
                waited = True
                continue
            act, name = a.split(":")
            if act == "Q":
                assert name in QUESTIONS[k] and name not in asked
                assert (
                    not waited and p.mode != "only" and (not tested or p.mode == "mix")
                )
                asked.add(name)
                cost += fee
            else:
                assert act == ("L" if waited else "T")
                assert name in TESTS[k] and name not in tested
                tested.add(name)
                cost += late if waited else 4
        if p.mode == "all":
            assert len(asked) == len(QUESTIONS[k])
        costs.append(cost)
    assert max(costs) == tree.peak and sum(costs) == tree.total
    return len(costs)


def trace_stats(k, tree, row, fee, late, ns):
    y, trace = simulate(k, tree, row)
    c = Counter(a[0] for a, _ in trace)
    ticks = c["T"] * 4 + fee * c["Q"] + late * c["L"]
    warm = sum(median(ns[a.split(":")[1]]) for a, _ in trace if a[0] in "TL")
    path = " ".join(
        a + "=" + ("".join(map(str, v)) if a == "W" else str(v)) for a, v in trace
    )
    return {
        "result": y,
        "cost": ticks / 4,
        "tests": c["T"],
        "asks": c["Q"],
        "wait": c["W"],
        "late_tests": c["L"],
        "warm_ns": warm,
        "path": path,
    }


def read(name):
    return json.loads((ROOT / f"data/{name}.json").read_text())


def write(name, data, record):
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(data[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    path = ROOT / "results" / (name + ".csv")
    if record:
        path.write_text(buf.getvalue())
    elif path.read_text() != buf.getvalue():
        raise ValueError(f"replay mismatch in {name}")


def audit():
    answers, raw, ns = read("answers"), read("raw"), read("times")["ns"]
    labels = []
    for k in TESTS:
        h = HISTORY[k]
        assert (
            h["committed"] <= h["reviewed"] < h["records"][-1]["created"] <= h["merged"]
        )
        for stage in STAGES:
            obs = raw[k][stage]
            assert h[stage] == obs["sha"] and set(obs["raw"]) == set(TESTS[k])
            assert all(
                len(ns[k][stage][t]) == 9 and min(ns[k][stage][t]) > 0 for t in TESTS[k]
            )
            row = observed(k, obs["raw"], answers[k])
            assert verdict(k, row) == checklist(k, obs["raw"])
            labels.append(
                {
                    "case": k,
                    "stage": stage,
                    "sha": h[stage],
                    "tests": " ".join(TESTS[k]),
                    "values": "".join(map(str, row[: len(TESTS[k])])),
                    "answers": "".join(map(str, answers[k])),
                    "result": "accept" if checklist(k, obs["raw"]) else "reject",
                }
            )
    extra = raw["1105"]["final"]["extra"]
    assert extra["roundtrip_space"] == [["a b.py", 3]]
    assert extra["roundtrip_tab"] != [["a\tb.py", 3]]
    return answers, raw, ns, labels


def experiment(record):
    if not __debug__:
        raise ValueError("Run without -O")
    answers, raw, ns, labels = audit()
    cases, grid, robustness = [], [], []
    tally = Counter()
    for deadline in ("defer", "now"):
        for mode in MODES:
            for k in TESTS:
                p = Problem(k, mode, deadline)
                for objective in OBJECTIVES:
                    for late in LATE if deadline == "defer" else (16,):
                        for fee in FEES:
                            tree = p.solve(fee, late, objective)
                            tally["trees"] += 1
                            tally["paths"] += check_tree(p, tree, fee, late)
                            main = fee == 4 and late == 16
                            for stage in STAGES if main else ("early",):
                                r = raw[k][stage]["raw"]
                                row = observed(k, r, answers[k])
                                stats = trace_stats(
                                    k, tree, row, fee, late, ns[k][stage]
                                )
                                gold = "accept" if checklist(k, r) else "reject"
                                assert stats["result"] in (gold, "unknown")
                                short = {
                                    "deadline": deadline,
                                    "objective": objective,
                                    "mode": mode,
                                    "ask_price": fee / 4,
                                    "late_price": late / 4,
                                }
                                detailed = dict(
                                    **short,
                                    case=k,
                                    stage=stage,
                                    gold=gold,
                                    **stats,
                                    peak=tree.peak / 4,
                                    model_mean=round(tree.total / 4 / len(p.rows), 6),
                                )
                                if main or (
                                    deadline == "now"
                                    and objective == "worst"
                                    and fee == 20
                                ):
                                    cases.append(detailed)
                                if stage == "early":
                                    grid.append(detailed)
                for variant in (
                    "reverse_test_ties",
                    "allow_tab_expansion",
                    "allow_tab_expansion_high",
                ):
                    stress_fee = 20 if variant.endswith("high") else 4
                    candidate = Problem(
                        k, mode, deadline, reverse=variant.startswith("reverse")
                    )
                    tree = candidate.solve(stress_fee)
                    tally["stress_trees"] += 1
                    tally["stress_paths"] += check_tree(candidate, tree, stress_fee, 16)
                    for stage in ("early", "final"):
                        row = observed(
                            k,
                            raw[k][stage]["raw"],
                            answers[k],
                            narrow=variant.startswith("allow"),
                        )
                        stats = trace_stats(k, tree, row, stress_fee, 16, ns[k][stage])
                        robustness.append(
                            dict(
                                variant=variant,
                                ask_price=stress_fee / 4,
                                deadline=deadline,
                                mode=mode,
                                case=k,
                                stage=stage,
                                **stats,
                            )
                        )
                    candidate.expand.cache_clear()
                p.expand.cache_clear()
    # Aggregate by price without counting controls as new histories.
    groups = defaultdict(list)
    keys = list(short)
    for d in grid:
        groups[tuple(d[x] for x in keys)].append(d)
    summary = []
    for key, entries in sorted(groups.items()):
        assert len(entries) == len(TESTS)
        out = dict(zip(keys, key, strict=True))
        out["resolved"] = sum(e["result"] != "unknown" for e in entries)
        for field in (
            "cost",
            "tests",
            "asks",
            "wait",
            "late_tests",
            "warm_ns",
            "peak",
            "model_mean",
        ):
            out[field] = round(sum(e[field] for e in entries), 5)
        summary.append(out)
    write("contracts", labels, record)
    write("paths", cases, record)
    write("prices", summary, record)
    write("stress", robustness, record)
    print(
        len(labels),
        "snapshots,",
        sum(len(t) for t in TESTS.values()) * len(STAGES),
        "probe records",
    )
    print(
        sum(len(Problem(k, "mix", "now").rows) for k in TESTS),
        "distinct worlds across PRs",
    )
    print(dict(tally), "all checks passed")


if __name__ == "__main__":
    experiment("--record" in sys.argv)
