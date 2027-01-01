"""Exact pointwise certificates and a common-tree budget DP, using the frozen FM7 model."""

import csv
import json
import sys
from functools import cache
from io import StringIO
from itertools import product
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
LAB = ROOT.parent / "replay-lab"
sys.path.insert(0, str(LAB))
from bounds import min_certificate
from oracle import checklist, observed
from spec import QUESTIONS, TESTS, required, verdict, worlds


def subsets(n):
    return [tuple(i for i in range(n) if mask >> i & 1) for mask in range(1 << n)]


def certificate(k, w, rows, fees):
    n = len(fees)
    b = w[n:]
    y = verdict(k, w)
    labels = [z for z in rows if verdict(k, z) != y]
    bitdiff = [
        sum(1 << i for i, (u, v) in enumerate(zip(w, z, strict=True)) if u != v)
        for z in labels
    ]
    policies = list(product((0, 1), repeat=len(b)))
    pairs = []
    for questions in subsets(len(b)):
        qs = sum(1 << (i + n) for i in questions)
        left = [
            required(k, c) for c in policies if all(c[i] == b[i] for i in questions)
        ]
        for tests in subsets(n):
            mask = qs + sum(1 << i for i in tests)
            valid = all(mask & d for d in bitdiff)
            # Independent gate characterization in Scope.lean.
            if y:
                scoped = all(
                    all(
                        v is None or (i in tests and w[i] == v)
                        for i, v in enumerate(req)
                    )
                    for req in left
                )
            else:
                scoped = all(
                    any(req[i] is not None and req[i] != w[i] for i in tests)
                    for req in left
                )
            assert valid == scoped
            if valid:
                pairs.append(
                    (len(questions), sum(fees[i] for i in tests), questions, tests)
                )
    q, t, ask, probe = min(pairs)
    assert q == min_certificate(k, w, False)
    floor = min(cost for _, cost, _, _ in pairs)
    curve = tuple(
        min(cost for a, cost, _, _ in pairs if a <= limit)
        for limit in range(q, len(b) + 1)
    )
    assert t == curve[0] and floor == curve[-1]
    return q, floor, curve, ask, probe


def common(rows, labels, fees, caps, targets):
    """Least worst excess above targets, given per-world question caps.
    Return None if there is no common tree. Save a witness for path checks."""
    n = len(fees)
    m = len(rows[0])

    @cache
    def dp(ids, seen):
        spent = sum(fees[i] for i in range(n) if seen >> i & 1)
        asked = (seen >> n).bit_count()
        if any(asked > caps[i] for i in ids):
            return None
        if len({labels[i] for i in ids}) == 1:
            return max(spent - targets[i] for i in ids), -1, {}
        best = None
        for j in range(m):
            if seen >> j & 1:
                continue
            parts = {}
            for i in ids:
                parts.setdefault(rows[i][j], []).append(i)
            if len(parts) == 1:
                continue
            children = {
                v: dp(tuple(group), seen | (1 << j)) for v, group in parts.items()
            }
            if any(z is None for z in children.values()):
                continue
            worst = max(z[0] for z in children.values())
            if best is None or worst < best[0]:
                best = worst, j, children
        return best

    tree = dp(tuple(range(len(rows))), 0)
    dp.cache_clear()
    if tree is None:
        return None
    paths = {}
    excess = []
    for i, w in enumerate(rows):
        node = tree
        path = []
        while node[1] != -1:
            j = node[1]
            assert j not in path
            path.append(j)
            node = node[2][w[j]]
        assert sum(j >= n for j in path) <= caps[i]
        cost = sum(fees[j] for j in path if j < n)
        excess.append(cost - targets[i])
        key = tuple((j, w[j]) for j in path)
        assert paths.setdefault(key, labels[i]) == labels[i]
    assert max(excess) == tree[0]
    return tree[0]


def local_bad(rows, labels, n, caps):
    """Independent feasibility check on question trees after complete test observation."""

    def works(ids, q):
        if len({labels[i] for i in ids}) == 1:
            return True
        if any(q >= caps[i] for i in ids):
            return False
        for j in range(n, len(rows[0])):
            left = [i for i in ids if rows[i][j] == 0]
            right = [i for i in ids if rows[i][j] == 1]
            if left and right and works(left, q + 1) and works(right, q + 1):
                return True
        return False

    groups = {}
    for i, w in enumerate(rows):
        groups.setdefault(w[:n], []).append(i)
    return [x for x, ids in groups.items() if not works(ids, 0)]


def table(name, seq):
    buf = StringIO()
    wr = csv.DictWriter(buf, fieldnames=list(seq[0]), lineterminator="\n")
    wr.writeheader()
    wr.writerows(seq)
    p = ROOT / "results" / (name + ".csv")
    if "--record" in sys.argv:
        p.write_text(buf.getvalue())
    elif p.read_text() != buf.getvalue():
        raise ValueError(name)


def read(name):
    return json.loads((LAB / "data" / (name + ".json")).read_text())


def bits(seq):
    return "".join(map(str, seq))


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    obs, answers, ns = read("raw"), read("answers"), read("times")["ns"]
    with (LAB / "results/paths.csv").open() as stream:
        prior = {
            (r["case"], int(float(r["ask_price"]))): r
            for r in csv.DictReader(stream)
            if r["deadline"] == "now"
            and r["mode"] == "mix"
            and r["stage"] == "early"
            and r["objective"] == "worst"
        }
    actual, model, uniform, detail = [], [], [], []
    for k, tests in TESTS.items():
        rows = worlds(k)
        n = len(tests)
        m = len(QUESTIONS[k])
        labels = [verdict(k, w) for w in rows]
        for price in ["unit", "early_ns"]:
            fees = [1 if price == "unit" else median(ns[k]["early"][t]) for t in tests]
            stats = [certificate(k, w, rows, fees) for w in rows]
            delta = [c[0] - t for _, t, c, _, _ in stats]
            qmins = [q for q, *_ in stats]
            tmins = [s[1] for s in stats]
            for w, (q, t, c, a, s) in zip(rows, stats, strict=True):
                detail.append(
                    {
                        "case": k,
                        "price": price,
                        "tests": bits(w[:n]),
                        "policy": bits(w[n:]),
                        "accept": int(verdict(k, w)),
                        "q": q,
                        "t": t,
                        "curve": "/".join(map(str, c)),
                        "delta": c[0] - t,
                        "ask": " ".join(QUESTIONS[k][j] for j in a),
                        "probe": " ".join(tests[j] for j in s),
                    }
                )
            model.append(
                {
                    "case": k,
                    "price": price,
                    "worlds": len(rows),
                    "joint": delta.count(0),
                    "gaps": len(rows) - delta.count(0),
                    "max_delta": max(delta),
                    "accept_gaps": sum(
                        y and d > 0 for y, d in zip(labels, delta, strict=True)
                    ),
                    "reject_gaps": sum(
                        (not y) and d > 0 for y, d in zip(labels, delta, strict=True)
                    ),
                }
            )
            for slack in range(m + 1):
                caps = [min(q + slack, m) for q in qmins]
                floors = [c[min(slack, len(c) - 1)] for _, _, c, _, _ in stats]
                point = max(v - t for v, t in zip(floors, tmins, strict=True))
                bad = local_bad(rows, labels, n, caps)
                peak = common(rows, labels, fees, caps, tmins)
                search = common(rows, labels, fees, caps, floors)
                assert bool(bad) == (peak is None) == (search is None)
                if peak is not None:
                    assert 0 <= search <= peak and point <= peak <= sum(fees)
                    assert peak <= point + search
                uniform.append(
                    {
                        "case": k,
                        "price": price,
                        "extra_q": slack,
                        "bad_classes": len(bad),
                        "example": bits(bad[0]) if bad else "",
                        "point_max": point,
                        "uniform_extra": "inf" if bad else peak,
                        "search_extra": "inf" if bad else search,
                    }
                )
            for stage in ("base", "early", "final"):
                raw = obs[k][stage]["raw"]
                w = observed(k, raw, answers[k])
                assert verdict(k, w) == checklist(k, raw)
                q, t, c, a, s = stats[rows.index(w)]
                out = {
                    "case": k,
                    "price": price,
                    "stage": stage,
                    "accept": int(verdict(k, w)),
                    "q": q,
                    "t": t,
                    "at_q": c[0],
                    "delta": c[0] - t,
                    "questions": " ".join(QUESTIONS[k][j] for j in a),
                    "probes": " ".join(tests[j] for j in s),
                }
                for f in [1, 5]:
                    aq = spent = excess = ""
                    if stage == "early":
                        r = prior[k, f]
                        aq = int(r["asks"])
                        spent = int(r["tests"] if price == "unit" else r["warm_ns"])
                        excess = spent - c[aq - q]
                        assert aq >= q and excess >= 0
                    out.update(
                        {f"asks{f}": aq, f"spent{f}": spent, f"above_curve{f}": excess}
                    )
                actual.append(out)
    for name, seq in zip(
        ["actual", "model", "trees", "worlds"],
        [actual, model, uniform, detail],
        strict=True,
    ):
        table(name, seq)
    print(
        "Verified both price models for 21 observations and",
        len(detail) // 2,
        "distinct model rows.",
    )


if __name__ == "__main__":
    main()
