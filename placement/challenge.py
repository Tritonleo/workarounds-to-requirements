"""Second screen. The short inputs here never enter the search policy."""

from bridge_local import PRE, RULES
import itertools as it
import subprocess as sp
import sys
import csv
from pathlib import Path
from core import read, save, normal, cmark, authors, chains
from sweep import project, blocked, changes, run, bank, eligible, snapshots
from oracle import MD
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
from subject_sandbox import check_output as sandbox_output

GROUPS = [
    "rt-mistune",
    "rt-marko",
    "markdown",
    "marko",
    "markdown-it-py",
    "mistune",
    "commonmark-java",
    "rt-commonmark-java",
]


def skip():
    return blocked() | {
        r[x][:8]
        for r in csv.DictReader((PRE / "results/cases.csv").read_text().splitlines())
        for x in ("b", "f")
    }


def windows(g):
    # Join only compatible pre-existing screening windows. Every endpoint is re-executed.
    a = project(g)
    old = bank(RULES / "results", a)
    seen = skip()
    by = {}
    for group in dict.fromkeys([a, g]):
        for row in read(PRE / "results" / (group + "-screen.json"))["history"]:
            if row["b"][:8] in seen:
                continue
            r = {k: row[k] for k in ("index", "o", "b", "cutoff", "runtime", "omit")}
            if not r["omit"] and any(eligible(x, r) for x in old):
                by[r["index"]] = r
    return [by[i] for i in sorted(by)]


def texts():
    for r in authors():
        yield r["section"], r["text"]
    # Cross container and block transitions.
    for a, b, sep in it.product(
        [
            "a",
            "- a",
            "-",
            "- > a",
            "> a",
            ">",
            "1. a",
            "2) a",
            "- - a",
            "    a",
            "<div>\nx\n</div>",
            "~~~\nx\n~~~",
        ],
        [
            "- b",
            "-",
            "1. b",
            "  - b",
            "    - b",
            "  > b",
            "> b",
            "     x",
            "    <div>\nx\n    </div>",
            "  [x]: /u",
            "    [x]: /u",
            "[x]: /u",
            "   ~~~\nx\n   ~~~",
            "    ~~~",
            "    ***",
            "  # x",
            "    b",
            "===",
        ],
        ["\n", "\n\n", "\n\n\n"],
    ):
        for tail in ["", "\n- c", "\n\n    c"]:
            yield (301 if a not in (">", "> a") else 228), a + sep + b + tail + "\n"
    # Literal -> markup collisions, escaped punctuation, code boundaries.
    for token in [
        "*",
        "_",
        "**",
        "__",
        "`",
        "``",
        "~",
        "!",
        "[",
        "]",
        "<",
        ">",
        "\\",
        "&",
        "#",
        "-",
        "=",
        "+",
        "|",
        "(",
        ")",
    ]:
        for left, right in [
            ("", ""),
            ("- ", ""),
            ("> ", ""),
            ("*", "*"),
            ("_", "_"),
            ("**", "**"),
            ("[", "](/u)"),
            ("![", "](/u)"),
            ("# ", ""),
            ("a\n", ""),
            ("a ", " b"),
        ]:
            for inner in [
                f"\\{token}x\\{token}",
                f"\\{token} x",
                f"x\\{token}",
                f"\\{token}x{token}",
                f"{token}x\\{token}",
                f"\\{token}{token}x{token}",
                f"\\{token}\n{token}x",
                f"x  \n\\{token} y",
                f"x{token}  \ny",
                f"{token}  \ny{token}",
                f"{token}\\\nx",
                f"a {token}\n{token} b",
            ]:
                yield (
                    (
                        328
                        if "`" in token
                        else 350
                        if token in ("*", "_", "**", "__")
                        else 12
                    ),
                    left + inner + right + "\n",
                )
    for first, second in it.product(
        ["a", "*a", "_a", "**a", "a \\", "a\\\\", "a  ", "a *", "a `b`", "a [x](u)"],
        [
            "*",
            "***",
            "** b",
            "1. a",
            "2. a",
            "+ b",
            "# b",
            "##",
            "===",
            "~~~",
            "~~~x",
            "---",
            "___",
            "*** x",
            "> b",
            "<i>",
            "<div>",
            "[b]: /u",
            "    - b",
            "  - b",
        ],
    ):
        for left, right in [
            ("", ""),
            ("- ", ""),
            ("> ", ""),
            ("*", "*"),
            ("_", "_"),
            ("[", "](/u)"),
            ("", " \n==="),
        ]:
            yield 219, left + first + "\n" + second + right + "\n"
    for s in ["`", "``", "```", "~~~", "````"]:
        for body in [
            "x",
            " x ",
            "  x",
            "x  ",
            " x",
            "x ",
            "   ",
            "`x",
            "x`",
            "``",
            "x```y",
            "\\`",
            "~foo",
            "` x `",
            "##",
            "*x*",
            "a&b",
            "a\\b",
            "<x>",
            "a\nb",
        ]:
            for line in [
                s + body + s,
                s + "\n" + body + "\n" + s,
                s + body + "\nx\n" + s,
            ]:
                for left, r in [("", ""), ("- ", ""), ("![", "](/u)"), ("a\\", "")]:
                    yield 328, left + line + r + "\n"
    for lab in [
        "x",
        "x\\]y",
        "x\\*y",
        "`a`",
        "`[`",
        "`]`",
        "*x*",
        "x&copy;",
        "a!",
        "[x]",
        "\\[x\\]",
        "a\\",
        "x\nb",
        "\\`x",
        "a `x",
        "_b_",
    ]:
        for dest in [
            "",
            "u",
            "<a b>",
            "(x)",
            "x\\)",
            "<>",
            "a%20b",
            "u 't'",
            ' "y"',
            'u "a\\"b"',
            '<u> "a\'b"',
            "x\\*y",
        ]:
            for pre in ["", "!"]:
                for doc in [
                    f"{pre}[{lab}]({dest})",
                    f"{pre}[{lab}][a]\n\n[a]: {dest}",
                    f"- {pre}[{lab}]\n\n  [{lab}]: {dest}\n- b",
                ]:
                    yield (571 if pre else 481), doc + "\n"
    for i, j, k in it.product(
        ["*", "**", "_", "__", "`", "``", "\\`", "\\*", "["], repeat=3
    ):
        for x in [
            f"{i}a{j}b{k}",
            f"{i}a {j}b{j} c{k}",
            f"x{i}a{j}b{i}c{k}",
            f"{i}a{j}b{k}c{j}",
            f"{i}a {j} b{k} c{i}",
        ]:
            yield 328 if "`" in x else 350, x + "\n"


def panel(work):
    docs = {}
    for topic, x in texts():
        docs.setdefault(x, topic)
    ref = cmark(work)
    alt = (
        sandbox_output(
            [work / "bin" / "md4c" / MD],
            readable=[work / "bin" / "md4c" / MD],
            timeout=30,
            input=("\0".join(docs) + "\0").encode(),
        )
        .decode()
        .split("\0")
    )
    assert alt.pop() == ""
    ids = {v["text"]: v["id"] for v in authors()}
    return [
        dict(id=ids.get(x, "p" + str(i)), section=docs[x], text=x, want=ref(x), alt=y)
        for i, (x, y) in enumerate(zip(docs, alt, strict=True))
        if normal(ref(x)) == normal(y)
    ]


def obs(key):
    rt, s = key
    try:
        vs = run(WORK, G, s, rt, DOCS)
        assert len(vs) == len(DOCS)
        return dict(
            valid=format(sum(1 << i for i, v in enumerate(vs) if v is not None), "x"),
            passed=format(
                sum(
                    1 << i
                    for i, v in enumerate(vs)
                    if v is not None and normal(v) == GOLD[i]
                ),
                "x",
            ),
        )
    except (sp.SubprocessError, ValueError, AssertionError) as exc:
        print(
            G,
            s[:8],
            type(exc).__name__,
            str(getattr(exc, "stderr", b""))[-95:],
            flush=True,
        )
        return dict(error=type(exc).__name__)


def collect(work, out, groups):
    global WORK, G, DOCS, GOLD
    WORK = work
    if not (out / "panel.json").exists():
        save(out / "panel.json", panel(work))
    f = read(out / "panel.json")
    DOCS = [x["text"] for x in f]
    GOLD = [normal(x["want"]) for x in f]
    for G in groups:
        h = windows(G)
        keys = snapshots(h)
        dest = out / (G + "-screen.json")
        values = read(dest) if dest.exists() else {}
        remaining = [k for k in keys if "valid" not in values.get("/".join(k), {})]
        print(G, len(h), len(remaining), len(f), flush=True)
        if G == "rt-commonmark-java" and remaining:
            run(work, G, remaining[0][1], remaining[0][0], ["x\n"])
        with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as pool:
            values.update(
                {
                    "/".join(key): r
                    for key, r in zip(remaining, pool.map(obs, remaining), strict=True)
                }
            )
        save(dest, values)


def identify(g, f, values, h=None):
    h = windows(g) if h is None else h
    assert set(values) == {"/".join(k) for k in snapshots(h)}
    rows = changes(h, values, len(f))
    events = []
    for i, x in enumerate(rows):
        if not x.get("up") or not x.get("down"):
            continue
        for j, y in enumerate(rows[i + 1 :], i + 1):
            if x["runtime"] != y["runtime"] or not y.get("up"):
                continue
            shared = sorted(set(x["down"]) & set(y["up"]))

            def stays(t):
                return all(
                    int(values[x["runtime"] + "/" + y[k]]["passed"], 16) >> t & 1
                    for k in ("o", "b")
                )

            if shared and any(map(stays, x["up"])):
                t = next(t for t in x["up"] if stays(t))
                w = shared[0]
                events.append(
                    dict(
                        group=g,
                        project=project(g),
                        i=i,
                        j=j,
                        **{k: x[k] for k in ("o", "b", "index", "runtime", "cutoff")},
                        f0=y["o"],
                        f=y["b"],
                        t=t,
                        w=w,
                        direct=True,
                        spec=all(not f[k]["id"].startswith("p") for k in (t, w)),
                        count=len(shared),
                    )
                )
                break
    return dict(
        group=g,
        changes=len(rows),
        tested=sum(bool(x.get("compared")) for x in rows),
        both=sum(bool(x.get("up") and x.get("down")) for x in rows),
        events=len(events),
        chains=len(chains(events)),
    ), chains(events)


if __name__ == "__main__":
    collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:] or GROUPS)
