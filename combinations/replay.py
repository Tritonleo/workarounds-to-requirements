"""Obtain real old, changed, pre-restoration and restoration outputs."""

import json
import sys
from pathlib import Path

from builds import REPOS, save
from common import cmark, normal
from screen import chains, identify, run
from strategy_combo import Coverage, make, pool


def key(e):
    return e["b"][:9]


def read(folder, name):
    return json.loads((folder / (name + ".json")).read_bytes())


def tasks(folder, apps=REPOS):
    fixtures = read(folder, "fixtures")
    ev = []
    for app in apps:
        ev.extend(identify(app, read(folder, app), fixtures))
    return fixtures, ev, chains(ev)


def four(work, e, texts):
    return [
        list(v)
        for v in zip(
            *(run(work, e["project"], e[k], texts) for k in ("o", "b", "f0", "f")),
            strict=True,
        )
    ]


def primary(t):
    cov = Coverage(t)
    guards = cov.truncate(t, pool(t, 1), 1, 0)
    return cov.select(t, guards, 0)


def collect(work, out, app):
    fixtures, ev, reps = tasks(out, [app])
    render = cmark(work)
    result = {}
    for e in reps:
        t, w = [fixtures[e[k]] for k in ("t", "w")]
        # Only the visible target and its chapter go into the generator.
        ref = {}

        def reference(x):
            ref[x] = render(x)
            return ref[x]

        task = make(t["text"], t["section"], reference)
        selected = primary(task)
        xs = list(task["rows"])
        # Preserve the entire reference transcript, including any construction queries.
        assert set(xs) <= ref.keys()
        texts = list(dict.fromkeys(xs + [w["text"]]))
        observed = four(work, e, texts)
        data = dict(zip(texts, observed, strict=True))
        assert normal(ref[t["text"]]) == normal(t["want"])
        assert [normal(x) == normal(w["want"]) for x in data[w["text"]]] == [
            True,
            False,
            False,
            True,
        ]
        assert [normal(x) == normal(t["want"]) for x in data[t["text"]][:2]] == [
            False,
            True,
        ]
        # A second batch uses only the four requested documents.
        live = [run(work, app, e[k], selected) for k in ("o", "b")]
        assert all(
            data[x][:2] == [live[0][i], live[1][i]] for i, x in enumerate(selected)
        )
        result[key(e)] = dict(event=e, ref=ref, data=data, live=live, selected=selected)
        print(app, key(e), e["direct"], len(xs), flush=True)
    save(out / ("runs-" + app + ".json"), result)


if __name__ == "__main__":
    work, out = [Path(x).resolve() for x in sys.argv[1:3]]
    for app in sys.argv[3:] or REPOS:
        collect(work, out, app)
