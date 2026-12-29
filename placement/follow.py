"""Secondary screen. Separate mainline changes from PR revisions and proposed recoveries."""

import itertools as it
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import sys
import challenge as ch
from bridge_local import RULES
from core import read, save, git, seq, normal
from sweep import project, snapshots, eligible, bank
from reference import call
from oracle import MD
from subject_sandbox import check_output


def extra():
    for outer, inner in it.product(["*", "_", "**", "__"], repeat=2):
        for left, r in [
            ("", ""),
            ("a", "b"),
            ("a ", " b"),
            ("!", "?"),
            ("\\", ""),
            ("", "\\"),
            ("  \n", ""),
            ("x\n", ""),
        ]:
            for z in ["x", " y ", "a*b", "*b*", "_b_", "a\\*b"]:
                for x in [
                    outer + left + inner + z + inner + r + outer,
                    outer + left + inner + z + outer + r + inner,
                    outer + left + "\\" + inner + z + "\\" + inner + r + outer,
                ]:
                    yield 350, x + "\n"
        for delim in ["", " ", "!", "x", "\n", "\\", "  \n", " and "]:
            for lead in ["", "\\", "*", "_", "!"]:
                a = lead + outer + "a" + outer
                b = "\\" + inner + "b" + "\\" + inner
                for x in [
                    a + delim + b,
                    b + delim + a,
                    a + delim + "\\" + inner,
                    a + delim + inner + "b" + inner,
                ]:
                    yield 350, x + "\n"
    for prefix, marker in it.product(
        ["", "a\n", "  ", "- ", "> ", "*", "x", "\\", "  \n", "1. "],
        ["=", "-", "~", "*", "+", "`", "#", ">", "_", "&", "[", "]", "<"],
    ):
        for n in [1, 2, 3, 4]:
            token = marker * n
            for s in ["\\" + token, ("\\" + marker) * n, token + "\\", token + " x"]:
                yield 12, prefix + s + "\n"
                yield 12, prefix + "a\n" + s + "\n===\n"
    for left, body, right in it.product(
        ["[", "![", "- [", "\\[", "[x]("],
        [
            "x\\]y",
            "a\\[x",
            "\\!",
            "\\<",
            "\\*",
            "x\\\\",
            "`x`",
            "<x>",
            "\\`",
            "&amp;",
            "*a*",
        ],
        ["](u)", "]() ", "](<>)", "](<u>)", "]", "(x)", "][]\n\n[x]: u"],
    ):
        yield 481, left + body + right + "\n"
    for m, n, z, gap in it.product(
        ["-", "1.", "*"],
        [0, 1, 2, 3, 4, 5, 6, 8],
        ["- c", "1. c", "-", "*", "    c", "<div>x</div>", "  [c]: /u"],
        ["\n", "\n\n"],
    ):
        for mid in ["  - b", "    - b", "    b", "        b", "    > b"]:
            yield 301, m + " a\n" + mid + gap + " " * n + z + "\n"


def panel(work, out):
    f = read(out / "panel.json")
    existing = {r["text"] for r in f}
    bank = {}
    for i, x in extra():
        if x not in existing:
            bank.setdefault(x, i)
    exe = work / "bin" / "md4c" / MD
    alt = (
        check_output(
            [exe], readable=[exe], input=("\0".join(bank) + "\0").encode(), timeout=60
        )
        .decode()
        .split("\0")
    )
    assert alt.pop() == ""
    vals = call(work, list(bank))
    return [
        dict(text=x, id="s" + str(i), section=bank[x], want=y, alt=z)
        for i, (x, y, z) in enumerate(zip(bank, vals, alt, strict=True))
        if normal(y) == normal(z)
    ]


def pin(work, out):
    records = []
    for g in ("rt-mistune", "rt-marko", "markdown", "markdown-it-py"):
        a = project(g)
        repo = work / a
        priors = bank(RULES / "results", a)
        main = seq(work, a)
        seen = ch.skip() | {"3f1dd309", "62db5a38"}
        h = [r for r in ch.windows(g) if r["b"][:8] not in seen]
        if g.startswith("rt-"):
            # All revisions in this window which touched the Markdown renderer.
            rt_commits = {
                r["b"]
                for r in read(ch.PRE / "results" / (g + "-screen.json"))["history"]
            }
            h = [r for r in h if r["b"] in rt_commits]
            records.append(dict(g=g, kind="later", h=h, pr=0))
            for pr in (
                [
                    518,
                    520,
                    523,
                    524,
                    526,
                    529,
                    533,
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
                ]
                if a == "mistune"
                else [374]
            ):
                s = git(repo, "rev-parse", f"refs/screen/pr/{pr}").decode().strip()
                assert git(repo, "rev-parse", s + "^").decode().strip() == main[-1]
                r = dict(o=main[-1], b=s, runtime=a, omit=False)
                records.append(dict(g=g, kind="proposal", h=h + [r], pr=pr))
        else:
            for row in read(RULES / "results" / (a + "-drafts.json")):
                if row["pr"] not in [
                    1343,
                    1426,
                    1503,
                    1593,
                    1649,
                    1670,
                    1696,
                    1697,
                    272,
                    273,
                    283,
                    394,
                    433,
                ]:
                    continue
                h = [
                    dict(x, index=row["index"], cutoff=row["cutoff"]) for x in row["h"]
                ]
                if any(r["b"][:8] in seen for r in h) or not any(
                    eligible(v, h[0]) for v in priors
                ):
                    continue
                records.append(dict(g=g, kind="draft", h=h, pr=row["pr"]))
    save(out / "windows.json", records)


def collect(work, out):
    dest = out / "supplement.json"
    if not dest.exists():
        save(dest, panel(work, out))
    f = read(out / "panel.json") + read(dest)
    steps = read(out / "windows.json")
    ch.WORK = work
    for g in dict.fromkeys(r["g"] for r in steps):
        path = out / (g + "-more.json")
        keys = list(
            dict.fromkeys(k for r in steps if r["g"] == g for k in snapshots(r["h"]))
        )
        ch.G = g
        values = read(path) if path.exists() else {}
        old = read(out / (g + "-screen.json"))
        n = len(read(out / "panel.json"))
        for reuse in [False, True]:
            todo = [
                k
                for k in keys
                if "/".join(k) not in values and ("/".join(k) in old) == reuse
            ]
            if not todo:
                continue
            rows = f[n:] if reuse else f
            ch.DOCS = [x["text"] for x in rows]
            ch.GOLD = [normal(x["want"]) for x in rows]
            print(g, len(todo), len(rows), flush=True)
            with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as p:
                for k, obs in zip(todo, p.map(ch.obs, todo), strict=True):
                    key = "/".join(k)
                    assert "error" not in obs, (key, obs)
                    if reuse:
                        obs = {
                            z: format(
                                int(old[key][z], 16) | (int(obs[z], 16) << n), "x"
                            )
                            for z in ("valid", "passed")
                        }
                    values[key] = obs
            save(path, values)


def reports(out):
    f = read(out / "panel.json") + read(out / "supplement.json")
    for r in read(out / "windows.json"):
        g = r["g"]
        vals = read(out / (g + "-more.json"))
        v = {"/".join(k): vals["/".join(k)] for k in snapshots(r["h"])}
        stats, events = ch.identify(g, f, v, r["h"])
        if r["kind"] == "proposal":
            events = [e for e in events if e["f"] == r["h"][-1]["b"]]
            stats.update(chains=len(events))
        yield (
            dict(**stats, pr=r["pr"], kind=r["kind"]),
            [dict(**e, pr=r["pr"], kind=r["kind"]) for e in events],
        )


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2])
    if "--pin" in sys.argv:
        pin(work, out)
    else:
        collect(work, out)
