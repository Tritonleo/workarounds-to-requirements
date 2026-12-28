"""Within-chain descriptive contrasts. Reuse of a chain never increases sample size."""

import csv
from pathlib import Path
import sys
from link import OUT
from core import read  # noqa: F401
from measure import put


def report(out, check):
    with (out / "stages.csv").open() as f:
        rows = list(csv.DictReader(f))
    names = "n queries edits valid dual added generated exact_generated pair_valid kept_count kept exact_kept pair_kept pair_selected pair_hit hit exact_hit unlimited".split()
    totals, contrasts = [], []
    for group in ("dev", "test", "extra"):
        cells = {(r["chain"], r["method"]): r for r in rows if r["part"] == group}
        chains = sorted({c for c, m in cells})
        methods = sorted({m for c, m in cells})
        assert len(cells) == len(chains) * 17
        for m in methods:
            rr = [cells[c, m] for c in chains]
            totals.append(
                dict(
                    part=group,
                    method=m,
                    chains=len(chains),
                    **{
                        k: sum(int(r[k]) for r in rr) if all(r[k] for r in rr) else ""
                        for k in names
                    },
                )
            )
        for i, stage in enumerate("EGKS"):
            for k in (
                "valid",
                "generated",
                "pair_valid",
                "kept_count",
                "kept",
                "pair_kept",
                "hit",
                "exact_hit",
            ):
                diffs = []
                for m in methods:
                    if m == "prior" or m[i] != "0":
                        continue
                    other = m[:i] + "1" + m[i + 1 :]
                    diffs.extend(
                        int(cells[c, other][k]) - int(cells[c, m][k]) for c in chains
                    )
                assert len(diffs) == 8 * len(chains)
                contrasts.append(
                    dict(
                        part=group,
                        stage=stage,
                        metric=k,
                        chains=len(chains),
                        comparisons=len(diffs),
                        gain=sum(d > 0 for d in diffs),
                        flat=diffs.count(0),
                        loss=sum(d < 0 for d in diffs),
                        net=sum(diffs),
                    )
                )
    put(out, "effects", totals, check)
    put(out, "factorial", contrasts, check)


if __name__ == "__main__":
    report(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT, "--check" in sys.argv)
