"""Restore mainline and PR cases. Join records by ancestor and strict upload cutoff."""

from pathlib import Path
import sys
from core import APPS, COVERALLS, read, save, chains, authors
from records import eligible, report
from scan_rules import identify, snapshots, changes
from dependence import graph, files, weights
from route import traits
from cover import measure


def bank(out, a):
    entries = read(out / (a + "-bank.json"))
    lookup = {r["sha"]: r for r in entries}
    for v in entries:
        if "link" in v:
            old = lookup[v["link"]]
            assert old["index"] < v["index"]
            v.update(passed=old["passed"], blobs=old["blobs"])
    return entries


def fixtures(out):
    return read(out / "panel.json") + read(out / "inline/add.json")["rows"]


def panels(out, apps, include_drafts=True):
    f = read(out / "panel.json")
    for a in apps:
        p = out / (a + "-log.json")
        log = read(p)
        events, stat = identify(a, log, f)
        yield dict(part="main", **stat), chains(events)
        path = out / "tags" / (a + ".json")
        if path.exists():
            entry = read(path)
            for k, v in entry["reuse"].items():
                assert entry["values"][k] == log["values"][v]
            tags, stats = identify(a, entry, f)
            assert not tags, "A separate release group needs scoring"
            yield dict(part="tags", **stats), []
        if a == "markdown" and (out / "inline/log.json").exists():
            rows, stats = identify(a, read(out / "inline/log.json"), fixtures(out))
            for item in rows:
                item["part"] = "inline"
            yield dict(part="inline", **stats), chains(rows)
        branch = out / (a + "-branch.json")
        if not include_drafts or not branch.exists():
            continue
        values = log["values"] | read(branch)
        events = []
        stats = []
        for v in read(out / (a + "-drafts.json")):
            h = [dict(x, index=v["index"], cutoff=v["cutoff"]) for x in v["h"]]
            vs = {"/".join(k): values["/".join(k)] for k in snapshots(h)}
            obs = dict(history=changes(h, vs, len(f)), values=vs)
            rows, z = identify(a, obs, f)
            for x in rows:
                x["pr"] = v["pr"]
            events.extend(rows)
            stats.append(z)
        yield (
            dict(
                part="pr",
                project=a,
                **{
                    k: sum(r[k] for r in stats)
                    for k in ("changes", "omit", "tested", "both", "new_events")
                },
                chains=len(chains(events)),
            ),
            chains(events),
        )


def evidence(past):
    if not past:
        return []
    if isinstance(past["passed"], list):
        return [(r["text"], r["want"], 0) for r in past["passed"]]
    return [
        (x["text"], x["want"], x["section"])
        for i, x in enumerate(authors())
        if str(i) in past["passed"]
    ]


def sample(out, apps):
    for s, events in panels(out, apps):
        a = s["project"]
        records = bank(out, a)
        for e in events:
            past = next((r for r in reversed(records) if eligible(r, e)), None)
            yield a + "-" + e["b"][:10], e, past


def classify(rec, past):
    if past is None:
        return "missing", {}
    w = weights(rec["graph"])
    if w:
        return "line", w
    if past.get("build") and past["percent"]:
        active = set().union(*(traits(x) for x, _, _ in evidence(past)))
        w = {k: v for k, v in weights(rec["graph"], True).items() if k in active}
        if w:
            return "suite", w
    return "missing", {}


def join(work, out, apps, online):
    sub = out / "traces"
    sub.mkdir(exist_ok=True)
    for key, e, past in sample(out, apps):
        a = e["project"]
        dest = sub / (key + ".json")
        if past is None:
            print(key, "missing history", flush=True)
            continue
        paths = files(work / a, a, e)
        if not online:
            lines = read(dest)["lines"]
        elif a in COVERALLS:
            lines = measure(past, paths)
        else:
            lines = report(work, a, past, paths)
        rec = dict(
            source=past["sha"],
            event=e,
            files=paths,
            lines=lines,
            graph=graph(work / a, e, past, lines, paths),
        )
        label, w = classify(rec, past)
        print(key, label, len(w), len(lines), flush=True)
        save(dest, rec)


if __name__ == "__main__":
    w, d = map(Path, sys.argv[1:3])
    join(
        w,
        d,
        [s for s in sys.argv[3:] if s != "--online"] or APPS,
        "--online" in sys.argv,
    )
