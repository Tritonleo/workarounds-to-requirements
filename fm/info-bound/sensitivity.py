"""Test early-version price and contract sensitivity. No resampling of worlds."""

from statistics import median

from cases import TESTS, certificate, observed, read, table, worlds


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    answers, raw, ns = read("answers"), read("raw"), read("times")["ns"]
    out = []
    for k, tests in TESTS.items():
        for relaxed in [False, True] if k == "1105" else [False]:
            w = observed(k, raw[k]["early"]["raw"], answers[k], narrow=relaxed)
            for rep in ["unit", "median", *range(9)]:
                prices = [ns[k]["early"][name] for name in tests]
                fees = [
                    1 if rep == "unit" else median(v) if rep == "median" else v[rep]
                    for v in prices
                ]
                q, t, c, _, s = certificate(k, w, worlds(k), fees)
                out.append(
                    {
                        "case": k,
                        "relaxed": int(relaxed),
                        "sample": rep,
                        "q": q,
                        "t": t,
                        "at_q": c[0],
                        "extra": c[0] - t,
                        "probes": " ".join(tests[i] for i in s),
                    }
                )
    table("sensitivity", out)
    for k in TESTS:
        d = [
            r["extra"]
            for r in out
            if r["case"] == k and r["relaxed"] == 0 and isinstance(r["sample"], int)
        ]
        print(k, sum(x > 0 for x in d), "of 9 positive", min(d), max(d))


if __name__ == "__main__":
    main()
