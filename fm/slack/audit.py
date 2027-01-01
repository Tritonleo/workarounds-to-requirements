"""Compare every model row with the previous independent exact-budget audit."""

import csv
import json
import sys
from pathlib import Path
from statistics import median

from enumerate_slack import save
from planner import Contract, bits, certificates, regret

ROOT = Path(__file__).resolve().parent
LAB = ROOT.parent / "replay-lab"
INFO = ROOT.parent / "info-bound"
sys.path.insert(0, str(LAB))
from oracle import checklist, observed
from spec import QUESTIONS, TESTS, domains, required, verdict, worlds


def get(name):
    return json.loads((LAB / "data" / (name + ".json")).read_text())


def read(name):
    with (INFO / "results" / (name + ".csv")).open() as s:
        return list(csv.DictReader(s))


def make(k, price):
    timing = get("times")["ns"][k]["early"]
    fees = tuple(1 if price == "unit" else median(timing[z]) for z in TESTS[k])
    return Contract(
        tuple(map(tuple, domains(k))),
        tuple(required(k, b) for b in bits(len(QUESTIONS[k]))),
        fees,
    )


def encode(w):
    return "".join(map(str, w))


def main():
    if not __debug__:
        raise ValueError("enable assertions")
    gold = {
        (x["case"], x["price"], x["tests"] + x["policy"]): (int(x["q"]), int(x["t"]))
        for x in read("worlds")
    }
    old = {
        (x["case"], x["price"], int(x["extra_q"])): float(x["uniform_extra"])
        for x in read("trees")
    }
    answers, obs = get("answers"), get("raw")
    rows, curves, hist, signs = [], [], [], []
    frontier = []
    for k in TESTS:
        for price in ["unit", "early_ns"]:
            c = make(k, price)
            r = c.minimum_slack()
            assert r == min(
                j for j in range(c.m + 1) if old[k, price, j] != float("inf")
            )
            allrows = worlds(k)
            sigs = c.signatures()
            if price == "unit":
                for f in sigs:
                    signs.append(
                        {
                            "case": k,
                            "labels": encode(map(int, f)),
                            "qmin": encode(certificates(f)),
                            "extra": regret(f),
                        }
                    )
            W = len(allrows)
            free = c.lower()
            line = [int(old[k, price, j]) for j in range(r, c.m + 1)]
            assert free == line[-1] and line == sorted(line, reverse=True)
            frontier.append(
                {
                    "case": k,
                    "price": price,
                    "questions": c.m,
                    "minimum": r,
                    "at_minimum": line[0],
                    "at_one": int(old[k, price, 1]),
                    "unlimited": free,
                    "r_for_2x": next(i for i, v in enumerate(line, r) if v <= 2 * free),
                    "r_for_125pct": next(
                        i for i, v in enumerate(line, r) if 4 * v <= 5 * free
                    ),
                    "r_for_exact": r + line.index(free),
                }
            )
            for slack in range(r, c.m + 1):
                optimum = int(old[k, price, slack])
                assert optimum >= c.lower()
                for count in sorted({0, 1, 2, c.n, c.reserve(), c.reserve(1, 2)}):
                    plan = c.plan(count, slack)
                    outputs = {}
                    for w in allrows:
                        ok, path = plan.run(w.__getitem__)
                        assert ok == verdict(k, w) and len(path) == len(set(path))
                        q, t = gold[k, price, encode(w)]
                        asks = sum(i >= c.n for i in path)
                        cost = sum(c.fees[i] for i in path if i < c.n)
                        assert q <= asks <= q + slack and t <= cost
                        outputs[w] = (asks, cost, cost - t, asks - q, path)
                    peak = max(v[2] for v in outputs.values())
                    assert optimum <= peak <= optimum + plan.B
                    if count == c.reserve(1, 2):
                        assert 2 * peak <= 3 * optimum
                    if count == c.reserve():
                        assert peak <= 2 * optimum
                    if not plan.B:
                        assert peak == optimum
                    curves.append(
                        {
                            "case": k,
                            "price": price,
                            "minimum_slack": r,
                            "slack": slack,
                            "tail": count,
                            "worlds": W,
                            "policies": len(c.b),
                            "signatures": len(sigs),
                            "lower": c.lower(),
                            "prefix_fee": plan.B,
                            "optimum": optimum,
                            "peak": peak,
                            "max_extra_q": max(v[3] for v in outputs.values()),
                            "total_test": sum(v[1] for v in outputs.values()),
                            "total_ask": sum(v[0] for v in outputs.values()),
                        }
                    )
                    if slack != r:
                        continue
                    for stage in ("base", "early", "final"):
                        rec = obs[k][stage]["raw"]
                        w = observed(k, rec, answers[k])
                        assert checklist(k, rec) == verdict(k, w)
                        a, t, e, u, path = outputs[w]
                        fields = TESTS[k] + QUESTIONS[k]
                        trace = " ".join(
                            ("Q" if j >= c.n else "T")
                            + ":"
                            + fields[j]
                            + "="
                            + str(w[j])
                            for j in path
                        )
                        hist.append(
                            {
                                "case": k,
                                "price": price,
                                "stage": stage,
                                "tail": count,
                                "slack": r,
                                "result": int(verdict(k, w)),
                                "asks": a,
                                "tests": len(path) - a,
                                "fee": t,
                                "extra_t": e,
                                "extra_q": u,
                                "path": trace,
                            }
                        )
                        if stage == "early" and count == c.reserve():
                            assert plan.B <= c.lower() and peak <= 2 * optimum
                            rows.append(
                                {
                                    "case": k,
                                    "price": price,
                                    "slack": r,
                                    "tail": count,
                                    "queries": a,
                                    "tests": len(path) - a,
                                    "observed_extra": e,
                                    "lower": c.lower(),
                                    "prefix_fee": plan.B,
                                    "optimum": optimum,
                                    "peak": peak,
                                }
                            )
    save("frontier", frontier)
    save("signatures", signs)
    save("summary", rows)
    save("paths", hist)
    save("budgets", curves)
    print(
        "Verified", len(curves), "budget comparisons and", len(hist), "snapshot paths"
    )


if __name__ == "__main__":
    main()
