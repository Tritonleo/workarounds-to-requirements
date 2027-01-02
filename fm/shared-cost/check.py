"""Independent budget decision procedure on complete rows and closed test subsets."""

from functools import cache


def floor_check(g):
    closed = [s for s, v in enumerate(g.cl) if s == v]
    for i, (x, b) in enumerate(g.rows):
        contrary = [
            (x ^ u, b ^ v) for j, (u, v) in enumerate(g.rows) if g.y[j] != g.y[i]
        ]
        qc = min(
            z.bit_count()
            for z in range(1 << g.m)
            if all(a or (d & z) for a, d in contrary)
        )
        tc = min(g.cost[z] for z in closed if all(d or (a & z) for a, d in contrary))
        assert qc == g.q[i] and tc == g.t[i]


def possible(g, r, limit):
    """Check a proposed pair of caps by AND/OR reachability, no objective scores."""

    @cache
    def can(seen, values):
        rows = [i for i, o in enumerate(g.obs) if o & seen == values]
        if not rows:
            return True
        count = (seen >> g.n).bit_count()
        paid = g.cost[seen % (1 << g.n)]
        if any(count > g.q[i] + r or paid > g.t[i] + limit for i in rows):
            return False
        if all(g.y[i] == g.y[rows[0]] for i in rows):
            return True
        for j in reversed(range(g.m + g.n)):
            mask = 1 << j
            if seen & mask or (j < g.n and g.cl[mask] & ~(seen | mask)):
                continue
            if can(seen | mask, values | mask) and can(seen | mask, values):
                return True
        return False

    result = can(0, 0)
    can.cache_clear()
    return result


def audit(g, ps):
    floor_check(g)
    for r, p in enumerate(ps):
        if p is None:
            assert not possible(g, r, g.cost[-1])
        else:
            assert possible(g, r, p.peak) and not possible(g, r, p.peak - 1)
            assert g.verify(p, r) == p.peak
