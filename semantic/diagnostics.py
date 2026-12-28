"""Post hoc diagnostics only. Never feed old-version labels into main policies."""

import sys
from pathlib import Path
import csv
from shared import DATA, read
from capture import heldout, build, development
from boundary import old, select, truncate, pools
from measure import put, grade


def profile(folder, check):
    rows = []
    seen = {x for _, _, _, _, r in development() for x in r["data"]}
    reuse = []
    main = list(csv.DictReader((folder / "primary.csv").open()))
    for chain, e, t, w, _ in heldout(folder):
        reuse.append(
            dict(
                chain=chain,
                project=e["project"],
                target_seen=int(t["text"] in seen),
                witness_seen=int(w["text"] in seen),
            )
        )
        raw = read(folder / "test" / (chain + ".json"))
        task, ref, selected = build(t, raw["ref"].__getitem__)
        docs = list(task["rows"])
        cov = old.Coverage(task)
        guards = truncate(task, cov, pools(task)[1], 1, 0)
        flags = {x: grade(raw, w, x, True) for x in guards}

        def record(name, chosen, extra=0):
            assert len(chosen) == len(set(chosen)) == 4 and chosen[0] == t["text"]
            probes = [x for x in chosen if x not in task["targets"]]
            labels = [grade(raw, w, x, True) for x in probes]
            by_slot = [task["evidence"].get(x) for x in probes]

            def which(q):
                return (
                    tuple(q[k] for k in ("seed", "axis", "start", "end")) if q else None
                )

            rows.append(
                dict(
                    chain=chain,
                    project=e["project"],
                    method=name,
                    guards=len(probes),
                    ids=" ".join(str(docs.index(x)) for x in probes),
                    old_correct=sum(v["match"][0] == "1" for v in labels),
                    old_wrong_fixed=sum(v["match"][:2] == "01" for v in labels),
                    root=sum(q is not None and q["seed"] == 0 for q in by_slot),
                    same_slot=int(
                        all(by_slot) and len({which(q) for q in by_slot}) == 1
                    ),
                    extra_old_calls=extra,
                    hit=max(v["same"] for v in labels),
                )
            )

        for r in main:
            if r["chain"] == chain:
                record(r["method"], [docs[int(i)] for i in r["steps"].split()])
                assert int(r["hit"]) == rows[-1]["hit"]
        # Offer the same selector only those candidates actually passing on O.
        # Observing O for all 24 first costs 22 more O calls. No score for this in the main study.
        viable = [x for x in guards if flags[x]["match"].startswith("1")]
        assert len(viable) >= 2
        for s in (0, 1):
            record(
                "old-pass-only-S" + str(s),
                select(task, cov, viable, s, 0),
                len(guards) - 2,
            )
    put(folder, "eligibility", rows, check)
    put(folder, "reuse", reuse, check)
    return rows


if __name__ == "__main__":
    profile(Path(sys.argv[1]) if len(sys.argv) > 1 else DATA, "--check" in sys.argv)
