"""Exploratory target search conditional on a known recovery. Never feeds the policy a witness."""

from pathlib import Path
from itertools import product
import sys
from paths_scope import OUT
from discovery import read, save, changes, normal, reference, execute, project, run


def goals(g, i):
    if g == "rt-mistune":
        for label, sep, quote, body in product(
            ["x", "a b", "`a`", "[x]"],
            [" ", "\n", "  "],
            ['"', "'"],
            [
                "a\\",
                "\\",
                "\\\\",
                "a\\x",
                "a\\*",
                "a\\\\",
                "a\\ b",
                "\\a",
                'x\\"',
                "x\\'",
                "\\>",
                "x\\_",
                "\\&",
                "\\`",
            ],
        ):
            title = quote + body + quote
            for x in [
                f"[{label}](u{sep}{title})",
                f"![{label}](u{sep}{title})",
                f"[{label}]: u{sep}{title}\n\n[{label}]",
                f"[x][{label}]\n\n[{label}]: u{sep}{title}",
            ]:
                yield 481, x + "\n"
    elif i == 113:
        for token in [
            "<!--",
            "<!-->",
            "<!--->",
            "<!-- a",
            "<!-- a -->",
            "<!--a--->",
            "<!--[if a]>",
            "<!--a-- >",
            "<!-- x --!>",
            "</",
            "</>",
        ]:
            for left, right in [
                ("a ", " b"),
                ("`", "`"),
                ("a `", "` b"),
                ("**", "**"),
                ("- ", ""),
                ("> ", ""),
                ("[", "](x)"),
                ("x\n", ""),
                ("x\n\n", ""),
                ("<div>\n", "\n</div>"),
            ]:
                for t in (
                    token,
                    token + " x",
                    token + "\ny",
                    token + "\n\nz",
                    token + " <!-- x -->",
                ):
                    yield 328 if "`" in left else 219, left + t + right + "\n"
    else:
        for delim, body, x in product(
            ["*", "**", "_", "__", "***", "___"],
            [
                "a",
                "(a)",
                "a(b)",
                "(x) y",
                "단어(설명)",
                "x*",
                "*a",
                "x _y",
                "* a",
                "a**",
                "a!",
                "a?",
                "a*b",
                "a**b",
                "a *b*",
            ],
            [
                "a",
                "b.",
                "文",
                "입니다.",
                "-a",
                "(b)",
                "!",
                "*a",
                "_a",
                "a*",
                "a**",
                "/a",
                "...",
                "é",
            ],
        ):
            for s in [
                delim + body + delim + x,
                x + delim + body + delim,
                x + delim + body + delim + x,
            ]:
                yield 350, s + "\n"


def recoveries(out):
    docs = read(out / "panel.json")
    for r in read(out / "windows.json"):
        g = r["g"]
        if r["part"] != "main" or g not in ("rt-mistune", "markdown"):
            continue
        rows = changes(r["h"], read(out / (g + ".json")), len(docs))
        for i, x in enumerate(rows):
            if x.get("up") or not x.get("down"):
                continue
            for y in rows[i + 1 :]:
                common = sorted(set(x["down"]) & set(y.get("up", [])))
                if not common:
                    continue
                yield dict(
                    group=g,
                    project=project(g),
                    pr=0,
                    part="focused",
                    **{k: x[k] for k in ("index", "cutoff", "o", "b", "runtime")},
                    f0=y["o"],
                    f=y["b"],
                    w=common[0],
                    losses=len(common),
                )
                break


def collect(work, out):
    results = []
    for e in recoveries(out):
        g = e["group"]
        pool = {}
        for k, x in goals(g, e["index"]):
            pool.setdefault(x, k)
        xs = list(pool)
        refs = reference.call(work, xs)
        alt = execute.alt(work, xs)
        docs = [
            dict(text=x, section=pool[x], want=y, alt=z, id="d" + str(i))
            for i, (x, y, z) in enumerate(zip(xs, refs, alt, strict=True))
            if normal(y) == normal(z)
        ]
        outs = [
            run(work, g, e[k], e["runtime"], [d["text"] for d in docs])
            for k in ("o", "b", "f0", "f")
        ]
        bits = []
        for doc, vs in zip(docs, zip(*outs, strict=True), strict=True):
            bits.append(
                "".join(
                    "?" if v is None else str(int(normal(v) == normal(doc["want"])))
                    for v in vs
                )
            )
        print(
            e["b"][:9],
            len(docs),
            bits.count("0111"),
            sum("?" in x for x in bits),
            flush=True,
        )
        results.append(dict(event=e, docs=docs, bits=bits))
    save(out / "supplement.json", results)


def additions(out):
    for e, z in zip(recoveries(out), read(out / "supplement.json"), strict=True):
        assert z["event"] == e and len(z["docs"]) == len(z["bits"])
        if "0111" in z["bits"]:
            i = z["bits"].index("0111")
            yield dict(e, t=-1, targets=z["bits"].count("0111")), z["docs"][i]


if __name__ == "__main__":
    collect(
        Path(sys.argv[1]).resolve(), Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    )
