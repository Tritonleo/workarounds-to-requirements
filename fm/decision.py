"""Exact finite analysis of replay outputs. No search uses a software-specific formula."""

import csv
import itertools
import json
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"


def read(name):
    with (OUT / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def masks(n, k):
    for picks in itertools.combinations(range(n), k):
        yield sum(1 << i for i in picks)


def setbits(m):
    while m:
        yield m & -m
        m &= m - 1


def suffixes(n):
    return [(1 << n) - (1 << j) for j in range(n)]


class Game:
    """One D is a failure mask. A policy H vetoes iff D & H is nonempty."""

    def __init__(self, name, labels, states, policies):
        self.name, self.labels = name, list(labels)
        self.states = tuple(sorted(set(states)))
        self.policies = tuple(policies)
        self.all = (1 << len(self.policies)) - 1
        self.answers = {
            w: sum(1 << i for i, p in enumerate(policies) if w & p) for w in self.states
        }
        self.n = len(self.labels)
        assert (
            states
            and policies
            and all(0 <= x < 1 << self.n for x in (*states, *policies))
        )

    def describe(self):
        row = {
            "labels": self.labels,
            "policies": self.policies,
            "losses": list(self.states),
            "answers": [self.answers[d] for d in self.states],
        }
        for task in ("summary", "each"):
            code = {
                w: (val if task == "each" else (val != 0, val == self.all))
                for w, val in self.answers.items()
            }
            cuts = {
                x ^ y
                for x, y in itertools.combinations(self.states, 2)
                if code[x] != code[y]
            }
            for k in range(self.n + 1):
                sols = [m for m in masks(self.n, k) if all(m & c for c in cuts)]
                if sols:
                    row[task] = {
                        "min": k,
                        "optima": len(sols),
                        "first": sols[0],
                        "essential": [
                            c.bit_length() - 1
                            for c in sorted(cuts)
                            if c.bit_count() == 1
                        ],
                    }
                    # Cross-check by direct decoding on all subsets of minimum size or smaller.
                    for r in range(k + 1):
                        for m in masks(self.n, r):
                            vec = {(w & m, code[w]) for w in self.states}
                            assert (m in sols) == (len(vec) == len({v for v, _ in vec}))
                    break
        return row

    @cache
    def solve(self, ws, hs, kept, tests, late):
        # Terminal reward: count (w,h) with forced answers. If both results
        # are possible at this leaf after h is revealed, abstain for that h.
        disagree = 0
        for w in ws:
            disagree |= self.answers[ws[0]] ^ self.answers[w]
        best = (len(ws) * (hs & ~disagree).bit_count(), ("stop",))
        if not hs & disagree or not tests or not kept:
            return best
        options = []
        if late:
            for j in range(1, len(self.policies)):
                h = hs & ((1 << j) - 1)
                if 0 < h < hs:
                    options.append(
                        (
                            ("ask", j),
                            (ws, h, kept, tests, late - 1),
                            (ws, hs ^ h, kept, tests, late - 1),
                        )
                    )
        for x in setbits(kept):
            a = tuple(w for w in ws if w & x)
            if a and len(a) < len(ws):
                other = tuple(w for w in ws if not w & x)
                options.append(
                    (
                        ("test", x.bit_length() - 1),
                        (a, hs, kept ^ x, tests - 1, late),
                        (other, hs, kept ^ x, tests - 1, late),
                    )
                )
        for op, args1, args2 in options:
            left, l = self.solve(*args1)
            right, r = self.solve(*args2)
            if left + right > best[0]:
                best = (left + right, (*op, l, r))
        return best

    @cache
    def choose(self, hs, k, b, q1):
        # All size-k choices cover all smaller choices too (unused tests permitted).
        return max(
            (self.solve(self.states, hs, m, b, q1)[0], m) for m in masks(self.n, k)
        )

    def experiment(self, k, b, q0=0, q1=0):
        groups = [(self.all,)]
        if q0:
            assert q0 == 1
            groups += [
                ((1 << j) - 1, self.all ^ ((1 << j) - 1))
                for j in range(1, len(self.policies))
            ]
        score, plan = max(
            (sum(self.choose(h, k, b, q1)[0] for h in g), g) for g in groups
        )

        def leaf(h):
            _, m = self.choose(h, k, b, q1)
            return {
                "policies": h,
                "keep": m,
                "tree": self.solve(self.states, h, m, b, q1)[1],
            }

        rules = [leaf(h) for h in plan]
        certified = 0
        for h in range(len(self.policies)):
            [record] = [p for p in rules if p["policies"] >> h & 1]
            buckets = {}
            for w in self.states:
                node = record["tree"]
                nt = nq = 0
                path = []
                while node[0] != "stop":
                    op, i, left, right = node
                    if op == "ask":
                        side = h < i
                        nq += 1
                    else:
                        assert record["keep"] >> i & 1
                        side = bool(w >> i & 1)
                        nt += 1
                    path.append(side)
                    node = left if side else right
                assert nt <= b and nq <= q1 and record["keep"].bit_count() <= k
                buckets.setdefault(tuple(path), []).append(self.answers[w] >> h & 1)
            certified += sum(len(v) for v in buckets.values() if len(set(v)) == 1)
        assert certified == score
        return dict(
            k=k,
            b=b,
            pre=q0,
            post=q1,
            certified=score,
            total=len(self.states) * len(self.policies),
            strategy=rules,
        )


def drift(g):
    """The early answer describes a provisional rank, off by at most d places."""
    results = []
    n = g.n
    for d in range(n):
        viable = []
        for cut in range(1, n):
            answers = []
            for early in [True, False]:
                hs = sum(
                    1 << h
                    for h in range(n)
                    if any(abs(h - t) <= d and (t < cut) == early for t in range(n))
                )
                answers.append(hs)
            viable.append(answers)

        def possible(k, b):
            return any(
                all(
                    g.choose(h, k, b, 0)[0] == h.bit_count() * len(g.states)
                    for h in pair
                )
                for pair in viable
            )

        feasible = []
        for k, b in itertools.product(range(n + 1), range(4)):
            ok = possible(k, b)
            expected = min(n, (n + 1) // 2 + d)
            assert ok == (min(k, (1 << b) - 1) >= expected)
            if ok:
                feasible.append((k, b))
        k, b = min(feasible)
        results.append(dict(radius=d, minimum_k=k, minimum_b=b))
    return results


def moby():
    with (HERE / "clients.csv").open() as f:
        xs = [int(r["minor"]) for r in csv.DictReader(f)]
    assert xs == sorted(set(xs)) and len(xs) == 6
    data = read("moby")
    assert len(data) == 3 * 22 * 32
    allrows = {}
    for r in data:
        m, v, a, b, p = [
            int(r[z]) for z in ["default", "client", "minimum", "maximum", "passed"]
        ]
        assert p == int(a <= v <= b)
        key = (r["version"], m, a, b)
        obs = allrows.setdefault(key, {})
        assert v not in obs
        obs[v] = p
    assert len(allrows) == 66 and all(
        set(obs) == set(range(23, 55)) for obs in allrows.values()
    )
    defaults = {}
    values = {}
    for (tag, mode, a, b), obs in allrows.items():
        w = sum((1 - obs[x]) << i for i, x in enumerate(xs))
        if mode:
            defaults[tag] = (a, w)
        elif tag == "raise":
            values[a] = w
    assert defaults == {"prior": (24, 0), "raise": (44, 63), "restore": (40, 3)}
    assert set(values) == set(range(24, 45)) and set(values.values()) == {
        (1 << i) - 1 for i in range(7)
    }
    ps = suffixes(6)
    config = Game("M-config", xs, list(values.values()), ps)
    default = Game("M-default", xs, [w for _, w in defaults.values()], ps)
    # Actual policy snapshots including a floor which protects no represented legacy client.
    policy = Game("M-policy", xs, list(default.states), [ps[0], ps[2], 0])
    # Each adjacent pair is a certificate against omission of exactly one test.
    pairs = []
    for i, x in enumerate(xs):
        w = (1 << i) - 1
        assert values[x] == w and values[x + 1] == w + (1 << i)
        assert not (values[x] & ps[i]) and values[x + 1] & ps[i]
        pairs.append([x, x + 1, x, values[x], values[x + 1]])
    with (OUT / "pairs.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["floor_a", "floor_b", "protected_from", "failures_a", "failures_b"])
        w.writerows(pairs)
    return config, default, policy


def vscode():
    rows = read("vscode")
    assert len(rows) == 108
    by = {}
    counts = {}
    for r in rows:
        tag = r["release"]
        g, x = [int(r[z]) for z in ("glibc_minor", "libstdcxx_file_patch")]
        bad = g < 28 or x < 25
        loss = int(not int(r["reached_stub"]))
        assert loss == int(bad and tag == "1.86.0")
        assert int(r["exit"]) == 99 * loss
        assert int(r["diagnostic"]) == int(bad and tag != "1.85.2")
        by.setdefault(tag, {})[g, x] = loss
        counts[tag] = sum(by[tag].values())
    assert counts == {"1.85.2": 0, "1.86.0": 27, "1.86.1": 0}
    # Check all 36 points. Ordered suffix requirements only for fixed x.
    assert all(len(v) == 36 for v in by.values())
    labs = sorted(g for g, x in by["1.85.2"] if x == 25)
    single = Game(
        "V-fixed",
        labs,
        [sum(v[g, 25] << i for i, g in enumerate(labs)) for v in by.values()],
        suffixes(len(labs)),
    )
    # Product order on six illustrative environments, including a strict inversion in g.
    pts = [(17, 19), (23, 25), (27, 30), (28, 25), (31, 24), (35, 30)]
    full = [sum(v[z] << i for i, z in enumerate(pts)) for v in by.values()]
    assert full[1] & (1 << 4) and not full[1] & (1 << 3)
    ps = [
        sum(1 << i for i, (a, b) in enumerate(pts) if a >= g and b >= x) for g, x in pts
    ]
    both = Game("V-pair", pts, full, ps)
    return single, both


def torch():
    rows = read("pytorch")
    assert len(rows) == 48

    def parse(z):
        if z == "UNKNOWN":
            return None
        return {int(s.removesuffix("+PTX").replace(".", "")) for s in z.split(";") if s}

    targets = {
        (r["version"], r["cuda"], r["package"], r["arch"]): parse(r["targets"])
        for r in rows
    }
    assert len(targets) == 48

    def t(v, c="12.8", kind="manywheel", arch="x86_64"):
        return targets[v, c, kind, arch]

    full = t("2.8", "12.6")
    xs = sorted(full)
    assert xs == [50, 60, 70, 75, 80, 86, 90]
    assert t("restore") == t("2.8") == t("before") | {70}
    assert t("2.11") == t("before")
    assert t("restore", "12.9", "libtorch") == t("before", "12.9", "libtorch")
    assert t("restore", "12.9", "libtorch") == t("restore", "12.9") - {70, 86}

    # Cross-build policy projection onto old cu126 targets. A counterfactual comparison.
    # Not the same-CUDA longitudinal case.
    def masks_for(labels, records):
        return [
            sum(1 << i for i, x in enumerate(labels) if x not in ts) for ts in records
        ]

    same = sorted(t("2.8"))
    pair = Game(
        "P-version", same, masks_for(same, [t("2.8"), t("2.11")]), suffixes(len(same))
    )
    # Option 2, compromise, option 1 in the restricted common universe.
    ps = [(1 << len(xs)) - 1, suffixes(len(xs))[2], suffixes(len(xs))[3]]
    wheels = Game("P-wheels", xs, masks_for(xs, [full, t("before"), t("restore")]), ps)
    mixed = Game(
        "P-mixed",
        xs,
        masks_for(
            xs, [full, t("before"), t("restore"), t("restore", "12.9", "libtorch")]
        ),
        ps,
    )
    # Synthetic floors make the hole at 86 relevant. Do not infer these extra policies.
    ext = Game("P-extra", xs, list(mixed.states), suffixes(len(xs)))
    assert 39 in mixed.states  # missing sm50,60,70,86
    for tag in ("missing", "add", "extend"):
        for a in ("x86_64", "aarch64"):
            assert (t(tag, "12.9", arch=a) is None) == (tag == "missing")
            for c in ("12.6", "12.9", "13.0", "13.2"):
                assert t("add", c, arch=a) == t("extend", c, arch=a)
    assert t("add", "12.9") == {75, 80, 86, 90, 100, 120}
    assert t("add", "12.9", arch="aarch64") == {80, 90, 100, 120}
    assert [int(r["cu129_job_minutes"]) for r in rows if r["cu129_job_minutes"]] == [
        280,
        280,
        400,
    ]
    return pair, wheels, mixed, ext


def main():
    cfg, defaults, history = moby()
    games = [cfg, defaults, history, *vscode(), *torch()]
    tables = {g.name: g.describe() for g in games}
    scores = {}
    for g in games:
        rows = [g.experiment(3, 2, p, q) for p, q in [(0, 0), (1, 0), (0, 1)]]
        scores[g.name] = rows
        print(
            g.name,
            tables[g.name]["summary"]["min"],
            tables[g.name]["each"]["min"],
            [r["certified"] for r in rows],
            "/",
            rows[0]["total"],
        )
    assert [r["certified"] for r in scores["M-config"]] == [36, 42, 36]
    assert [r["certified"] for r in scores["M-default"]] == [18, 18, 18]
    # Check the complete budget grid against the single-chain result, only on M-config.
    grid = []
    for k, b, p, q in itertools.product(range(7), range(4), range(2), range(2)):
        r = cfg.experiment(k, b, p, q)
        actual = r["certified"] == r["total"]
        assert actual == (6 <= 2**p * min(k, 2**q * (2**b - 1)))
        grid.append([k, b, p, q, r["certified"], r["total"], int(actual)])
    with (OUT / "grid.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["k", "b", "pre", "post", "certified", "total", "exact"])
        w.writerows(grid)
    detail = dict(games=tables, budget=scores, drift=drift(cfg))
    (OUT / "decision.json").write_text(json.dumps(detail, indent=2) + "\n")
    with (OUT / "summary.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(
            ["case", "points", "states", "policies", "summary", "each", "none", "before", "after", "total"]
        )
        for g in games:
            z = tables[g.name]
            w.writerow(
                [
                    g.name,
                    g.n,
                    len(g.states),
                    len(g.policies),
                    z["summary"]["min"],
                    z["each"]["min"],
                    *[r["certified"] for r in scores[g.name]],
                    scores[g.name][0]["total"],
                ]
            )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    main()
