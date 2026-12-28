"""Counterfactuals tied to an actual historical input, under one local edit."""

from functools import lru_cache
import re
from random import Random
from predicates import model
import route as base
from route import prev, old, last

MAX_EDITS = 128
MAX_QUERIES = 1024
METHODS = tuple(f"{i:04b}" for i in range(16))
ARMS = ("H", "I", "C", "C+", "prior", "0000", "1110", "1111")


@lru_cache(8192)
def slots(x):
    """axis, interval, current scalar, strength of context, candidate substitutions."""
    out = []
    for m in re.finditer(r"([*_\x60])\1*", x):
        i, j = m.span()
        n = j - i
        char = m[1]
        if n > 10:
            continue
        following = re.search(re.escape(char) + r"+", x[j:])
        other = len(following[0]) if following else 0
        internal = int(i > 0 and x[i - 1].isalnum() and x[j : j + 1].isalnum())
        vals = [char * (n + 1), char * (n - 1), char * 2, char]
        if char == "`":
            out.append(("width", i, j, n, int(bool(other)) + int(other == n), vals))
        else:
            if other:
                score = (
                    2 * internal
                    + int(other == n)
                    + int(n >= 2)
                    + int((other + n) % 3 == 0)
                    + int(n == 3 and other == 3)
                )
                out.append(("mod3", i, j, n + other, score, vals))
            out.append(("run", i, j, n, internal + int(other != 0) + int(n > 1), vals))
            for k in (i, j):
                out.append(
                    (
                        "flank",
                        k,
                        k,
                        0,
                        internal + int(bool(other)),
                        [" ", ".", "x", "!"],
                    )
                )
    for m in re.finditer(r"\n(?:[ \t]*\n)*", x.rstrip("\n")):
        n = m[0].count("\n")
        tail = x[m.end() :]
        context = (
            int(bool(re.match(r"[ \t]", tail)))
            + int(n > 1)
            + int(bool(re.match(r" {4,}|\t", tail)))
            + int(bool(re.search(r"(?m)^\s*(?:-|\*|\d+\.|>) ", x[: m.start()])))
        )
        out.append(
            (
                "blank",
                *m.span(),
                n - 1,
                context
                + 2
                * int(
                    bool(re.match(r"(?: {4,}|\t)", x[: m.start()].split("\n")[-1]))
                    and bool(re.match(r"(?: {4,}|\t)", tail))
                ),
                ["\n" * (n + 1), "\n" * max(1, n - 1), "  \n", "\\\n"],
            )
        )
    for m in re.finditer(r"(?m)^[ \t]*(?=\S)", x):
        s = m[0]
        n = len(s.expandtabs(4))
        if n <= 12:
            out.append(
                (
                    "indent",
                    *m.span(),
                    n,
                    int(bool(m.start())) + int(n in (3, 4, 5)) + int("\t" in s),
                    [" " * (n + 1), " " * max(0, n - 1), "\t", "\t\t", " " * 4],
                )
            )
    for m in re.finditer(r"(?m)^(?:[ \t]*)(\d{1,6}[.)]|[-*+>#])(?=[ \t\n]|$)", x):
        out.append(
            (
                "marker",
                *m.span(1),
                int(m[1][:-1]) if len(m[1]) > 1 else 1,
                int(m.start() > 0) + int(len(m[1]) > 1),
                ["-", "1.", "2.", ">", "+"],
            )
        )
    for m in re.finditer(r"\[([^\[\]\n]{0,50})\]", x):
        s = m[1]
        out.append(
            (
                "label",
                *m.span(1),
                len(s),
                int("`" in s) + int(not s) + int("]:" in x),
                ["", " ", "`" + s + "`", s + "`", "[" + s + "]"],
            )
        )
    for m in re.finditer(r"\]\(([^()\n]{0,50})\)", x):
        s = m[1]
        out.append(
            (
                "dest",
                *m.span(1),
                len(s),
                int(" " in s) + int(not s),
                ["", "u", "a b", "<" + s + ">", s + ' "x"'],
            )
        )
    for m in re.finditer(r"(\\*)(?=[*_\x60\[\]()#>!~+-])", x):
        out.append(
            (
                "escape",
                *m.span(),
                len(m[0]),
                int(bool(m[0])) + int(m.start() == 0 or x[m.start() - 1] == "\n"),
                ["", "\\", "\\\\"],
            )
        )
    return out


def candidates(x, profile):
    for axis, i, j, n, ctx, vals in slots(x):
        if axis not in profile:
            continue
        weight, nums = profile[axis]
        boundary = int(axis == "mod3" and n % 3 == 0 or n in nums)
        extra = []
        if axis in ("run", "width", "indent", "blank"):
            token = " " if axis == "indent" else "\n" if axis == "blank" else x[i]
            extra = [
                token * (d + int(axis == "blank"))
                for b in nums
                if b <= 6
                for d in [max(1, b - 1), b, b + 1]
            ]
        for v in dict.fromkeys(vals + extra):
            if v == x[i:j]:
                continue
            delta = len(v) - len(x[i:j])
            nxt = n + delta
            if axis == "blank":
                nxt = max(0, v.count("\n") - 1)
            if axis == "marker":
                nxt = int(v[:-1]) if len(v) > 1 else 1
            if axis == "indent":
                nxt = len(v.expandtabs(4))
            flip = int(
                (axis == "mod3" and (n % 3 == 0) != (nxt % 3 == 0))
                or any((n < b) != (nxt < b) or (n == b) != (nxt == b) for b in nums)
            )
            if axis == "indent" and "\t" in v:
                flip = int(len(v.expandtabs(4)) != n)
            # Local conditions only, not the number of unrelated features in the file.
            strength = weight + ctx * 7 + 6 * boundary + 5 * flip
            yield (strength, flip, -abs(delta), int(delta > 0), -i), axis, i, j, v


def rank(task, profile, weights, enhanced):
    if not enhanced or not profile:
        return base.rank_history(task, weights)
    a = task["anchor"]

    def key(x):
        score = max((z[0][:2] for z in candidates(x, profile)), default=(0, 0))
        return score, task["history"][x], -len(x)

    ordered = sorted(sorted(task["history"]), key=key, reverse=True)
    return [
        [
            x
            for x in ordered
            if (last.context(old.gates(x)) == last.ctx(task, a)) == same
        ]
        for same in [True, False]
    ]


class Limit(Exception):
    pass


def expand(raw, oracle, weights, profile, e, g):
    t = dict(raw, rows=dict(raw["rows"]), weights=weights, probes={})
    aa, bb = rank(t, profile, weights, e)
    t["retrieved"] = aa[:12] + bb[:12]
    t["seeds"] = aa[:2] + bb[:2]
    for x in t["retrieved"]:
        base.replace(t, x, oracle)
    asked = set()

    def ask(u):
        if u not in asked and len(asked) >= MAX_QUERIES:
            raise Limit
        asked.add(u)
        return oracle(u)

    def proposed(i, x):
        if not g or not profile:
            yield from prev.probe(i, x, ask, t["tag"])
            for k, u in base.crosses(x, weights):
                if prev.signature(ask(u)) != prev.signature(ask(x)):
                    yield dict(seed=i, text=u, axis=k, mode="flip", relevance=2)
        else:
            visited = set()
            for keys, k, left, r, v in sorted(candidates(x, profile), reverse=True):
                u = x[:left] + v + x[r:]
                if not u.strip() or u in visited:
                    continue
                visited.add(u)
                changed = prev.signature(ask(u)) != prev.signature(ask(x))
                yield dict(
                    seed=i,
                    text=u,
                    axis=k,
                    mode="flip" if changed else "same",
                    relevance=2 * int(changed),
                    strength=keys[0],
                    crossed=keys[1],
                    start=left,
                    end=r,
                    before=x[left:r],
                    after=v,
                    cost=prev.cost(x[left:r], v),
                )

    seeds = t["seeds"]
    streams = [iter(proposed(i, x)) for i, x in enumerate(seeds)]
    while streams and len(t["probes"]) < MAX_EDITS:
        for stream in streams.copy():
            try:
                q = next(stream)
            except (StopIteration, Limit):
                streams.remove(stream)
                continue
            u = q["text"]
            if u in t["targets"] or u in t["probes"]:
                continue
            t["probes"][u] = q
            base.replace(t, u, oracle)
            if len(t["probes"]) >= MAX_EDITS:
                break
    t["queries"] = len(asked)
    ps = last.pools(t)[1]
    t["rows"] = {x: t["rows"][x] for x in sorted(set(ps) | set(t["targets"]))}
    t["live"] = bool(weights and t["history"])
    t["factors"] = {x: base.traits(x) & weights.keys() for x in ps}
    t["utility"] = {x: base.risk(x, weights) for x in ps}
    # For the old generator, recover provenance from the seed associated with each edit.
    t["pairs"] = {}
    for y, q in t["probes"].items():
        x = seeds[q["seed"]]
        assert x in t["history"] and x in ps and x != y
        if "start" in q:
            assert x[: q["start"]] + q["after"] + x[q["end"] :] == y
        axis = q["axis"]
        score = q.get("strength", profile.get(axis, (0,))[0])
        key = (
            score,
            q["mode"] == "flip",
            q.get("crossed", 0),
            -q.get("cost", 2),
            len(y) > len(x),
            -q.get("start", 0),
            -len(x),
        )
        t["pairs"][(x, y)] = (key, axis)
    return t, ps, old.Coverage(t)


def ordered(t, pool, seed):
    pool = set(pool)
    ps = sorted(p for p in t["pairs"] if set(p) <= pool)
    Random(seed).shuffle(ps)
    return sorted(ps, key=lambda p: t["pairs"][p][0], reverse=True)


def trim(t, cv, pool, k, seed):
    cap = base.trim(t, cv, pool, 1, seed)
    if not k:
        return cap
    keep = old.protected(t)
    seen = set()
    pairs = ordered(t, pool, seed)
    for diverse in (True, False):
        for x, y in pairs:
            tag = (t["pairs"][x, y][1], last.ctx(t, x))
            if diverse and tag in seen:
                continue
            if len(set(keep) | {x, y}) > 24:
                continue
            seen.add(tag)
            keep = list(dict.fromkeys(keep + [x, y]))
            if len(keep) == 24:
                return keep
    return list(dict.fromkeys(keep + cap))[:24]


def select(t, cv, cap, s, seed):
    ps = ordered(t, cap, seed) if s else []
    if ps:
        x, y = ps[0]
        return [t["anchor"], x, t["targets"][1], y]
    return base.select(t, cv, cap, 1, seed)


def policies(target, history, weights, conditions, oracle):
    raw = last.build(target["text"], target["section"], history, oracle)
    assert raw["history"]
    profile = model(conditions)
    sets = {
        (e, g): expand(raw, oracle, weights, profile, e, g)
        for e in (0, 1)
        for g in (0, 1)
    }
    caps = {}
    choices = {}
    for (e, g), (t, pool, cv) in sets.items():
        for k in (0, 1):
            cap = trim(t, cv, pool, k, 0)
            assert len(cap) == len(set(cap)) == 24 and set(cap) <= set(pool)
            caps[e, g, k] = cap
            for s in (0, 1):
                choices[f"{e}{g}{k}{s}"] = select(t, cv, cap, s, 0)
    t, p, cv = sets[1, 1]
    cap = caps[1, 1, 1]
    for name in ARMS[:4]:
        choices[name] = old.baseline(t, cap, name, 0)
    prior = base.setup(raw, oracle, weights, 1, 1)
    u, pool, c = prior
    choices["prior"] = base.select(u, c, base.trim(u, c, pool, 1, 0), 1, 0)
    generic = {
        k: (50, ())
        for k in (
            "flank",
            "indent",
            "blank",
            "run",
            "width",
            "marker",
            "escape",
            "dest",
            "label",
            "mod3",
        )
    }
    u, pool, c = expand(raw, oracle, weights, generic, 1, 1)
    choices["generic"] = select(u, c, trim(u, c, pool, 1, 0), 1, 0)
    assert all(
        len(set(xs)) == len(xs) == 4 and xs[0] == target["text"]
        for xs in choices.values()
    )
    return sets, caps, choices, prior
