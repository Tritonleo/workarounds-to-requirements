"""Search before proving. Enumerate every binary verdict on m remaining policy bits."""

import csv
import io
import sys
from collections import Counter
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def save(name, rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    target = ROOT / "results" / (name + ".csv")
    if "--record" in sys.argv:
        target.write_text(buf.getvalue())
    elif target.read_text() != buf.getvalue():
        raise ValueError(name)


def solve(m, f):
    """Truth bit b of integer f is the answer on assignment b."""
    size = 1 << m
    cube = (1 << size) - 1
    bit = [sum(1 << w for w in range(size) if w >> i & 1) for i in range(m)]
    cert = [m] * size

    @cache
    def collect(state, depth):
        if not state & f or not state & ~f:
            for w in range(size):
                if state >> w & 1:
                    cert[w] = min(cert[w], depth)
            return
        for a in bit:
            if state & a and state & ~a:
                collect(state & a, depth + 1)
                collect(state & ~a, depth + 1)

    collect(cube, 0)

    @cache
    def value(state):
        if not state & f or not state & ~f:
            return -min(cert[w] for w in range(size) if state >> w & 1)
        return 1 + min(
            max(value(state & a), value(state & ~a))
            for a in bit
            if state & a and state & ~a
        )

    r = value(cube)
    relevant = sum(
        any((f >> w ^ f >> (w ^ (1 << i))) & 1 for w in range(size)) for i in range(m)
    )
    collect.cache_clear()
    value.cache_clear()
    return r, relevant, cert


def main():
    if not __debug__:
        raise ValueError("enable assertions")
    hist = []
    for m in range(1, 5):
        rows = Counter()
        first = {}
        for f in range(1 << (1 << m)):
            r, d, c = solve(m, f)
            assert 0 <= r <= max(0, d - 1)
            if d >= 2:
                line = min(f.bit_count(), (1 << m) - f.bit_count())
                assert (r == d - 1) == (line == 1 << (m - d))
            rows[d, r] += 1
            first.setdefault((d, r), f)
        print(m, sorted(rows.items()), flush=True)
        for (d, r), count in sorted(rows.items()):
            hist.append(
                {
                    "bits": m,
                    "relevant": d,
                    "slack": r,
                    "count": count,
                    "example": first[d, r],
                }
            )
    save("small", hist)
    fam = []
    for m in range(1, 9):
        for s in range(1, m + 1):
            # Threshold s rejections out of m questions.
            f = sum(1 << w for w in range(1 << m) if w.bit_count() >= s)
            r, d, c = solve(m, f)
            assert d == m and r == max(s - 1, m - s)
            fam.append(
                {
                    "bits": m,
                    "threshold": s,
                    "slack": r,
                    "min_cert": min(c),
                    "max_cert": max(c),
                }
            )
        print(m, [x["slack"] for x in fam if x["bits"] == m], flush=True)
    save("threshold", fam)


if __name__ == "__main__":
    main()
