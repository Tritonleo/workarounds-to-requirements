"""Generate from successful examples and probe the nearest boundary in other contexts."""

from difflib import SequenceMatcher
from random import Random
import re
from bridge import normal
import boundary as prev

old = prev.old
STAGES = tuple(f"{i:03b}" for i in range(8))
ARMS = ("H", "I", "C", "C+", "000", "110", "111")


def context(g):
    return tuple(
        g[k] for k in ("container", "flow", "continuation", "nesting", "escape", "tab")
    )


def build(anchor, topic, passed, render):
    # passed consists solely of (input, contract, chapter). Neither revisions nor labels.
    t = prev.construct(anchor, topic, render)
    t["previous"] = prev.pools(t)[1]
    rows = t["rows"]
    pivot = rows[anchor]
    g = pivot["axes"]
    markers = set(re.findall(r"[*_!\[\]()+>~<#=\x60-]", anchor))

    def relation(x, h, same):
        marks = set(re.findall(r"[*_!\[\]()+>~<#=\x60-]", x))
        return (
            int(same),
            len(markers & marks) / max(1, len(markers | marks)),
            sum(g[k] == h[k] for k in g),
            SequenceMatcher(None, anchor, x, autojunk=False).ratio(),
        )

    success = {}
    for x, want, chapter in passed:
        if x in t["targets"] or normal(render(x)) != normal(want):
            continue
        h = old.gates(x)
        success[x] = relation(x, h, chapter == topic)
    t["history"] = success

    def add(x, op):
        if x in rows or x in t["targets"]:
            return
        h = old.gates(x)
        y = any(k == t["tag"] for k, _ in normal(render(x)))
        _, score = old.relation(anchor, pivot["want"], x, y)
        rows[x] = dict(
            axes=h,
            want=y,
            failed=[k for k in g if h[k] != g[k]],
            near=SequenceMatcher(None, anchor, x, autojunk=False).ratio(),
            score=score,
            op=op,
            stage=4,
            role="P",
            family="other",
            spec=h["open"] + "|" + h["container"],
            rules=[],
        )

    ranked = sorted(sorted(success), key=success.get, reverse=True)
    near = [x for x in ranked if context(old.gates(x)) == context(g)][:12]
    cross = [x for x in ranked if context(old.gates(x)) != context(g)][:12]
    t["retrieved"] = near + cross
    for x in t["retrieved"]:
        add(x, "pass")
    edges = {}
    t["seeds"] = near[:2] + cross[:2]
    for i, seed in enumerate(t["seeds"]):
        for q in prev.probe(i, seed, render, t["tag"]):
            x = q["text"]
            if x in t["targets"]:
                continue
            add(x, "pass-edit")
            if x not in edges or prev.priority(q) > prev.priority(edges[x]):
                edges[x] = q
    t["probes"] = edges
    return t


def pools(t):
    return t["previous"], sorted(
        set(t["previous"]) | set(t["retrieved"]) | set(t["probes"])
    )


def rank(t, xs, seed):
    r = t["rows"]
    a = t["anchor"]

    def key(x):
        v = t["history"].get(x)
        q = t["probes"].get(x) or t["evidence"].get(x)
        return (
            v is not None,
            v[:2] if v else (),
            bool(q),
            r[x]["want"] != r[a]["want"],
            q["relevance"] if q else 0,
            v[2:] if v else (),
            r[x]["near"],
        )

    left = sorted(x for x in xs if x in t["history"] or x in t["probes"])
    Random(seed).shuffle(left)
    return sorted(left, key=key, reverse=True)


def ctx(t, x):
    return context(t["rows"][x]["axes"])


def truncate(t, cov, xs, k, seed):
    legacy = prev.truncate(t, cov, xs, 1, seed)
    if not k:
        return legacy
    ranked = rank(t, xs, seed)
    keep = old.protected(t)
    for direct in (True, False):
        seen = set()
        before = len(keep)
        group = [x for x in ranked if (x in t["history"]) == direct]
        for diverse in (True, False):
            for x in group:
                if len(keep) - before >= 8:
                    break
                q = t["probes"].get(x)
                key = ctx(t, x) if direct else (q["axis"], q["mode"])
                if x in keep or (diverse and key in seen):
                    continue
                keep.append(x)
                seen.add(key)
    return list(dict.fromkeys(keep + legacy))[:24]


def pick(t, cov, guards, s, seed, cross=True):
    fallback = prev.select(t, cov, guards, 1, seed)
    if not s:
        return fallback
    ranked = rank(t, guards, seed)
    if not ranked:
        return fallback
    x = ranked[0]
    rest = list(dict.fromkeys(ranked[1:] + fallback[1::2]))
    y = max(
        (u for u in rest if u != x),
        key=lambda u: (
            u in t["history"],
            cross and ctx(t, u) != ctx(t, x),
            cross and t["rows"][u]["want"] != t["rows"][x]["want"],
        ),
    )
    return [t["anchor"], x, t["targets"][1], y]
