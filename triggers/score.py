"""Offline outcome scoring, factor swaps, equal budgets and sensitivity."""

from pathlib import Path
from collections import defaultdict
import sys
import json
from hashlib import sha256
from random import Random
from link import PREV
from observe import source, allowed, choose, flatten, load, union
from core import read, normal
from sweep import identify, GROUPS
from pairs import ordered, METHODS, ARMS, select, trim, base, old, model, rank
from measure import grade, put


def text(x):
    return json.dumps(
        x if len(x) < 180 else x[:70] + " ... " + x[-40:], ensure_ascii=False
    )


def analyze(out, sample, tables):
    key, part, e, t, w, p = sample
    tr = allowed(out, key, part, e, p)
    label = tr["label"] if tr else "missing"
    meta = dict(part=part, project=e["project"], chain=key)
    if label == "missing":
        raise ValueError("insufficient support " + key)
    v = load(out, key)
    sets, caps, choices, prior, refs = choose(t, tr, v["ref"].__getitem__)
    assert refs == v["ref"] and choices == v["selected"]
    assert len(v["live"]) == 2 and all(
        [v["data"][x][j] for x in flatten(choices)] == v["live"][j] for j in (0, 1)
    )
    if part == "dev":
        assert (
            choices["prior"]
            == read(PREV / "results/replay" / (key[4:] + ".json"))["selected"]["1111"]
        )
    docs = union(sets, prior, choices)
    ids = {x: i for i, x in enumerate(docs)}
    raw = v["data"]
    z = w["text"]
    assert set(raw) == set(docs) | {z} == set(v["independent"])
    assert normal(v["independent"][z]) == normal(w["want"])
    assert all(y is not None for y in raw[z])
    assert "".join(str(int(normal(y) == normal(w["want"]))) for y in raw[z]) == "1001"
    task, pool, cv = sets[1, 1]
    H = task["history"]
    targets = set(task["targets"])
    flags = {x: grade(v, w, x, x not in targets) for x in docs}
    assert flags[t["text"]]["match"][:2] == "01"
    good = {x for x, r in flags.items() if r["same"]}
    dual = {x for x in docs if normal(v["independent"][x]) == normal(refs[x])}
    prof = model(tr["conditions"])
    assert t["text"] in dual
    tables["cases"].append(
        dict(
            **meta,
            **{k: e[k] for k in ("o", "b", "f0", "f", "cutoff")},
            target=t["id"],
            witness=w["id"],
            ttext=text(t["text"]),
            wtext=text(z),
            goal=flags[t["text"]]["match"],
            evidence=label,
            history=p["sha"],
            end=p["end"],
            sessions=p.get("sessions", ""),
            logged=len(H),
            files=len(tr["lines"]),
            scopes=sum(r["level"] > 0 for r in tr["graph"]),
            signals=len(tr["conditions"]),
            axes=" ".join(sorted(prof)),
            w_logged=int(z in H),
            reference=len(refs),
            audit=len(raw),
            missing=sum(y is None for ys in raw.values() for y in ys),
        )
    )
    for x in docs:
        tables["inputs"].append(
            dict(
                **meta,
                id=ids[x],
                short=text(x),
                size=len(x),
                sha=sha256(x.encode()).hexdigest(),
                role="T" if x in targets else "P",
                logged=int(x in H),
                pool=int(x in pool),
                kept=int(x in caps[1, 1, 1]),
                chosen=int(x in choices["1111"]),
                dual=int(x in dual),
                **flags[x],
            )
        )
    for a in (0, 1):
        u = sets[a, 1][0]
        aa, bb = rank(u, prof, tr["weights"], a)
        assert u["seeds"] == aa[:2] + bb[:2]
        tables["retrieval"].append(
            dict(
                **meta,
                e=a,
                logged=len(H),
                target_context=len(aa),
                other_context=len(bb),
                retrieved=len(u["retrieved"]),
                seeds=len(u["seeds"]),
                seed_ids=" ".join(str(ids[x]) for x in u["seeds"]),
                old_ok=sum(flags[x]["match"][0] == "1" for x in u["retrieved"]),
                change=len(set(u["retrieved"]) - set(sets[0, 1][0]["retrieved"])),
                useful=len(good & set(u["retrieved"])),
                witness=int(z in u["retrieved"]),
            )
        )

    def pair_ok(x, y):
        return flags[x]["match"] == "1111" and y in good

    def first_rank(ps):
        return next((i for i, pair in enumerate(ps, 1) if pair_ok(*pair)), "")

    full = ordered(task, pool, 0)
    clipped = ordered(task, caps[1, 1, 1], 0)

    def good_ids(xs):
        return " ".join(str(i) for i in sorted(ids[x] for x in good.intersection(xs)))

    tables["funnel"].append(
        dict(
            **meta,
            signals=len(tr["conditions"]),
            history=len(H),
            parents=len(task["seeds"]),
            parent_change=len(set(task["seeds"]) - set(sets[0, 1][0]["seeds"])),
            valid_pool=good_ids(pool),
            valid_children=good_ids(task["probes"]),
            valid_old_cap=good_ids(caps[1, 1, 0]),
            valid_new_cap=good_ids(caps[1, 1, 1]),
            pairs=len(full),
            first_valid=first_rank(full),
            kept_pairs=len(clipped),
            first_valid_kept=first_rank(clipped),
            hit_ids=good_ids(choices["1111"]),
        )
    )
    for (a, b), (u, ps, c) in sets.items():
        for (x, y), (priority, axis) in sorted(u["pairs"].items()):
            q = u["probes"][y]
            tables["pairs"].append(
                dict(
                    **meta,
                    e=a,
                    g=b,
                    parent=ids[x],
                    child=ids[y],
                    axis=axis,
                    score=priority[0],
                    change=q["mode"],
                    begin=q.get("start", ""),
                    end=q.get("end", ""),
                    before=text(q.get("before", "")),
                    after=text(q.get("after", "")),
                    pm=flags[x]["match"],
                    cm=flags[y]["match"],
                    valid=int(pair_ok(x, y)),
                    oldkeep=int({x, y} <= set(caps[a, b, 0])),
                    keep=int({x, y} <= set(caps[a, b, 1])),
                    chosen=int(choices[f"{a}{b}11"][1::2] == [x, y]),
                )
            )

    def assess(m, xs, scenario="main", seed=0):
        assert len(set(xs)) == len(xs) == 4 and xs[0] == t["text"]
        guards = [x for x in xs if x not in targets]
        row = dict(
            **meta,
            method=m,
            scenario=scenario,
            seed=seed,
            ids=" ".join(str(ids[x]) for x in xs),
            hit=int(bool(good.intersection(xs))),
            exact=int(z in xs and z in good),
            dual=int(bool(good.intersection(xs) & dual)),
            two=int(any(flags[x]["two"] for x in guards)),
            guards=len(guards),
            logged=sum(x in H for x in guards),
            before=sum(flags[x]["match"][0] == "1" for x in guards),
            match=" ".join(flags[x]["match"] for x in xs),
        )
        tables["primary" if scenario == "main" else "seeds"].append(row)
        return row["hit"]

    for m, xs in choices.items():
        hit = assess(m, xs)
        if m not in METHODS and m != "prior":
            continue
        if m == "prior":
            u, ps, c = prior
            cap = base.trim(u, c, ps, 1, 0)
            directed = base.select(u, c, ps, 1, 0)
        else:
            a, b, k, s = map(int, m)
            u, ps, c = sets[a, b]
            cap = caps[a, b, k]
            directed = select(u, c, ps, s, 0)
        assert set(xs) <= set(cap) | targets
        matches = good & set(ps)
        saved = matches & set(cap)
        pairs = u.get("pairs", {})
        full = [(x, y) for x, y in pairs if x in cap and y in cap]
        pair = tuple(xs[1::2])
        tables["stages"].append(
            dict(
                **meta,
                method=m,
                n=len(ps),
                queries=u.get("queries", ""),
                edits=len(u["probes"]),
                pairs=len(pairs),
                valid=len(matches),
                dual=len(matches & dual),
                added=len(matches - set(prior[1])),
                generated=int(bool(matches)),
                exact_generated=int(z in matches),
                pair_valid=sum(pair_ok(*p) for p in pairs),
                kept_count=len(saved),
                kept=int(bool(saved)),
                exact_kept=int(z in saved),
                complete=len(full),
                pair_kept=sum(pair_ok(*p) for p in full),
                pair_selected=int(pair in full),
                pair_hit=int(pair in full and pair_ok(*pair)),
                hit=hit,
                exact_hit=int(z in xs and z in good),
                unlimited=int(bool(good.intersection(directed))),
                failure="hit"
                if hit
                else "generation"
                if not matches
                else "truncation"
                if not saved
                else "selection",
            )
        )
    reserved = set(old.protected(task))
    for seed in range(32):
        order = sorted(set(pool) | set(prior[1]) | set(sets[0, 0][1]))
        Random(key + str(seed)).shuffle(order)
        for scenario in ("tie", "subset"):
            for i, (u, pool0, c) in enumerate([prior, sets[0, 0], sets[1, 1]]):
                ps = pool0
                if scenario == "subset":
                    rest = set(ps) - reserved
                    ps = sorted(
                        reserved
                        | set([x for x in order if x in rest][: len(rest) * 4 // 5])
                    )
                if i == 0:
                    cap = base.trim(u, c, ps, 1, seed)
                    assess("prior", base.select(u, c, cap, 1, seed), scenario, seed)
                elif i == 1:
                    cap = trim(u, c, ps, 0, seed)
                    assess("0000", select(u, c, cap, 0, seed), scenario, seed)
                else:
                    cap = trim(u, c, ps, 1, seed)
                    for m in ARMS[:4]:
                        assess(m, old.baseline(u, cap, m, seed), scenario, seed)
                    for s in (0, 1):
                        assess(
                            "111" + str(s), select(u, c, cap, s, seed), scenario, seed
                        )


def aggregate(tables):
    groups = defaultdict(set)
    for r in tables["cases"]:
        part = r["part"]
        k = r["chain"]
        groups[part].add(k)
        if part == "test":
            groups["omit-" + r["project"]]  # reserve name
            if r["evidence"] == "line":
                groups["absolute"].add(k)
        if part == "extra":
            groups[r["project"]].add(k)
    for g in list(groups):
        if g.startswith("omit-"):
            groups[g] = {
                r["chain"]
                for r in tables["cases"]
                if r["part"] == "test" and r["project"] != g[5:]
            }
    for group, keys in groups.items():
        if not keys:
            continue
        for m in (*METHODS, "prior", *ARMS[:4], "generic"):
            rows = [
                r for r in tables["primary"] if r["chain"] in keys and r["method"] == m
            ]
            assert len(rows) == len(keys)
            tables["summary"].append(
                dict(
                    group=group,
                    method=m,
                    n=len(keys),
                    **{
                        k: sum(r[k] for r in rows)
                        for k in (
                            "hit",
                            "dual",
                            "exact",
                            "two",
                            "before",
                            "guards",
                            "logged",
                        )
                    },
                )
            )
        trials = defaultdict(int)
        for row in tables["seeds"]:
            if row["chain"] in keys:
                trials[row["scenario"], row["seed"], row["method"]] += row["hit"]
        for scenario in ("tie", "subset"):
            for seed in range(32):
                scores = {m: trials[scenario, seed, m] for m in ARMS}
                tables["stability"].append(
                    dict(
                        group=group,
                        scenario=scenario,
                        seed=seed,
                        **scores,
                        margin=scores["1111"] - max(scores[m] for m in ARMS[:-1]),
                    )
                )


def all_tables(out, check):
    tables = defaultdict(list)
    for g in GROUPS:
        tables["screen"].append(identify(out, g)[0])
    for item in source(out):
        print(item[0], flush=True)
        analyze(out, item, tables)
    aggregate(tables)
    for name, rows in tables.items():
        put(out, name, rows, check)


if __name__ == "__main__":
    all_tables(Path(sys.argv[1]), "--check" in sys.argv)
