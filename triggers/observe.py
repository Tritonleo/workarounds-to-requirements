"""Select without version outputs, execute four ordered decisions, then audit their pools."""

from pathlib import Path
import gzip
import json
import sys
import subprocess as sp
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import check_output as sandbox_output

from link import PREV
from core import read, normal, cmark
from admit import source, allowed
from pairs import policies
from sweep import run
from oracle import MD


def entry(e):
    return e["project"] if e["group"] == "revert" else e["group"]


def record(out, key):
    return out / "observations" / (key + ".json.gz")


def load(out, key):
    return json.loads(gzip.decompress(record(out, key).read_bytes()))


def choose(t, tr, lookup):
    seen = {}

    def ref(x):
        if x not in seen:
            seen[x] = lookup(x)
        return seen[x]

    args = (
        {k: t[k] for k in ("section", "text")},
        tr["entries"],
        tr["weights"],
        tr["conditions"],
        ref,
    )
    sets, caps, selected, prior = policies(*args)
    assert normal(ref(t["text"])) == normal(t["want"])
    return sets, caps, selected, prior, seen


def flatten(selected):
    return [x for m in sorted(selected) for x in selected[m]]


def union(sets, prior, selected):
    return sorted(
        set(flatten(selected)).union(*(set(p) for _, p, _ in [*sets.values(), prior]))
    )


def collect(work, out, groups):
    (out / "observations").mkdir(exist_ok=True)
    oracle = cmark(work)
    for key, part, e, t, w, p in source(out, groups):
        tr = allowed(out, key, part, e, p)
        if not tr or tr["label"] == "missing":
            continue
        print(key, "prepare", flush=True)
        sets, _, selected, prior, refs = choose(t, tr, oracle)
        if part == "dev":
            assert (
                selected["prior"]
                == read(PREV / "results/replay" / (key.removeprefix("dev-") + ".json"))[
                    "selected"
                ]["1111"]
            )
        flat = flatten(selected)
        print(key, len(refs), "locked", flush=True)

        def execute(k, docs):
            return run(work, entry(e), e[k], e["runtime"], docs)

        live = [execute(k, flat) for k in ("o", "b")]
        # Only now read the witness and future outcomes.
        docs = sorted(set(union(sets, prior, selected)) | {w["text"]})
        values = [execute(k, docs) for k in ("o", "b", "f0", "f")]
        ys = dict(zip(docs, zip(*values, strict=True), strict=True))
        assert [[ys[x][j] for x in flat] for j in (0, 1)] == live
        alt = (
            sandbox_output(
                [work / "bin" / "md4c" / MD], input=("\0".join(docs) + "\0").encode(),
                readable=[work / "bin" / "md4c" / MD], timeout=30
            )
            .decode()
            .split("\0")
        )
        assert alt.pop() == ""
        z = dict(
            selected=selected,
            ref=refs,
            data=ys,
            live=live,
            independent=dict(zip(docs, alt, strict=True)),
        )
        buf = json.dumps(z, sort_keys=True, separators=(",", ":")).encode()
        record(out, key).write_bytes(gzip.compress(buf, compresslevel=6, mtime=0))
        print(key, "captured", len(docs), len(buf), flush=True)


if __name__ == "__main__":
    collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:] or None)
