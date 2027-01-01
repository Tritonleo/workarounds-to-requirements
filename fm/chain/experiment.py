"""Deterministic finite checks of the price window and the tight bounds."""

import csv
import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

from chain import Chain, Solver
from oracle import full


def write(path, header, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def check(c, a, f, v):
    assert 0 <= f - v <= c.edge(a) and f <= 2 * v
    if c.n <= 3:
        assert f == v
    if c.n <= 4:
        assert 3 * f <= 4 * v
    m, T = min(c.t, default=0), max(c.t, default=0)
    assert f - v <= max(0, v - m - 2 * a)
    assert a > T or (m + T + a) * f <= (m + 2 * T) * v


def compare(c, a, values):
    assert values == tuple(full(c, a, m) for m in (False, True)), (c, a, values)


def scan(out):
    stats = []
    for n in range(1, 6):
        tally = Counter()
        for t in product((1, 2), repeat=n):
            for p in product((1, 4), repeat=n):
                for b in product((0, 1), repeat=n - 1):
                    c = Chain(t, p, b)
                    s = Solver(c)
                    tally["chains"] += 1
                    gs = []
                    for a in range(3):
                        f, v = s.values(a)
                        gs.append(f - v)
                        check(c, a, f, v)
                        tally["prices"] += 1
                        tally["wins"] += f > v
                        if n <= 3 or (n == 4 and not any(b)):
                            compare(c, a, (f, v))
                            tally["oracle"] += 1
                    assert max(gs) == s.gap(s.peak)
                    tally["some"] += max(gs) > 0
                    tally["rise"] += max(gs) > gs[0]
                    for d in (1, 2):
                        want = [a for a, g in enumerate(gs) if g >= d]
                        expected = (min(want), max(want)) if want else None
                        assert s.certificate(d) == expected == s.window(d), (c, d, gs)
                        tally["windows"] += 1
        print(n, tally, flush=True)
        stats.append(
            [n]
            + [
                tally[k]
                for k in (
                    "chains",
                    "prices",
                    "wins",
                    "some",
                    "rise",
                    "oracle",
                    "windows",
                )
            ]
        )
    write(
        out / "grid.csv",
        "n chains fees_checked strict_fee_pairs any_strict larger_than_free full_pairs windows",
        stats,
    )
    return [sum(x) for x in zip(*stats)][1:]


def special(out):
    ex = [
        ("four", (3, 0, 2, 2), (9,) * 4, (0,) * 3),
        ("five", (1, 1, 0, 1, 1), (4,) * 5, (0,) * 4),
        ("six", (1, 1, 0, 1, 1, 1), (4, 4, 4, 4, 1, 1), (0,) * 5),
        ("rising", (2, 2, 1, 2, 1, 2), (6,) * 6, (0,) * 5),
        ("previous", (3,) * 7, (12, 4, 4, 12, 4, 4, 12), (0,) * 6),
        ("free_center", (5, 5, 5, 0, 5, 5, 5), (20, 5, 5, 20, 5, 5, 20), (0,) * 6),
        (
            "positive",
            (10, 10, 10, 1, 10, 10, 10),
            (40, 11, 11, 40, 11, 11, 40),
            (0,) * 6,
        ),
        ("biased", (3,) * 7, (12, 4, 4, 12, 4, 4, 12), (0, 2, 4, 1, 2, 0)),
        ("empty", (), (), ()),
        ("zeros", (0,) * 3, (0,) * 3, (0,) * 2),
    ]
    details = {}
    rows = []
    for label, t, p, b in ex:
        c = Chain(t, p, b)
        s = Solver(c)
        I = (0, c.n)
        win = s.window()
        assert win == s.certificate()
        details[label] = dict(
            t=t,
            p=p,
            b=b,
            C=s.C[I],
            S=s.S[I],
            peak=s.peak,
            window=win,
            profiles=s.profiles(),
        )
        for a in range(max(t, default=0) + 2):
            f, v = s.values(a)
            compare(c, a, (f, v))
            check(c, a, f, v)
            rows.append([label, c.n, a, s.C[I], s.S[I], s.peak, f, v, f - v, c.edge(a)])
    write(out / "cases.csv", "name n fee C S peak first mix saving edge_bound", rows)
    (out / "inputs.json").write_text(json.dumps(details, indent=2) + "\n")
    return len(rows)


def family(out):
    stats = []
    for n in range(7, 17):
        count = positive = 0
        for T in range(6):
            for m in range(T + 1):
                c = Chain(
                    (T,) * 3 + (m,) + (T,) * (n - 4),
                    tuple(4 * T if i in (0, 3, n - 1) else T for i in range(n)),
                    (0,) * (n - 1),
                )
                s = Solver(c)
                assert s.window() == ((0, T - 1) if T else None)
                for a in range(T + 2):
                    f, v = s.values(a)
                    check(c, a, f, v)
                    assert f == m + 2 * T and v == m + T + min(a, T)
                    count += 1
                    positive += f > v
        stats.append([n, count, positive])
    write(out / "family.csv", "n checks strict", stats)
    return [sum(x) for x in zip(*stats)][1:]


def extra(out):
    # Vary the alphabet to guard against conclusions from a restricted grid.
    rows = []
    for n, alphabet, post in [(4, (0, 1, 2, 3), 9), (6, (1, 2), 6)]:
        for early in product(alphabet, repeat=n):
            c = Chain(early, (post,) * n, (0,) * (n - 1))
            solver = Solver(c)
            savings = []
            for a in range(max(alphabet) + 1):
                f, v = solver.values(a)
                compare(c, a, (f, v))
                check(c, a, f, v)
                savings.append(f - v)
                rows.append(
                    [n, "".join(map(str, early)), post, a, f, v, f - v, solver.peak]
                )
            assert solver.gap(solver.peak) == max(savings)
            assert solver.window() == solver.certificate()
    write(out / "supplement.csv", "n early late fee first mix gap peak", rows)
    pos = []
    for n in (7, 8, 13, 32):
        for T in (1, 2, 3, 5, 10, 100, 1000, 10000):
            c = Chain(
                (T,) * 3 + (1,) + (T,) * (n - 4),
                tuple((4 * T if i in (0, 3, n - 1) else T) + 1 for i in range(n)),
                (0,) * (n - 1),
            )
            assert all(0 < t < p for t, p in zip(c.t, c.p))
            f, v = Solver(c).values(1)
            check(c, 1, f, v)
            if n <= 8:
                compare(c, 1, (f, v))
            assert (
                1 + 2 * T <= f <= 2 + 2 * T and T + 2 <= v <= T + 3 and 2 * v <= f + 5
            )
            pos.append([n, T, f, v, f - v, 2 * v - f])
    write(out / "positive.csv", "n T first mix saving twice_mix_minus_first", pos)
    return len(rows), len(pos), sum(n <= 8 for n, *_ in pos)


def main(out):
    assert __debug__
    out.mkdir(parents=True, exist_ok=True)
    sc = special(out)
    grid = scan(out)
    fam = family(out)
    more, positive, checked = extra(out)
    summary = dict(
        supplement=more,
        positive=positive,
        full_pairs_total=more + sc + checked + grid[5],
        chains=grid[0],
        fees=grid[1],
        strict=grid[2],
        any_strict=grid[3],
        rising=grid[4],
        windows=grid[6],
        oracle_pairs_grid=grid[5],
        oracle_pairs_cases=sc,
        family_checks=fam[0],
        family_strict=fam[1],
    )
    print(summary)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "results"))
