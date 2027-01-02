"""Additional reviewer controls. Python 3.12, no network. Does not change the archived solvers."""

import csv
import sys
from functools import cache
from io import StringIO
from itertools import permutations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "shared-cost"))
from bench import ACTIONS
from cases import CASES, SCOPES, load_builds, make, obs, prices
from check import audit
from game import Model, charges, union
from small import price


def save(key, rows):
    buf = StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    p = HERE / "evidence" / (key + ".csv")
    if "--record" in sys.argv:
        p.write_text(buf.getvalue())
    else:
        assert p.read_text() == buf.getvalue(), p


def ordered(g, r, perm, *, skip):
    """Optimize question timing, allowing only forward moves in the fixed test order.
    If skip=False, no intervening test can be skipped before stopping.
    """
    n = g.n

    @cache
    def dp(seen, bits):
        pending = [j for j, w in enumerate(g.obs) if w & seen == bits]
        spent = g.cost[seen % (1 << n)]
        asks = (seen >> n).bit_count()
        if any(asks > r + g.q[j] for j in pending):
            return None
        if len({g.y[j] for j in pending}) == 1:
            return max(spent - g.t[j] for j in pending)
        last = max((k for k, i in enumerate(perm) if seen >> i & 1), default=-1)
        next_tests = perm[last + 1 :] if skip else perm[last + 1 : last + 2]
        best = None
        for i in (*next_tests, *range(n, n + g.m)):
            bit = 1 << i
            if seen & bit or (i < n and g.pred[i] & ~seen):
                continue
            # The full cube always supplies both children.
            lo = dp(seen | bit, bits)
            if lo is None:
                continue
            hi = dp(seen | bit, bits | bit)
            if hi is not None and (best is None or max(lo, hi) < best):
                best = max(lo, hi)
        return best

    val = dp(0, 0)
    dp.cache_clear()
    return val


def legal(g, p):
    seen = 0
    for i in p:
        if g.pred[i] & ~seen:
            return False
        seen |= 1 << i
    return True


def orders(logs):
    out = []
    for case in CASES:
        name = case["project"]
        for scope in SCOPES:
            g = make(prices(logs[name, "base"][0]), scope)
            perms = [p for p in permutations(range(g.n)) if legal(g, p)]
            assert len(perms) == 20 and g.order in perms
            for r, p in enumerate(g.curve()):
                if p is None:
                    continue
                for perm in perms:
                    mandatory = ordered(g, r, perm, skip=False)
                    skipping = ordered(g, r, perm, skip=True)
                    batch = g.solve(r, perm).peak
                    assert p.peak <= skipping <= mandatory <= batch
                    out.append(
                        {
                            "project": name,
                            "scope": scope,
                            "r": r,
                            "order": "".join(ACTIONS[i] for i in perm),
                            "cold": int(g.order == perm),
                            "exact": p.peak,
                            "ordered_skip": skipping,
                            "ordered_no_skip": mandatory,
                            "questions_last": batch,
                        }
                    )
    save("orders", out)
    print("Checked", len(out), "order comparisons")


def support(logs):
    rows = []
    for case in CASES:
        name = case["project"]
        base = prices(logs[name, "base"][0])
        past = {obs(logs[name, stage][1]) for stage in ("base", "new")}
        for x in sorted(set(range(32)) - past):
            g = make(base, valid=past | {x})
            line = g.curve()
            audit(g, line)
            lo = next(i for i, p in enumerate(line) if p)
            opt = next(i for i, p in enumerate(line) if p and p.peak == line[-1].peak)
            assert lo == int(x & 1 == 1 and x & 6 != 6 and x & 24 != 24)
            rows.append(
                {
                    "project": name,
                    "added": f"{x:05b}"[::-1],
                    "r_min": lo,
                    "r_opt": opt,
                    "e0": "inf" if lo else line[0].peak,
                    "e1": line[1].peak,
                    "e2": line[2].peak,
                }
            )
    save("support", rows)
    print("Verified", len(rows), "extended supports")


def trace_bound(g, r):
    """Optimize the all-pass lower bound over question trees of depth <= r."""

    @cache
    def visit(bs, d):
        scopes = [g.req[b] for b in bs]
        value = g.cost[g.cl[union(scopes)]] - min(g.cost[g.cl[s]] for s in scopes)
        if d and value:
            for i in range(g.m):
                l = tuple(b for b in bs if b >> i & 1)
                h = tuple(b for b in bs if not (b >> i & 1))
                if l and h:
                    value = min(value, max(visit(l, d - 1), visit(h, d - 1)))
        return value

    result = visit(tuple(range(len(g.req))), r)
    visit.cache_clear()
    return result


def trace_cases(logs):
    c = charges((1, 10, 12), (1, 3, 7, 4))
    gs = [
        ("layered-fork", Model((1, 1, 1, 1, 1, 3, 5, 7), c, (0, 1, 1))),
        ("separate-fork", Model((1, 3, 5, 7), c, (0, 1, 1))),
        ("expensive-core", Model((1, 1, 1, 7), charges((1, 10, 12), (8, 1, 2, 1)))),
    ]
    for case in CASES:
        name = case["project"]
        for scope in SCOPES:
            gs.append((name + "-" + scope, make(prices(logs[name, "base"][0]), scope)))
    rows = []
    for key, g in gs:
        for r, p in enumerate(g.curve()):
            if p is not None:
                a = trace_bound(g, r)
                lower = max(a, g.exact_unlimited())
                assert lower <= p.peak
                rows.append(
                    {
                        "case": key,
                        "r": r,
                        "trace": a,
                        "floor": g.exact_unlimited(),
                        "lower": lower,
                        "exact": p.peak,
                    }
                )
    save("trace", rows)


def gap_family():
    rows = []
    for k in [*range(4, 65), 100, 1000, 1000000]:
        g = Model((1, 1, 1, 7), charges((1, 10, 12), (k, 1, 2, 1)))
        ps = g.curve()
        audit(g, ps)
        a = trace_bound(g, 1)
        assert ps[0] is None and ps[1].peak == k + 1
        assert a == g.exact_unlimited() == ps[2].peak == 4
        rows.append(
            {
                "K": k,
                "A1": a,
                "L": g.exact_unlimited(),
                "E1": ps[1].peak,
                "E2": ps[2].peak,
            }
        )
    save("gap", rows)
    print("Audited", len(rows), "instances of the independent-core family")


def synthetic():
    # Reuse the exact model grid, without inheriting the conclusions.
    reports = []
    with (HERE.parent / "shared-cost" / "results" / "small.csv").open() as stream:
        configs = list(csv.DictReader(stream))
    for cfg in configs:
        m = int(cfg["m"])
        fees = price(
            () if cfg["blocks"] == "-" else tuple(map(int, cfg["blocks"].split("/")))
        )
        pred = tuple(map(int, cfg["pred"]))
        n = exact = win = tie = lose = bad = positive_bad = 0
        witness = ""
        trace_tight = floor_tight = stronger = 0
        cold_exact = locked_exact = 0
        gap = ""
        for req in product(range(8), repeat=1 << m):
            g = Model(req, fees, pred)
            for r, p in enumerate(g.curve()):
                if p is None:
                    continue
                n += 1
                old = g.old_solver(r)
                cold_exact += max(old(i)[1] - t for i, t in enumerate(g.t)) == p.peak
                locked_exact += g.solve(r, g.old_prefix()).peak == p.peak
                a = trace_bound(g, r)
                floor = g.exact_unlimited()
                lb = max(floor, a)
                assert lb <= p.peak
                floor_tight += floor == p.peak
                trace_tight += lb == p.peak
                stronger += a > floor
                if not gap and lb < p.peak and all(req):
                    gap = f"{req}/{r}/{floor}/{a}/{p.peak}"
                fixed = ordered(g, r, g.order, skip=True)
                revised = g.solve(r, g.safe_prefix()).peak
                assert fixed >= p.peak and p.peak <= revised <= 2 * p.peak
                exact += fixed == p.peak
                win += revised < fixed
                tie += revised == fixed
                lose += revised > fixed
                bad += fixed > 2 * p.peak
                positive_bad += fixed > 2 * p.peak > 0
                if (
                    not witness
                    and fixed > 2 * p.peak > 0
                    and all(req)
                    and revised < fixed
                ):
                    witness = f"{req}/{r}/{p.peak}/{fixed}/{revised}"
        assert n == int(cfg["budgets"]) == win + tie + lose
        reports.append(
            {
                "m": m,
                "blocks": cfg["blocks"],
                "pred": cfg["pred"],
                "n": n,
                "ordered_exact": exact,
                "prefix_better": win,
                "equal": tie,
                "prefix_worse": lose,
                "ordered_over_2x": bad,
                "ordered_over_2x_positive": positive_bad,
                "cold_exact": cold_exact,
                "locked_exact": locked_exact,
                "floor_tight": floor_tight,
                "combined_tight": trace_tight,
                "trace_stronger": stronger,
                "gap": gap,
                "example": witness,
            }
        )
    save("grid", reports)
    print({k: sum(r[k] for r in reports) for k in list(reports[0])[3:-2]})


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    data = load_builds()
    gap_family()
    trace_cases(data)
    support(data)
    orders(data)
    synthetic()
