"""Membership is frozen separately from policy execution."""

from bridge_local import PRE, RULES
import sys
from pathlib import Path
from core import read, save, cmark
from challenge import GROUPS, identify, bank, eligible
import admit
from sweep import RT
from dependence import files, graph, weights
from records import report
import mapping
import predicates


def cases(out, dev=True, new=True):
    if dev:
        for k, part, e, t, w, p in admit.source(PRE / "results"):
            if part != "dev":
                yield k, "dev", e, t, w, p
    if new:
        f = read(out / "panel.json")
        used = set()
        for g in GROUPS:
            stats, events = identify(g, f, read(out / (g + "-screen.json")))
            for e in events:
                if {e["b"], e["f"]} & used:
                    continue
                used.update([e["b"], e["f"]])
                p = next(
                    x
                    for x in reversed(bank(RULES / "results", e["project"]))
                    if eligible(x, e)
                )
                yield g + "-" + e["b"][:10], "test", e, f[e["t"]], f[e["w"]], p

        import follow

        f += read(out / "supplement.json")
        for stats, events in follow.reports(out):
            for e in events:
                if {e["b"], e["f"]} & used:
                    continue
                used.update([e["b"], e["f"]])
                p = next(
                    x
                    for x in reversed(bank(RULES / "results", e["project"]))
                    if eligible(x, e)
                )
                yield (
                    e["group"] + "-" + e["b"][:10],
                    e["kind"],
                    e,
                    f[e["t"]],
                    f[e["w"]],
                    p,
                )

        import focused

        diagnostic = focused.choose(out)
        if diagnostic:
            e, t, w, _, _ = diagnostic
            if not {e["b"], e["f"]} & used:
                p = next(
                    x
                    for x in reversed(bank(RULES / "results", e["project"]))
                    if eligible(x, e)
                )
                yield e["group"] + "-" + e["b"][:10], "focused", e, t, w, p


def allowed(out, k, part, e, p):
    tr = read(out / "history" / (k + ".json"))
    assert (
        eligible(p, e) and p["sha"] == tr["sha"] and tr["end"] == p["end"] < e["cutoff"]
    )
    if part == "dev":
        saved = admit.allowed(PRE / "results", k, "test", e, p)
        assert all(tr[n] == v for n, v in saved.items())
    assert weights(tr["graph"]) == tr["weights"]
    assert tr["label"] == "missing" or (
        tr["entries"] and any(r["level"] for r in tr["graph"])
    )
    for v in tr["graph"]:
        valid = {n for n, c in tr["lines"].get(v["path"], []) if c in (0, 2)}
        assert all(n in valid for _, n in v["lines"]) and bool(v["lines"]) == bool(
            v["level"]
        )
    for rec in tr["implicit"] + tr["conditions"]:
        path = rec.get("via") or rec["support"]
        assert any(
            r["path"] == rec["path"]
            and r["name"] == path[0]
            and r["level"] == rec["level"] > 0
            for r in tr["graph"]
        )
    return tr


def prepare(work, out, online):
    dest = out / "history"
    dest.mkdir(exist_ok=True)
    oracle = cmark(work)
    for k, part, e, t, w, p in cases(out):
        a = e["project"]
        repo = work / a
        path = dest / (k + ".json")
        if part == "dev":
            tr = admit.allowed(PRE / "results", k, "test", e, p)
        else:
            paths = files(repo, a, e)
            if e["group"].startswith("rt-") and RT[a].endswith(".py"):
                paths = sorted(set(paths) | {RT[a]})
            lines = (
                report(work, a, p, paths)
                if online and not path.exists()
                else read(path)["lines"]
            )
            d = graph(repo, e, p, lines, paths)
            hist, blobs = admit.examples(work, e, p, oracle)
            label = "relative" if e["group"] == "rt-marko" else "line"
            if not hist or not any(r["level"] for r in d):
                label = "missing"
            tr = dict(
                sha=p["sha"],
                end=p["end"],
                entries=hist,
                blobs=blobs,
                files=paths,
                lines=lines,
                graph=d,
                weights=weights(d),
                label=label,
                conditions=predicates.extract(repo, e, d),
            )
        tr["implicit"] = mapping.extract(repo, e, tr)
        save(path, tr)
        allowed(out, k, part, e, p)
        print(k, tr["label"], len(tr["entries"]), len(tr["implicit"]), flush=True)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), "--online" in sys.argv)
