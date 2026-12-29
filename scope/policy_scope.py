"""Five binary interventions. No historical revision outputs, identities or bug labels."""

from paths_scope import PREV  # noqa:F401
from allocate import (
    base,
    last,
    old,
    prev,
    localized,
    model,
    enhance,
    decorate,
    cut,
    decision,
)
from structure import diagnose, retrieve, generate, quality, atoms, joints
from random import Random
from itertools import product

METHODS = [f"{n:05b}" for n in range(32)]
BASELINES = ("H", "I", "C", "C+", "prior", "always", "prior-select")
FULL = "11111"


def contract(t, tr):
    # Do not pass any filenames other than production evidence and no screening fields.
    info = {k: tr[k] for k in ("weights", "entries", "conditions", "implicit")}
    info["edits"] = [
        r["path"] + " " + r["name"]
        for r in tr["graph"]
        if r["level"] and r["relation"] == "edit"
    ]
    return dict(t={k: t[k] for k in ("section", "text")}, tr=info)


def source(u, x):
    if x in u["found"]:
        return "chapter"
    if x in u["made"]:
        return "structure"
    if x in u["history"]:
        return "pass"
    if x in u["probes"]:
        return "local"
    return "shared"


def choice_order(u, pool, seed):
    # Distinct contexts first within each source, no observed version values.
    xs = sorted(pool)
    Random(seed).shuffle(xs)
    return sorted(xs, key=u["priority"].__getitem__, reverse=True)


def truncate(u, c, pool, k, seed):
    legacy = cut(u, c, pool, 1, seed)
    if not k:
        return legacy
    keep = old.protected(u)
    order = choice_order(u, pool, seed)
    for group, limit in [
        (("chapter",), 5),
        (("structure",), 5),
        (("pass", "local"), 4),
    ]:
        seen = set()
        for x in order:
            if x in keep or source(u, x) not in group:
                continue
            key = (atoms(x), joints(x))
            if key in seen:
                continue
            keep.append(x)
            seen.add(key)
            if len(seen) == limit:
                break
    return list(dict.fromkeys(keep + legacy + order))[:24]


def select(u, c, cap, s, seed):
    if not s:
        return decision(u, c, cap, "auto", seed)[0]
    order = choice_order(u, cap, seed)
    first = next((x for x in order if source(u, x) in ("chapter", "pass")), order[0])
    other = [x for x in order if x != first]

    def value(x):
        return (
            source(u, x) == "structure",
            bool(joints(x) - joints(first)),
            source(u, x) != source(u, first),
        )

    second = max(other, key=value)
    return [u["anchor"], first, u["targets"][1], second]


def build(t, tr, ref):
    raw = last.build(t["text"], t["section"], tr["entries"], ref)
    assert raw["history"]
    d = diagnose(t["text"], tr, raw["history"])
    weights = tr["weights"]
    ops = tr["implicit"]
    prof = enhance(model(tr["conditions"]), ops)
    common = set(ref.cache)
    local, lp, lc = localized(raw, ref, weights, prof, ops)
    local_cost = set(ref.cache) - common
    # Use exactly the same history start points. With G on, spend all 128 slots on combinations.
    base_pool = set(raw["previous"]) | set(local["retrieved"])
    for e, r, g in product((0, 1), repeat=3):
        budget = set()

        def ask(x):
            if x not in common:
                budget.add(x)
            return ref(x)

        found = []
        made = {}
        active = not (e and d["sufficient"])
        if r and active:
            found = retrieve(base_pool | set(raw["targets"]), t["section"], d, e)
        if g and active:
            u = dict(
                raw,
                rows=dict(raw["rows"]),
                weights=weights,
                probes={},
                pairs={},
                retrieved=local["retrieved"],
                seeds=local["seeds"],
                live=local["live"],
            )
            made = generate(
                raw["history"],
                found,
                base_pool | set(found) | set(raw["targets"]),
                d,
                e,
            )
            for x in u["retrieved"]:
                base.replace(u, x, ask)
            for x, (parent, op) in made.items():
                u["probes"][x] = dict(
                    mode="flip"
                    if prev.signature(ask(x)) != prev.signature(ask(parent))
                    else "same",
                    axis=op,
                    relevance=1,
                )
            pool = sorted(base_pool | set(found) | set(made))
        else:
            budget.update(local_cost)
            u = dict(local, rows=dict(local["rows"]))
            pool = sorted(set(lp) | set(found))
        # Count every reference input above preparation, even if cached by a different ablation.
        for x in [*found, *made]:
            ask(x)
            base.replace(u, x, ask)
        u["rows"] = {x: u["rows"][x] for x in sorted(set(pool) | set(raw["targets"]))}
        u["factors"] = {x: base.traits(x) & weights.keys() for x in pool}
        u["utility"] = {x: base.risk(x, weights) for x in pool}
        u.update(
            found=found,
            made=made,
            budget=len(budget),
            common=len(common),
            diagnosis=d,
            active=active,
        )
        assert len(budget) <= 1024 and len(u["probes"]) <= 128
        u["priority"] = {
            x: quality(x, d, e) + (int(x in raw["history"]),) for x in pool
        }
        decorate(u, pool, prof, ops)
        yield (e, r, g), (u, pool, old.Coverage(u))


class Memo:
    def __init__(self, lookup):
        self.lookup = lookup
        self.cache = {}

    def __call__(self, x):
        if x not in self.cache:
            self.cache[x] = self.lookup(x)
        return self.cache[x]


def policies(t, tr, lookup):
    ref = Memo(lookup)
    sets = dict(build(t, tr, ref))
    caps = {}
    choices = {}
    for prefix, (u, pool, c) in sets.items():
        for k in (0, 1):
            cap = caps[(*prefix, k)] = truncate(u, c, pool, k, 0)
            assert len(cap) == len(set(cap)) == 24 and set(cap) <= set(pool)
            for s in (0, 1):
                choices["".join(map(str, (*prefix, k, s)))] = select(u, c, cap, s, 0)
    choices["prior"] = choices["00000"]
    choices["always"] = choices["01111"]
    choices["prior-select"] = choices["11110"]
    for name in BASELINES[:4]:
        choices[name] = old.baseline(u, cap, name, 0)
    assert all(
        len(set(v)) == len(v) == 4 and v[0] == t["text"] for v in choices.values()
    )
    docs = sorted(
        set().union(*(set(p) for _, p, _ in sets.values()), *map(set, choices.values()))
    )
    assert set(docs) <= set(ref.cache)
    return dict(selected=choices, ref=ref.cache, docs=docs), sets, caps


def perturb(sets, seed, subset):
    full = sets[1, 1, 1]
    prior = sets[0, 0, 0]
    order = sorted(set(full[1]) | set(prior[1]))
    Random(seed).shuffle(order)
    result = {}
    for i, (u, pool, c) in enumerate([prior, full]):
        if subset:
            reserved = set(old.protected(u))
            others = set(pool) - reserved
            rest = [x for x in order if x in others]
            pool = sorted(reserved | set(rest[: len(rest) * 4 // 5]))
        cap = truncate(u, c, pool, i, seed)
        if i:
            for name in BASELINES[:4]:
                result[name] = old.baseline(u, cap, name, seed)
            result[FULL] = select(u, c, cap, 1, seed)
        else:
            result["prior"] = select(u, c, cap, 0, seed)
    return result
