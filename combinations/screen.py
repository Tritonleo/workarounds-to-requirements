"""Find reversals without importing the three strategies."""

import subprocess as sp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import run as sandbox_run

from builds import EXTRA, REPOS, cmd, env, history, path, revisions, save
from common import cmark, normal, provenance


def run(work, app, sha, texts):
    assert all(x and "\0" not in x for x in texts)
    raw = ("\0".join(texts) + "\0").encode()
    readable = [path(work, app, sha)]
    if app in ("showdown", "marked"):
        readable.extend(
            location for location in (work / "node_modules", work / "legacy/node_modules")
            if location.exists()
        )
    result = sandbox_run(
        cmd(work, app, sha),
        input=raw,
        env=env(work),
        stdout=sp.PIPE,
        stderr=sp.PIPE,
        timeout=20 if app in ("commonmark-java", "showdown", "markdown2") else 4,
        check=True,
        readable=readable,
    )
    values = result.stdout.decode().split("\0")
    assert len(values) == len(texts) + 1 and not values[-1], (len(values), len(texts))
    return values[:-1]


def screen(work, app, fixtures):
    h = history(work, app)
    passed = {}
    if app in EXTRA:
        fixtures = [x for x in fixtures if x["source"] != "prior"]
    texts = [r["text"] for r in fixtures]
    gold = [normal(r["want"]) for r in fixtures]
    for j, rev in enumerate(revisions(h)):
        if j % 60 == 0:
            print(app, j, flush=True)
        if not path(work, app, rev).exists():
            passed[rev] = "unbuilt"
            continue
        try:
            values = run(work, app, rev, texts)
        except (sp.CalledProcessError, sp.TimeoutExpired, AssertionError, UnicodeError):
            passed[rev] = "unreadable"
            continue
        bits = sum(1 << i for i, out in enumerate(values) if normal(out) == gold[i])
        passed[rev] = format(bits, "x")
    for row in h:
        if row["omit"]:
            continue
        first, last = (passed[row[x]] for x in ("o", "b"))
        if {first, last} & {"unbuilt", "unreadable"}:
            continue
        a, b = int(first, 16), int(last, 16)
        row["up"] = [i for i in range(len(texts)) if ((b & ~a) >> i) & 1]
        row["down"] = [i for i in range(len(texts)) if ((a & ~b) >> i) & 1]
    return dict(history=h, passed=passed)


def identify(app, log, fixtures):
    h = log["history"]
    events = []
    # Only targets with a defined chapter and at least four original control examples.
    for i, e in enumerate(h):
        up = [u for u in e.get("up", []) if fixtures[u]["section"]]
        if not up or not e["down"]:
            continue
        for w in e["down"]:
            j = next((j for j in range(i + 1, len(h)) if w in h[j].get("up", [])), None)
            if j is None:
                continue
            t = up[0]
            direct = all(fixtures[v]["source"] != "prior" for v in (t, w))
            spec = all(
                fixtures[v]["source"] in ("spec", "archive-spec") for v in (t, w)
            )
            events.append(
                dict(
                    project=app,
                    i=i,
                    j=j,
                    o=e["o"],
                    b=e["b"],
                    f0=h[j]["o"],
                    f=h[j]["b"],
                    t=t,
                    w=w,
                    direct=direct,
                    spec=spec,
                )
            )
            break
    return events


def chains(events, interval=False):
    groups = []

    def touches(a, b):
        if a["project"] != b["project"]:
            return False
        if interval:
            return max(a["i"], b["i"]) <= min(a["j"], b["j"])
        return bool({a["b"], a["f"]} & {b["b"], b["f"]})

    for e in events:
        matches = [g for g in groups if any(touches(e, m) for m in g)]
        for g in matches:
            groups.remove(g)
        groups.append([e] + [x for g in matches for x in g])
    return sorted(
        [
            min(g, key=lambda x: (not x["direct"], not x["spec"], x["i"]))
            for g in groups
        ],
        key=lambda e: (e["project"], e["i"]),
    )


if __name__ == "__main__":
    work, out = map(lambda a: Path(a).resolve(), sys.argv[1:3])
    out.mkdir(parents=True, exist_ok=True)
    fixtures = provenance(work, cmark(work))
    save(out / "fixtures.json", fixtures)
    for app in sys.argv[3:] or REPOS:
        report = screen(work, app, fixtures)
        save(out / (app + ".json"), report)
        events = identify(app, report, fixtures)
        print(
            app,
            "built, tested, both, events, chains, direct",
            sum(v != "unbuilt" for v in report["passed"].values()),
            sum("up" in x for x in report["history"]),
            sum(bool(x.get("up") and x["down"]) for x in report["history"]),
            len(events),
            len(chains(events)),
            sum(e["direct"] for e in chains(events)),
            flush=True,
        )
