"""Generate and commit to all inputs before collecting evaluation-only observations."""

import sys
from pathlib import Path
from bridge import save, read, authors, cmark, chains, normal
from archive import run
from census import summarize_log
from ledger import latest
from history_policy import build, truncate, pick, pools, old, STAGES, ARMS


def panels(folder):
    f = authors()
    for name in ("dart", "marked", "mistune", "reports"):
        a = "dart" if name == "reports" else name
        bank = read(folder / (a + "-passes.json"))
        log = read(folder / (name + ".json"))
        events, stats = summarize_log(a, log, f)
        items = []
        for e in chains(events):
            past = latest(bank, e)
            tag = (
                "reports"
                if name == "reports"
                else ("direct" if a == "dart" else "suite")
            )
            if past is None:
                tag = "cold" if name != "reports" else "cold-reports"
            key = name + "-" + e["b"][:10]
            items.append((key, tag, e, f[e["t"]], f[e["w"]], past))
        yield (
            dict(stats, panel=name, with_history=sum(bool(item[-1]) for item in items)),
            items,
        )


def evidence(record, mask=None):
    if not record:
        return []
    return [
        (x["text"], x["want"], x["section"])
        for i, x in enumerate(authors())
        if str(i) in record["hits"] and x["text"] != mask
    ]


def primary(t, cov=None, seed=0):
    if cov is None:
        cov = old.Coverage(t)
    p = pools(t)
    cut = {(g, k): truncate(t, cov, p[g], k, seed) for g in (0, 1) for k in (0, 1)}
    picks = {
        m: pick(t, cov, cut[int(m[0]), int(m[1])], int(m[2]), seed) for m in STAGES
    }
    picks.update({m: old.baseline(t, cut[1, 1], m, seed) for m in ARMS[:4]})
    picks["local"] = pick(t, cov, cut[1, 1], 1, seed, cross=False)
    return cut, picks


def plan(target, past, render, mask=None):
    ref = {}

    def reference(x):
        if x not in ref:
            ref[x] = render(x)
        return ref[x]

    t = build(target["text"], target["section"], evidence(past, mask), reference)
    assert normal(ref[target["text"]]) == normal(target["want"])
    return t, ref


def collect(work, folder, root, only):
    sub = folder / "runs"
    sub.mkdir(exist_ok=True)
    render = cmark(root)
    for stats, items in panels(folder):
        print(stats, flush=True)
        for key, tag, e, target, w, past in items:
            if only and key not in only:
                continue
            t, ref = plan(target, past, render)
            _, selections = primary(t)
            docs = list(t["rows"])

            def execute(k, xs):
                return run(work, e["project"], e[k], e["runtime"], xs)

            flat = [x for m in sorted(selections) for x in selections[m]]
            live = [execute(k, flat) for k in ("o", "b")]
            # Only now expose the witness for separate diagnostic replay.
            if w["text"] in t["history"]:
                alt, extra = plan(target, past, render, w["text"])
                docs += list(alt["rows"])
                ref.update(extra)
            docs = list(dict.fromkeys(docs + [w["text"]]))
            data = {
                x: list(v)
                for x, v in zip(
                    docs,
                    zip(
                        *(execute(k, docs) for k in ("o", "b", "f0", "f")), strict=True
                    ),
                    strict=True,
                )
            }
            assert all(
                data[x][:2] == [line[i] for line in live] for i, x in enumerate(flat)
            )
            save(
                sub / (key + ".json"),
                dict(
                    event=e,
                    history=past["sha"] if past else None,
                    ref=ref,
                    selected=selections,
                    data=data,
                    live=live,
                ),
            )
            print(key, tag, len(docs), flush=True)


if __name__ == "__main__":
    w, out, root = [Path(arg).resolve() for arg in sys.argv[1:4]]
    collect(w, out, root, sys.argv[4:])
