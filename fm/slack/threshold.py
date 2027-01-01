"""Linear-time optimal policy for a core check and one threshold-gated check."""

from itertools import product

from enumerate_slack import save


def solve(m, s, r, observe):
    """observe(0) runs the core, observe(1) the costly check, 2+i asks person i."""
    if not 1 <= s <= m or r < max(s - 1, m - s):
        raise ValueError("invalid threshold or insufficient slack")
    if not observe(0):
        return False
    test_first = r < m
    if test_first and observe(1):
        return True
    yes = 0
    for i in range(m):
        yes += observe(2 + i)
        if yes >= s:
            return not test_first and bool(observe(1))
        if yes + m - i - 1 < s:
            return True
    raise AssertionError


def main():
    if not __debug__:
        raise ValueError("enable assertions")
    rows = []
    for m in range(1, 9):
        for s in range(1, m + 1):
            for r in range(max(s - 1, m - s), m + 1):
                peak = extra = 0
                for w in product((0, 1), repeat=m + 2):
                    a, x, *b = w
                    path = []

                    def observe(i, w=w, path=path):
                        path.append(i)
                        return w[i]

                    on = sum(b) >= s
                    assert solve(m, s, r, observe) == (a and (not on or x))
                    assert len(path) == len(set(path))
                    qmin = (s if on else m - s + 1) if a and not x else 0
                    tmin = 1 if not a or not on else 100 + x
                    peak = max(peak, (0 in path) + 100 * (1 in path) - tmin)
                    extra = max(extra, sum(i >= 2 for i in path) - qmin)
                assert extra <= r and peak == (100 if r < m else 1)
                rows.append(
                    {
                        "bits": m,
                        "threshold": s,
                        "budget": r,
                        "extra": extra,
                        "peak": peak,
                    }
                )
    print(len(rows), "optimal threshold schedules checked")
    save("schedules", rows)


if __name__ == "__main__":
    main()
