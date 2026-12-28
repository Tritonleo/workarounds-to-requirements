"""Recompute screening, observable symptoms, stage ablations and paired stability."""

import argparse
import csv
import io
import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from random import Random

from builds import DATA, REPOS, revisions
from common import normal, symptoms
from replay import key, read, tasks
from screen import chains
from strategy_combo import Coverage, baseline, make, pool, protected

CONTROLS = ("H", "I", "C", "C+", "LG", "000")
SEEDS = range(32)


def table(data, filename, rows, check):
    text = io.StringIO()
    w = csv.DictWriter(text, fieldnames=rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    target = data / (filename + ".csv")
    if check:
        if target.read_bytes() != text.getvalue().encode():
            raise ValueError("different: " + filename)
    else:
        target.write_bytes(text.getvalue().encode())


def audit(app, log, fixtures):
    hist = log["history"]
    passed = log["passed"]
    partial = log["author_only"]
    assert set(passed) == set(revisions(hist))
    assert all(passed[k] == "unreadable" for k in partial)
    n = sum(x["source"] != "prior" for x in fixtures)
    for row in hist:
        if row["omit"]:
            continue
        a, b = [partial.get(row[k], passed[row[k]]) for k in ("o", "b")]
        if {a, b} & {"unbuilt", "unreadable"}:
            assert "up" not in row
            continue
        size = n if {row["o"], row["b"]} & partial.keys() else len(fixtures)
        x, y = int(a, 16), int(b, 16)
        low = (1 << size) - 1
        assert sum(1 << v for v in row["up"]) == (y & ~x & low)
        assert sum(1 << v for v in row["down"]) == (x & ~y & low)
    return dict(
        project=app,
        changes=len(hist),
        omitted=sum(e["omit"] for e in hist),
        snapshots=len(passed),
        unbuilt=list(passed.values()).count("unbuilt"),
        short=len(partial),
        missing=list(passed.values()).count("unreadable") - len(partial),
        tested=sum("up" in e for e in hist),
        improved=sum(bool(e.get("up")) for e in hist),
        both=sum(bool(e.get("up") and e["down"]) for e in hist),
    )


def draw(t, available, n, salt):
    fixed = protected(t)
    rest = sorted(set(available) - set(fixed))
    return sorted(fixed + Random(salt).sample(rest, n - len(fixed)))


def score(task, raw, witness):
    data = raw["data"]
    ref = raw["ref"]
    a = task["anchor"]
    assert [normal(y) == normal(ref[a]) for y in data[a][:2]] == [False, True]
    assert [normal(y) == normal(witness["want"]) for y in data[witness["text"]]] == [
        True,
        False,
        False,
        True,
    ]
    direction = set(symptoms(witness["want"], data[witness["text"]][1]))
    flags = {}
    for x, r in task["rows"].items():
        match = [normal(y) == normal(ref[x]) for y in data[x]]
        loss = r["role"] == "P" and match[:2] == [True, False]
        shape = symptoms(ref[x], data[x][1]) if loss else []
        restored = loss and match[2:] == [False, True]
        same = bool(restored and direction.intersection(shape))
        exact = x == witness["text"] and same
        flags[x] = dict(
            match="".join(str(int(b)) for b in match),
            loss=int(loss),
            restored=int(restored),
            same=int(same),
            exact=int(exact),
            shape=" ".join(shape),
        )
    return flags


def process(e, t, w, raw, out, short):
    code = key(e)
    task = make(t["text"], t["section"], raw["ref"].__getitem__)
    assert raw["event"] == e and set(raw["data"]) == set(task["rows"]) | {w["text"]}
    rows = task["rows"]
    ids = {x: i for i, x in enumerate(rows)}
    flags = score(task, raw, w)

    def eligible(xs, metric="same"):
        return [x for x in xs if flags[x][metric]]

    cov = Coverage(task)
    pools = [pool(task, g) for g in (0, 1)]
    assert set(pools[0]) <= set(pools[1])
    meta = dict(
        chain=code,
        project=e["project"],
        direct=int(e["direct"]),
        spec=int(e["spec"]),
        interval=int(code in short),
    )

    def trial(scenario, seed, method, chosen, guards):
        assert len(chosen) == len(set(chosen)) == 4 and chosen[0] == task["anchor"]
        assert set(chosen) <= set(guards + task["targets"])
        hits = eligible(chosen)
        row = dict(
            meta,
            scenario=scenario,
            seed=seed,
            method=method,
            steps=" ".join(str(ids[x]) for x in chosen),
            hit=int(bool(hits)),
            first=chosen.index(hits[0]) + 1 if hits else 0,
            exact=int(bool(eligible(chosen, "exact"))),
            two=int(bool(eligible(chosen, "loss"))),
            possible=int(bool(eligible(guards))),
        )
        out["trials"].append(row)
        if scenario == "tie" and seed == 0:
            out["primary"].append(row)
            if method == "111":
                assert raw["selected"] == chosen
                for i, x in enumerate(chosen):
                    assert raw["data"][x][:2] == [rr[i] for rr in raw["live"]]

    main = {}
    for g, ps in enumerate(pools):
        pure = [
            x
            for x in ps
            if any("@" in s and int(s[0]) <= g + 1 for s in rows[x]["from"])
        ]
        for k in [0, 1]:
            guard = cov.truncate(task, ps, k, 0)
            assert len(set(guard)) == len(guard) == 24
            main[g, k] = guard
            for s in [0, 1]:
                method = f"{g}{k}{s}"
                chosen = (
                    cov.select(task, guard, 0) if s else baseline(task, guard, "LG", 0)
                )
                full = cov.select(task, ps, 0) if s else baseline(task, ps, "LG", 0)
                av, kept, hit = map(
                    lambda v: int(bool(eligible(v))), [ps, guard, chosen]
                )
                failure = (
                    "generation"
                    if not av
                    else "cap"
                    if not kept
                    else "selection"
                    if not hit
                    else "hit"
                )
                out["stages"].append(
                    dict(
                        meta,
                        method=method,
                        total=len(ps),
                        synthetic=len(pure),
                        syn_found=int(bool(eligible(pure))),
                        full_count=len(eligible(ps)),
                        kept_count=len(eligible(guard)),
                        generated=av,
                        kept=kept,
                        hit=hit,
                        no_cap=int(bool(eligible(full))),
                        stage=failure,
                    )
                )
                if k == 0:
                    trial("full", 0, "full" + str(g) + str(s), full, ps)
                if method not in ("000", "111"):
                    trial("tie", 0, method, chosen, guard)
    # Post hoc diagnostic only. For a cap miss, replace the final non-control
    # slot with each confirmed guard in turn. No injected result is a main hit.
    for g, ps in enumerate(pools):
        for k in [0, 1]:
            kept = main[g, k]

            def coverage(xs):
                union = 0
                for z in xs + task["targets"]:
                    union |= cov.bits[z]
                return union.bit_count()

            out["coverage"].append(
                dict(
                    meta,
                    g=g,
                    k=k,
                    total=coverage(ps),
                    covered=coverage(kept),
                    fraction=round(coverage(kept) / coverage(ps), 6),
                    valid=len(eligible(kept)),
                )
            )
    if not eligible(main[1, 1]):
        for extra in eligible(pools[1]):
            guards = main[1, 1][:-1] + [extra]
            assert set(protected(task)) <= set(guards) and len(set(guards)) == 24
            seen = 0
            for z in main[1, 1] + task["targets"]:
                seen |= cov.bits[z]
            v = dict(
                meta,
                id=ids[extra],
                exact=flags[extra]["exact"],
                pairs=cov.bits[extra].bit_count(),
                uncovered=(cov.bits[extra] & ~seen).bit_count(),
                identical=sum(
                    cov.bits[z] == cov.bits[extra] for z in main[1, 1] + task["targets"]
                ),
            )
            for name in ("C", "C+", "LG", "S1"):
                sel = (
                    cov.select(task, guards, 0)
                    if name == "S1"
                    else baseline(task, guards, name, 0)
                )
                v[name] = int(extra in sel)
            out["rescue"].append(v)
    for x, i in ids.items():
        r = rows[x]
        out["inputs"].append(
            dict(
                chain=code,
                id=i,
                role=r["role"],
                stage=r["stage"],
                op=r["op"],
                origin=" ".join(r["from"]),
                text=json.dumps(x, ensure_ascii=False),
                **flags[x],
                **{f"K{a}{b}": int(x in main[a, b]) for a, b in main},
            )
        )
    out["cases"].append(
        dict(
            meta,
            o=e["o"],
            b=e["b"],
            f0=e["f0"],
            f=e["f"],
            target=t["id"],
            witness=w["id"],
            tag=task["tag"],
            sensitive=" ".join(task["sensitive"]),
            symptom=" ".join(symptoms(w["want"], raw["data"][w["text"]][1])),
            target_F=int(flags[task["anchor"]]["match"][-1]),
            requests=len(rows),
            reference=len(raw["ref"]),
        )
    )

    @lru_cache(None)
    def select(available, method, seed):
        return baseline(task, list(available), method, seed)

    for seed in SEEDS:
        salt = code + "-" + str(seed)
        # Volume-matched test. Same number of unique guards as G0, retain H and I.
        ps = draw(task, pools[1], len(pools[0]), salt + "-size")
        guard = cov.truncate(task, ps, 1, 0)
        out["matched"].append(
            dict(
                meta,
                seed=seed,
                G0=len(pools[0]),
                G1=len(ps),
                generated=int(bool(eligible(ps))),
                kept=int(bool(eligible(guard))),
                hit=int(bool(eligible(cov.select(task, guard, 0)))),
            )
        )
        # Uniform truncation, post hoc. Same backgrounds and 24 slots.
        uniform = draw(task, pools[1], 24, salt + "-uniform")
        out["uniform"].append(
            dict(
                meta,
                seed=seed,
                kept=int(bool(eligible(uniform))),
                LG=int(bool(eligible(baseline(task, uniform, "LG", 0)))),
                S1=int(bool(eligible(cov.select(task, uniform, 0)))),
            )
        )
        for scenario in ("tie", "perturb"):
            if scenario == "tie":
                q = pools
                tie = seed
            else:
                q = [
                    draw(
                        task,
                        x,
                        len(protected(task)) + (len(x) - len(protected(task))) * 4 // 5,
                        salt,
                    )
                    for x in pools
                ]
                tie = 0
            orig = cov.truncate(task, q[0], 0, tie)
            guard = cov.truncate(task, q[1], 1, tie)
            assert len(guard) == len(orig) == 24
            trial(scenario, seed, "000", select(tuple(orig), "LG", tie), orig)
            for control in CONTROLS[:-1]:
                chosen = select(tuple(guard), control, tie)
                trial(scenario, seed, control, chosen, guard)
            trial(scenario, seed, "111", cov.select(task, guard, tie), guard)


def evaluate(data, apps, check):
    fixtures, events, reps = tasks(data, apps)
    out = defaultdict(list)
    short = {key(x) for x in chains(events, True)}
    assert short <= {key(x) for x in reps}
    for app in apps:
        r = audit(app, read(data, app), fixtures)
        groups = [e for e in reps if e["project"] == app]
        runs = read(data, "runs-" + app)
        assert set(runs) == {key(e) for e in groups}
        out["history"].append(
            dict(
                r,
                events=sum(e["project"] == app for e in events),
                chains=len(groups),
                direct=sum(e["direct"] for e in groups),
            )
        )
        for e in groups:
            process(e, fixtures[e["t"]], fixtures[e["w"]], runs[key(e)], out, short)
    for name in [
        "direct",
        "all",
        "spec",
        "interval",
        "native",
        "narrow",
        *["without-" + a for a in apps],
    ]:

        def include(r):
            if name == "all":
                return True
            if name == "narrow":
                return r["direct"] and r["chain"] not in {
                    "a37bd643f",
                    "e4c43ea43",
                    "cb4981c55",
                }
            if name == "native":
                return r["direct"] and r["project"] in (
                    "goldmark",
                    "md4c",
                    "commonmark-java",
                )
            if name.startswith("without-"):
                return r["direct"] and r["project"] != name.removeprefix("without-")
            return r[name] and r["direct"]

        n = sum(include(r) for r in out["cases"])
        if not n:
            continue
        for method in dict.fromkeys(r["method"] for r in out["primary"]):
            rs = [r for r in out["primary"] if include(r) and r["method"] == method]
            assert len(rs) == n
            out["summary"].append(
                dict(
                    scope=name,
                    method=method,
                    n=n,
                    **{
                        k: sum(x[k] for x in rs)
                        for k in ("hit", "exact", "two", "possible")
                    },
                )
            )
        for scenario in ("tie", "perturb"):
            sets = defaultdict(dict)
            for r in out["trials"]:
                if (
                    r["scenario"] == scenario
                    and include(r)
                    and r["method"] in (*CONTROLS, "111")
                ):
                    sets[r["seed"]].setdefault(r["method"], 0)
                    sets[r["seed"]][r["method"]] += r["hit"]
            assert len(sets) == len(SEEDS)
            for m in (*CONTROLS, "best"):
                delta = [
                    d["111"] - (d[m] if m != "best" else max(d[x] for x in CONTROLS))
                    for d in sets.values()
                ]
                out["stability"].append(
                    dict(
                        scope=name,
                        scenario=scenario,
                        against=m,
                        win=sum(d > 0 for d in delta),
                        tie=delta.count(0),
                        loss=sum(d < 0 for d in delta),
                        total=sum(d["111"] for d in sets.values()),
                        comparator=sum(d["111"] for d in sets.values()) - sum(delta),
                    )
                )
    for k, v in out.items():
        if v:
            table(data, k, v, check)
    print(
        "Condition combinations:",
        len(reps),
        "chains,",
        len(out["inputs"]),
        "inputs,",
        len(out["trials"]),
        "traces",
    )
    for scope in ("direct", "all"):
        print(
            scope,
            [
                (r["method"], r["hit"], r["n"])
                for r in out["summary"]
                if r["scope"] == scope
            ],
        )
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--data", type=Path, default=DATA)
    p.add_argument("apps", nargs="*")
    args = p.parse_args()
    evaluate(
        args.data,
        args.apps
        or [
            a for a in REPOS if not (args.data.name == "releases" and a == "gomarkdown")
        ],
        args.check,
    )
