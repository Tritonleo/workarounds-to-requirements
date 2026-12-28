"""Factorial policy. Only pre-change records, static dependencies and contract inputs."""

from difflib import SequenceMatcher
from random import Random
import re
from core import normal
import history_policy as last
from history_policy import old, prev

ARMS = ("H", "I", "C", "C+", "0000", "1110", "1111")
STAGES = tuple(f"{i:04b}" for i in range(16))


def traits(x):
    tests = {
        "list": r"^\s*(?:[-*+]|\d+[.)])(?:\s|$)",
        "quote": r"^\s*>",
        "heading": r"^\s*(?:#|=+|-+\s*$)",
        "break": r"^\s*(?:[-*_]\s*){3,}$",
        "link": r"\[|<\w+:",
        "ref": r"\]\s*[:\[]",
        "image": r"!\[",
        "code": r"`|~{3}|^(?:    |\t)",
        "em": r"[*_]",
        "escape": r"\\",
        "space": r"^[ \t]|\n\n|  |\t",
        "line": r"\n(?=.)",
        "paragraph": r"^\w",
    }
    return {k for k, v in tests.items() if re.search(v, x, re.M)}


def risk(x, w):
    shared = traits(x) & w.keys()
    return sum(w[k] for k in shared), len(shared)


def rank_history(t, w):
    a = t["anchor"]
    c = last.ctx(t, a)
    H = t["history"]
    ranked = sorted(sorted(H), key=lambda x: (risk(x, w), H[x]), reverse=True)
    return [
        [x for x in ranked if (last.context(old.gates(x)) == c) == same]
        for same in (True, False)
    ]


def replace(t, x, render):
    if x in t["rows"]:
        return
    a = t["anchor"]
    p = t["rows"][a]
    h = old.gates(x)
    y = any(k == t["tag"] for k, _ in normal(render(x)))
    _, score = old.relation(a, p["want"], x, y)
    t["rows"][x] = dict(
        axes=h,
        want=y,
        failed=[k for k in h if p["axes"][k] != h[k]],
        near=SequenceMatcher(None, a, x, autojunk=False).ratio(),
        score=score,
        op="context",
        stage=5,
        role="P",
        family="other",
        spec=h["open"] + "|" + h["container"],
        rules=[],
    )


def crosses(seed, w):
    # A second semantic condition is supplied by a wrapper, not a new pass.
    wrappers = {
        "list": ("- ", "1. "),
        "quote": ("> ",),
        "space": ("  ", "\t"),
        "code": ("    ", "`"),
        "heading": ("# ",),
        "link": ("[",),
        "image": ("![",),
        "em": ("*", "_"),
        "escape": ("\\",),
        "paragraph": ("p\n",),
        "line": ("p  \n",),
        "ref": ("[q]: u\n\n",),
        "break": ("---\n",),
    }
    for k in sorted(w, key=lambda k: (-w[k], k))[:3]:
        for pre in wrappers.get(k, ()):
            post = (
                "](u)" if pre.endswith("[") else pre if pre in ("*", "_", "`") else ""
            )
            yield k, pre + seed.rstrip("\n") + post + "\n"


def setup(raw, render, w, r, g):
    t = dict(raw, rows=dict(raw["rows"]), weights=w)
    H = t["history"]
    if not w or not H:
        r = g = 0
    if r:
        a, b = rank_history(t, w)
        t["retrieved"] = a[:12] + b[:12]
        t["seeds"] = a[:2] + b[:2]
        t["probes"] = {}
        for x in t["retrieved"]:
            replace(t, x, render)
        for i, x in enumerate(t["seeds"]):
            for q in prev.probe(i, x, render, t["tag"]):
                u = q["text"]
                if u in t["targets"]:
                    continue
                replace(t, u, render)
                if u not in t["probes"] or prev.priority(q) > prev.priority(
                    t["probes"][u]
                ):
                    t["probes"][u] = q
    if g:
        t["probes"] = dict(t["probes"])
        for i, x in enumerate(t["seeds"]):
            for k, u in crosses(x, w):
                if (
                    u in t["targets"]
                    or u in t["probes"]
                    or prev.signature(render(u)) == prev.signature(render(x))
                ):
                    continue
                replace(t, u, render)
                t["probes"][u] = dict(seed=i, axis=k, mode="flip", text=u, relevance=2)
    pool = last.pools(t)[1]
    t["rows"] = {x: t["rows"][x] for x in sorted(set(pool) | set(t["targets"]))}
    t["live"] = bool(w and H)
    t["factors"] = {x: traits(x) & w.keys() for x in pool}
    t["utility"] = {x: risk(x, w) for x in pool}
    return t, pool, old.Coverage(t)


def order(t, xs, seed):
    z = sorted(xs)
    Random(seed).shuffle(z)

    def key(x):
        q = t["probes"].get(x) or t["evidence"].get(x, {})
        return (
            t["utility"][x],
            q.get("mode") == "flip",
            x in t["history"],
            t["rows"][x]["near"],
        )

    return sorted(z, key=key, reverse=True)


def trim(t, cov, xs, k, seed):
    original = last.truncate(t, cov, xs, 1, seed)
    if not k or not t["live"]:
        return original
    keep = old.protected(t)
    ranked = order(t, xs, seed)
    for logged in (True, False):
        n = len(keep)
        tokens = set()
        for x in ranked:
            sig = (tuple(sorted(t["factors"][x])), last.ctx(t, x))
            if sig in tokens or x in keep or logged != (x in t["history"]):
                continue
            keep.append(x)
            tokens.add(sig)
            if len(keep) - n == 8:
                break
    return list(dict.fromkeys(keep + original))[:24]


def select(t, cov, cap, s, seed, both=False):
    if not s or not t["live"]:
        return last.pick(t, cov, cap, 1, seed)
    z = order(t, cap, seed)
    first = next((x for x in z if x in t["history"]), z[0])

    def key(x):
        q = t["probes"].get(x) or t["evidence"].get(x, {})
        return (
            both and x in t["history"],
            bool(t["factors"][x]),
            last.ctx(t, x) != last.ctx(t, first),
            len(t["factors"][x] - t["factors"][first]),
            q.get("mode") == "flip",
            t["utility"][x],
        )

    other = max((x for x in z if x != first), key=key)
    return [t["anchor"], first, t["targets"][1], other]
