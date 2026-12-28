"""Post-selection checks. No hindsight target or known witness enters the main scores."""

from pathlib import Path
import sys
from core import APPS, read, save, cmark
from sample import fixtures, sample, classify, evidence
from evaluate_rules import paths, policies, last, rank_history, grade, put, flatten
from route import crosses, prev
from scan_rules import render


def alternate(out, work, mode, f):
    # Revisit the sole non-persistent goal with the first improvement still present in F.
    key, e, past = next(sample(out, ["markdown"]))
    log = read(out / "inline/log.json")
    mask = int(log["values"][e["runtime"] + "/" + e["f"]]["passed"], 16)
    t = next(i for i in log["history"][e["i"]]["up"] if (1 << i) & mask)
    target = f[t]
    assert t != e["t"]
    trace = read(paths(out, key)[0])
    w = f[e["w"]]
    path = out / "inline/alternate.json"
    if mode == "collect":
        _, _, choices, refs = policies(
            target, past, {"graph": trace["graph"]}, cmark(work)
        )
        docs = flatten(choices)
        obs = [
            render(work, e["project"], e[k], e["runtime"], docs)
            for k in ("o", "b", "f0", "f")
        ]
        data = dict(zip(docs, zip(*obs, strict=True), strict=True))
        assert all([data[x][j] for x in docs] == obs[j] for j in range(4))
        data[w["text"]] = read(paths(out, key)[1])["data"][w["text"]]
        save(path, dict(t=t, ref=refs, selected=choices, data=data))
        return
    v = read(path)
    sets, _, choices, refs = policies(
        target, past, {"graph": trace["graph"]}, v["ref"].__getitem__
    )
    assert v["t"] == t and v["selected"] == choices and refs == v["ref"]
    assert v["data"][w["text"]] == read(paths(out, key)[1])["data"][w["text"]]
    assert grade(v, w, target["text"], False)["match"] == "0111"
    targets = sets[0, 0][0]["targets"]
    rows = []
    for m, xs in choices.items():
        checks = [grade(v, w, x, x not in targets) for x in xs]
        rows.append(
            dict(
                chain=key,
                target=target["id"],
                method=m,
                match=" ".join(g["match"] for g in checks),
                hit=max(g["same"] for g in checks),
                two=max(g["two"] for g in checks),
            )
        )
    put(out, "alternate", rows, mode == "check")


def reach(out, work, mode, f):
    # Compute a ceiling for retrieval alone. No tested version is consulted here.
    import json
    from hashlib import sha256

    rows = []
    for key, e, past in sample(out, APPS):
        if not past:
            continue
        tr, r = paths(out, key)
        kind, weights = classify(read(tr), past)
        if kind == "missing":
            continue
        gold = f[e["w"]]["text"]
        raw = read(r)
        target = f[e["t"]]
        task = last.build(
            target["text"], target["section"], evidence(past), raw["ref"].__getitem__
        )
        name = out / "audit" / (key + "-reach.json")
        ordered = sorted(task["history"])
        if mode == "collect":
            ref = cmark(work)
            stats = []
            for i, x in enumerate(ordered):
                base = {q["text"] for q in prev.probe(i, x, ref, task["tag"])}
                new = {
                    u
                    for _, u in crosses(x, weights)
                    if prev.signature(ref(u)) != prev.signature(ref(x))
                }
                assert gold not in task["targets"]
                candidates = sorted((base | new) - set(task["targets"]))
                stats.append(
                    dict(
                        n=len(candidates),
                        digest=sha256(json.dumps(candidates).encode()).hexdigest(),
                        flip=gold in base,
                        wrap=gold in new,
                    )
                )
            save(name, stats)
            print(
                key,
                len(ordered),
                sum(s["flip"] or s["wrap"] for s in stats),
                flush=True,
            )
            continue
        stats = read(name)
        sources = [
            x for s, x in zip(stats, ordered, strict=True) if s["flip"] or s["wrap"]
        ]
        row = dict(
            chain=key,
            seeds=len(stats),
            derivations=sum(s["n"] for s in stats),
            sources=len(sources),
            flip=sum(s["flip"] for s in stats),
            wrap=sum(s["wrap"] for s in stats),
        )
        for r, w in enumerate(({}, weights)):
            ranks = rank_history(task, w)
            row[f"best{r}"] = min(
                [group.index(x) + 1 for group in ranks for x in sources if x in group],
                default="",
            )
        rows.append(row)
    if mode != "collect":
        put(out, "reach", rows, mode == "check")


if __name__ == "__main__":
    mode = sys.argv[1]
    out = Path(sys.argv[2])
    work = Path(sys.argv[3]).resolve() if mode == "collect" else None
    f = fixtures(out)
    alternate(out, work, mode, f)
    reach(out, work, mode, f)
