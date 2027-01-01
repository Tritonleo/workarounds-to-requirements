"""Replace the componentwise median by each of the nine past price vectors."""

from audit import TESTS, get, make, verdict, worlds
from enumerate_slack import save
from planner import Contract


def peak(c, k, r, tail):
    p = c.plan(tail, r)
    worst = 0
    for w in worlds(k):
        label, path = p.run(w.__getitem__)
        assert label == verdict(k, w)
        fee = sum(c.fees[i] for i in path if i < c.n)
        rule = c.policies[c.b.index(w[c.n :])]
        bad = [c.fees[i] for i, v in enumerate(rule) if v is not None and v != w[i]]
        floor = (
            min(bad)
            if bad
            else sum(c.fees[i] for i, v in enumerate(rule) if v is not None)
        )
        worst = max(worst, fee - floor)
    return worst


def main():
    if not __debug__:
        raise ValueError("enable assertions")
    times = get("times")["ns"]
    rows = []
    for k in TESTS:
        model = make(k, "early_ns")
        r = model.minimum_slack()
        for j in range(9):
            fees = tuple(times[k]["early"][t][j] for t in TESTS[k])
            c = Contract(model.domain, model.policies, fees)
            line = [peak(c, k, u, c.n) for u in range(r, c.m + 1)]
            actual = peak(c, k, r, c.reserve())
            assert line[-1] == c.lower() and line[0] <= actual <= 2 * line[0]
            rows.append(
                {
                    "case": k,
                    "round": j + 1,
                    "minimum": r,
                    "opt": line[0],
                    "auto": actual,
                    "at_one": line[1 - r],
                    "unlimited": line[-1],
                    "r_for_exact": r + line.index(line[-1]),
                }
            )
        s = rows[-9:]
        print(
            k,
            sum(x["opt"] == x["auto"] for x in s),
            round(max(x["auto"] / x["opt"] for x in s), 4),
            [x["r_for_exact"] for x in s],
            round(max(x["at_one"] / x["unlimited"] for x in s), 4),
        )
    save("sensitivity", rows)


if __name__ == "__main__":
    main()
