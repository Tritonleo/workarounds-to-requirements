"""Separate measured builds, hypothetical requirements, and robustness to prices."""

import json
from pathlib import Path
from statistics import median

from bench import ACTIONS, CASES, JOBS, NEED
from check import audit
from game import ROOT, Model, charges, save

# Bits in numeric order (low bit first). 1=S, 7=SRM, 25=SDF, 31=SRMDF.
SCOPES = {
    "routes": (1, 7, 25, 31),
    "layered": (1, 1, 1, 1, 1, 7, 25, 31),
    "bundle": (1, 1, 1, 31),
}
PRED = (0, 1, 1, 0, 8)
RES = tuple(sum(1 << JOBS.index(j) for j in seq) for seq in NEED)


def obs(bits):
    return int(bits[::-1], 2)


def ids(path):
    return " ".join(
        ACTIONS[j] if j < len(ACTIONS) else "Q" + str(j - len(ACTIONS)) for j in path
    )


def load_builds(f=ROOT / "results" / "builds.jsonl"):
    logs = [json.loads(s) for s in Path(f).read_text().splitlines()]
    assert len(logs) == len(CASES) * 2 * 5 * 6
    files = {}
    for case in CASES:
        k = case["project"]
        for stage, v in zip(("base", "new"), case["versions"], strict=True):
            items = [a for a in logs if a["project"] == k and a["version"] == v]
            costs = []
            for j in range(1, 6):
                d = {a["mode"]: a for a in items if a["round"] == j}
                assert set(d) == set(ACTIONS + "J")
                joint = d["J"]
                assert set(joint["us"]) == set(JOBS)
                if j == 1:
                    snapshot = joint
                assert (
                    joint["bits"] == snapshot["bits"]
                    and joint["details"] == snapshot["details"]
                )
                for i, a in enumerate(ACTIONS):
                    z = d[a]
                    assert set(z["us"]) == set(NEED[i])
                    for ii, bit in enumerate(z["bits"]):
                        if bit != "-":
                            assert bit == joint["bits"][ii]
                    assert all(
                        joint["details"][x] == y for x, y in z["details"].items()
                    )
                cold = sum(sum(d[t]["us"].values()) for t in ACTIONS)
                costs.append((tuple(joint["us"][s] for s in JOBS), cold))
            assert snapshot["bits"] == ("10011" if stage == "base" else "11110")
            files[k, stage] = (costs, snapshot["bits"])
    return files


def prices(costs):
    return tuple(median(z[i] for z, _ in costs) for i in range(len(JOBS)))


def make(fees, scope="routes", valid=None):
    return Model(SCOPES[scope], charges(RES, fees), PRED, valid)


def paths(g, r):
    p = g.solve(r)
    fp = g.safe_prefix()
    improved = g.solve(r, fp)
    locked = g.solve(r, g.old_prefix())
    old = g.old_solver(r)
    trees = {"exact": p, "safe": improved, "locked": locked}

    def route(k, i):
        return old(i) if k == "old" else g.path(trees[k], i, r)

    def score(k):
        return max(route(k, i)[1] - g.t[i] for i in range(len(g.rows)))

    vals = {k: score(k) for k in ["exact", "old", "locked", "safe"]}
    assert vals["exact"] == p.peak
    assert (
        vals["exact"]
        <= vals["safe"]
        <= vals["exact"] + g.overhead(fp)
        <= 2 * vals["exact"]
    )
    return route, vals


def assessment(g, scope, project, curves, comparisons, traces, files):
    line = g.curve()
    audit(g, line)
    r = next(j for j, p in enumerate(line) if p)
    L = g.exact_unlimited()
    assert line[-1].peak == L
    curves.append(
        {
            "project": project,
            "scope": scope,
            "r_min": r,
            "r_2x": next(j for j, p in enumerate(line) if p and p.peak <= 2 * L),
            "r_opt": next(j for j, p in enumerate(line) if p and p.peak == L),
            "free": L,
            "curve": "/".join("inf" if p is None else str(p.peak) for p in line),
        }
    )
    for j in range(r, g.m + 1):
        route, vals = paths(g, j)
        comparisons.append(
            dict(
                project=project,
                scope=scope,
                r=j,
                old_first=ids(g.old_prefix()),
                safe_first=ids(g.safe_prefix()),
                delta=g.overhead(g.safe_prefix()),
                free=L,
                **vals,
            )
        )
        if j != r:
            continue
        for stage in ("base", "new"):
            x = obs(files[project, stage][1])
            for b, s in enumerate(g.req):
                idx = g.rows.index((x, b))
                for label in vals:
                    path, c = route(label, idx)
                    traces.append(
                        {
                            "project": project,
                            "scope": scope,
                            "stage": stage,
                            "b": b,
                            "required": ids(i for i in range(g.n) if s >> i & 1),
                            "solver": label,
                            "path": ids(path),
                            "result": int(g.y[idx]),
                            "us": c,
                            "extra": c - g.t[idx],
                            "extra_q": sum(i >= g.n for i in path) - g.q[idx],
                        }
                    )


def main(f):
    files = load_builds(f)
    timings, curves, comparisons, traces, shift, support = [], [], [], [], [], []
    for case in CASES:
        k = case["project"]
        for stage in ("base", "new"):
            costs, bits = files[k, stage]
            cold = median(c for _, c in costs)
            joint = median(sum(z) for z, _ in costs)
            timings.append(
                dict(
                    project=k,
                    stage=stage,
                    bits=bits,
                    cold_us=cold,
                    joint_us=joint,
                    saved_pct=round(100 * (1 - joint / cold), 2),
                    wins=sum(sum(z) < c for z, c in costs),
                    **dict(zip(JOBS, prices(costs), strict=True)),
                )
            )
        base = prices(files[k, "base"][0])
        for scope in SCOPES:
            g = make(base, scope)
            assessment(g, scope, k, curves, comparisons, traces, files)
        narrow = make(base, valid=[obs(files[k, h][1]) for h in ["base", "new"]])
        line = narrow.curve()
        audit(narrow, line)
        support.append(
            {
                "project": k,
                "states": len(narrow.rows),
                "curve": "/".join(str(t.peak) if t else "inf" for t in line),
            }
        )
        # Plan with old measurements. Evaluate the unchanged trees at new prices.
        g = make(base)
        r = 1
        route, vals = paths(g, r)
        paths_fixed = {
            key: [
                sum(1 << i for i in route(key, j)[0] if i < g.n)
                for j in range(len(g.rows))
            ]
            for key in vals
        }
        for j, (fees, _) in enumerate(files[k, "new"][0], 1):
            h = make(fees)
            _, updated = paths(h, r)
            actual = {
                key: max(h.cost[u] - h.t[i] for i, u in enumerate(seq))
                for key, seq in paths_fixed.items()
            }
            assert min(actual.values()) >= updated["exact"]
            shift.append(
                dict(
                    project=k,
                    round=j,
                    oracle=updated["exact"],
                    replanned=updated["safe"],
                    **actual,
                )
            )
    for name, rows in [
        ("timing", timings),
        ("curves", curves),
        ("policies", comparisons),
        ("traces", traces),
        ("transfer", shift),
        ("restricted", support),
    ]:
        save(name, rows)
    print(
        "Checked",
        len(comparisons),
        "settings and",
        len(traces),
        "real-output policy traces",
    )


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    main(ROOT / "results" / "builds.jsonl")
