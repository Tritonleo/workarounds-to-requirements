"""Live execution: select first in isolation, then execute the ordered decisions, then audit."""

import sys
import json
import gzip
from pathlib import Path
import subprocess as sp
from bridge_local import PRE
from cohort import cases, allowed
from core import normal
from reference import call, contract
from observe import entry, flatten, load
from subject_sandbox import check_output
from sweep import run
from oracle import MD


def path(out, k):
    return out / "observations" / (k + ".json.gz")


def data(out, k):
    return json.loads(gzip.decompress(path(out, k).read_bytes()))


def alt(work, docs):
    exe = work / "bin" / "md4c" / MD
    vals = (
        check_output(
            [exe], readable=[exe], input=("\0".join(docs) + "\0").encode(), timeout=60
        )
        .decode()
        .split("\0")
    )
    assert vals.pop() == "" and len(vals) == len(docs)
    return vals


def collect(work, out, only):
    (out / "observations").mkdir(exist_ok=True)
    for k, part, e, t, w, p in cases(out):
        if only and k not in only:
            continue
        tr = allowed(out, k, part, e, p)
        if tr["label"] == "missing":
            continue
        z = call(work, contract(t, tr))
        assert normal(t["want"]) == normal(z["ref"][t["text"]])
        if part == "dev":
            assert (
                z["selected"]["prior"] == load(PRE / "results", k)["selected"]["1111"]
            )
        print(k, "locked", z["modes"]["1111"], flush=True)
        flat = flatten(z["selected"])

        def apply(s, xs):
            return run(work, entry(e), s, e["runtime"], xs)

        z["live"] = [apply(e[q], flat) for q in ("o", "b")]
        docs = sorted(set(z.pop("docs")) | {w["text"]})
        four = [apply(e[q], docs) for q in ("o", "b", "f0", "f")]
        z["data"] = dict(zip(docs, zip(*four, strict=True), strict=True))
        assert z["live"] == [[z["data"][x][j] for x in flat] for j in (0, 1)]
        z["independent"] = dict(zip(docs, alt(work, docs), strict=True))
        # Historical inputs are audited after all selections, never used to repair eligibility.
        hist = sorted({x for x, _, _ in tr["entries"] if x in z["ref"]})
        z["later_audit"] = {
            s: apply(s, hist) for s in dict.fromkeys([p["sha"], e["o"], e["b"]])
        }
        path(out, k).write_bytes(
            gzip.compress(
                json.dumps(z, sort_keys=True, separators=(",", ":")).encode(), mtime=0
            )
        )
        print(k, "saved", len(docs), flush=True)


if __name__ == "__main__":
    try:
        collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:])
    except sp.CalledProcessError as error:
        print(str(error.stderr)[-1100:])
        raise
