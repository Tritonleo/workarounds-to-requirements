"""Build independent histories using only published author examples."""

import subprocess as sp
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from shared import authors, normal, save, read, identify, chains
from sources import REPOS, history, execute


def snapshots(h):
    return list(
        dict.fromkeys(
            (r["runtime"], r[k]) for r in h if not r["omit"] for k in ("o", "b")
        )
    )


def observed(work, app, rt, sha, fixtures):
    try:
        xs = execute(work, app, sha, [v["text"] for v in fixtures], rt)
    except (sp.SubprocessError, ValueError, AssertionError) as err:
        return dict(error=type(err).__name__)
    ok = sum(1 << i for i, x in enumerate(xs) if x is not None)
    hits = sum(
        1 << i
        for i, (x, t) in enumerate(zip(xs, fixtures, strict=True))
        if x is not None and normal(x) == normal(t["want"])
    )
    return dict(valid=format(ok, "x"), passed=format(hits, "x"))


def changes(h, values, n):
    ans = []
    for r in h:
        z = dict(r)
        ans.append(z)
        if r["omit"]:
            continue
        a, b = [values[r["runtime"] + "/" + r[k]] for k in ("o", "b")]
        if "error" in a or "error" in b:
            continue
        valid = int(a["valid"], 16) & int(b["valid"], 16)
        x, y = int(a["passed"], 16), int(b["passed"], 16)
        assert not (x & ~int(a["valid"], 16) or y & ~int(b["valid"], 16))
        z["compared"] = valid.bit_count()
        if not valid:
            continue
        z["up"] = [i for i in range(n) if (valid & y & ~x) >> i & 1]
        z["down"] = [i for i in range(n) if (valid & x & ~y) >> i & 1]
    return ans


def summarize(app, log, fixtures):
    h = log["history"]
    raw = [
        {k: v for k, v in r.items() if k in ("o", "b", "omit", "runtime", "date")}
        for r in h
    ]
    assert changes(raw, log["values"], len(fixtures)) == h
    assert set(log["values"]) == {rt + "/" + sha for rt, sha in snapshots(h)}
    events = []
    for rt in sorted({x["runtime"] for x in h}):
        mask = [x if x["runtime"] == rt else {} for x in h]
        events.extend(
            dict(e, runtime=rt) for e in identify(app, dict(history=mask), fixtures)
        )
    events.sort(key=lambda x: x["i"])
    return events, dict(
        project=app,
        changes=len(h),
        omitted=sum(x["omit"] for x in h),
        snapshots=len(log["values"]),
        tested=sum("up" in x for x in h),
        partial=sum(0 < x.get("compared", 0) < len(fixtures) for x in h),
        both=sum(bool(x.get("up") and x.get("down")) for x in h),
        events=len(events),
        chains=len(chains(events)),
    )


def load_all(folder):
    f = authors()
    ev = []
    stats = []
    for a in REPOS:
        events, s = summarize(a, read(folder / (a + ".json")), f)
        stats.append(s)
        ev.extend(events)
    return f, ev, stats


def run(work, out, apps):
    out.mkdir(parents=True, exist_ok=True)
    f = authors()
    for a in apps:
        h = history(work, a)
        with ThreadPoolExecutor(4) as ex:
            keys = snapshots(h)
            result = ex.map(lambda k: observed(work, a, *k, f), keys)
            vals = {
                rt + "/" + sha: v for (rt, sha), v in zip(keys, result, strict=True)
            }
        log = dict(history=changes(h, vals, len(f)), values=vals)
        save(out / (a + ".json"), log)
        print(a, len(h), len(vals), "snapshots", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:] or REPOS)
