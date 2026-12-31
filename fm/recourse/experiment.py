"""Rebuild all deterministic tables. The slow oracle and reduced solver share
instance definitions but not decision recurrences. No external data needed."""

import csv
import json
import sys
from dataclasses import asdict, replace
from itertools import product
from pathlib import Path

from game import Case, bits, replay, solve
from scan import chain, search
from threshold import add_dp, full_sets, threshold

MODES = ("fixed", "first", "mix")


def write(out, name, h, rows):
    with (out / name).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(h.split())
        w.writerows(rows)


def examples(out):
    seven = Case((1,) * 7, (3,) * 7, (12, 4, 4, 12, 4, 4, 12), (30,) * 7, q=1, fee=1)
    mixed = Case((1,) * 3, (1, 6, 1), (10, 7, 3), (15, 13, 4), cols=2)
    inversion = Case((1,) * 3, (3, 5, 2), (4, 10, 3), (5, 12, 4), cols=2, q=1, fee=1)
    keep = Case((1,) * 4, (3,) * 4, (4,) * 4, (17,) * 4, cols=2)
    five = Case((0,) * 5, (3, 6, 3, 6, 3), (9, 3, 9, 3, 9), (30,) * 5, q=1, fee=1)
    cases = [
        ("mixed", mixed, False),
        ("inversion", inversion, False),
        ("keep_only", keep, False),
        ("seven_hard", seven, True),
        ("seven_paid", seven, False),
        ("seven_cap6", replace(seven, cap=6), False),
        ("seven_uniform", replace(seven, warm=(4,) * 7), False),
        ("three_chain", Case((1,) * 3, (2,) * 3, (10,) * 3, (20,) * 3), False),
        ("five_hard", five, True),
        ("five_paid", five, False),
    ]
    plans = {}
    rows = []
    for label, c, hard in cases:
        item = dict(case=asdict(c), hard=hard)
        values = []
        for mode in MODES:
            v, p = solve(c, mode, hard)
            num = replay(c, mode, v, p, hard)
            item[mode] = dict(value=v, plan=p, paths=num)
            values.append(v)
        if not hard:
            assert add_dp(c) == values[0]
        rows.append([label, *values, num])
        plans[label] = item
        print(label, values, flush=True)
    write(out, "examples.csv", "name fixed first mix paths_per_mode", rows)
    (out / "trees.json").write_text(json.dumps(plans, separators=(",", ":")) + "\n")
    write(
        out,
        "retention.csv",
        "mask rows cost",
        [
            [k, "+".join(str(i + 1) for i in bits(k)) or "-", v]
            for k, v in sorted(full_sets(inversion).items())
        ],
    )
    assert rows[-2][1:4] == [13, 10, 10] and rows[-1][1:4] == [9, 9, 7]
    assert threshold(mixed) == (10, 7, 3, 1)
    assert list(rows[4][1:4]) == [18, 16, 15]
    assert list(rows[3][1:4]) == [20, 16, 16]


def seven_scan(out):
    # Exhaustive finite alphabet. Recheck every case at K=all using the full
    # world solver (allows arbitrary post-reveal tests), not the chain recurrence.
    rows = search()
    write(out, "scan.csv", "n cases strict created", rows)
    checks = paths = 0
    hits = []
    for n in range(1, 8):
        for t in (1, 2, 3):
            for L in product((t + 1, 4 * t), repeat=n):
                c = Case((0,) * n, (t,) * n, L, L, q=1, fee=1)
                vs = []
                for mode in ("first", "mix"):
                    v, p = solve(c, mode, onlyK=c.all)
                    assert v == chain(n, t, L, 1, mode == "mix")
                    paths += replay(c, mode, v, p)
                    vs.append(v)
                    checks += 1
                if vs[0] > vs[1]:
                    hits.append([t, list(L), *vs])
    assert hits == [[3, [12, 4, 4, 12, 4, 4, 12], 9, 8]]
    phase = []
    for t in range(1, 6):
        for fee in range(0, 2 * t + 1):
            for w in range(t, 4 * t + 1):
                L = (4 * t, w, w, 4 * t, w, w, 4 * t)
                a, b = (chain(7, t, L, fee, m) for m in (False, True))
                assert a == 3 * t and b == min(3 * t, t + fee + w)
                phase.append([t, fee, w, a, b, a - b])
    write(out, "phase.csv", "early query warm first mix gap", phase)
    return dict(
        instances=sum(r[1] for r in rows),
        values=checks,
        replayed=paths,
        hits=hits,
        phase=len(phase),
        strict=sum(r[-1] > 0 for r in phase),
    )


def compare(out):
    # (retention, early, retained late, lost late)
    alphabet = [(1, 1, 3, 5), (0, 2, 2, 6), (2, 2, 5, 8)]
    regimes = [
        (0, 0, 0, 0, 0, 0),
        (0, 0, 1, 1, 0, 0),
        (0, 0, 2, 1, 1, 1),
        (1, 1, 1, 1, 0, 1),
        (1, 0, 1, 0, 1, 1),
    ]
    rows = []
    paths = 0
    for n in range(1, 5):
        for cols, family in [(1, "chain"), (2, "chain"), (1, "free")]:
            joint = n <= 2 * cols or family == "free"
            for ix in product(range(len(alphabet)), repeat=n):
                r, t, w, l = zip(*(alphabet[j] for j in ix))
                for z, (q0, d, q, f, cut, setup) in enumerate(regimes):
                    c = Case(
                        r, t, w, l, cols, q, f, n - cut, q0, d, setup, setup, family
                    )
                    values = []
                    for mode in MODES:
                        v, p = solve(c, mode)
                        paths += replay(c, mode, v, p)
                        values.append(v)
                    assert values[0] >= values[1] >= values[2]
                    assert add_dp(c) == values[0], (c, values)
                    if joint:
                        assert values[0] == values[2], (c, values)
                    if q0 == 0 and q == 0:
                        assert threshold(c)[0] == values[0]
                    rows.append(
                        [n, cols, family, "".join(map(str, ix)), z, int(joint), *values]
                    )
            print(n, cols, family, len(rows), flush=True)
    write(out, "grid.csv", "rows cols family types regime common fixed first mix", rows)
    return dict(
        instances=len(rows),
        common=sum(x[5] for x in rows),
        replayed=paths,
        read_gain=sum(x[6] > x[7] for x in rows),
        interleave_gain=sum(x[7] > x[8] for x in rows),
    )


def clipped(out):
    rows = []
    for n in range(1, 5):
        for q0, d, q, cap in [
            (0, 0, 0, n),
            (0, 0, 1, n),
            (1, 0, 1, n - 1),
            (1, 1, 1, n),
        ]:
            c = Case((1,) * n, (2,) * n, (9,) * n, (9,) * n, 1, q, 1, cap, q0, d)
            for mode in MODES:
                h, _ = solve(c, mode, True)
                for x in (0, 2, 5, 8, 11, 15):
                    v, _ = solve(replace(c, cold=(x,) * n, warm=(x,) * n), mode)
                    assert v == min(h, x)
                    rows.append([n, q0, d, q, cap, mode, h, x, v])
    write(
        out,
        "clip.csv",
        "n provisional drift questions cap mode hard fallback optimum",
        rows,
    )
    return len(rows)


def levels(out):
    rows = []
    for fee, warm in product((0, 2, 3, 5, 7), (3, 7, 10, 15)):
        for cold in (warm, warm + 4, 24):
            c = Case((1,) * 4, (3,) * 4, (warm,) * 4, (cold,) * 4, cols=2, q=2, fee=fee)
            hard = min(12, fee + 6, 2 * fee + 3)
            predicted = min(cold, 4 + warm, 4 + hard)
            assert solve(replace(c, r=(0,) * 4), "mix", True, c.all)[0] == hard
            assert add_dp(c) == predicted
            for mode in MODES:
                v, p = solve(c, mode)
                assert v == predicted
                replay(c, mode, v, p)
            rows.append(
                [
                    fee,
                    warm,
                    cold,
                    hard,
                    4 + warm,
                    4 + hard,
                    predicted,
                    int(predicted < min(cold, 4 + warm)),
                ]
            )
    write(
        out,
        "levels.csv",
        "fee warm cold hard_suffix keep_wait verify optimum strict",
        rows,
    )
    return dict(instances=len(rows), strict=sum(row[-1] for row in rows))


def main(out):
    assert __debug__
    out.mkdir(parents=True, exist_ok=True)
    examples(out)
    summary = dict(
        levels=levels(out),
        clip=clipped(out),
        scan=seven_scan(out),
        comparison=compare(out),
    )
    print(summary)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "results"))
