"""Describe overlap, not a pooled treatment effect, across seven staged experiments."""

from pathlib import Path
import csv
import io
import sys
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[1]
ROUNDS = (
    "combinations",
    "semantic",
    "history",
    "rules",
    "triggers",
    "placement",
    "scope",
)


def save(name, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    p = ROOT / "docs" / (name + ".csv")
    if "--check" in sys.argv:
        assert buf.getvalue().encode() == p.read_bytes()
    else:
        p.write_bytes(buf.getvalue().encode())


def inventory():
    rows = []
    ledger = defaultdict(list)
    totals = []
    for d in ROUNDS:

        def read(n):
            with (ROOT / d / "results" / (n + ".csv")).open() as f:
                return list(csv.DictReader(f))

        cases = read("chains" if d in ("placement", "scope") else "cases")
        method = (
            "11111"
            if d == "scope"
            else "1111"
            if d in ("rules", "triggers", "placement")
            else "111"
        )
        st = [r for r in read("stages") if r["method"] == method]
        lookup = {r["chain"]: r for r in st}
        assert len(st) == len(lookup) and set(lookup) <= {r["chain"] for r in cases}
        for r in cases:
            if r["chain"] not in lookup:
                continue
            q = lookup[r["chain"]]
            pool = int(q["reachable" if d == "scope" else "generated"])
            cap = int(q["survived" if d == "scope" else "kept"])
            hit = int(q["hit"])
            assert 0 <= hit <= cap <= pool <= 1
            key = (r["project"], r["b"], r["f"])
            assert len(key[1]) == len(key[2]) == 40
            xs = ledger[key]
            z = dict(
                study=d,
                arm=method,
                project=r["project"],
                cohort=r.get("part", r.get("group", "all")),
                chain=r["chain"],
                o=r["o"],
                b=r["b"],
                f0=r["f0"],
                f=r["f"],
                first=int(not xs),
                first_study=xs[0]["study"] if xs else d,
                pool=pool,
                kept=cap,
                hit=hit,
                first_loss="pool"
                if not pool
                else "cut"
                if not cap
                else "select"
                if not hit
                else "hit",
            )
            xs.append(z)
            rows.append(z)
        part = [r for r in rows if r["study"] == d]
        assert len(part) == len(lookup)
        totals.append(
            dict(
                study=d,
                scored=len(part),
                new_pairs=sum(r["first"] for r in part),
                **{
                    s: sum(r["first_loss"] == s for r in part)
                    for s in ("pool", "cut", "select", "hit")
                },
            )
        )
    sensitivity = []
    for label, cols in [
        ("BF", ("b", "f")),
        ("OBF0F", ("o", "b", "f0", "f")),
        ("B", ("b",)),
        ("F", ("f",)),
    ]:
        for use_last in (False, True):
            a = {
                (x["project"], *(x[k] for k in cols)): x
                for x in (rows if use_last else reversed(rows))
            }
            ct = Counter(r["first_loss"] for r in a.values())
            sensitivity.append(
                dict(
                    unit=label,
                    occurrence="last" if use_last else "first",
                    n=len(a),
                    **{s: ct[s] for s in ("pool", "cut", "select", "hit")},
                )
            )
    save("chain-sensitivity", sensitivity)
    save("chain-inventory", rows)
    save("round-inventory", totals)
    print("Rows, pairs, projects", len(rows), len(ledger), len({r[0] for r in ledger}))
    print("First appearance", Counter(v[0]["first_loss"] for v in ledger.values()))
    print("Repeated pairs", Counter(len(v) for v in ledger.values()))
    print(
        "Distinct B or F",
        len({(p, b) for p, b, f in ledger}),
        len({(p, f) for p, b, f in ledger}),
    )
    print(
        "All four commits",
        len({(r["project"], r["o"], r["b"], r["f0"], r["f"]) for r in rows}),
    )


if __name__ == "__main__":
    inventory()
