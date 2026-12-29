"""Reconstruct the policies from reference records, then evaluate outcomes."""

from collections import defaultdict
from hashlib import sha256
import json
import sys
from pathlib import Path
from paths_scope import PREV
from discovery import reports
from evidence_scope import cases, allowed
from policy_scope import contract, policies, source, perturb, BASELINES, FULL, METHODS
from structure import chapters, joints
from core import normal, read
from execute import data
from observe import flatten
from measure import grade, put


def quote(s):
    return json.dumps(
        s if len(s) < 180 else s[:95] + " … " + s[-55:], ensure_ascii=False
    )


def analyze(out, item, tabs):
    k, part, e, t, w, p = item
    tr = allowed(out, k, part, e, p)
    meta = dict(part=part, project=e["project"], chain=k)
    info = dict(
        **meta,
        **{name: e[name] for name in ("o", "b", "f0", "f", "cutoff")},
        source=p["sha"],
        end=p["end"],
        sessions=p["sessions"],
        evidence=tr["label"],
        entries=len(tr["entries"]),
        files=len(tr["lines"]),
        linked=sum(bool(r["level"]) for r in tr["graph"]),
        goal=t["id"],
        target=quote(t["text"]),
        chapter=t["section"],
        protection=w["id"],
        witness=quote(w["text"]),
    )
    tabs["chains"].append(info)
    if tr["label"] == "missing":
        return
    z = data(out, k)
    r, sets, caps = policies(**contract(t, tr), lookup=z["ref"].__getitem__)
    assert r["ref"] == z["ref"] and r["selected"] == z["selected"]
    if part == "dev":
        assert r["selected"]["prior"] == data(PREV / "results", k)["selected"]["1111"]
    assert z["live"] == [
        [z["data"][x][j] for x in flatten(r["selected"])] for j in (0, 1)
    ]
    z["ref"].update(z["extra_ref"])
    a = t["text"]
    b = w["text"]
    full, pool, _ = sets[1, 1, 1]
    targets = set(full["targets"])
    hist = set(full["history"])
    universe = set(r["docs"]) | set(chapters()) | {x[0] for x in tr["entries"]} | {b}
    assert universe == set(z["data"]) == set(z["independent"])
    docs = sorted(universe)
    ids = {x: i for i, x in enumerate(docs)}
    labels = {x: grade(z, w, x, x not in targets) for x in docs}
    dual = {x for x in docs if normal(z["ref"][x]) == normal(z["independent"][x])}
    good = {x for x in docs if labels[x]["same"]}
    assert normal(z["ref"][a]) == normal(t["want"]) and normal(z["ref"][b]) == normal(
        w["want"]
    )
    assert (
        labels[a]["match"] == "0111"
        and labels[b]["match"] == "1001"
        and {a, b} <= dual
        and b in good
    )
    before = {x for x in docs if labels[x]["match"].startswith("1")}
    audit = {x for x, y in z["audit"].items() if normal(y) == normal(z["ref"][x])}
    old, prior, _ = sets[0, 0, 0]
    other = {x for x, q in chapters().items() if q != t["section"] and x not in targets}
    d = full["diagnosis"]
    for i, (pair, n, c) in enumerate(d["support"], 1):
        assert n == sum(pair in joints(x) for x in hist)
        tabs["support"].append(
            dict(
                **meta,
                priority=i,
                terms="+".join(pair),
                examples=n,
                contexts=c,
                adequate=int(c >= 2),
            )
        )
    tabs["audit"].append(
        dict(
            **meta,
            sufficient=int(d["sufficient"]),
            history=len(hist),
            source_ok=len(hist & audit),
            old_ok=len(hist & before),
            history_hits=len(hist & good),
            prior_hits=len(set(prior) & good),
            local_hits=len(set(old["probes"]) & good),
            cross_author=len(other),
            cross_hits=len(other & good),
            retrieved_hits=len(set(full["found"]) & good),
            composed_hits=len(set(full["made"]) & good),
            goal=labels[a]["match"],
            witness=labels[b]["match"],
            dual=int(b in dual),
            all_inputs=len(docs),
            extra_audit=len(universe - set(r["docs"])),
            missing=sum(y is None for vs in z["data"].values() for y in vs),
        )
    )
    for x in docs:
        tabs["inputs"].append(
            dict(
                **meta,
                id=ids[x],
                text=quote(x),
                sha256=sha256(x.encode()).hexdigest(),
                chapter=chapters().get(x, ""),
                goal=int(x in targets),
                history=int(x in hist),
                origin=source(full, x)
                if x in pool
                else ("target" if x in targets else "audit"),
                dual=int(x in dual),
                prior=int(x in prior),
                current=int(x in pool),
                retained=int(x in caps[1, 1, 1, 1]),
                chosen=int(x in z["selected"][FULL]),
                **labels[x],
            )
        )

    def assess(m, xs, condition="fixed", seed=0):
        assert xs[0] == a and len(set(xs)) == len(xs) == 4
        guards = set(xs) - targets
        hit = guards & good
        tabs["primary" if condition == "fixed" else "trials"].append(
            dict(
                **meta,
                method=m,
                scenario=condition,
                seed=seed,
                ids=" ".join(str(ids[x]) for x in xs),
                match=" ".join(labels[x]["match"] for x in xs),
                guards=len(guards),
                before=len(guards & before),
                two=int(any(labels[x]["two"] for x in guards)),
                hit=int(bool(hit)),
                dual=int(bool(hit & dual)),
                exact=int(b in hit),
            )
        )
        return int(bool(hit))

    for m, xs in sorted(z["selected"].items()):
        hit = assess(m, xs)
        if m not in METHODS:
            continue
        idx = tuple(map(int, m))
        u, ps, _ = sets[idx[:3]]
        cap = caps[idx[:4]]
        assert set(xs) <= set(cap) | targets and len(set(cap)) == 24
        assert len(u["probes"]) <= 128 and u["budget"] <= 1024 and len(u["found"]) <= 24
        assert all(chapters()[x] != t["section"] for x in u["found"])
        val = set(ps) & good
        kept = set(cap) & good
        tabs["stages"].append(
            dict(
                **meta,
                method=m,
                sufficient=int(d["sufficient"]),
                common_queries=u["common"],
                extra_queries=u["budget"],
                retrieved=len(u["found"]),
                retrieve_ok=len(set(u["found"]) & good),
                edited=len(u["probes"]),
                composed=len(u["made"]),
                compose_ok=len(set(u["made"]) & good),
                pool=len(ps),
                valid=len(val),
                added=len(val - set(prior)),
                lost=len((good & set(prior)) - val),
                reachable=int(bool(val)),
                retained=len(kept),
                survived=int(bool(kept)),
                hit=hit,
                failure="hit"
                if hit
                else "pool"
                if not val
                else "truncation"
                if not kept
                else "selection",
            )
        )
        if m.endswith("11"):
            for x in [*u["found"], *u["made"]]:
                root, op = u["made"].get(x, (x, "chapter"))
                tabs["origins"].append(
                    dict(
                        **meta,
                        variant=m[:3],
                        id=ids[x],
                        root=ids[root],
                        root_history=int(root in hist),
                        rule=op,
                        other_chapter=chapters().get(root, ""),
                        match=labels[x]["match"],
                        same=labels[x]["same"],
                        kept=int(x in cap),
                        selected=int(x in xs),
                    )
                )
    for seed in range(32):
        for subset in (False, True):
            for m, xs in perturb(sets, seed, subset).items():
                assess(m, xs, "subset" if subset else "tie", seed)


def aggregate(tabs):
    chains = [x for x in tabs["chains"] if x["evidence"] != "missing"]
    groups = defaultdict(set)
    for row in chains:
        k = row["chain"]
        groups[row["part"]].add(k)
        if row["part"] != "dev":
            groups["explore"].add(k)
            if row["evidence"] == "line":
                groups["absolute"].add(k)
            for proj in sorted({x["project"] for x in chains if x["part"] != "dev"}):
                if proj != row["project"]:
                    groups["omit-" + proj].add(k)
    for group, keys in groups.items():
        stages = {
            (r["chain"], r["method"]): r for r in tabs["stages"] if r["chain"] in keys
        }
        for m in [*METHODS, *BASELINES]:
            rows = [
                r for r in tabs["primary"] if r["chain"] in keys and r["method"] == m
            ]
            assert len(rows) == len(keys)
            sums = {
                n: sum(x[n] for x in rows)
                for n in ("guards", "before", "two", "hit", "dual", "exact")
            }
            tabs["summary"].append(dict(group=group, method=m, n=len(keys), **sums))
            if m not in METHODS:
                continue
            rs = [stages[k, m] for k in sorted(keys)]
            tabs["effects"].append(
                dict(
                    group=group,
                    method=m,
                    n=len(keys),
                    **{
                        n: sum(x[n] for x in rs)
                        for n in (
                            "common_queries",
                            "extra_queries",
                            "retrieved",
                            "retrieve_ok",
                            "edited",
                            "composed",
                            "compose_ok",
                            "pool",
                            "valid",
                            "added",
                            "lost",
                            "reachable",
                            "retained",
                            "survived",
                            "hit",
                        )
                    },
                )
            )
        for i, stage in enumerate("ERGKS"):
            for metric in ["valid", "reachable", "survived", "hit", "extra_queries"]:
                ds = [
                    stages[k, m[:i] + "1" + m[i + 1 :]][metric] - stages[k, m][metric]
                    for k in keys
                    for m in METHODS
                    if m[i] == "0"
                ]
                tabs["factorial"].append(
                    dict(
                        group=group,
                        stage=stage,
                        metric=metric,
                        chains=len(keys),
                        pairs=len(ds),
                        gain=sum(x > 0 for x in ds),
                        equal=ds.count(0),
                        loss=sum(x < 0 for x in ds),
                        net=sum(ds),
                    )
                )
        for condition in ("tie", "subset"):
            for seed in range(32):
                scores = {m: 0 for m in (*BASELINES[:5], FULL)}
                for r in tabs["trials"]:
                    if (
                        r["chain"] in keys
                        and r["scenario"] == condition
                        and r["seed"] == seed
                    ):
                        scores[r["method"]] += r["hit"]
                tabs["stability"].append(
                    dict(
                        group=group,
                        mode=condition,
                        seed=seed,
                        **scores,
                        margin=scores[FULL] - max(scores[m] for m in BASELINES[:5]),
                    )
                )


def main(out, check):
    tabs = defaultdict(list)
    tabs["screen"] = [r for r, _ in reports(out)]
    for z in read(out / "supplement.json"):
        tabs["followup"].append(
            dict(
                group=z["event"]["group"],
                b=z["event"]["b"],
                f=z["event"]["f"],
                docs=len(z["bits"]),
                goals=z["bits"].count("0111"),
                missing=sum("?" in v for v in z["bits"]),
            )
        )
    for item in cases(out):
        print(item[0], flush=True)
        analyze(out, item, tabs)
    aggregate(tabs)
    for name, rows in tabs.items():
        put(out, name, rows, check)


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--check" in sys.argv)
