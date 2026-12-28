"""Reconstruct all four-probe policies from their allowed inputs, then score."""

import sys
import csv
import io
import json
from collections import defaultdict
from random import Random
from pathlib import Path

from shared import DATA, read, chains, normal, symptoms
from capture import development, heldout, build
from screening import load_all
from sources import EARLY, REPOS
from boundary import old, pools, truncate, select, signature

ARMS = ("H", "I", "C", "C+", "000", "110", "111")
SEEDS = range(32)
STAGES = tuple(f"{i:03b}" for i in range(8))


def put(folder, name, rows, check):
    txt = io.StringIO()
    writer = csv.DictWriter(txt, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    p = folder / (name + ".csv")
    if check:
        if p.read_bytes() != txt.getvalue().encode():
            raise ValueError(name)
    else:
        p.write_bytes(txt.getvalue().encode())


def grade(raw, w, x, is_guard):
    data = raw["data"][x]
    ref = raw["ref"][x]
    match = "".join(
        "?" if y is None else str(int(normal(y) == normal(ref))) for y in data
    )
    loss = is_guard and match.startswith("10")
    shape = symptoms(ref, data[1]) if loss else []
    direction = symptoms(w["want"], raw["data"][w["text"]][1])
    valid = bool(loss and match == "1001" and set(shape) & set(direction))
    return dict(
        match=match,
        two=int(loss),
        same=int(valid),
        exact=int(valid and x == w["text"]),
        shape=" ".join(shape),
    )


def subset(t, ps, seed):
    # Both pools see the same relative order on their intersection.
    rank = list(ps[1])
    Random(seed).shuffle(rank)
    reserved = old.protected(t)

    def trim(xs):
        rest = set(xs) - set(reserved)
        return sorted(reserved + [x for x in rank if x in rest][: len(rest) * 4 // 5])

    return tuple(map(trim, ps))


def equal(t, ps, seed):
    fixed = set(old.protected(t)) | set(t["evidence"])
    assert len(fixed) <= len(ps[0])
    other = sorted(set(ps[1]) - fixed)
    return sorted(fixed | set(Random(seed).sample(other, len(ps[0]) - len(fixed))))


def examine(folder, item, unseen, short, out, dev):
    key, e, t, w, prior = item
    group = (
        "test"
        if not dev
        else (
            "release"
            if key.startswith("tags-")
            else ("dev" if e["direct"] else "extra")
        )
    )
    raw = read(folder / ("dev" if dev else "test") / (key + ".json"))
    assert e == raw["event"]
    if prior:
        for name in ("ref", "data"):
            assert not set(raw[name]) & set(prior[name])
            raw[name].update(prior[name])
    task, ref, primary = build(t, raw["ref"].__getitem__)
    assert ref == raw["ref"] and primary == raw["selected"]
    rows = task["rows"]
    ids = {x: i for i, x in enumerate(rows)}
    assert set(raw["data"]) == set(rows) | {w["text"]}
    assert normal(ref[t["text"]]) == normal(t["want"])
    d = raw["data"][w["text"]]
    assert all(y is not None for y in d) and [
        normal(y) == normal(w["want"]) for y in d
    ] == [True, False, False, True]
    assert all(
        raw["data"][x][:2] == [v[i] for v in raw["live"]] for i, x in enumerate(primary)
    )
    flags = {x: grade(raw, w, x, r["role"] == "P") for x, r in rows.items()}
    assert flags[t["text"]]["match"].startswith("01")
    ev = task["evidence"]
    ps = pools(task)
    legacy = set(ps[0])
    cov = old.Coverage(task)
    good = {x for x in rows if flags[x]["same"]}
    assert good <= set(ps[1]) and set(ps[0]) <= set(ps[1])
    meta = dict(group=group, chain=key, project=e["project"])
    # Record each reference-grounded slot intervention, including ties and overlaps.
    for q in task["edges"]:
        x = q["text"]
        seed = task["roots"][q["seed"]]
        assert seed[: q["start"]] + q["after"] + seed[q["end"] :] == x
        assert (signature(ref[x]) != signature(ref[seed])) == (q["mode"] == "flip")
        out["edges"].append(
            dict(
                **meta,
                id=ids[x],
                seed=q["seed"],
                axis=q["axis"],
                start=q["start"],
                end=q["end"],
                before=json.dumps(q["before"]),
                after=json.dumps(q["after"]),
                cost=q["cost"],
                mode=q["mode"],
                relevance=q["relevance"],
                in_old=int(x in legacy),
                same=flags[x]["same"],
            )
        )
    same_scope = int(t["section"] == w["section"])
    clean = int(not {t["text"], w["text"]} & unseen)
    out["cases"].append(
        dict(
            **meta,
            **{k: e[k] for k in ("o", "b", "f0", "f")},
            target=t["id"],
            witness=w["id"],
            same_topic=same_scope,
            new_project=int(not dev and e["project"] not in EARLY),
            fresh=clean,
            interval=int(key in short),
            target_F=int(flags[t["text"]]["match"][-1] == "1"),
            symptom=" ".join(symptoms(w["want"], d[1])),
            slots=len(
                {(q["seed"], q["axis"], q["start"], q["end"]) for q in task["edges"]}
            ),
            root_slots=len(
                {
                    (q["axis"], q["start"], q["end"])
                    for q in task["edges"]
                    if q["seed"] == 0
                }
            ),
            boundary=len(ev),
            boundary_valid=len(good & ev.keys()),
            added=len(set(ev) - legacy),
            added_valid=len(good - legacy),
            root_valid=len({q["text"] for q in task["edges"] if q["seed"] == 0} & good),
            queries=len(ref),
            documents=len(raw["data"]),
            missing=sum(y is None for v in raw["data"].values() for y in v),
        )
    )
    saved = {}

    def trial(scenario, seed, arm, xs, guard):
        assert len(xs) == len(set(xs)) == 4 and xs[0] == t["text"]
        assert set(xs) <= set(guard) | set(task["targets"])
        found = [x for x in xs if x in good]
        row = dict(
            **meta,
            scenario=scenario,
            seed=seed,
            method=arm,
            steps=" ".join(str(ids[x]) for x in xs),
            hit=int(bool(found)),
            first=xs.index(found[0]) + 1 if found else 0,
            exact=max(flags[x]["exact"] for x in xs),
            two=max(flags[x]["two"] for x in xs),
            kept=int(bool(good.intersection(guard))),
            unseen_hit=int(any(x != w["text"] for x in found)),
        )
        if scenario == "main":
            out["primary"].append(row)
        elif scenario in ("tie", "perturb"):
            out["trials"].append(row)
        return row

    def choose(xs, method, s):
        return (
            select(task, cov, xs, int(method[-1]), s)
            if method in STAGES
            else old.baseline(task, xs, method, s)
        )

    for g, p in enumerate(ps):
        synth = {
            x
            for x in p
            if any("@" in tag for tag in rows[x].get("from", [])) or g and x in ev
        }
        for k in (0, 1):
            picked = saved[g, k] = truncate(task, cov, p, k, 0)
            assert len(set(picked)) == len(picked) == 24 and set(picked) <= set(p)
            for s in (0, 1):
                method = f"{g}{k}{s}"
                chosen = choose(picked, method, 0)
                rec = trial("main", 0, method, chosen, picked)
                no_cap = choose(p, method, 0)
                generated = good.intersection(p)
                remains = good.intersection(picked)
                stage = (
                    "generation"
                    if not generated
                    else "cap"
                    if not remains
                    else "selection"
                    if not rec["hit"]
                    else "hit"
                )
                out["stages"].append(
                    dict(
                        **meta,
                        method=method,
                        total=len(p),
                        synthetic=len(synth),
                        synth_valid=len(good & synth),
                        valid=len(generated),
                        generated=int(bool(generated)),
                        kept_valid=len(remains),
                        kept=int(bool(remains)),
                        hit=rec["hit"],
                        uncapped=int(bool(good.intersection(no_cap))),
                        uncapped_steps=" ".join(str(ids[x]) for x in no_cap),
                        stage=stage,
                    )
                )
                if method == "111":
                    assert chosen == primary
                if method == "000" and prior:
                    assert chosen == prior["selected"]
    guard = saved[1, 1]
    for arm in ARMS[:4]:
        trial("main", 0, arm, choose(guard, arm, 0), guard)
    for x, r in rows.items():
        info = ev.get(x, {})
        out["inputs"].append(
            dict(
                **meta,
                id=ids[x],
                text=json.dumps(x, ensure_ascii=False),
                role=r["role"],
                op=r["op"],
                author=int("human" in r.get("from", [])),
                old=int(x in legacy),
                boundary=int(x in ev),
                axis=info.get("axis", ""),
                mode=info.get("mode", ""),
                **flags[x],
                **{f"K{g}{k}": int(x in xs) for (g, k), xs in saved.items()},
            )
        )
    if dev:
        return
    if not good.intersection(guard):
        for x in sorted(good):
            injected = guard[:-1] + [x]
            assert set(old.protected(task)) <= set(injected)
            out["rescue"].append(
                dict(
                    **meta,
                    id=ids[x],
                    exact=flags[x]["exact"],
                    **{
                        arm: int(x in choose(injected, arm, 0))
                        for arm in ("C", "C+", "110", "111")
                    },
                )
            )
    for seed in SEEDS:
        salt = key + "-" + str(seed)
        matched = equal(task, ps, salt + "-size")
        assert len(matched) == len(legacy)
        for k in (0, 1):
            cap = truncate(task, cov, matched, k, 0)
            out["matched"].append(
                dict(
                    **meta,
                    seed=seed,
                    k=k,
                    n=len(matched),
                    valid=len(good.intersection(matched)),
                    generated=int(bool(good.intersection(matched))),
                    kept=int(bool(good.intersection(cap))),
                    S0=int(bool(good.intersection(select(task, cov, cap, 0, 0)))),
                    S1=int(bool(good.intersection(select(task, cov, cap, 1, 0)))),
                )
            )
        for scenario in ("tie", "perturb"):
            tie = seed if scenario == "tie" else 0
            p0, p1 = ps if scenario == "tie" else subset(task, ps, salt)
            org = truncate(task, cov, p0, 0, tie)
            cap = truncate(task, cov, p1, 1, tie)
            for arm in ARMS:
                c = org if arm == "000" else cap
                trial(scenario, seed, arm, choose(c, arm, tie), c)


def evaluate(folder, check=False):
    out = defaultdict(list)
    f, events, stats = load_all(folder)
    out["history"] = stats
    short = {e["b"][:10] for e in chains(events, True)}
    dev = list(development())
    seen = {x["text"] for _, _, t, w, _ in dev for x in (t, w)}
    test = list(heldout(folder))
    assert len(test) >= 3 and len(
        {x for _, e, *_ in test for x in (e["b"], e["f"])}
    ) == 2 * len(test)
    assert {e["project"] for _, e, *_ in test}.isdisjoint(
        e["project"] for _, e, *_ in dev
    )
    for item in test + dev:
        examine(folder, item, seen, short, out, item[4] is not None)
    main = {r["chain"] for r in out["cases"] if r["group"] == "test"}
    assert short <= main
    for mode in [
        "test",
        "new_project",
        "fresh",
        "interval",
        "same_topic",
        "target_F",
        "dev",
        "release",
        "extra",
    ] + ["without-" + a for a in REPOS]:
        keys = {
            r["chain"]
            for r in out["cases"]
            if r["group"] == mode
            or (
                r["group"] == "test"
                and (
                    r["project"] != mode[8:]
                    if mode.startswith("without-")
                    else r.get(mode) == 1
                )
            )
        }
        for method in STAGES + ARMS[:4]:
            rs = [
                r
                for r in out["primary"]
                if r["chain"] in keys and r["method"] == method
            ]
            assert len(rs) == len(keys)
            out["summary"].append(
                dict(
                    scope=mode,
                    method=method,
                    n=len(rs),
                    **{
                        k: sum(r[k] for r in rs)
                        for k in ("hit", "two", "exact", "kept", "unseen_hit")
                    },
                )
            )
        if mode in ("dev", "extra", "release"):
            continue
        for scenario in ("tie", "perturb"):
            sums = defaultdict(int)
            for r in out["trials"]:
                if r["chain"] in keys and r["scenario"] == scenario:
                    sums[r["seed"], r["method"]] += r["hit"]
            for arm in ARMS[:-1] + ("best",):
                ds = [
                    sums[i, "111"]
                    - (
                        max(sums[i, a] for a in ARMS[:-1])
                        if arm == "best"
                        else sums[i, arm]
                    )
                    for i in SEEDS
                ]
                out["stability"].append(
                    dict(
                        scope=mode,
                        scenario=scenario,
                        against=arm,
                        win=sum(v > 0 for v in ds),
                        tie=ds.count(0),
                        loss=sum(v < 0 for v in ds),
                    )
                )
    for name, rows in out.items():
        if rows:
            put(folder, name, rows, check)
    print(
        len(test),
        "test chains",
        len(dev),
        "development replays",
        len(out["trials"]),
        "trial traces",
    )
    for group in ("test", "dev", "release"):
        print(
            group,
            [
                (r["method"], r["hit"], r["n"])
                for r in out["summary"]
                if r["scope"] == group
            ],
        )
    return out


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]) if len(sys.argv) > 1 else DATA, "--check" in sys.argv)
