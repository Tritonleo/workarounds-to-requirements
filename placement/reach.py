"""Post hoc ceiling: all eligible parents and edits, and all author examples."""

from pathlib import Path
import sys
import gzip
import json
from bridge_local import OUT
from core import normal, authors
from cohort import cases, allowed
from execute import data, alt
from reference import call
from sweep import run
from measure import grade, put
from allocate import last, prev, base, model, enhance, positions


def record(out, k):
    return out / "observations" / (k + ".ceiling.json.gz")


def enumerate_inputs(t, tr, v):
    raw = last.build(t["text"], t["section"], tr["entries"], v["ref"].__getitem__)
    ops = tr["implicit"]
    profile = enhance(model(tr["conditions"]), ops)
    H = sorted(raw["history"])
    prior = {z["text"] for z in authors()}
    children = set()
    fallback = []
    other = set()
    for x in H:
        rows = list(positions(x, ops, profile))
        if rows:
            children.update(
                x[:i] + value + x[j:]
                for _, _, _, _, i, j, value, _ in rows
                if value != x[i:j] and (x[:i] + value + x[j:]).strip()
            )
        else:
            fallback.append(x)
            other.update(
                x[:i] + value + x[j:]
                for axis, i, j, values in prev.slots(x)
                for value in values
                if value != x[i:j] and (x[:i] + value + x[j:]).strip()
            )
            other.update(y for _, y in base.crosses(x, tr["weights"]) if y.strip())
    return raw, prior, children, fallback, other, H


def compute(out, work=None):
    rows = []
    for k, part, e, t, w, p in cases(out, dev=False):
        tr = allowed(out, k, part, e, p)
        if tr["label"] == "missing":
            continue
        v = data(out, k)
        raw, prior, children, fallback, other, hist = enumerate_inputs(t, tr, v)
        queries = sorted((prior | children | other) - v["ref"].keys())
        saved = record(out, k)
        if work:
            extra = {"ref": dict(zip(queries, call(work, queries), strict=True))}
        else:
            extra = json.loads(gzip.decompress(saved.read_bytes()))
        assert set(extra["ref"]) == set(queries)
        v["ref"].update(extra["ref"])
        ref = v["ref"].__getitem__
        for x in fallback:
            children.update(q["text"] for q in prev.probe(0, x, ref, raw["tag"]))
            children.update(
                y
                for _, y in base.crosses(x, tr["weights"])
                if prev.signature(ref(y)) != prev.signature(ref(x))
            )
        children.difference_update(raw["targets"])
        prior.difference_update(raw["targets"])
        combined = children | prior | set(hist)
        new = sorted(combined - set(v["data"]))
        if work:
            vals = [
                run(work, e["group"], e[a], e["runtime"], new)
                for a in ("o", "b", "f0", "f")
            ]
            extra.update(
                data=dict(zip(new, zip(*vals, strict=True), strict=True)),
                independent=dict(zip(new, alt(work, new), strict=True)),
            )
            saved.write_bytes(
                gzip.compress(
                    json.dumps(extra, sort_keys=True, separators=(",", ":")).encode(),
                    mtime=0,
                )
            )
        assert set(extra["data"]) == set(extra["independent"]) == set(new)
        for field in ("data", "independent"):
            v[field].update(extra[field])
        good = {x for x in combined if grade(v, w, x, True)["same"]}
        for kind, xs in [
            ("parents", set(hist)),
            ("edits", children),
            ("author", prior),
        ]:
            rows.append(
                dict(
                    chain=k,
                    part=part,
                    kind=kind,
                    n=len(xs),
                    qualified=len(xs & good),
                    dual=sum(
                        normal(ref(x)) == normal(v["independent"][x]) for x in xs & good
                    ),
                    witness=int(w["text"] in xs),
                    missing=sum(None in v["data"][x] for x in xs),
                    added_union=len(new),
                    reference_union=len(queries),
                )
            )
        print(k, len(children), len(new), len(good), flush=True)
    put(out, "ceiling", rows, work is None)


if __name__ == "__main__":
    compute(
        Path(sys.argv[1]) if len(sys.argv) > 1 else OUT,
        None if "--check" in sys.argv else Path(sys.argv[2]).resolve(),
    )
