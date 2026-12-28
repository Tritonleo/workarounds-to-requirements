"""Commit to all policies from pre-change evidence. Then replay and score separately."""

from pathlib import Path
import sys
import csv
import json
from collections import defaultdict
from random import Random
from core import HERE, APPS, save, read, cmark, normal
from route import setup, trim, select, old, last, ARMS, STAGES, rank_history
from sample import fixtures, evidence, sample, panels, classify, weights
from scan_rules import render
from measure import grade, put


def policies(target, past, trace, reference):
    kind, w = classify(trace, past)
    assert kind != "missing"
    ref = {}

    def oracle(x):
        if x not in ref:
            ref[x] = reference(x)
        return ref[x]

    raw = last.build(target["text"], target["section"], evidence(past), oracle)
    assert normal(ref[target["text"]]) == normal(target["want"])
    assert raw["history"]
    sets = {(r, g): setup(raw, oracle, w, r, g) for r in (0, 1) for g in (0, 1)}
    caps = {}
    chosen = {}
    for (r, g), (t, p, cov) in sets.items():
        for k in (0, 1):
            cap = trim(t, cov, p, k, 0)
            assert len(set(cap)) == len(cap) == 24 and set(cap) <= set(p)
            caps[r, g, k] = cap
            for s in (0, 1):
                chosen[f"{r}{g}{k}{s}"] = select(t, cov, cap, s, 0)
    t, p, cov = sets[1, 1]
    cap = caps[1, 1, 1]
    chosen.update({m: old.baseline(t, cap, m, 0) for m in ARMS[:4]})
    chosen["logged"] = select(t, cov, cap, 1, 0, True)
    static = setup(raw, oracle, weights(trace["graph"], True), 1, 1)
    t0, p0, c0 = static
    chosen["static"] = select(t0, c0, trim(t0, c0, p0, 1, 0), 1, 0)
    oldcov = old.Coverage(raw)
    oldcap = last.truncate(raw, oldcov, last.pools(raw)[1], 1, 0)
    assert oldcap == caps[0, 0, 0] and chosen["0000"] == last.pick(
        raw, oldcov, oldcap, 1, 0
    )
    assert all(
        len(xs) == len(set(xs)) == 4 and xs[0] == target["text"]
        for xs in chosen.values()
    )
    return sets, caps, chosen, ref


def paths(out, k):
    return out / "traces" / (k + ".json"), out / "replay" / (k + ".json")


def flatten(choices):
    return [x for m in sorted(choices) for x in choices[m]]


def documents(sets, choices):
    return sorted(
        set.union(*(set(t["rows"]) for t, _, _ in sets.values()), set(flatten(choices)))
    )


def capture(work, out, apps):
    f = fixtures(out)
    (out / "replay").mkdir(exist_ok=True)
    ref = cmark(work)
    for key, e, past in sample(out, apps):
        tr, run = paths(out, key)
        if not past:
            continue
        trace = read(tr)
        assert trace["event"] == e and trace["source"] == past["sha"]
        if classify(trace, past)[0] == "missing":
            continue
        sets, _, choices, refs = policies(
            f[e["t"]], past, {"graph": trace["graph"]}, ref
        )
        flat = flatten(choices)

        def execute(k, docs):
            return render(work, e["project"], e[k], e["runtime"], docs)

        live = [execute(k, flat) for k in ("o", "b")]
        # Held-out witness only enters after the live four-probe decisions.
        docs = sorted(set(documents(sets, choices)) | {f[e["w"]]["text"]})
        data = dict(
            zip(
                docs,
                zip(*(execute(k, docs) for k in ("o", "b", "f0", "f")), strict=True),
                strict=True,
            )
        )
        assert all([data[x][i] for x in flat] == v for i, v in enumerate(live))
        save(run, dict(event=e, selected=choices, live=live, ref=refs, data=data))
        print(key, len(docs), len(refs), flush=True)


def audit_record(trace, past, e):
    assert trace["event"] == e and trace["source"] == past["sha"]
    for r in trace["graph"]:
        fp = r["path"]
        assert fp in trace["files"]
        hit = {n for n, c in trace["lines"].get(fp, []) if c in (0, 2)}
        for _, n in r["lines"]:
            assert n in hit
        assert bool(r["level"]) == bool(r["lines"])


def earlier():
    return {
        r["case"][:7]
        for r in csv.DictReader(
            (HERE.parent / "paired-search/results/cases.csv").read_text().splitlines()
        )
    }


def examine(out, key, e, past, f, tables):
    a = e["project"]
    tr, run = paths(out, key)
    target, w = f[e["t"]], f[e["w"]]
    z = w["text"]
    trace = read(tr) if past else {}
    if past:
        audit_record(trace, past, e)
    group, weight = classify(trace, past)
    meta = dict(
        project=a,
        chain=key,
        part="pr" if "pr" in e else e.get("part", "main"),
        evidence=group,
    )
    tables["cases"].append(
        dict(
            **meta,
            **{k: e[k] for k in ("o", "b", "f0", "f", "cutoff")},
            pr=e.get("pr", ""),
            target=target["id"],
            witness=w["id"],
            spec=int(e["spec"]),
            prior_B=int(e["b"][:7] in earlier()),
            prior_F=int(e["f"][:7] in earlier()),
            source=past["sha"] if past else "",
            end=past["end"] if past else "",
            build=past.get("build", "") if past else "",
            historical=len(evidence(past)),
            files=len(trace.get("lines", {})),
            rules=json.dumps(weight, sort_keys=True),
        )
    )
    if group == "missing":
        return
    raw = read(run)
    assert raw["event"] == e
    sets, caps, choices, refs = policies(
        target, past, {"graph": trace["graph"]}, raw["ref"].__getitem__
    )
    flat = flatten(choices)
    assert choices == raw["selected"] and refs == raw["ref"]
    assert len(raw["live"]) == 2 and all(
        [raw["data"][x][i] for x in flat] == v for i, v in enumerate(raw["live"])
    )
    docs = documents(sets, choices)
    assert set(raw["data"]) == set(docs) | {z}
    assert all(v is not None for v in raw["data"][z])
    assert [normal(v) == normal(w["want"]) for v in raw["data"][z]] == [
        True,
        False,
        False,
        True,
    ]
    ids = {x: i for i, x in enumerate(docs)}
    t, p, c = sets[1, 1]
    target_set = set(t["targets"])
    flags = {x: grade(raw, w, x, x not in target_set) for x in docs}
    assert flags[target["text"]]["match"].startswith("01")
    good = {x for x in docs if flags[x]["same"]}
    logged = set(t["history"])
    assert not logged & target_set
    for i, x in enumerate(docs):
        tables["inputs"].append(
            dict(
                **meta,
                id=i,
                text=json.dumps(x, ensure_ascii=False),
                logged=int(x in logged),
                role="T" if x in target_set else "P",
                retrieved=int(x in t["retrieved"]),
                derived=int(x in t["probes"]),
                axis=t["probes"].get(x, {}).get("axis", ""),
                pool=int(x in p),
                kept=int(x in caps[1, 1, 1]),
                chosen=int(x in choices["1111"]),
                **flags[x],
            )
        )
    for r in (0, 1):
        v = sets[r, 0][0]
        rank = rank_history(v, weight if r else {})
        assert v["retrieved"] == rank[0][:12] + rank[1][:12]
        place = next(
            ((k, ls.index(z) + 1) for k, ls in enumerate(rank) if z in ls), ("", "")
        )
        tables["retrieval"].append(
            dict(
                **meta,
                r=r,
                logged=len(logged),
                w_logged=int(z in logged),
                cross=place[0],
                rank=place[1],
                retrieved=len(v["retrieved"]),
                w_retrieved=int(z in v["retrieved"]),
                valid=len(good.intersection(v["retrieved"])),
                seeds=len(v["seeds"]),
            )
        )

    def score(m, xs, scenario="main", seed=0):
        assert len(xs) == len(set(xs)) == 4 and xs[0] == target["text"]
        guards = [x for x in xs if x not in target_set]
        row = dict(
            **meta,
            method=m,
            scenario=scenario,
            seed=seed,
            steps=" ".join(str(ids[x]) for x in xs),
            hit=int(bool(good.intersection(xs))),
            exact=int(z in xs and z in good),
            two=max(flags[x]["two"] for x in xs),
            guards=len(guards),
            old_ok=sum(flags[x]["match"][0] == "1" for x in guards),
            logged=len(logged.intersection(guards)),
            cross=int(len({last.context(old.gates(x)) for x in guards}) > 1),
        )
        tables["primary" if scenario == "main" else "trials"].append(row)
        return row["hit"]

    for m, xs in choices.items():
        hit = score(m, xs)
        if m not in STAGES:
            continue
        r, g, k, s = map(int, m)
        tg, ps, cov = sets[r, g]
        cap = caps[r, g, k]
        assert set(xs) <= set(cap) | target_set
        full = select(tg, cov, ps, s, 0)
        gen = good.intersection(ps)
        kept = good.intersection(cap)
        tables["stages"].append(
            dict(
                **meta,
                method=m,
                total=len(ps),
                valid=len(gen),
                generated=int(bool(gen)),
                kept_valid=len(kept),
                kept=int(bool(kept)),
                hit=hit,
                uncapped=int(bool(good.intersection(full))),
                failure="hit"
                if hit
                else "generation"
                if not gen
                else "truncation"
                if not kept
                else "selection",
            )
        )
    tables["costs"].append(
        dict(
            **meta,
            queries=len(refs),
            docs=len(raw["data"]),
            missing=sum(x is None for vs in raw["data"].values() for x in vs),
            affected=sum(r["level"] > 0 for r in trace["graph"]),
            target_F=int(flags[target["text"]]["match"][-1] == "1"),
            new_valid=len(good.intersection(p) - set(sets[0, 0][1])),
            static_same=int(choices["static"] == choices["1111"]),
        )
    )
    reserved = set(old.protected(t))
    for seed in range(32):
        order = sorted(set(p) | set(sets[0, 0][1]))
        Random(key + str(seed)).shuffle(order)
        for scenario in ("tie", "perturb"):
            for i in (0, 1):
                task, ps, cov = sets[i, i]
                if scenario == "perturb":
                    rest = set(ps) - reserved
                    ps = sorted(
                        reserved
                        | set([x for x in order if x in rest][: len(rest) * 4 // 5])
                    )
                cap = trim(task, cov, ps, i, seed)
                for m in ARMS[:4] + ARMS[-2:] if i else ("0000",):
                    xs = (
                        select(task, cov, cap, int(m[-1]), seed)
                        if m in STAGES
                        else old.baseline(task, cap, m, seed)
                    )
                    score(m, xs, scenario, seed)


def summarize(tables):
    grouped = defaultdict(list)
    for v in tables["cases"]:
        if v["evidence"] == "missing":
            continue
        grouped[v["part"] + "-" + v["evidence"]].append(v["chain"])
        if v["part"] == "main" and not v["prior_B"] and not v["prior_F"]:
            grouped["both-unseen-" + v["evidence"]].append(v["chain"])
    for group, keys in grouped.items():
        for m in (*STAGES, *ARMS[:4], "static", "logged"):
            rows = [
                r for r in tables["primary"] if r["method"] == m and r["chain"] in keys
            ]
            assert len(rows) == len(keys)
            tables["summary"].append(
                dict(
                    group=group,
                    method=m,
                    n=len(rows),
                    **{
                        k: sum(r[k] for r in rows)
                        for k in (
                            "hit",
                            "exact",
                            "two",
                            "old_ok",
                            "logged",
                            "guards",
                            "cross",
                        )
                    },
                )
            )
        counts = defaultdict(int)
        for row in tables["trials"]:
            if row["chain"] in keys:
                counts[row["scenario"], row["seed"], row["method"]] += row["hit"]
        for scenario in ("tie", "perturb"):
            for seed in range(32):
                scores = {m: counts[scenario, seed, m] for m in ARMS}
                delta = scores["1111"] - max(scores[m] for m in ARMS[:-1])
                tables["stability"].append(
                    dict(
                        group=group, scenario=scenario, seed=seed, **scores, delta=delta
                    )
                )


def analyze(out, apps, check):
    f = fixtures(out)
    outdata = defaultdict(list)
    for s, events in panels(out, apps):
        outdata["screen"].append(s)
    for item in sample(out, apps):
        examine(out, *item, f, outdata)
        print(item[0], flush=True)
    summarize(outdata)
    for name, rows in outdata.items():
        put(out, name, rows, check)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "collect":
        capture(Path(sys.argv[2]).resolve(), Path(sys.argv[3]), sys.argv[4:] or APPS)
    else:
        analyze(Path(sys.argv[2]), sys.argv[3:] or APPS, mode == "check")
