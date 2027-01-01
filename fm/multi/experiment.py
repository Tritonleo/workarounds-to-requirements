"""Rebuild all synthetic tables with standard Python only."""

import csv
import json
import sys
from collections import Counter
from dataclasses import asdict
from itertools import product
from pathlib import Path

from multi import Prices, Solver, blocks, replay
from oracle import full


def write(path, cols, rows):
    with path.open("w", newline="") as handle:
        w = csv.writer(handle, lineterminator="\n")
        w.writerow(cols.split())
        w.writerows(rows)


def check(c, s, q, raw=False):
    f, v = s.values(q)
    assert v <= f <= (q + 1) * v
    if q:
        pf, pv = s.values(q - 1)
        assert f <= pf and v <= pv
        if q >= c.n:
            assert (f, v) == (pf, pv)
    edge = max([0] + [min(x, y) - z for x, y, z in zip(c.early, c.early[1:], c.fees)])
    m = min(c.early, default=0)
    a = min(c.fees, default=0)
    assert f - v <= q * min(edge, max(0, v - m - 2 * a))
    r = (c.n - 1).bit_length() if c.n else 0
    if r <= q:
        assert f - v <= r * max(c.fees, default=0)
    if raw:
        assert (f, v) == tuple(full(c, q, x) for x in (False, True)), (c, q, f, v)
    return f, v


def grid(out):
    # The first two alphabets match the discovery search. The final
    # one allows the two query positions on a path to cost differently.
    designs = [
        ("binary", ((0, 10), (1, 10)), (0,), 10),
        ("fallback", ((1, 6), (0, 6), (6, 1)), (0,), 7),
        ("priced", ((1, 5), (3, 7), (2, 1)), (0, 1), 5),
    ]
    rows = []
    total = Counter()
    for label, alphabet, fees, end in designs:
        for n in range(1, end + 1):
            counts = [Counter() for _ in range(4)]
            for terms in product(alphabet, repeat=n):
                t, p = zip(*terms)
                for b in product(fees, repeat=n - 1):
                    c = Prices(t, p, b)
                    s = Solver(c, 3)
                    total["tables"] += 1
                    for q, st in enumerate(counts):
                        raw = n <= 3 or (label == "binary" and n == 4)
                        f, v = check(c, s, q, raw)
                        info = Counter(
                            tested=1,
                            strict=f > v,
                            above_two=f > 2 * v,
                            tight=(v > 0 and f == (q + 1) * v),
                            raw=int(raw),
                        )
                        st.update(info)
                        total.update(info)
            for q, st in enumerate(counts):
                rows.append(
                    [
                        label,
                        n,
                        q,
                        *[
                            st[k]
                            for k in ("tested", "strict", "above_two", "tight", "raw")
                        ],
                    ]
                )
        print(label, dict(total), flush=True)
    write(
        out / "grid.csv",
        "alphabet n q tested strict above_two tight_positive_denominator raw",
        rows,
    )
    return dict(total)


def patterns(out):
    rows = []
    saved = {}
    paths = raw = 0
    cases = [
        ("empty", Prices((), (), ()), 3),
        ("paid_plateau", Prices((3, 0, 2, 2), (9,) * 4, (1,) * 3), 5),
        ("all_positive_plateau", Prices((2, 2, 1, 2, 1, 2), (6,) * 6, (1,) * 5), 6),
        ("old_seven", Prices((3,) * 7, (12, 4, 4, 12, 4, 4, 12), (1,) * 6), 7),
        (
            "fallback_gap",
            Prices(((1, 4, 1, 0) * 4)[:-1], ((4, 1, 4, 4) * 4)[:-1], (0,) * 14),
            5,
        ),
        ("one_free", blocks(1), 4),
        ("two_free", blocks(2), 6),
        ("two_positive", blocks(2, 100, 1, 1), 6),
        ("three_free", blocks(3), 7),
        ("three_positive", blocks(3, 100, 1, 1), 7),
        ("four_free", blocks(4), 4),
        ("four_positive", blocks(4, 100, 1, 1), 4),
    ]
    for name, c, limit in cases:
        solver = Solver(c, limit)
        print(name, c.n, flush=True)
        if c.n <= 19:
            saved[name] = dict(prices=asdict(c), policies={})
        for q in range(limit + 1):
            use = c.n <= 7 or (c.n <= 19 and q == 2)
            f, v = check(c, solver, q, use)
            raw += int(use)
            item = {}
            measures = []
            for mix, opt in enumerate((f, v)):
                plan = solver.policy(q, bool(mix))
                size, asked, late = replay(c, q, bool(mix), plan, opt)
                paths += size
                measures.extend((asked, late))
                if c.n <= 19:
                    item["mix" if mix else "first"] = plan
            if c.n <= 19:
                saved[name]["policies"][q] = item
            rows.append([name, c.n, q, f, v, f - v, *measures, int(use)])
        if name == "two_positive":
            assert solver.values(2) == (301, 104)
        if name == "two_free":
            assert [solver.values(i) for i in range(5)] == [
                (3, 3),
                (3, 2),
                (3, 1),
                (2, 1),
                (1, 1),
            ]
        if name.endswith("_free"):
            q = {"one": 1, "two": 2, "three": 3, "four": 4}[name.split("_")[0]]
            assert solver.values(q) == (q + 1, 1)
    write(
        out / "cases.csv",
        "name n q first mix saving max_asks_first late_paths_first max_asks_mix late_paths_mix raw",
        rows,
    )
    (out / "trees.json").write_text(json.dumps(saved, separators=(",", ":")) + "\n")
    return dict(instances=len(rows), raw=raw, paths=paths)


def scaled(out):
    rows = []
    for q in range(4):
        for T in (1, 2, 5, 10, 100, 1000):
            for m in (0, 1):
                c = blocks(q, T, m, m)
                s = Solver(c, q)
                f, v = check(c, s, q)
                assert f >= (q + 1) * T and T <= v <= T + 2 * q * m
                if m == 0:
                    assert f == (q + 1) * T and v == T
                else:
                    assert all(0 < x < y for x, y in zip(c.early, c.late))
                rows.append([q, c.n, T, m, m, f, v, int(f > 2 * v), (q + 1) * v - f])
    write(out / "scaling.csv", "q n T separator fee first mix above_two deficit", rows)
    return dict(tested=len(rows), above_two=sum(row[-2] for row in rows))


def structured(out):
    # Search all 1..5 identical runs of length 1..5, separated by a free probe.
    rows = []
    for count, length in product(range(1, 6), repeat=2):
        t = (((1,) * length + (0,)) * count)[:-1]
        n = len(t)
        c = Prices(t, (10,) * n, (0,) * (n - 1))
        f, v = check(c, Solver(c, 2), 2)
        rows.append([n, count, length, f, v, int(f > 2 * v)])
    rows.sort()
    write(out / "structured.csv", "n runs length first mix above_two", rows)
    return dict(
        tested=len(rows),
        above_two=sum(r[-1] for r in rows),
        first_hit=next(r for r in rows if r[-1]),
    )


def homogeneous(out):
    rows = []
    for n in range(1, 13):
        counts = Counter()
        for t, p, a in product((0, 1, 3), (0, 2, 12), (0, 1, 3)):
            c = Prices((t,) * n, (p,) * n, (a,) * (n - 1))
            s = Solver(c, 5)
            for q in range(6):
                # For i questions, the largest leaf size is ceil(n / 2^i).
                # Its bit length is ceil(log2(size+1)).
                expected = min(
                    [p]
                    + [
                        i * a + ((n + 2**i - 1) // (2**i)).bit_length() * t
                        for i in range(q + 1)
                    ]
                )
                f, v = check(c, s, q)
                assert f == v == expected
                counts.update(tested=1, strict=int(f > v))
        rows.append([n, counts["tested"], counts["strict"]])
    write(out / "uniform.csv", "n checked strict", rows)
    return sum(row[1] for row in rows)


def main(out):
    if not __debug__:
        raise RuntimeError("assertions must be enabled")
    out.mkdir(exist_ok=True, parents=True)
    summary = dict(
        grid=grid(out),
        structured=structured(out),
        uniform=homogeneous(out),
        scale=scaled(out),
        cases=patterns(out),
    )
    print(summary)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "results"))
