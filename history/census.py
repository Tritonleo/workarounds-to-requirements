"""Screen human-authored examples, with an optional coarser panel of published reports."""

import sys
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from archive import REPOS, history, run
from bridge import save, read, authors, normal
from screening import snapshots, changes, summarize


def measure(work, a, key, f):
    rt, sha = key
    try:
        ys = run(work, a, sha, rt, [x["text"] for x in f])
    except (sp.SubprocessError, AssertionError, ValueError) as err:
        print(
            a,
            sha[:9],
            type(err).__name__,
            str(getattr(err, "stderr", ""))[:175],
            flush=True,
        )
        return dict(error=type(err).__name__)
    ok = sum(1 << i for i, y in enumerate(ys) if y is not None)
    hits = sum(
        1 << i
        for i, (x, y) in enumerate(zip(f, ys, strict=True))
        if y is not None and normal(y) == normal(x["want"])
    )
    return dict(valid=format(ok, "x"), passed=format(hits, "x"))


def window(folder, a, h):
    # Consecutive published Dart reports. Cut off history before the first
    # core change in each interval, even when the report lands much later.
    bank = read(folder / (a + "-passes.json"))
    out = []
    for p, q in zip(bank, bank[1:]):
        diff = [x for x in h if p["index"] < x["index"] <= q["index"]]
        out.append(
            dict(
                o=p["sha"],
                b=q["sha"],
                index=p["index"] + 1,
                cutoff=min([q["published"]] + [x["cutoff"] for x in diff]),
                omit=not diff or any(x["omit"] for x in diff),
                runtime=a,
            )
        )
    return out


def summarize_log(a, log, f):
    h = log["history"]
    base = [
        {k: v for k, v in x.items() if k not in ("compared", "up", "down")} for x in h
    ]
    assert changes(base, log["values"], len(f)) == h
    events, stats = summarize(
        a,
        dict(
            history=[
                {k: v for k, v in x.items() if k not in ("index", "cutoff")} for x in h
            ],
            values=log["values"],
        ),
        f,
    )
    return [
        dict(e, index=h[e["i"]]["index"], cutoff=h[e["i"]]["cutoff"]) for e in events
    ], stats


def collect(work, out, apps):
    f = authors()
    for a in apps:
        base = history(work, a)
        panels = [(a, base)]
        if a == "dart":
            panels.append(("reports", window(out, a, base)))
        cache = {}
        for name, h in panels:
            keys = snapshots(h)
            with ThreadPoolExecutor(4) as pool:
                need = [k for k in keys if k not in cache]
                cache.update(
                    zip(
                        need,
                        pool.map(lambda k: measure(work, a, k, f), need),
                        strict=True,
                    )
                )
            values = {rt + "/" + sha: cache[rt, sha] for rt, sha in keys}
            log = dict(history=changes(h, values, len(f)), values=values)
            save(out / (name + ".json"), log)
            print(name, summarize_log(a, log, f)[1], flush=True)


if __name__ == "__main__":
    collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:] or REPOS)
