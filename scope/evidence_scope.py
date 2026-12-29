"""Time and membership checks before submitting a case to the policy."""

from paths_scope import PREV, RULES
import sys
from pathlib import Path
import subprocess
from core import read, save, git
import cohort
import admit
import predicates
import mapping
import reference
from discovery import reports, used
from supplement_scope import additions
from release_scope import release, TAGS
from sweep import bank, eligible, RT
from dependence import files, graph, weights
from records import report


def events(out):
    rows = [e for _, es in reports(out) for e in es]
    seen = used()
    for e in sorted(rows, key=lambda e: ("main", "draft", "proposal").index(e["part"])):
        pair = {e["b"][:8], e["f"][:8]}
        if not pair & seen:
            yield e
            seen.update(pair)


def cases(out, dev=True, new=True):
    if dev:
        for k, origin, e, t, w, p in cohort.cases(PREV / "results", dev=False):
            yield k, "dev", e, t, w, p
    if not new:
        return
    f = read(out / "panel.json")
    records = [(e, f[e["t"]]) for e in events(out)]
    used_here = used()
    for e, goal in records + list(additions(out)) + list(release(out)):
        endpoints = {e["b"][:8], e["f"][:8]}
        assert not endpoints & used_here
        used_here.update(endpoints)
        p = next(
            x for x in reversed(bank(RULES / "results", e["project"])) if eligible(x, e)
        )
        yield e["group"] + "-" + e["b"][:10], e["part"], e, goal, f[e["w"]], p


def allowed(out, k, part, e, p):
    tr = cohort.allowed(out, k, "test", e, p)
    assert tr["ancestor"] == [p["sha"], e["o"]] and tr["sha"] == p["sha"]
    if part == "dev":
        old = cohort.allowed(PREV / "results", k, "test", e, p)
        assert all(tr[n] == v for n, v in old.items())
    return tr


def prepare(work, out, online, mode):
    dest = out / "history"
    dest.mkdir(exist_ok=True)
    for k, part, e, t, w, p in cases(out, mode != "new", mode != "dev"):
        a = e["project"]
        repo = work / a
        path = dest / (k + ".json")
        for lo, hi in [
            (p["sha"], e["o"]),
            (e["o"], e["b"]),
            (e["b"], e["f0"]),
            (e["f0"], e["f"]),
        ]:
            subprocess.run(
                ["git", "-C", repo, "merge-base", "--is-ancestor", lo, hi], check=True
            )
        if part == "release":
            assert [e[q] for q in ("o", "b", "f0", "f")] == [
                git(repo, "rev-parse", tag + "^{commit}").decode().strip()
                for tag in TAGS
            ]
            assert e["cutoff"] == min(
                map(
                    int,
                    git(
                        repo, "log", "--format=%at %ct", e["o"] + ".." + e["b"]
                    ).split(),
                )
            )
        else:
            assert git(repo, "rev-parse", e["b"] + "^1").decode().strip() == e["o"]
            assert git(repo, "rev-parse", e["f"] + "^1").decode().strip() == e["f0"]
        if part == "dev":
            tr = cohort.allowed(PREV / "results", k, "test", e, p)
        else:
            paths = files(repo, a, e)
            if e["group"].startswith("rt-"):
                paths = sorted(set(paths) | {RT[a]})
            lines = (
                report(work, a, p, paths)
                if online and not path.exists()
                else read(path)["lines"]
            )
            d = graph(repo, e, p, lines, paths)
            # Batch the independent reference calls used in checking the earlier fixture assertions.
            requests = {}

            def gather(x):
                requests[x] = ""
                return ""

            admit.examples(work, e, p, gather)
            lookup = dict(
                zip(
                    requests,
                    reference.call(work, list(requests)) if requests else [],
                    strict=True,
                )
            )
            hist, blobs = admit.examples(work, e, p, lookup.__getitem__)
            status = "relative" if e["group"] == "rt-marko" else "line"
            if not hist or not any(r["level"] for r in d):
                status = "missing"
            tr = dict(
                sha=p["sha"],
                end=p["end"],
                entries=hist,
                blobs=blobs,
                files=paths,
                lines=lines,
                graph=d,
                weights=weights(d),
                label=status,
                conditions=predicates.extract(repo, e, d),
                implicit=mapping.extract(repo, e, {"graph": d}),
            )
        tr["ancestor"] = [p["sha"], e["o"]]
        save(path, tr)
        allowed(out, k, part, e, p)
        print(part, k, tr["label"], len(tr["entries"]), len(tr["lines"]), flush=True)


if __name__ == "__main__":
    prepare(
        Path(sys.argv[1]).resolve(),
        Path(sys.argv[2]),
        "--online" in sys.argv,
        sys.argv[3] if len(sys.argv) > 3 else "both",
    )
