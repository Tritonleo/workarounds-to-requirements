"""Acquire reference traces and real four-snapshot renders. No ranking feedback."""

from pathlib import Path
import sys
from shared import PREV, read, save, normal, chains, cmark
from screening import load_all
from sources import execute
from boundary import construct, pools, old, select, truncate
from screen import run as old_run


def development():
    for prefix, folder in [
        ("dev", PREV / "results"),
        ("tags", PREV / "results/releases"),
    ]:
        f = read(folder / "fixtures.json")
        for path in sorted(folder.glob("runs-*.json")):
            for key, r in read(path).items():
                e = r["event"]
                yield prefix + "-" + key, e, f[e["t"]], f[e["w"]], r


def heldout(folder):
    f, events, _ = load_all(folder)
    for e in chains(events):
        yield e["b"][:10], e, f[e["t"]], f[e["w"]], None


def build(t, render):
    ref = {}

    def reference(x):
        ref[x] = render(x)
        return ref[x]

    task = construct(t["text"], t["section"], reference)
    guards = truncate(task, old.Coverage(task), pools(task)[1], 1, 0)
    return task, ref, select(task, old.Coverage(task), guards, 1, 0)


def collect(work, out, reference, mode, items=None):
    dev = mode == "dev"
    sub = out / mode
    sub.mkdir(exist_ok=True, parents=True)
    render = cmark(reference)
    if items is None:
        items = development() if dev else heldout(out)
    for key, e, t, w, prior in items:
        task, ref, selected = build(t, render)
        assert normal(ref[t["text"]]) == normal(t["want"])
        docs = list(dict.fromkeys(list(task["rows"]) + [w["text"]]))
        if prior:
            assert set(prior["data"]) <= set(docs)
            assert all(ref[x] == y for x, y in prior["ref"].items())
            docs = [x for x in docs if x not in prior["data"]]
            ref = {x: y for x, y in ref.items() if x not in prior["ref"]}

        def run(k, xs):
            if dev:
                return old_run(work, e["project"], e[k], xs)
            return execute(work, e["project"], e[k], xs, e["runtime"])

        observed = list(
            zip(*(run(k, docs) for k in ("o", "b", "f0", "f")), strict=True)
        )
        data = dict(zip(docs, observed, strict=True))
        full = {**(prior["data"] if prior else {}), **data}
        assert [
            normal(x) == normal(w["want"]) if x is not None else None
            for x in full[w["text"]]
        ] == [True, False, False, True]
        assert [
            normal(x) == normal(t["want"]) if x is not None else None
            for x in full[t["text"]][:2]
        ] == [False, True]
        live = [run(k, selected) for k in ("o", "b")]
        assert all(
            list(full[x][:2]) == [live[0][i], live[1][i]]
            for i, x in enumerate(selected)
        )
        save(
            sub / (key + ".json"),
            dict(event=e, ref=ref, data=data, selected=selected, live=live),
        )
        print(mode, e["project"], key, len(docs), flush=True)


if __name__ == "__main__":
    work, out, reference = map(lambda x: Path(x).resolve(), sys.argv[1:4])
    collect(work, out, reference, sys.argv[4])
