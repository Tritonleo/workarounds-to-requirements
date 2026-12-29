"""Subject execution starts only after the fixed choices have been returned."""

import sys
import json
import gzip
from pathlib import Path
from paths_scope import PREV
from policy_scope import contract
from dispatch import request
from evidence_scope import cases, allowed
from runtime_scope import run
from observe import flatten
from core import authors, normal
from execute import alt, path, data
from reference import call


def collect(work, out, mode):
    (out / "observations").mkdir(exist_ok=True)
    for k, part, e, t, w, p in cases(out, mode != "new", mode != "dev"):
        if mode not in ("both", "new", "dev", k):
            continue
        tr = allowed(out, k, part, e, p)
        if tr["label"] == "missing":
            continue
        z = request(work, contract(t, tr))
        if part == "dev":
            assert (
                data(PREV / "results", k)["selected"]["1111"] == z["selected"]["prior"]
            )
        assert normal(z["ref"][t["text"]]) == normal(t["want"])
        flat = flatten(z["selected"])
        print(k, "locked", len(flat), flush=True)

        def apply(sha, xs):
            return run(work, e["group"], sha, e["runtime"], xs)

        z["live"] = [apply(e[q], flat) for q in ("o", "b")]
        # Audit all author examples and eligible historic inputs only after the budgeted calls.
        extra = (
            {x["text"] for x in authors()}
            | {x for x, _, _ in tr["entries"]}
            | {w["text"]}
        )
        docs = sorted(set(z.pop("docs")) | extra)
        more = sorted(extra - z["ref"].keys())
        z["extra_ref"] = dict(zip(more, call(work, more) if more else [], strict=True))
        obs = [apply(e[q], docs) for q in ("o", "b", "f0", "f")]
        z["data"] = dict(zip(docs, zip(*obs, strict=True), strict=True))
        assert z["live"] == [[z["data"][x][j] for x in flat] for j in (0, 1)]
        z["independent"] = dict(zip(docs, alt(work, docs), strict=True))
        hist = sorted({x for x, _, _ in tr["entries"]})
        z["audit"] = dict(zip(hist, apply(p["sha"], hist), strict=True))
        path(out, k).write_bytes(
            gzip.compress(
                json.dumps(z, sort_keys=True, separators=(",", ":")).encode(), mtime=0
            )
        )
        print(k, "audit", len(docs), flush=True)


if __name__ == "__main__":
    collect(
        Path(sys.argv[1]).resolve(),
        Path(sys.argv[2]),
        sys.argv[3] if len(sys.argv) > 3 else "both",
    )
