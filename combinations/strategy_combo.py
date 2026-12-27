"""Counterfactual edits, down-selection and four probes. No historical outputs."""

import re
import sys
from difflib import SequenceMatcher
from itertools import combinations
from random import Random

from common import ROOT, SUITES, TOPICS, base, features, normal

sys.path.insert(0, str(ROOT.parent / "impact"))
from policy import choose as lg

sys.path.insert(0, str(ROOT.parent / "preserve"))
from selectors_new import previous
from strategy import relation, stable

Search = previous.prev.Search
CAP = 24
TAGS = {
    1: "pre li blockquote",
    12: "em a code br",
    43: "hr",
    62: "h1 h2 h3 h4 h5 h6",
    80: "h1 h2",
    107: "pre",
    119: "pre",
    192: "a",
    219: "p",
    228: "blockquote",
    253: "li",
    301: "ul ol",
    328: "code",
    350: "em strong",
    481: "a",
    571: "img",
    633: "br",
}
MARK = r"([*_`~#>+\[\]\\()-])\1*"


def edits(s):
    """Each operation tests a gate. Apply positions relative to the current input."""

    def prefix(x):
        return "".join(x + line + "\n" for line in s.removesuffix("\n").split("\n"))

    def put(i, t):
        return s[:i] + t + s[i:]

    yield "container", "quote", prefix("> ")
    yield "container", "bullet", "- " + prefix("  ")[2:]
    yield "offset", "edge", prefix("   ")
    yield "offset", "code", prefix("    ")
    yield "offset", "tab", s.replace(" ", "\t", 1)
    yield "break", "gap", s.replace("\n", "\n\n", 1)
    yield "break", "flow", "p\n" + s
    yield "break", "tail", s.rstrip("\n") + "\nq\n"
    yield "continuation", "lazy", "> " + s
    yield "continuation", "in", s.replace("\n", "\n  ", 1)
    yield "continuation", "out", re.sub(r"\n[ \t>]+", "\n", s)
    yield "marker", "swap", s.translate(str.maketrans("*_", "_*"))
    yield "boundary", "space", s.replace(" ", "", 1)
    marks = list(re.finditer(MARK, s))
    if marks:
        for side, m in [("open", marks[0]), ("close", marks[-1])]:
            i, j = m.span()
            yield side, "drop", s[:i] + s[i + 1 :]
            yield side, "length", put(i, m[0][0])
            yield side + "flank", "inner", put(j if side == "open" else i, " ")
            yield side + "flank", "outer", put(i if side == "open" else j, "b")
            yield "escape", side, put(i, "\\")


def candidates(s, paired):
    for a, v, t in edits(s):
        if t == s or not t.strip():
            continue
        yield a, t, 1
        if not paired:
            continue
        for b, w, u in edits(t):
            if b != a and u not in (s, t) and u.strip():
                yield a + "+" + b, u, 2


def gates(s):
    lines = s.removesuffix("\n").split("\n")
    f = features(s)
    matches = list(re.finditer(MARK, s))

    def flank(i):
        if not 0 <= i < len(s) or s[i].isspace():
            return "edge"
        return "word" if s[i].isalnum() else "punct"

    g = dict(
        indent=min(
            4, len(lines[0].expandtabs(4)) - len(lines[0].expandtabs(4).lstrip())
        ),
        container="quote"
        if f["quote"]
        else "list"
        if re.search(r"(?m)^\s*(?:[-*+]|\d+[.)])\s", s)
        else "plain",
        flow="blank" if f["blank"] else "multi" if len(lines) > 1 else "one",
        continuation=f["continuation"],
        tab=f["tab"],
        escape=f["escape"],
        nesting=f["brackets"],
        trail=f["trail"],
    )
    for k, m in [("open", matches[:1]), ("close", matches[-1:])]:
        g[k] = m[0][0][0] if m else ""
        g[k + "width"] = min(4, len(m[0][0])) if m else 0
        g[k + "side"] = (flank(m[0].start() - 1), flank(m[0].end())) if m else ("", "")
    return g


def make(text, topic, render):
    """Called with no project/revision, witness, failure label or repair data."""
    family = TAGS[topic].split()
    doc = normal(render(text))
    tag = next((t for t in family if any(x == t for x, _ in doc)), family[0])

    def projection(s):
        return any(x == tag for x, _ in normal(render(s)))

    controls = [
        r["markdown"]
        for r in base()
        if TOPICS[r["example"]] == topic and r["markdown"] != text
    ]
    fixed = [
        r["markdown"]
        for r in base()
        if r["example"] in SUITES[topic][1] and r["markdown"] != text
    ]
    # Perturb payload but require the same reference tag structure.
    targets = [text]
    for new in ["w", "z"]:

        def rename(m):
            return new * len(m[0])

        x = re.sub("[a-zA-Z]+", rename, text)
        if (
            not x.strip()
            or x in targets
            or [k for k, _ in normal(render(x))] != [k for k, _ in doc]
        ):
            x = "\n" * len(targets) + text
        targets.append(x)
    assert len(set(targets)) == 3 and all(
        projection(x) == projection(text) for x in targets
    )
    author = list(dict.fromkeys(x for x in controls if x not in targets))
    hand = targets[:1] + author[:3]
    fixed = targets[:2] + [x for x in fixed if x in author][:2]
    assert len(set(fixed)) == len(set(hand)) == 4
    entries = {}

    def add(x, op, stage, seed):
        if x in entries:
            r = entries[x]
            r["stage"] = min(stage, r["stage"])
            if seed not in r["from"]:
                r["from"].append(seed)
            return
        entries[x] = dict(op=op, stage=stage, **{"from": [seed]})

    for x in targets:
        add(x, "target", 0, "goal")
    for x in author:
        add(x, "author", 0, "human")
    # Identical roots for both generators. Only the maximum edit order changes.
    roots = [text] + fixed[2:]
    for depth in [1, 2]:
        for i, s in enumerate(roots):
            for op, u, n in candidates(s, depth == 2):
                if n == depth:
                    add(u, op, n, str(depth) + "@" + str(i))
    rows = {}
    a = gates(text)
    for x, z in entries.items():
        vals = gates(x)
        y = projection(x)
        diff = [k for k in vals if a[k] != vals[k]]
        near = SequenceMatcher(None, text, x, autojunk=False).ratio()
        _, score = relation(text, projection(text), x, y)
        rules = sorted(
            {
                k
                for k, v in vals.items()
                if v not in (False, "", "plain", "one", ("", ""))
            }
            | set(re.findall(MARK, x))
            | {tag}
        )
        role = "T" if x in targets else "P"
        rows[x] = dict(
            z,
            axes=vals,
            role=role,
            want=y,
            rules=rules,
            failed=diff,
            near=near,
            spec=vals["open"] + "|" + vals["container"],
            family="other" if x != text else "anchor",
            score=(2 if x == targets[1] else 1) if role == "T" else score,
        )
    # A gate is locally necessary only at a demonstrated one-field boundary.
    sensitive = sorted(
        {
            r["failed"][0]
            for r in rows.values()
            if r["stage"] <= 1
            and len(r["failed"]) == 1
            and r["want"] != rows[text]["want"]
        }
    )
    return dict(
        anchor=text,
        targets=targets,
        hand=hand,
        fixed=fixed,
        tag=tag,
        sensitive=sensitive,
        rows=rows,
    )


def protected(t):
    return list(dict.fromkeys(t["hand"][1:] + t["fixed"][2:]))


def pool(t, g):
    return sorted(
        x for x, r in t["rows"].items() if r["role"] == "P" and r["stage"] <= g + 1
    )


def old_cap(rows, available, keep):
    # The initial old ranking pass gives each as-yet unseen op the same bonus.
    order = sorted(available, key=lambda x: (rows[x]["score"], stable(x)), reverse=True)
    reps = {}
    for x in order:
        reps.setdefault(rows[x]["op"], x)
    return list(dict.fromkeys(keep + list(reps.values()) + order))[:CAP]


def atoms(r):
    return dict(r["axes"], expected=r["want"])


class Coverage:
    """Encode condition pairs as bitsets. No outcome or oracle for a tested revision."""

    def __init__(self, t):
        self.bits = {}
        self.special = {}
        sensitive = set(t["sensitive"])
        ids = {}
        for x, r in t["rows"].items():
            pairs = combinations(sorted(atoms(r).items()), 2)
            bits = focused = 0
            for a, b in pairs:
                key = (a, b)
                bit = 1 << ids.setdefault(key, len(ids))
                bits |= bit
                if {a[0], b[0]} & sensitive:
                    focused |= bit
            self.bits[x], self.special[x] = bits, focused

    def gain(self, x, used):
        return (self.bits[x] & ~used).bit_count() + 2 * (
            self.special[x] & ~used
        ).bit_count()

    def truncate(self, t, available, k, seed):
        rows = t["rows"]
        keep = protected(t)
        assert set(keep) <= set(available)
        if k == 0:
            return old_cap(rows, available, keep)
        seen = 0
        for x in keep + t["targets"]:
            seen |= self.bits[x]
        left = sorted(set(available) - set(keep))
        Random(seed).shuffle(left)
        while len(keep) < CAP and left:
            x = max(left, key=lambda x: (self.gain(x, seen), rows[x]["near"]))
            keep.append(x)
            left.remove(x)
            seen |= self.bits[x]
        return keep

    def select(self, t, guards, seed):
        # Local contrast with a small number of changed conditions, then a
        # complementary pair assignment under a different context.
        a, b = t["targets"][:2]
        r = t["rows"]
        pivot = r[a]
        sensitive = set(t["sensitive"])
        left = sorted(guards)
        Random(seed).shuffle(left)
        seen = self.bits[a]

        def local(x):
            v = r[x]
            d = set(v["failed"])
            return (
                v["want"] != pivot["want"],
                bool(d & sensitive),
                -abs(2 - len(d)),
                self.gain(x, seen),
                v["near"],
            )

        x = max(left, key=local)
        seen |= self.bits[x] | self.bits[b]
        left.remove(x)

        def complement(y):
            v = r[y]
            return (self.gain(y, seen), v["want"] != r[x]["want"], v["near"])

        return [a, x, b, max(left, key=complement)]


def baseline(t, guards, method, seed):
    a = t["anchor"]
    rows = {x: t["rows"][x] for x in sorted(guards + t["targets"])}
    if method == "LG":
        return list(lg(rows, a, lambda x: "=", seed))
    if method in ("H", "I"):
        return t["hand" if method == "H" else "fixed"]
    assert method in ("C", "C+")
    data = {
        x: dict(
            fields=(features(x) if method == "C" else atoms(r)),
            family=r["family"],
            contract=r["want"],
        )
        for x, r in rows.items()
    }
    return list(Search(data, t["hand"], t["fixed"], a).run("C", lambda x: "=", seed))
