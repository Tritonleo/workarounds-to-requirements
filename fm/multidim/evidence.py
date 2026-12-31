"""Audit old-pass restriction, reference fingerprints and timing. No downloads."""

import csv
import json
from collections import Counter, defaultdict
from statistics import median

from grid import OUT, measured
from solver import bits, oracle

N = 4
X = (5, 10, 15, 20)
UP = [
    sum(1 << (N * a + b) for a in range(i, N) for b in range(j, N))
    for i in range(N)
    for j in range(N)
]
ALL = (1 << (N * N)) - 1


def veto(loss):
    return sum(1 << i for i, upper in enumerate(UP) if upper & loss)


def lower(U, L):
    return all(not U >> i & 1 or not up & L or L >> i & 1 for i, up in enumerate(UP))


def reject(count):
    return sum(1 << (i * N + j) for i, x in enumerate(count) for j in range(N) if x > j)


def rows_to_lines(bits_):
    return "/".join(
        "".join(str(bits_ >> (N * i + j) & 1) for j in range(N)) for i in range(N)
    )


def mincost(states):
    ds = sorted(set(states))
    choices = [(1 << i, [(w >> (N * i)) & 15 for w in ds]) for i in range(N)]
    opt, _ = oracle([veto(w) for w in ds], choices, [], [1] * N)
    return opt(ALL, N, 0)[0]


def audit():
    stages = defaultdict(list)
    metrics = Counter()
    with (OUT / "corpus.csv").open() as f:
        corpus = list(csv.reader(f))[1:]
        assert len(corpus) == 127 and len({t[0] for t in corpus}) == 127
    with (OUT / "changed.csv").open("w") as f:
        out = csv.writer(f)
        out.writerow(
            [
                "name",
                "old_pass",
                "loss",
                "veto",
                "missed",
                "global_ideal",
                "relative_ideal",
            ]
        )
        for row in corpus:
            old, new = tuple(map(int, row[2:6])), tuple(map(int, row[6:]))
            assert all(x >= y for x, y in zip(old, old[1:])) and all(
                x >= y for x, y in zip(new, new[1:])
            )
            u = ALL ^ reject(old)
            d = u & reject(new)
            v = veto(d)
            stages[u].append(d)
            metrics["files"] += 1
            metrics["old_pass_all"] += int(u == ALL)
            metrics["loss_files"] += int(bool(d))
            metrics["ideal_violation"] += int(not lower(ALL, d))
            metrics["relative_violation"] += int(not lower(u, d))
            metrics["vetoes"] += v.bit_count()
            metrics["old_eligible"] += u.bit_count()
            metrics["point_losses"] += d.bit_count()
            metrics["missed_by_corner"] += (v & ~d).bit_count()
            # H = upper cone intersect old passing points. Its minima are the
            # only observations needed to decide a veto for this policy.
            for i, upper in enumerate(UP):
                inside = upper & u
                minima = sum(
                    1 << j
                    for j in bits(inside)
                    if not any(h != j and UP[h] >> j & 1 for h in bits(inside))
                )
                metrics["empty"] += int(not inside)
                metrics["nontrivial_frontier"] += int(minima.bit_count() > 1)
                metrics["wrong_on_minima"] += int(bool(minima & d) != bool(v >> i & 1))
            if d:
                out.writerow(
                    [
                        row[0],
                        *(rows_to_lines(z) for z in [u, d, v]),
                        (v & ~d).bit_count(),
                        int(lower(ALL, d)),
                        int(lower(u, d)),
                    ]
                )
    assert metrics["relative_violation"] == metrics["wrong_on_minima"] == 0
    old = [(len(ds), len(set(ds)), mincost(ds)) for ds in stages.values()]
    metrics["old_signatures"] = len(old)
    metrics["unique_losses"] = len(set(d for ds in stages.values() for d in ds))
    metrics["worst_per_old_signature"] = max(t[2] for t in old)
    metrics["without_old_signature"] = mincost(
        [d for ds in stages.values() for d in ds]
    )
    metrics["full_grid_worst"] = mincost([reject(h) for h in measured()])
    return dict(metrics)


def timings():
    runs = json.loads((OUT / "bench.json").read_text())["samples"]
    by = defaultdict(dict)
    for r in runs:
        by[r["name"], r["mode"]][r["block"]] = r["ms"]
    summary = {}
    for (name, kind), ms in by.items():
        assert set(ms) == set(range(12))
        speedups = [by[name, "cell"][j] / val for j, val in ms.items()]
        summary[name + "/" + kind] = [
            round(f(x), 3) for x in [ms.values(), speedups] for f in (min, median, max)
        ]
    return summary


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    record = {"corpus": audit(), "timing": timings()}
    print(record)
    (OUT / "audit.json").write_text(json.dumps(record, indent=2) + "\n")
