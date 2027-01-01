"""Exhaust all labelled total Boolean functions, including constants and ignored bits."""

import json
import sys
from collections import Counter
from functools import cache
from pathlib import Path


def explore(tests, asks):
    n = tests + asks
    W = tuple(range(1 << n))
    actions = tuple(range(n))
    bits = tuple(sum(1 << w for w in W if (w >> i) & 1) for i in actions)
    T = (1 << tests) - 1
    obs = [
        [
            (
                sum(1 << z for z in W if not (z ^ w) & s),
                (s >> tests).bit_count(),
                (s & T).bit_count(),
                s,
            )
            for s in W
        ]
        for w in W
    ]
    universe = (1 << len(W)) - 1
    counts = Counter()
    examples = {}
    frontier = Counter()
    for f in range(universe + 1):
        counts["functions"] += 1
        used = all(any((f >> w ^ f >> (w ^ (1 << i))) & 1 for w in W) for i in actions)
        mono = all(
            not (f >> w) & 1 or all((f >> (w | (1 << i))) & 1 for i in actions)
            for w in W
        )
        corners = []
        mins = []
        for w in W:
            opposite = f if not (f >> w) & 1 else f ^ universe
            cert = [(a, t, s) for match, a, t, s in obs[w] if not match & opposite]
            q, at = min((a, t) for a, t, _ in cert)
            t = min(b for _, b, _ in cert)
            opts = [s for a, b, s in cert if (a, b) == (q, t)]
            corners.append(opts)
            mins.append((q, t))
            counts["worlds"] += 1
            counts["incompatible"] += int(at > t)
            frontier[at - t] += 1

            def example(name, f=f, w=w, q=q, t=t, at=at):
                if name not in examples:
                    examples[name] = {
                        "truth": "".join(str((f >> i) & 1) for i in W),
                        "input": w,
                        "q": q,
                        "t": t,
                        "at_q": at,
                    }

            if at > t:
                example("gap")
                if mono and used and q * t:
                    example("positive_monotone")
            if opts and any(
                a == q and b > t and not any((r >> tests) == (s >> tests) for r in opts)
                for a, b, s in cert
            ):
                example("wrong_minimum_question_choice")
        best_by_row = tuple(tuple(row) for row in corners)
        if not all(corners):
            continue
        counts["pointwise"] += 1

        @cache
        def shared(state, seen, f=f, best_by_row=best_by_row):
            if not state & f or not state & (f ^ universe):
                return True
            return any(
                not (seen >> j) & 1
                and all(
                    any(
                        (s & (seen | 1 << j)) == (seen | 1 << j) for s in best_by_row[i]
                    )
                    for i in W
                    if (state >> i) & 1
                )
                and shared(state & bits[j], seen | 1 << j)
                and shared(state & ~bits[j], seen | 1 << j)
                for j in actions
            )

        ok = shared(universe, 0)
        counts["one_tree"] += int(ok)

        # Independent check using caps alone, without the certificate masks.
        @cache
        def fits(state, seen, mins=mins, f=f):
            if any(
                (seen & T).bit_count() > mins[i][1]
                or (seen >> tests).bit_count() > mins[i][0]
                for i in W
                if state >> i & 1
            ):
                return False
            if not state & f or not state & (f ^ universe):
                return True
            return any(
                fits(state & bits[j], seen | 1 << j)
                and fits(state & ~bits[j], seen | 1 << j)
                for j in actions
                if not (seen >> j) & 1
            )

        assert ok == fits(universe, 0)
        if used and not ok and "no_common_tree" not in examples:
            examples["no_common_tree"] = {
                "truth": "".join(str((f >> i) & 1) for i in W)
            }
        shared.cache_clear()
        fits.cache_clear()
    return dict(
        tests=tests,
        questions=asks,
        **counts,
        delta_histogram=dict(sorted(frontier.items())),
        examples=examples,
    )


def main():
    if not __debug__:
        raise ValueError("Enable assertions")
    results = [explore(t, n - t) for n in (2, 3, 4) for t in range(1, n)]
    s = json.dumps(results, indent=2) + "\n"
    p = Path(__file__).parent / "results/small.json"
    if "--record" in sys.argv:
        p.write_text(s)
    elif p.read_text() != s:
        raise ValueError("small enumeration differs")
    for r in results:
        print(
            r["tests"],
            r["questions"],
            r["pointwise"],
            r["one_tree"],
            r["delta_histogram"],
            r["examples"],
        )


if __name__ == "__main__":
    main()
