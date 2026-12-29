"""Placement ablation. No tested version, event id, symptoms or witness in the interface."""

from mapping import positions
import pairs
from pairs import base, last, prev, old, model
from random import Random
from collections import Counter
import re
from functools import lru_cache

METHODS = tuple(f"{n:04b}" for n in range(16))
ARMS = ("H", "I", "C", "C+", "prior", "paired", "separate", "1111")


def enhance(prof, ops):
    p = dict(prof)
    for o in ops:
        for k in o["features"]:
            if k in {"edge", "continuation", "definition"}:
                continue
            v, ns = p.get(k, (0, ()))
            p[k] = (max(v, 55 + 10 * o["level"]), ns)
    return p


def localized(raw, oracle, weights, profile, ops):
    t = dict(raw, rows=dict(raw["rows"]), weights=weights, probes={}, pairs={})
    H = t["history"]
    group = pairs.rank(t, profile, weights, 1)

    def locations(x):
        return sorted(
            positions(x, ops, profile),
            key=lambda r: (-r[0], abs(len(r[6]) - (r[5] - r[4])), r[2], r[1], r[6]),
        )

    def quality(x):
        p = locations(x)
        return (p[0][0] if p else 0, -sum(q[0] == p[0][0] for q in p), H[x])

    pools = [sorted(g, key=quality, reverse=True) for g in group]
    seeds = t["seeds"] = sum((g[:2] for g in pools), [])
    t["retrieved"] = sum((g[:12] for g in pools), [])
    for x in t["retrieved"]:
        base.replace(t, x, oracle)
    asked = set()

    def ask(x):
        if len(asked) >= 1024 and x not in asked:
            raise pairs.Limit
        asked.add(x)
        return oracle(x)

    def probes(i, x):
        rows = locations(x)
        used = set()
        for strength, k, a, b, left, r, v, idx in rows:
            y = x[:left] + v + x[r:]
            if not y.strip() or y == x or y in used:
                continue
            used.add(y)
            diff = prev.signature(ask(x)) != prev.signature(ask(y))
            yield dict(
                seed=i,
                text=y,
                axis=k,
                mode="flip" if diff else "same",
                relevance=2 * int(diff),
                strength=strength,
                start=left,
                end=r,
                after=v,
                before=x[left:r],
                loc=[a, b],
                op=idx,
                alternatives=sum(w[0] == strength and w[2] != a for w in rows),
                cost=prev.cost(x[left:r], v),
            )
        if not rows:
            yield from prev.probe(i, x, ask, t["tag"])
            for k, y in base.crosses(x, weights):
                if prev.signature(ask(x)) != prev.signature(ask(y)):
                    yield dict(seed=i, text=y, axis=k, mode="flip", relevance=2)

    queue = [iter(probes(i, x)) for i, x in enumerate(seeds)]
    while queue and len(t["probes"]) < 128:
        for stream in queue.copy():
            try:
                q = next(stream)
            except (StopIteration, pairs.Limit):
                queue.remove(stream)
                continue
            y = q["text"]
            x = seeds[q["seed"]]
            if y in t["targets"] or y in t["probes"]:
                continue
            base.replace(t, y, oracle)
            t["probes"][y] = q
            key = (
                q.get("strength", 0),
                q["mode"] == "flip",
                -q.get("alternatives", 0),
                -q.get("cost", 2),
                -len(x),
                -q.get("start", 0),
            )
            t["pairs"][x, y] = (key, q["axis"])
            if len(t["probes"]) == 128:
                break
    t["queries"] = len(asked)
    ps = last.pools(t)[1]
    t["rows"] = {x: t["rows"][x] for x in sorted(set(ps) | set(t["targets"]))}
    t["live"] = bool(weights and H)
    t["factors"] = {x: base.traits(x) & weights.keys() for x in ps}
    t["utility"] = {x: base.risk(x, weights) for x in ps}
    return t, ps, old.Coverage(t)


@lru_cache(50000)
def features(x):
    d = {
        "definition": r"(?m)^[ \t>]*\[[^\n]+\]:",
        "container": r"(?m)^[ \t]*(?:[-+*>]|\d+[.)]) ",
        "continuation": r"[^\n]\n[ \t]*[*_#>+=~\x60-]",
        "edge": r"(?m)\S[>\x60*_#\\]$",
        "width": r"\x60",
        "label": r"\[.*\]",
        "escape": r"\\\W",
        "blank": r"\n\n|  \n",
        "indent": r"(?m)^(?:  |\t)",
        "run": r"[*_]{2,}",
        "marker": r"(?m)^(?:#+|[*+-]|\d+[.)]|>) ",
        "dest": r"\]\(",
    }
    return frozenset(k for k, v in d.items() if re.search(v, x))


def singles(t, ps, seed):
    xs = sorted(ps)
    Random(seed).shuffle(xs)
    return sorted(xs, key=t["single"].__getitem__, reverse=True)


def decorate(t, pool, profile, ops):
    axes = set(profile) | {k for o in ops for k in o["features"]}
    t["single"] = {}
    for x in pool:
        hit = features(x) & axes
        joint = ("definition" in hit and "container" in features(x)) or (
            "continuation" in hit and "run" in features(x)
        )
        risk = t["utility"][x]
        t["single"][x] = (
            int(joint),
            len(hit),
            risk[0],
            int(x in t["history"]),
            int(x not in t["probes"]),
            -len(x),
        )


def cut(t, cv, pool, k, seed):
    prevcap = pairs.trim(t, cv, pool, 1, seed)
    if not k:
        return prevcap
    keep = list(old.protected(t))
    single = singles(t, pool, seed)
    # Keep up to eight independent alternatives from distinct contexts.
    seen = set()
    for x in single:
        tag = (features(x), last.ctx(t, x))
        if x in t["probes"] or tag in seen or x in keep:
            continue
        keep.append(x)
        seen.add(tag)
        if len(seen) == 8:
            break
    groups = Counter()
    for x, y in pairs.ordered(t, pool, seed):
        axis = t["pairs"][x, y][1]
        if groups[x, axis] >= 2 or len(set(keep) | {x, y}) > 24:
            continue
        groups[x, axis] += 1
        keep = list(dict.fromkeys(keep + [x, y]))
    return list(dict.fromkeys(keep + prevcap + single))[:24]


def decision(t, cv, cap, mode, seed):
    ordered = pairs.ordered(t, cap, seed)
    pair = ordered[0] if ordered else None
    q = t["probes"][pair[1]] if pair else {}
    linked = bool(
        pair
        and "loc" in q
        and q["mode"] == "flip"
        and q.get("strength", 0) >= 75
        and q["alternatives"] <= 2
    )
    if mode == "paired" or (mode == "auto" and linked):
        return pairs.select(t, cv, cap, 1, seed), ("pair" if pair else "fallback")
    # Independent guards cannot form a parent-child pair or share a derived parent.
    parent = {y: x for x, y in t["pairs"]}

    def root(v):
        return parent.get(v, v)

    ss = singles(t, cap, seed)
    x = ss[0]
    diff = [
        y
        for y in ss[1:]
        if root(y) != root(x) and (x, y) not in t["pairs"] and (y, x) not in t["pairs"]
    ]
    if not diff:
        diff = [
            y for y in ss[1:] if (x, y) not in t["pairs"] and (y, x) not in t["pairs"]
        ]
    y = next((y for y in diff if last.ctx(t, y) != last.ctx(t, x)), diff[0])
    return [t["anchor"], x, t["targets"][1], y], "separate"


def policies(target, tr, oracle):
    raw = last.build(target["text"], target["section"], tr["entries"], oracle)
    assert raw["history"]
    weights = tr["weights"]
    original = model(tr["conditions"])
    sets = {}
    caps = {}
    choices = {}
    modes = {}
    for a in (0, 1):
        ops = tr["implicit"] if a else []
        prof = enhance(original, ops)
        for located in (0, 1):
            u = (
                localized(raw, oracle, weights, prof, ops)
                if located
                else pairs.expand(raw, oracle, weights, prof, 1, 1)
            )
            sets[a, located] = u
            t, p, cv = u
            decorate(t, p, prof, ops)
            for k in (0, 1):
                cap = caps[a, located, k] = cut(t, cv, p, k, 0)
                assert len(set(cap)) == len(cap) == 24
                for d in (0, 1):
                    m = f"{a}{located}{k}{d}"
                    choices[m], modes[m] = decision(
                        t, cv, cap, "auto" if d else "paired", 0
                    )
    choices["prior"] = choices["0000"]
    for b in ARMS[:4]:
        choices[b] = old.baseline(t, cap, b, 0)
    for b in ("paired", "separate"):
        choices[b], modes[b] = decision(t, cv, cap, b, 0)
    assert all(
        len(set(v)) == len(v) == 4 and v[0] == target["text"] for v in choices.values()
    )
    return sets, caps, choices, modes
