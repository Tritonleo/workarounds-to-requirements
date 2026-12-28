"""Single-slot interventions. This module cannot read any historical outputs."""

from collections import defaultdict
from difflib import SequenceMatcher
from random import Random
import re
from shared import normal
import strategy_combo as old


def slots(s):
    """Return (axis, start, stop, possible values) from the input alone."""
    end = len(s.removesuffix("\n"))
    for m in re.finditer(r"\]\(([^()\n]*)\)", s):
        a, b = m.span(1)
        raw = m[1]
        title = re.search(r"""[ \t]+["'].*["']$""", raw)
        if title:
            yield "title", a + title.start(), b, [""]
            b = a + title.start()
        v = s[a:b]
        yield (
            "address",
            a,
            b,
            [
                "",
                "<>",
                "x",
                "<x>",
                " ",
                "a b",
                "<a b>",
                v[1:-1] if v.startswith("<") and v.endswith(">") else "<" + v + ">",
            ],
        )
    for m in re.finditer(r"\[([^\[\]\n]*)\]", s):
        yield "label", *m.span(1), ["", " ", "x", "x[y]", m[1].swapcase()]
    for m in re.finditer(r"(?m)^ {0,3}\[[^\n]+?\]:([ \t]*)(\S+)", s):
        yield "reference-gap", *m.span(1), ["", " ", "\n"]
        yield "reference-value", *m.span(2), ["", "<>", "x", "<x>"]
    for m in re.finditer(r"(`+)([^`]+)\1(?!`)", s):
        yield (
            "literal",
            *m.span(2),
            [" ", "  ", "x", " x ", " x", "x ", m[2].strip(), "\n"],
        )
    for m in re.finditer(r"(?m)^([ \t]*)(?=[^\s])", s):
        yield (
            "indent" if not m.start() else "continuation",
            *m.span(1),
            ["", " ", "  ", "   ", "    ", "\t"],
        )
    for m in re.finditer(r"(?m)^[ \t]*(?:(\d{1,9})[.)]|[>+*-]|#{1,7})([ \t]*)", s):
        if m[1]:
            yield "list-start", *m.span(1), ["0", "1", "2", "01"]
        yield "separation", *m.span(2), ["", " ", "  ", "\t", "    ", "     "]
    for m in re.finditer(r"([ \t]*|\\)\n(?=.)", s[:end], re.S):
        yield "break", *m.span(1), ["", " ", "  ", "\\", "\t", "\n"]
    for m in re.finditer(r"([*_#=`~>-])\1*", s[:end]):
        a, b = m.span()
        yield (
            "run",
            a,
            b,
            [m[1] * n for n in sorted({0, 1, 2, 3, b - a - 1, b - a + 1})],
        )
        if m[1] in "*_":
            left = re.search(r"[ \t]*$", s[:a]).start()
            right = b + len(re.match(r"[ \t]*", s[b:])[0])
            yield "left", left, a, ["", " ", "x", "."]
            yield "right", b, right, ["", " ", "x", "."]
    for m in re.finditer(r"(\\*)(?=[*_\[\]()!`#+~<>-])", s[:end]):
        yield "escape", *m.span(), ["", "\\", "\\\\"]


def signature(html):
    """Keep tree order, attribute occupancy, literal padding and visible punctuation."""

    def cls(v):
        return (
            "none"
            if v is None
            else "empty"
            if not v
            else "blank"
            if v.isspace()
            else "value"
        )

    def token(k, v):
        if k == "#raw":
            return k, cls(v), v[:1].isspace(), v[-1:].isspace()
        if k == "#":
            return k, tuple(sorted(set(v) & set("\\*_[]()`~#")))
        return k, tuple((a, cls(b)) for a, b in v) if isinstance(v, tuple) else ()

    return tuple(token(k, v) for k, v in normal(html))


def cost(a, b):
    # Unit-cost insertion, deletion or substitution within the one edited slot.
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        curr = [i]
        for j, y in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[-1] + 1, prev[j - 1] + (x != y)))
        prev = curr
    return prev[-1]


def probe(seed, s, render, tag):
    orig = signature(render(s))
    for axis, i, j, values in slots(s):
        levels = defaultdict(list)
        for v in sorted(set(values)):
            x = s[:i] + v + s[j:]
            if v == s[i:j] or not x.strip():
                continue
            z = signature(render(x))
            levels[z].append((cost(s[i:j], v), x, v))
        if not set(levels) - {orig}:
            continue
        flip_tag = any(
            [k for k, *_ in z].count(tag) != [k for k, *_ in orig].count(tag)
            for z in levels
        )
        structural = any(
            [k for k, *_ in z if not k.startswith("#")]
            != [k for k, *_ in orig if not k.startswith("#")]
            for z in levels
        )
        for z, items in levels.items():
            best = min(u[0] for u in items)
            for c, x, v in items:
                if c != best:
                    continue
                yield dict(
                    seed=seed,
                    axis=axis,
                    start=i,
                    end=j,
                    before=s[i:j],
                    after=v,
                    cost=c,
                    mode="flip" if z != orig else "same",
                    relevance=2 if flip_tag else int(structural),
                    text=x,
                )


def priority(q):
    # Syntactic payload and delimiter roles precede generic indentation and escapes.
    return (
        q["seed"] == 0,
        q["axis"] in ("address", "literal", "label", "reference-value", "title"),
        q["relevance"],
        q["axis"] not in ("escape", "indent"),
        -q["cost"],
        -q["seed"],
    )


def construct(text, topic, render):
    t = old.make(text, topic, render)
    t["legacy"] = old.pool(t, 1)
    rows = t["rows"]
    roots = [text] + t["fixed"][2:]
    t["roots"] = roots
    t["edges"] = []
    evidence = defaultdict(list)
    for i, s in enumerate(roots):
        for q in probe(i, s, render, t["tag"]):
            x = q["text"]
            t["edges"].append(q)
            if x in t["targets"]:
                continue
            evidence[x].append(q)
            if x in rows:
                continue
            vals = old.gates(x)
            y = any(k == t["tag"] for k, _ in normal(render(x)))
            diff = [k for k in vals if vals[k] != rows[text]["axes"][k]]
            _, score = old.relation(text, rows[text]["want"], x, y)
            rules = (
                {
                    k
                    for k, v in vals.items()
                    if v not in (False, "", "plain", "one", ("", ""))
                }
                | set(re.findall(old.MARK, x))
                | {t["tag"]}
            )
            rows[x] = dict(
                axes=vals,
                role="P",
                want=y,
                rules=sorted(rules),
                failed=diff,
                near=SequenceMatcher(None, text, x, autojunk=False).ratio(),
                spec=vals["open"] + "|" + vals["container"],
                family="other",
                score=score,
                op="slot",
                stage=3,
            )
    t["evidence"] = {x: max(v, key=priority) for x, v in evidence.items()}
    return t


def pools(t):
    return t["legacy"], sorted(set(t["legacy"]) | set(t["evidence"]))


def order(t, available, seed):
    q = t["evidence"]
    xs = sorted(set(available) & q.keys())
    Random(seed).shuffle(xs)
    return sorted(
        xs, key=lambda x: (priority(q[x]), t["rows"][x]["near"]), reverse=True
    )


def truncate(t, cov, xs, k, seed):
    if not k:
        return cov.truncate(t, xs, 1, seed)
    keep = old.protected(t)
    seen = set()
    choices = order(t, xs, seed)
    for detail in (False, True):
        for x in choices:
            z = t["evidence"][x]
            key = (
                (z["axis"], z["mode"], z["seed"], z["start"])
                if detail
                else (z["axis"], z["mode"])
            )
            if x in keep or key in seen:
                continue
            seen.add(key)
            keep.append(x)
            if len(keep) == 24:
                return keep
    return list(dict.fromkeys(keep + cov.truncate(t, xs, 1, seed)))[:24]


def select(t, cov, guards, s, seed):
    if not s:
        return cov.select(t, guards, seed)
    ranked = order(t, guards, seed)
    fallback = cov.select(t, guards, seed)[1::2]
    q = t["evidence"]
    # Cross a demonstrated boundary, then test a meaning-preserving neighbour
    # of that same condition. If absent, prefer a different axis.
    x = next((v for v in ranked if q[v]["mode"] == "flip"), (ranked or fallback)[0])
    same = [v for v in ranked if q[v]["mode"] == "same" and v != x]
    twins = [
        v
        for v in same
        if all(q[v][k] == q[x][k] for k in ("seed", "axis", "start", "end"))
    ]
    other = [v for v in ranked if q[v]["axis"] != q[x]["axis"]]
    y = next(v for v in twins + same + other + ranked + fallback if v != x)
    return [t["anchor"], x, t["targets"][1], y]
