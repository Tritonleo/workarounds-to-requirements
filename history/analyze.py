"""Reconstruct decisions before opening grading data, then isolate each stage."""

import json
import sys
from collections import defaultdict
from pathlib import Path
from random import Random
from bridge import normal, read
from runstudy import panels, plan, primary
from history_policy import STAGES, ARMS, old, ctx, pools, pick, truncate
from measure import grade, put, subset
from shared import symptoms


def examine(folder, item, out):
    key, tag, e, target, w, past = item
    raw = read(folder / "runs" / (key + ".json"))
    assert raw["event"] == e and raw["history"] == (past and past["sha"])
    assert not past or (
        past["published"] < e["cutoff"]
        and past["index"] < e["index"]
        and past["mode"] == e["runtime"]
    )
    t, ref = plan(target, past, raw["ref"].__getitem__)
    cov = old.Coverage(t)
    cut, choices = primary(t, cov)
    assert choices == raw["selected"]
    a = target["text"]
    z = w["text"]
    prior = t["history"]
    assert not set(t["targets"]) & prior.keys()
    refs = set(t["rows"])
    masked = choices["111"]
    if z in prior:
        alt, extra = plan(target, past, raw["ref"].__getitem__, z)
        assert z not in alt["history"]
        masked = primary(alt)[1]["111"]
        refs.update(alt["rows"])
        ref.update(extra)
    assert ref == raw["ref"] and refs | {z} == set(raw["data"])
    assert len(raw["live"]) == 2
    flat = [x for m in sorted(choices) for x in choices[m]]
    assert all(
        [raw["data"][x][i] for x in flat] == r for i, r in enumerate(raw["live"])
    )
    assert all(v is not None for v in raw["data"][z])
    assert [normal(v) == normal(w["want"]) for v in raw["data"][z]] == [
        True,
        False,
        False,
        True,
    ]
    flags = {x: grade(raw, w, x, x not in t["targets"]) for x in refs}
    assert flags[a]["match"].startswith("01")
    good = {x for x in t["rows"] if flags[x]["same"]}
    ps = pools(t)
    oldpool = set(ps[0])
    assert oldpool <= set(ps[1]) and good <= set(ps[1])
    assert all(
        len(set(xs)) == len(xs) == 24 and set(xs) <= set(ps[g])
        for (g, k), xs in cut.items()
    )
    meta = dict(group=tag, chain=key, project=e["project"])
    ids = {x: i for i, x in enumerate(t["rows"])}
    generated = set(t["probes"])
    selected = choices["111"]
    logset = set(ps[1]) & prior.keys()
    out["cases"].append(
        dict(
            **meta,
            **{k: e[k] for k in ("o", "b", "f0", "f", "cutoff")},
            target=target["id"],
            witness=w["id"],
            symptom=" ".join(symptoms(w["want"], raw["data"][z][1])),
            same_topic=int(w["section"] == target["section"]),
            target_F=int(flags[a]["match"][-1] == "1"),
            source=past["sha"] if past else "",
            published=past["published"] if past else "",
            job=past["job"] if past else "",
            records=len(past["hits"]) if past else 0,
            eligible=len(prior),
            logged_in_pool=len(logset),
            stale=sum(flags[x]["match"][0] == "0" for x in logset),
            w_logged=int(z in prior),
            w_retrieved=int(z in t["retrieved"]),
            w_in_old=int(z in oldpool),
            w_kept=int(z in cut[1, 1]),
            masked=int(any(flags[x]["same"] for x in masked)),
            masked_steps=json.dumps(masked),
            queries=len(ref),
            documents=len(raw["data"]),
            missing=sum(y is None for vs in raw["data"].values() for y in vs),
        )
    )
    for x, r in t["rows"].items():
        q = t["probes"].get(x, {})
        if q:
            parent = t["seeds"][q["seed"]]
            assert (
                parent in prior
                and parent[: q["start"]] + q["after"] + parent[q["end"] :] == x
            )
        out["inputs"].append(
            dict(
                **meta,
                id=ids[x],
                text=json.dumps(x, ensure_ascii=False),
                role=r["role"],
                old=int(x in oldpool),
                logged=int(x in prior),
                retrieved=int(x in t["retrieved"]),
                parent=ids[parent] if q else "",
                axis=q.get("axis", ""),
                mode=q.get("mode", ""),
                context=json.dumps(ctx(t, x)),
                cap=int(x in cut[1, 1]),
                selected=int(x in selected),
                **flags[x],
            )
        )

    def trial(scenario, seed, m, xs, guards):
        assert (
            len(set(xs)) == len(xs) == 4
            and xs[0] == a
            and set(xs) <= set(guards) | set(t["targets"])
        )
        gs = [x for x in xs if x not in t["targets"]]
        row = dict(
            **meta,
            scenario=scenario,
            seed=seed,
            method=m,
            steps=" ".join(str(ids[x]) for x in xs),
            hit=int(bool(good.intersection(xs))),
            exact=max(flags[x]["exact"] for x in xs),
            two=max(flags[x]["two"] for x in xs),
            non_w=int(bool((good - {z}).intersection(xs))),
            guards=len(gs),
            logged=sum(x in prior for x in gs),
            old_ok=sum(flags[x]["match"][0] == "1" for x in gs),
            contexts=len({ctx(t, x) for x in gs}),
        )
        out["primary" if scenario == "main" else "trials"].append(row)
        return row["hit"]

    for m, xs in choices.items():
        guards = cut[int(m[0]), int(m[1])] if m in STAGES else cut[1, 1]
        hit = trial("main", 0, m, xs, guards)
        if m not in STAGES:
            continue
        p = ps[int(m[0])]
        valid = good.intersection(p)
        kept = valid.intersection(guards)
        full = pick(t, cov, p, int(m[2]), 0)
        out["stages"].append(
            dict(
                **meta,
                method=m,
                total=len(p),
                valid=len(valid),
                generated=int(bool(valid)),
                log_valid=len(valid & prior.keys()),
                add_valid=len(valid - oldpool),
                probe_valid=len((valid - oldpool) & generated),
                kept_valid=len(kept),
                kept=int(bool(kept)),
                hit=hit,
                uncapped=int(bool(good.intersection(full))),
                stage="hit"
                if hit
                else "generation"
                if not valid
                else "cap"
                if not kept
                else "selection",
            )
        )
    if not past:
        assert choices["000"] == selected
    for seed in range(32):
        salt = key + "-" + str(seed)
        fixed = set(old.protected(t)) | (set(ps[1]) - oldpool)
        assert len(fixed) <= len(oldpool)
        equal = sorted(
            fixed
            | set(
                Random(salt + "-size").sample(
                    sorted(oldpool - fixed), len(oldpool) - len(fixed)
                )
            )
        )
        assert len(equal) == len(oldpool)
        cap = truncate(t, cov, equal, 1, 0)
        out["matched"].append(
            dict(
                **meta,
                seed=seed,
                generated=int(bool(good.intersection(equal))),
                kept=int(bool(good.intersection(cap))),
                hit=int(bool(good.intersection(pick(t, cov, cap, 1, 0)))),
            )
        )
        for scenario, pair in [("tie", ps), ("perturb", subset(t, ps, salt))]:
            baseline = truncate(t, cov, pair[0], 0, seed)
            common = truncate(t, cov, pair[1], 1, seed)
            for m in ARMS:
                guards = baseline if m == "000" else common
                xs = (
                    pick(t, cov, guards, int(m[-1]), seed)
                    if m in STAGES
                    else old.baseline(t, guards, m, seed)
                )
                trial(scenario, seed, m, xs, guards)


def summarize(out):
    groups = list(dict.fromkeys(v["group"] for v in out["cases"]))
    for group in groups:
        keys = {v["chain"] for v in out["cases"] if v["group"] == group}
        for m in (*STAGES, *ARMS[:4], "local"):
            rows = [
                r for r in out["primary"] if r["chain"] in keys and r["method"] == m
            ]
            assert len(rows) == len(keys)
            out["summary"].append(
                dict(
                    group=group,
                    method=m,
                    n=len(keys),
                    **{
                        k: sum(r[k] for r in rows)
                        for k in (
                            "hit",
                            "exact",
                            "two",
                            "non_w",
                            "guards",
                            "logged",
                            "old_ok",
                            "contexts",
                        )
                    },
                )
            )
        counts = defaultdict(int)
        for r in out["trials"]:
            if r["chain"] in keys:
                counts[r["scenario"], r["seed"], r["method"]] += r["hit"]
        for scenario in ("tie", "perturb"):
            for seed in range(32):
                v = {m: counts[scenario, seed, m] for m in ARMS}
                delta = v["111"] - max(v[m] for m in ARMS[:-1])
                out["stability"].append(
                    dict(group=group, scenario=scenario, seed=seed, **v, delta=delta)
                )


def main(folder, check):
    out = defaultdict(list)
    for stats, items in panels(folder):
        out["screening"].append(stats)
        for item in items:
            examine(folder, item, out)
            print(item[0], flush=True)
    summarize(out)
    for name, rows in out.items():
        put(folder, name, rows, check)
    assert len(list((folder / "runs").glob("*.json"))) == len(out["cases"])


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--check" in sys.argv)
