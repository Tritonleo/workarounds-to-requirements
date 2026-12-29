"""Offline policy reconstruction, 16 matched variants, and per-chain analysis."""

from collections import defaultdict
from pathlib import Path
from hashlib import sha256
from random import Random
import sys
import json
from bridge_local import PRE, OUT
from cohort import cases, allowed
from core import read, normal
from measure import grade, put
from observe import flatten, load
from execute import data
from allocate import ARMS, METHODS, old, cut, decision, pairs
from reference import pack, contract
import challenge as ch
import follow


def short(x):
    return json.dumps(
        x if len(x) < 170 else x[:80] + " ... " + x[-32:], ensure_ascii=False
    )


def analyze(out, item, tables):
    key, part, e, t, w, p = item
    tr = allowed(out, key, part, e, p)
    meta = dict(part=part, project=e["project"], chain=key)
    values = dict(
        **meta,
        **{k: e[k] for k in ("o", "b", "f0", "f", "cutoff")},
        pr=e.get("pr", ""),
        goal=t["id"],
        witness=w["id"],
        target=short(t["text"]),
        symptom=short(w["text"]),
        source=p["sha"],
        end=p["end"],
        sessions=p["sessions"],
        evidence=tr["label"],
        files=len(tr["lines"]),
        covered=sum(bool(r["level"]) for r in tr["graph"]),
        signals=len(tr["conditions"]),
        implicit=len(tr["implicit"]),
        operations=" ".join(sorted(set(z["op"] for z in tr["implicit"]))),
    )
    if tr["label"] == "missing":
        tables["excluded"].append(values)
        return
    v = data(out, key)
    r, sets, caps = pack(**contract(t, tr), lookup=v["ref"].__getitem__)
    assert all(v[q] == r[q] for q in ("modes", "selected", "ref"))
    selected = r["selected"]
    assert v["live"] == [[v["data"][x][j] for x in flatten(selected)] for j in (0, 1)]
    if part == "dev":
        assert selected["prior"] == load(PRE / "results", key)["selected"]["1111"]
    docs = r["docs"]
    ids = {x: i for i, x in enumerate(docs)}
    assert set(docs) | {w["text"]} == set(v["data"]) == set(v["independent"])
    assert normal(v["independent"][w["text"]]) == normal(w["want"])
    assert (
        "".join(str(int(normal(y) == normal(w["want"]))) for y in v["data"][w["text"]])
        == "1001"
    )
    u, pool, cv = sets[1, 1]
    H = u["history"]
    T = set(u["targets"])
    labels = {x: grade(v, w, x, x not in T) for x in docs}
    dual = {x for x in docs if normal(v["ref"][x]) == normal(v["independent"][x])}
    good = {x for x in docs if labels[x]["same"]}
    goal = labels[t["text"]]["match"]
    assert goal.startswith("01") and t["text"] in dual
    if part != "dev":
        assert goal == "0111"
    hist = sorted({x for x, _, _ in tr["entries"] if x in v["ref"]})

    def correct(s):
        return {
            x
            for x, y in zip(hist, v["later_audit"][s], strict=True)
            if x in H and y is not None and normal(y) == normal(v["ref"][x])
        }

    src, oldok, newok = map(correct, (p["sha"], e["o"], e["b"]))
    tables["chains"].append(
        dict(
            **values,
            match=goal,
            history=len(H),
            on_source=len(src),
            on_o=len(oldok),
            lost=len(oldok - newok),
            w_history=int(w["text"] in H),
            refs=len(v["ref"]),
            audit=len(v["data"]),
            missing=sum(y is None for ys in v["data"].values() for y in ys),
        )
    )
    for x in docs:
        tables["inputs"].append(
            dict(
                **meta,
                id=ids[x],
                text=short(x),
                digest=sha256(x.encode()).hexdigest(),
                size=len(x),
                target=int(x in T),
                history=int(x in H),
                full=int(x in pool),
                kept=int(x in caps[1, 1, 1]),
                chosen=int(x in selected["1111"]),
                dual=int(x in dual),
                **labels[x],
            )
        )

    def assess(m, xs, seed=0, scenario="main", mode=""):
        assert len(xs) == len(set(xs)) == 4 and xs[0] == t["text"]
        guards = set(xs) - T
        hit = good & guards
        row = dict(
            **meta,
            method=m,
            scenario=scenario,
            seed=seed,
            allocation=mode,
            ids=" ".join(str(ids[x]) for x in xs),
            match=" ".join(labels[x]["match"] for x in xs),
            guards=len(guards),
            before=sum(labels[x]["match"][0] == "1" for x in guards),
            hit=int(bool(hit)),
            exact=int(w["text"] in hit),
            dual=int(bool(hit & dual)),
            two=int(any(labels[x]["two"] for x in guards)),
        )
        tables["primary" if scenario == "main" else "trials"].append(row)
        return row["hit"]

    for m, xs in selected.items():
        hit = assess(m, xs, mode=r["modes"].get("0000" if m == "prior" else m, ""))
        if m not in METHODS:
            continue
        a, located, k, d = map(int, m)
        task, ps, c = sets[a, located]
        cap = caps[a, located, k]
        assert set(xs) <= set(cap) | T and len(set(cap)) == 24
        val = set(ps) & good
        retained = set(cap) & good
        children = set(task["probes"])
        ok = {
            (x, y)
            for x, y in task["pairs"]
            if y in good and labels[x]["match"] == "1111"
        }
        complete = {p for p in ok if set(p) <= set(cap)}
        assert task["queries"] <= 1024 and len(children) <= 128
        tables["stages"].append(
            dict(
                **meta,
                method=m,
                seeds=len(task["seeds"]),
                parents_changed=len(set(task["seeds"]) - set(sets[0, 0][0]["seeds"])),
                queries=task["queries"],
                edits=len(children),
                mapped=sum("loc" in q for q in task["probes"].values()),
                n=len(ps),
                valid=len(val),
                new=len(val - set(sets[0, 0][1])),
                generated=int(bool(val)),
                valid_edits=len(val & children),
                derived=int(bool(val & children)),
                pairs=len(ok),
                kept_count=len(retained),
                kept=int(bool(retained)),
                kept_edits=len(retained & children),
                kept_pairs=len(complete),
                pair_choice=int(r["modes"][m] == "pair"),
                hit=hit,
                failure="hit"
                if hit
                else "generation"
                if not val
                else "truncation"
                if not retained
                else "selection",
            )
        )
        if k or d:
            continue
        for (x, y), (_, axis) in task["pairs"].items():
            q = task["probes"][y]
            assert x in H and x != y
            op = q.get("op", -1)
            if op >= 0:
                assert a and op < len(tr["implicit"])
            start, end = q.get("loc", ("", ""))
            if start != "":
                assert (
                    0 <= start <= end <= len(x)
                    and x[: q["start"]] + q["after"] + x[q["end"] :] == y
                )
            tables["positions"].append(
                dict(
                    **meta,
                    variant=m[:2],
                    parent=ids[x],
                    child=ids[y],
                    axis=axis,
                    operation=tr["implicit"][op]["op"] if op >= 0 else "",
                    source_line=tr["implicit"][op]["line"] if op >= 0 else "",
                    span_start=start,
                    span_end=end,
                    trigger=short(x[start:end]) if start != "" else "",
                    edit_start=q.get("start", ""),
                    edit_end=q.get("end", ""),
                    after=short(q.get("after", "")),
                    strength=q.get("strength", 0),
                    rivals=q.get("alternatives", ""),
                    flip=int(q["mode"] == "flip"),
                    parent_match=labels[x]["match"],
                    child_match=labels[y]["match"],
                    valid=int((x, y) in ok),
                    kept=int({x, y} <= set(caps[a, located, 1])),
                    chosen=int(selected[m[:2] + "11"][1::2] == [x, y]),
                )
            )
    reserved = set(old.protected(u))
    for seed in range(32):
        order = sorted(set(pool) | set(sets[0, 0][1]))
        Random(key + str(seed)).shuffle(order)
        for scenario in ("tie", "subset"):
            for i in (0, 1):
                task, ps, c = sets[i, i]
                if scenario == "subset":
                    rest = set(ps) - reserved
                    ps = sorted(
                        reserved
                        | set([x for x in order if x in rest][: len(rest) * 4 // 5])
                    )
                limit = cut(task, c, ps, i, seed)
                if not i:
                    assess(
                        "prior",
                        pairs.select(task, c, limit, 1, seed),
                        seed,
                        scenario,
                        "pair" if pairs.ordered(task, limit, seed) else "fallback",
                    )
                else:
                    for m in ARMS[:4]:
                        assess(m, old.baseline(task, limit, m, seed), seed, scenario)
                    for m in ARMS[5:]:
                        z, mode = decision(
                            task, c, limit, "auto" if m == "1111" else m, seed
                        )
                        assess(m, z, seed, scenario, mode)


def aggregate(tables):
    groups = defaultdict(set)
    for c in tables["chains"]:
        groups[c["part"]].add(c["chain"])
        if c["part"] != "dev":
            groups["explore"].add(c["chain"])
            if c["evidence"] == "line":
                groups["absolute"].add(c["chain"])
    for c in tables["chains"]:
        if c["part"] != "dev":
            groups["omit-" + c["project"]] = {
                x["chain"]
                for x in tables["chains"]
                if x["part"] != "dev" and x["project"] != c["project"]
            }
    for group, keys in groups.items():
        if not keys:
            continue
        for m in (*METHODS, *ARMS[:-1]):
            rr = [
                r for r in tables["primary"] if r["chain"] in keys and r["method"] == m
            ]
            assert len(rr) == len(keys)
            tables["summary"].append(
                dict(
                    group=group,
                    method=m,
                    n=len(keys),
                    **{
                        k: sum(r[k] for r in rr)
                        for k in ("guards", "before", "two", "hit", "dual", "exact")
                    },
                    pairs=sum(r["allocation"] == "pair" for r in rr),
                )
            )
        scores = defaultdict(int)
        for r in tables["trials"]:
            if r["chain"] in keys:
                scores[r["scenario"], r["seed"], r["method"]] += r["hit"]
        for mode in ("tie", "subset"):
            for seed in range(32):
                a = {m: scores[mode, seed, m] for m in ARMS}
                tables["stability"].append(
                    dict(
                        group=group,
                        mode=mode,
                        seed=seed,
                        **a,
                        margin=a["1111"] - max(a[k] for k in ARMS[:-1]),
                    )
                )
        cells = {
            (r["chain"], r["method"]): r for r in tables["stages"] if r["chain"] in keys
        }
        metrics = "queries edits mapped n valid new generated valid_edits derived pairs kept_count kept kept_edits kept_pairs pair_choice hit".split()
        for m in METHODS:
            tables["effects"].append(
                dict(
                    group=group,
                    method=m,
                    chains=len(keys),
                    **{k: sum(cells[c, m][k] for c in keys) for k in metrics},
                )
            )
        for i, step in enumerate("ILKD"):
            for k in metrics:
                diffs = [
                    cells[c, m[:i] + "1" + m[i + 1 :]][k] - cells[c, m][k]
                    for c in keys
                    for m in METHODS
                    if m[i] == "0"
                ]
                tables["factorial"].append(
                    dict(
                        group=group,
                        stage=step,
                        metric=k,
                        n=len(keys),
                        gain=sum(d > 0 for d in diffs),
                        flat=diffs.count(0),
                        loss=sum(d < 0 for d in diffs),
                        net=sum(diffs),
                    )
                )


def main(out, check):
    tables = defaultdict(list)
    f = read(out / "panel.json")
    for g in ch.GROUPS:
        z = ch.identify(g, f, read(out / (g + "-screen.json")))[0]
        tables["screen"].append(dict(**z, pr=0, kind="primary"))
    for stats, _ in follow.reports(out):
        tables["screen"].append(stats)
    for sample in cases(out):
        print(sample[0], flush=True)
        analyze(out, sample, tables)
    aggregate(tables)
    for tab, rows in tables.items():
        put(out, tab, rows, check)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT, "--check" in sys.argv)
