"""Screen of ordinary formatting changes. Policies never import this file."""

import csv
from itertools import product
from pathlib import Path
import sys
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from paths_scope import PREV, RULES
import challenge as ch
from runtime_scope import run
import reference
import execute
from core import authors, read, save, normal, git, seq
from sweep import snapshots, project, bank, eligible, changes

INDEX = {
    "markdown": [
        17,
        50,
        56,
        78,
        91,
        96,
        99,
        107,
        113,
        115,
        116,
        119,
        127,
        140,
        142,
        143,
        146,
        149,
        156,
        162,
        189,
        192,
        197,
    ],
    "rt-mistune": [
        65,
        69,
        86,
        88,
        99,
        100,
        118,
        121,
        140,
        142,
        145,
        157,
        163,
        188,
        189,
        190,
        192,
        193,
        204,
        234,
        237,
        258,
        259,
        263,
        265,
        266,
        267,
    ],
    "rt-marko": [
        85,
        106,
        114,
        138,
        139,
        143,
        145,
        146,
        148,
        149,
        150,
        152,
        153,
        155,
        156,
        159,
        160,
        161,
        163,
        164,
        166,
        168,
        172,
        179,
        181,
        183,
        186,
        187,
        188,
        189,
        191,
        192,
        193,
        196,
        197,
        198,
        200,
        201,
        202,
        203,
        205,
        207,
        208,
        209,
        210,
        211,
        214,
        215,
        220,
        222,
        223,
        224,
    ],
    "markdown-it-py": [
        26,
        29,
        31,
        32,
        33,
        56,
        77,
        79,
        103,
        114,
        129,
        131,
        132,
        133,
        143,
        149,
        152,
        155,
        161,
        162,
        163,
    ],
    "marko": [
        85,
        106,
        114,
        139,
        150,
        152,
        153,
        155,
        156,
        163,
        168,
        179,
        187,
        192,
        197,
        200,
        207,
        208,
        209,
        211,
        214,
        215,
        220,
        222,
        223,
        224,
    ],
}
INDEX["mistune"] = INDEX["rt-mistune"]
DRAFTS = {
    "markdown": [1343, 1426, 1539, 1593, 1644, 1649, 1670, 1696, 1697],
    "rt-marko": [324],
    "marko": [324],
    "markdown-it-py": [272, 273, 276, 356, 433],
}
PROPOSALS = {
    "markdown-it-py": [522, 523, 525, 529, 530, 536, 541, 544, 556, 557],
    "rt-marko": [374],
    "rt-mistune": [
        518,
        520,
        523,
        524,
        526,
        529,
        536,
        539,
        540,
        541,
        544,
        557,
        582,
        587,
        588,
        597,
        598,
        600,
        607,
    ],
}


def used():
    return ch.skip() | {
        row[q][:8]
        for row in csv.DictReader(
            (PREV / "results/chains.csv").read_text().splitlines()
        )
        for q in ("b", "f")
    }


def pin(work):
    data = []
    skip = used()
    for g in INDEX:
        a = project(g)
        h = [
            x
            for x in ch.windows(g)
            if x["index"] in INDEX[g] and x["b"][:8] not in skip
        ]
        data.append(dict(g=g, part="main", pr=0, h=h))
        for v in read(RULES / "results" / (a + "-drafts.json")):
            if v["pr"] in DRAFTS.get(g, []):
                steps = [dict(x, index=v["index"], cutoff=v["cutoff"]) for x in v["h"]]
                if any(
                    eligible(p, steps[0]) for p in bank(RULES / "results", a)
                ) and all(r["b"][:8] not in skip for r in steps):
                    data.append(dict(g=g, part="draft", pr=v["pr"], h=steps))
        for pr in PROPOSALS.get(g, []):
            b = git(work / a, "rev-parse", f"refs/screen/pr/{pr}").decode().strip()
            o = git(work / a, "rev-parse", b + "^1").decode().strip()
            assert o == seq(work, a)[-1] and b[:8] not in skip
            data.append(
                dict(
                    g=g,
                    part="proposal",
                    pr=pr,
                    h=h + [dict(o=o, b=b, omit=False, runtime=a)],
                )
            )
    return data


def documents():
    for z in authors():
        yield z["section"], z["text"]
    for x in [
        "<!-- a -->",
        "<!--[if mso]>-->",
        "<!--<!endif]-->",
        "<!--a--->",
        "<!-->",
        "<!---->",
        "<!----->",
        "<!--x-->",
        "<i>x</i>",
        "<?x?>",
        "<!A>",
        "<x>",
        "</>",
        "<!>",
        "<div>",
        "<table>",
        "<img>",
        "<br />",
    ]:
        for first, last in [
            ("<table>", "</table>"),
            ("<div>", "</div>"),
            ("a", "b"),
            ("<span>", "</span>"),
            ("a <i>", "</i> b"),
            ("*a", "b*"),
            ("", ""),
        ]:
            for body in [
                x,
                x + " y",
                x + "\n<td>t</td>\n<!--<!endif]-->",
                x + "\n\nq",
                x + "\n" + x,
            ]:
                yield 219, first + "\n" + body + "\n" + last + "\n"
                yield 219, first + body + last + "\n"
    for sp, x in product(
        ["\t", "   ", "\u00a0", "\u2028", "\u2029", "\u3000", "\f", " \t", "\t "],
        [
            "#",
            "## a",
            "### a ###",
            "a",
            "*a*",
            "[a](u)",
            "---",
            "___",
            "<i>",
            "=== ",
            "```",
            "~~~",
            ">",
            "*",
            "1.",
            "# a #",
            "[x]: u",
            "a\\",
        ],
    ):
        for z in [
            x + sp,
            sp + x,
            x + sp + "b",
            x + "\n" + sp + "b",
            "x\n" + x + sp,
            x + sp + "\n---",
            "- " + x + sp + "\n  - b",
            "> " + x + "\n>" + sp + "> z",
            "[" + x + sp + "](u)",
        ]:
            yield 62 if "#" in x else 1, z + "\n"
    for a, b, c in product(
        [
            "- a",
            "-",
            "1. a",
            "2) a",
            "> a",
            "- b\n- c",
            ">",
            "- > a",
            "- `x`",
            "- - a",
            "- [x]: u",
            "1. >",
            "a\n===",
        ],
        [
            "-",
            "- b",
            "+",
            "  -",
            "  2. c",
            "   >",
            "    > b",
            "   - >",
            "1.",
            "2) b",
            "   [x]: u",
            "  # h",
            "    x",
            "   <!-- a -->",
        ],
        [
            "\n    x",
            "\n- b",
            "\n\n    x",
            "\n\n   <div>",
            "\n\n    <div>\na\n</div>",
            "\n\n   <pre>\nx\n</pre>",
            "\n\n  > c",
            "\n  - y",
            "\n  [x]\n",
            "\n\n\tc",
            "\n\n    ```\n    y\n    ```",
        ],
    ):
        for sep in ["\n", "\n\n"]:
            yield 301, a + sep + b + c + "\n"
    for lead, tail in [
        ("", ""),
        ("*", "*"),
        ("**", "**"),
        ("_", "_"),
        ("[", "](u)"),
        ("![", "](u)"),
        ("- ", ""),
        ("> ", ""),
        ("", "\n==="),
        ("# ", ""),
    ]:
        for left, right in product(
            [
                "x \\",
                "\\\\",
                "x\\\\",
                "x\\ ",
                "x\\\\  ",
                "x  ",
                "x*",
                "a `x`  ",
                "x**  ",
                "x _",
                "x\\*",
                "x\\_",
                "x *a*  ",
                "x[a](u)  ",
            ],
            [
                "* b",
                "- b",
                "> y",
                "# h",
                "<div>",
                "<i>x</i>",
                "1. b",
                "2) b",
                "\\# b",
                "\\- b",
                "`b`",
                "   b",
                "---",
                "===",
                "***",
                "  \\\\",
                "\\> z",
            ],
        ):
            yield 633, lead + left + "\n" + right + tail + "\n"
    for tok, dest in product(
        [
            "*a*",
            "a",
            "a\\*",
            "a\\_",
            "a\\[",
            "a\\]",
            "a *",
            "`x`",
            "x\\",
            "x\\\\",
            "x \n y",
            "\\`x`",
            "x`[`",
            "[x](v)",
            "a\u00a0b",
        ],
        [
            "u",
            "<>",
            "",
            "u 'a'",
            "x\\ y",
            "a\\\nb",
            "u\\&amp;",
            "a&nbsp;b",
            "<x\\ y>",
            "\\(x\\)",
            "a(b",
            "<a>",
            "<b",
            '<u> ""',
            "u \n 'a'",
        ],
    ):
        for x in [
            "[" + tok + "](" + dest + ")",
            "[" + tok + "]: " + dest + "\n\n[" + tok + "]",
            "[a]: " + dest + "\n\n[" + tok + "][a]",
            "[x]:\n" + dest + "\n===\n\n[x]",
            "[" + tok + "]\n(" + dest + ")",
            "[x]: " + dest + '\n  ""\n\n[x]',
            "[x](" + dest + ' "' + tok + '")',
        ]:
            yield 481, x + "\n"
            yield 571, "!" + x + "\n"
    for a, b, x in product(["*", "**", "_", "__", "***", "___"], repeat=3):
        for z in [
            a + "x" + b + "y" + x + b,
            a + "a " + b + "b" + a + " c" + x,
            a + b + "a " + x + "b" + a + b,
            a + "a " + b + "b" + x + " c" + a,
            "a" + a + "x" + b + "y" + x + "z",
            a + "a\\" + b + "b" + x,
            a + "\\*" + b + "a" + x,
            a + "a\\" + b + " b" + a + x,
            a + "a" + b + " b" + x + "c" + a,
            a + b + " a" + x + "b" + b,
        ]:
            yield 350, z + "\n"
    for a, b, c in product(["`", "``", "```", "````", "\\`", "` "], repeat=3):
        for x in [
            a + "x" + b + "y" + c,
            a + "x " + b + "y" + b + "z" + c,
            a + " x" + b + " y" + c,
            a + "x\\" + b + "y" + c,
            a + "[" + b + "]" + c,
            a + " " + b + " " + c,
        ]:
            for first, last in [("", ""), ("![", "](u)"), ("[", "](u)")]:
                yield 328, first + x + last + "\n"


def panel(work):
    bank = {}
    for k, x in documents():
        bank.setdefault(x, k)
    xs = list(bank)
    names = {v["text"]: v["id"] for v in authors()}
    ys = reference.call(work, xs)
    zs = execute.alt(work, xs)
    return [
        dict(id=names.get(x, "s" + str(i)), section=bank[x], text=x, want=y, alt=z)
        for i, (x, y, z) in enumerate(zip(xs, ys, zs, strict=True))
        if normal(y) == normal(z)
    ]


def collect(work, out):
    dest = out / "panel.json"
    if not dest.exists():
        save(dest, panel(work))
    docs = read(dest)
    ch.WORK = work
    ch.run = run
    ch.DOCS = [x["text"] for x in docs]
    ch.GOLD = [normal(x["want"]) for x in docs]
    for g in INDEX:
        ch.G = g
        path = out / (g + ".json")
        values = read(path) if path.exists() else {}
        keys = list(
            dict.fromkeys(
                k
                for r in read(out / "windows.json")
                if r["g"] == g
                for k in snapshots(r["h"])
            )
        )
        todo = [k for k in keys if "/".join(k) not in values]
        print(g, len(docs), len(todo), flush=True)
        with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as pool:
            for i, (key, v) in enumerate(
                zip(todo, pool.map(ch.obs, todo), strict=True)
            ):
                values["/".join(key)] = v
                if i % 12 == 11:
                    save(path, values)
        save(path, values)


def reports(out):
    docs = read(out / "panel.json")
    for r in read(out / "windows.json"):
        g, part, h = r["g"], r["part"], r["h"]
        obs = read(out / (g + ".json"))
        rows = changes(h, obs, len(docs))
        events = []
        for i, x in enumerate(rows[:-1]):
            if not x.get("up") or not x.get("down"):
                continue
            for j, y in enumerate(rows[i + 1 :], i + 1):
                if (
                    not y.get("up")
                    or x["runtime"] != y["runtime"]
                    or (part == "proposal" and j != len(h) - 1)
                ):
                    continue
                ws = sorted(set(x["down"]) & set(y["up"]))
                if not ws:
                    continue
                ts = [
                    v
                    for v in x["up"]
                    if all(
                        (int(obs[x["runtime"] + "/" + y[k]]["passed"], 16) >> v) & 1
                        for k in ("o", "b")
                    )
                ]
                if not ts:
                    continue
                e = dict(
                    group=g,
                    project=project(g),
                    pr=r["pr"],
                    part=part,
                    **{k: x[k] for k in ("index", "cutoff", "o", "b", "runtime")},
                    f0=y["o"],
                    f=y["b"],
                    t=ts[0],
                    w=ws[0],
                    targets=len(ts),
                    losses=len(ws),
                )
                events.append(e)
                break
        unique = rows[-1:] if part == "proposal" else rows
        yield (
            dict(
                group=g,
                part=part,
                pr=r["pr"],
                steps=len(unique),
                compared=sum(bool(v.get("compared")) for v in unique),
                both=sum(bool(v.get("up") and v.get("down")) for v in unique),
                events=len(events),
            ),
            events,
        )


if __name__ == "__main__":
    work, out = map(lambda p: Path(p).resolve(), sys.argv[1:3])
    if "--pin" in sys.argv:
        save(out / "windows.json", pin(work))
    else:
        collect(work, out)
