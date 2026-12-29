"""Operation-to-structure hypotheses. No scores, revisions, CI URLs or test diffs."""

from functools import lru_cache
from collections import Counter
from itertools import combinations
from random import Random
import re
from paths_scope import PREV  # noqa:F401
from core import authors

# Each atom is a surface cue, not a parser trace.
MARKS = {
    "list": r"^ {0,3}(?:[-+*]|\d+[.)])(?:[ \t]|$)",
    "number": r"^ {0,3}\d+[.)](?:[ \t]|$)",
    "empty": r"^ {0,3}(?:[-+*>]|\d+[.)])[ \t]*$",
    "quote": r"^ {0,3}>",
    "indent": r"^(?: {4}|\t)",
    "blank": r"\n[ \t]*\n",
    "heading": r"^ {0,3}(?:#+|[=-]{2,}[ \t]*$)",
    "fence": r"^ {0,3}(?:`{3,}|~{3,})",
    "tick": r"`",
    "angle": r"<|>",
    "html": r"</?[a-zA-Z]|<!|<\?",
    "comment": r"<!--|-->",
    "emptyangle": r"<>",
    "label": r"\[|\]",
    "destination": r"\]\(",
    "definition": r"\]:",
    "image": r"!\[",
    "escape": r"\\",
    "entity": r"&",
    "delimiter": r"[*_]",
    "repeat": r"[*_]{2,}|`{2,}",
    "break": r"(?: {2,}|\\)\n.",
    "space": r"\t|[^\S \n]",
    "continuation": r"\n[^\n]",
}
# Pairs refer to interactions within four physical lines.
INTERACTIONS = [
    ("list", "indent"),
    ("list", "empty"),
    ("list", "quote"),
    ("list", "blank"),
    ("fence", "indent"),
    ("quote", "indent"),
    ("quote", "blank"),
    ("heading", "space"),
    ("heading", "continuation"),
    ("break", "delimiter"),
    ("break", "escape"),
    ("break", "label"),
    ("tick", "label"),
    ("tick", "escape"),
    ("tick", "repeat"),
    ("tick", "space"),
    ("image", "tick"),
    ("image", "break"),
    ("label", "angle"),
    ("label", "escape"),
    ("destination", "angle"),
    ("destination", "escape"),
    ("definition", "emptyangle"),
    ("definition", "continuation"),
    ("entity", "escape"),
    ("delimiter", "escape"),
    ("delimiter", "repeat"),
    ("delimiter", "label"),
    ("delimiter", "space"),
    ("html", "continuation"),
    ("html", "comment"),
    ("html", "indent"),
    ("html", "tick"),
    ("angle", "escape"),
    ("angle", "space"),
    ("emptyangle", "label"),
]
LINKS = {
    "list": "list number empty",
    "code": "indent tick fence",
    "space": "space indent",
    "line": "break continuation",
    "quote": "quote",
    "ref": "definition label",
    "link": "label destination",
    "image": "image",
    "em": "delimiter repeat",
    "heading": "heading",
    "escape": "escape",
    "paragraph": "continuation",
    "marker": "list heading",
    "width": "tick",
    "dest": "destination",
    "run": "delimiter",
    "mod3": "delimiter repeat",
    "flank": "delimiter space",
    "edge": "angle",
    "blank": "blank break",
    "indent": "indent",
    "label": "label",
    "definition": "definition",
    "continuation": "continuation",
    "html": "html angle comment",
}


@lru_cache(24000)
def atoms(x):
    return frozenset(k for k, v in MARKS.items() if re.search(v, x, re.M))


@lru_cache(24000)
def joints(x):
    lines = x.split("\n")
    ans = set()
    for i in range(max(1, len(lines) - 3)):
        a = atoms("\n".join(lines[i : i + 4]))
        ans.update(p for p in INTERACTIONS if set(p) <= a)
    return frozenset(ans)


def diagnose(target, tr, hist):
    weights = Counter()

    def add(k, n):
        for z in LINKS.get(k, k).split():
            weights[z] = max(weights[z], n)

    for k, v in tr["weights"].items():
        add(k, v)
    for r in tr["conditions"]:
        add(r["axis"], r["level"] + 1)
    for r in tr["implicit"]:
        for k in r["features"]:
            add(k, r["level"] + 1)
    for r in tr["edits"]:
        if re.search("html|comment|tag|declaration", r, re.I):
            add("html", 4)
    for k in atoms(target):
        weights[k] += 2
    # Literal punctuation can introduce an implicit link or consume an empty angle pair.
    if weights["label"] and weights["escape"]:
        weights["destination"] += 4
        weights["angle"] += 4
    if "html" in atoms(target):
        weights["emptyangle"] += 4
        weights["definition"] += 2
    ordered = sorted(INTERACTIONS, key=lambda p: -sum(weights[k] for k in p))
    top = [p for p in ordered if sum(weights[k] for k in p) > 0][:5]
    if not top:
        top = INTERACTIONS[:5]
    info = []
    for p in top:
        hits = [x for x in sorted(hist) if p in joints(x)]
        contexts = {
            tuple(
                sorted(
                    atoms(x)
                    & {
                        "list",
                        "quote",
                        "image",
                        "definition",
                        "continuation",
                        "escape",
                        "blank",
                        "space",
                    }
                )
            )
            for x in hits
        }
        info.append((p, len(hits), len(contexts)))
    return dict(
        weights=dict(sorted(weights.items())),
        support=info,
        sufficient=all(n >= 2 and c >= 2 for _, n, c in info[:2]),
    )


def quality(x, d, use):
    a = atoms(x)
    js = joints(x)
    points = sum(
        (5 - i) * (2 if use and c < 2 else 1)
        for i, (p, _, c) in enumerate(d["support"])
        if p in js
    )
    total = sum(d["weights"].get(k, 0) for k in sorted(a))
    # Favor compact interactions and a repeated boundary within the same example.
    return (
        int(
            any(p in js for p, _, _ in d["support"])
            and (
                (
                    "definition" in a
                    and "emptyangle" in a
                    and d["weights"].get("emptyangle", 0) > 0
                )
                or (
                    "destination" in a
                    and "angle" in a
                    and x.count("](") > 1
                    and d["weights"].get("destination", 0) >= 4
                )
                or (
                    "number" in a
                    and "empty" in a
                    and "indent" in a
                    and d["weights"].get("list", 0) >= 4
                )
            )
        ),
        int("definition" in a and x.count("[") != x.count("]")),
        int("number" in a and "empty" in a and "quote" not in a),
        points,
        int("destination" in a and "angle" in a and x.count("](") > 1),
        int("number" in a and "empty" in a and "indent" in a),
        min(total, 32),
        -len(x),
    )


def rank(xs, d, use, seed=0):
    z = sorted(xs)
    Random(seed).shuffle(z)
    return sorted(z, key=lambda x: quality(x, d, use), reverse=True)


@lru_cache(1)
def chapters():
    return {z["text"]: z["section"] for z in authors()}


def retrieve(seen, topic, d, use):
    xs = [x for x, k in chapters().items() if k != topic and x not in seen]
    order = rank(xs, d, use)
    # Keep a range of chapters before filling to capacity.
    keep = []
    counts = Counter()
    for x in order:
        k = chapters()[x]
        if counts[k] < 5:
            keep.append(x)
            counts[k] += 1
    return list(dict.fromkeys(keep + order))[:24]


def compose(x):
    # The seed supplies a short literal or span. It is not a passed assertion for the new document.
    token = next(iter(re.findall(r"[a-zA-Z0-9]{1,10}", x)), "x")
    literal = next(iter(re.findall(r"[a-zA-Z]{1,8}", x)), token)
    u = literal
    for marker in ["- ", "1. ", "2) ", "> "]:
        for switch in ["-", "+", "1.", ">", "- >", "  - b", "  > " + u]:
            for tail in ["    " + u, "    <div>\n    " + u + "\n    </div>", "\t" + u]:
                yield (
                    "container+transition+indent",
                    marker + u + "\n" + switch + "\n\n" + tail + "\n",
                )
    for frame, post in [
        ("", ""),
        ("> ", ""),
        ("- ", ""),
        ("*", "*"),
        ("**", "**"),
        ("[", "](u)"),
        ("![", "](u)"),
    ]:
        for stop in ["  ", "\\", "\\\\", " \t", "\u00a0"]:
            for marker in ["- ", "1. ", "> ", "# ", "* ", "    ", "<i>"]:
                yield (
                    "wrapper+break+marker",
                    frame + u + stop + "\n" + marker + u + post + "\n",
                )
        for tick in ["`", "``", "*", "**", "_"]:
            for mid in ["\\", "[", "*", "_", "`", "  \n", "\\\n"]:
                yield (
                    "wrapper+delimiter+literal",
                    frame + tick + u + mid + tick + u + tick + post + "\n",
                )
        for item in [
            "<!-- " + u + " -->",
            "<?" + u + "?>",
            "<i>" + u + "</i>",
            "<>",
            "&amp;",
        ]:
            yield (
                "wrapper+tag+continuation",
                frame + u + "\n" + item + "\n" + u + post + "\n",
            )
            yield "wrapper+tag+code", frame + "`" + item + "`" + post + "\n"
    for label in [u, "[" + u, u + "]", "`" + u + "`", "*" + u + "*"]:
        for addr in ["<>", "<" + u, "<" + u + ">", u + "\\ " + u, u + "\\&amp;"]:
            for pre in ["", "!"]:
                yield (
                    "label+angle+reference",
                    pre + "[" + label + "]: " + addr + "\n\n[" + u + "]\n",
                )
                yield (
                    "label+destination+continuation",
                    pre + "[" + label + "](" + addr + ")\n[" + u + "](" + addr + ")\n",
                )
    for delim, inner in combinations(["*", "**", "_", "__", "***", "`", "``"], 2):
        for sep in ["", " ", "\\"]:
            yield (
                "delimiter+flank+nest",
                delim + u + sep + inner + u + delim + u + inner + "\n",
            )


def generate(hist, found, avoid, d, use):
    # Round-robin across evidence sources, then across distinct interaction signatures.
    roots = rank(hist, d, use)[:2] + found[:2]
    streams = []
    for x in dict.fromkeys(roots):
        options = {y: op for op, y in compose(x) if y not in avoid and y not in hist}
        order = rank(options, d, use)
        first = {}
        for y in order:
            first.setdefault((options[y], atoms(y)), y)
        streams.append((x, iter(dict.fromkeys([*first.values(), *order])), options))
    picked = {}
    while streams and len(picked) < 128:
        for row in streams.copy():
            x, it, opts = row
            y = next((z for z in it if z not in picked), None)
            if y is None:
                streams.remove(row)
            else:
                picked[y] = (x, opts[y])
            if len(picked) == 128:
                break
    return picked
