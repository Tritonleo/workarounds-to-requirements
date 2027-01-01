"""Independent threshold feasibility checks for all reported optimal tree costs."""

import csv
from functools import cache
from itertools import product
from statistics import median

from cases import ROOT, read

# cases has linked the frozen model directory.
# isort: split
from spec import QUESTIONS, TESTS, domains
from verify import independent


def rows_of(name):
    with (ROOT / "results" / (name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


def possible(domain, fees, qcap, tcap, verdicts):
    n = len(fees)

    @cache
    def win(known):
        ids = tuple(
            w
            for w in verdicts
            if all(x == -1 or x == v for x, v in zip(known, w, strict=True))
        )
        if not ids:
            return True
        q = sum(x != -1 for x in known[n:])
        t = sum(c for x, c in zip(known[:n], fees, strict=True) if x != -1)
        if any(qcap[w] < q or tcap[w] < t for w in ids):
            return False
        if len({verdicts[w] for w in ids}) == 1:
            return True
        for j, x in enumerate(known):
            if x == -1 and all(
                win(known[:j] + (v,) + known[j + 1 :]) for v in domain[j]
            ):
                return True
        return False

    ok = win((-1,) * len(domain))
    win.cache_clear()
    return ok


def main():
    if not __debug__:
        raise ValueError("enable assertions")
    times = read("times")["ns"]
    rows = rows_of("worlds")
    checks = 0
    for row in rows_of("trees"):
        k = row["case"]
        domain = domains(k) + [range(2)] * len(QUESTIONS[k])
        verdicts = {w: independent(k, w) for w in product(*domain)}
        fees = [
            1 if row["price"] == "unit" else median(times[k]["early"][name])
            for name in TESTS[k]
        ]
        data = {
            tuple(map(int, r["tests"] + r["policy"])): r
            for r in rows
            if r["case"] == k and r["price"] == row["price"]
        }
        assert data.keys() == verdicts.keys()
        slack = int(row["extra_q"])
        qcap = {w: int(r["q"]) + slack for w, r in data.items()}
        for field in ["uniform_extra", "search_extra"]:
            lower = {}
            for w, r in data.items():
                curve = list(map(int, r["curve"].split("/")))
                lower[w] = (
                    int(r["t"])
                    if field == "uniform_extra"
                    else curve[min(slack, len(curve) - 1)]
                )

            def test(
                excess,
                lower=lower,
                domain=domain,
                fees=fees,
                qcap=qcap,
                verdicts=verdicts,
            ):
                return possible(
                    domain,
                    fees,
                    qcap,
                    {w: c + excess for w, c in lower.items()},
                    verdicts,
                )

            if row[field] == "inf":
                assert not test(sum(fees))
            else:
                assert test(int(row[field])) and not test(int(row[field]) - 1)
            checks += 1
    print("Verified", checks, "optimality or infeasibility claims from scratch.")


if __name__ == "__main__":
    main()
