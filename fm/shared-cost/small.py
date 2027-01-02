"""Recheck counterexamples and every scope table in specified small universes."""

from itertools import product

from check import audit
from game import Model, charges, indices, save


def price(blocks):
    return charges(
        tuple(
            (1 << i) | sum(1 << (j + 3) for j, s in enumerate(blocks) if s >> i & 1)
            for i in range(3)
        ),
        (1, 1, 1) + (5,) * len(blocks),
    )


def row(g, name):
    ps = g.curve()
    audit(g, ps)
    limit = g.exact_unlimited()
    assert ps[-1].peak == limit
    forced = g.safe_prefix()
    output = []
    for r, p in enumerate(ps):
        if not p:
            continue
        old = g.old_solver(r)
        val = max(old(i)[1] - g.t[i] for i in range(len(g.rows)))
        fix = g.verify(g.solve(r, g.old_prefix()), r)
        use = g.verify(g.solve(r, forced), r)
        assert p.peak <= use <= p.peak + g.overhead(forced) <= 2 * p.peak
        output.append(
            {
                "example": name,
                "r": r,
                "free": limit,
                "exact": p.peak,
                "old": val,
                "old_prefix_exact_tail": fix,
                "revised": use,
                "extra_bound": g.overhead(forced),
            }
        )
    return output


def examples():
    out = []
    for cost in (1, 2, 4, 5, 10, 100, 1000):
        g = Model((1, 7), charges((9, 10, 4), (1, 1, 1, cost)))
        rows = row(g, "setup-" + str(cost))
        assert rows[1]["exact"] == 2 and rows[1]["old_prefix_exact_tail"] == cost + 1
        out.extend(rows)
    c = charges((1, 10, 12), (1, 3, 7, 4))
    for name, req, pred in [
        ("layered", (1, 1, 1, 1, 1, 3, 5, 7), (0, 1, 1)),
        ("same-gate", (1, 1, 1, 7), (0, 1, 1)),
        ("chain", (1, 1, 1, 7), (0, 1, 2)),
        ("independent", (1, 3, 5, 7), (0, 1, 1)),
    ]:
        out.extend(row(Model(req, c, pred), name))
    out.extend(
        row(Model((1, 1, 1, 7), charges((1, 10, 12), (8, 1, 2, 1))), "expensive-core")
    )
    save("examples", out)
    # A prerequisite order alone does not change feasibility. A restriction
    # on outcomes can remove the obstruction if both faults cannot co-occur.
    for xs in [None, (1, 3, 5, 7), (3, 5, 7), (7,)]:
        g = Model((1, 3, 5, 7), c, (0, 1, 1), xs)
        assert (g.solve(0) is None) == (xs is None or 1 in xs)
    # No single-failure witnesses: x=000 or 111. One check reveals all.
    tied = Model((7, 7), price(()), valid=(0, 7))
    assert tied.solve(0).peak == 0 and Model((7, 7), price(())).exact_unlimited() == 2
    assert tied.verify(tied.solve(0, (0, 1)), 0) == 0


def sweep(m, blocks, pred):
    c = price(blocks)
    totals = {
        "tables": 0,
        "budgets": 0,
        "infeasible": 0,
        "positive": 0,
        "zeros_failed_old": 0,
        "over2_old": 0,
        "over2_old_prefix": 0,
        "exact_revised": 0,
        "forced": 0,
        "tier_stronger": 0,
        "distinct_steps": 0,
    }
    oldRatio = newRatio = 0
    for req in product(range(8), repeat=1 << m):
        g = Model(req, c, pred)
        ps = g.curve()
        L = g.exact_unlimited()
        assert ps[-1].peak == L
        first = next(i for i, p in enumerate(ps) if p)
        # For one or two bits, only a singleton exception can require slack.
        assert first == int(
            m == 2 and any(sum((x & s) == s for s in req) in (1, 3) for x in range(8))
        )
        totals["tables"] += 1
        totals["infeasible"] += first
        totals["distinct_steps"] += len({p.peak for p in ps if p}) >= 3
        basic = max(
            c[g.cl[s]] - max((g.cold[i] for i in indices(s)), default=0) for s in req
        )
        assert basic <= L
        totals["tier_stronger"] += basic < L
        fp = g.safe_prefix()
        for r in range(first, m + 1):
            p = ps[r]
            assert p and p.peak == g.verify(p, r) and p.peak >= L
            old = g.old_solver(r)
            carry = max(old(i)[1] - t for i, t in enumerate(g.t))
            lock = g.verify(g.solve(r, g.old_prefix()), r)
            use = g.verify(g.solve(r, fp), r)
            assert p.peak <= use <= p.peak + g.overhead(fp) <= 2 * p.peak
            assert p.peak <= lock and p.peak <= carry
            totals["budgets"] += 1
            totals["positive"] += p.peak > 0
            totals["zeros_failed_old"] += p.peak == 0 and carry > 0
            totals["over2_old"] += carry > 2 * p.peak
            totals["over2_old_prefix"] += lock > 2 * p.peak
            totals["exact_revised"] += use == p.peak
            totals["forced"] += bool(fp)
            if p.peak:
                oldRatio = max(oldRatio, carry / p.peak)
                newRatio = max(newRatio, use / p.peak)
    return {
        "m": m,
        "blocks": "/".join(map(str, blocks)) or "-",
        "pred": "".join(map(str, pred)),
        **totals,
        "worst_old_positive": oldRatio,
        "worst_revised_positive": newRatio,
    }


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    examples()
    rows = []
    for p, q in product(range(2), range(4)):
        if (p, q) == (1, 3):
            continue
        for blocks in [(), (3,), (5,), (6,), (7,), (3, 6)]:
            rows.append(sweep(1, blocks, (0, p, q)))
    for blocks, pred in [((3,), (0, 0, 0)), ((3, 6), (0, 1, 1))]:
        rows.append(sweep(2, blocks, pred))
    save("small", rows)
    print({k: sum(t[k] for t in rows) for k in list(rows[0])[3:-2]})
