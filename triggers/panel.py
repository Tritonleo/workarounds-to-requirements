"""Independent small-document grammar for the search, never supplied to a policy."""

import itertools as it
import subprocess as sp
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import check_output as sandbox_output

from link import OUT
from core import normal, save, cmark, authors
from oracle import MD


def proposals():
    for x in authors():
        yield x["section"], x["text"]
    ticks = "`"
    for marker in ("*", "_", ticks):
        topic = 328 if marker == ticks else 350
        for n in [2, 3, 4]:
            for counts in it.product(range(1, 5), repeat=n):
                for a, b, c in [
                    ("", "x", ""),
                    ("x", "z", "x"),
                    ("", "b ", "c"),
                    ("a", " b", ""),
                    ("", "!b", " c"),
                    ("", "x\n", ""),
                ]:
                    yield topic, a + b.join(marker * i for i in counts) + c + "\n"
    for s, t in it.product(["*", "**", "_", "__", "`", "``"], repeat=2):
        for q in ["", " ", ".", "!", '"', "x", "\n"]:
            for body in ["b", "x y", "*", "_", "[x](u)"]:
                yield (
                    (328 if s[0] == ticks else 350),
                    s + "a" + q + t + body + q + s + t + "\n",
                )
                yield (
                    (328 if s[0] == ticks else 350),
                    s + "a" + q + t + body + q + s + ": x\n",
                )
    bits = [
        "a",
        "`a`",
        "a`",
        "`a",
        "`",
        "``",
        "``a`",
        "a `b`",
        "a b",
        "*a*",
        "x\\]y",
        "`]`",
        "`[`",
        "![x](u)",
        "\\`x",
        "[a]",
        "[]",
        "a\nb",
        "` `",
    ]
    for a, b in it.product(bits, repeat=2):
        for pre in ("", "!"):
            topic = 571 if pre else 481
            for end in [
                f"[{b}]\n\n[{b}]: /u",
                f"({b})",
                f"\n\n[{a}]: {b}",
                f'({b} "x")',
                f"[{b}](u)",
            ]:
                yield topic, pre + "[" + a + "]" + end + "\n"
    for op, label in [
        ("- ", 253),
        ("1. ", 253),
        ("> ", 228),
        ("    ", 107),
        ("", 219),
        ("# ", 62),
    ]:
        for left in ["", "p", "- a", "> a", "`a`", "*a*", "[a](u)", "a  "]:
            for gap in ["\n", "\n\n", "\n\n\n"]:
                for right in [
                    "  b",
                    "    b",
                    "\tb",
                    "      z",
                    "\t\tb",
                    "1. b",
                    "2. b",
                    "1.",
                    "- b",
                    "> b",
                    "=",
                    "--",
                    "***",
                    "~~~",
                    "+ b",
                    "    - c",
                    "[z]: /u",
                    "\\* b",
                    "###",
                    "b  \nc",
                    "\\# z",
                    "---",
                    "```",
                    "a\\\nb",
                    "* x*",
                    "\\> c",
                    "<b>x</b>",
                    "    > q",
                ]:
                    yield label, op + left + gap + right + "\n"
    for a, b in it.product(["`", "``", "```", "````", "`````"], repeat=2):
        for body in [
            "a",
            " a ",
            "  a",
            "a  ",
            " b\nc ",
            " ",
            "  ",
            "x\\",
            "a b",
            "a*b",
        ]:
            for s in [
                a + body + b,
                "p" + a + body + b + "x",
                "x \\" + a + body + b,
                a + body + b + "x" + b,
            ]:
                yield 328, s + "\n"
    for a in [
        "- a",
        "> a",
        "    a",
        "+ b",
        "`x`",
        "-",
        "##",
        "\\# a",
        "**x**",
        "a\\",
        "`x",
        "1. b",
        "+",
        "  * b",
        "===",
        "  ",
        "\ta",
        "```",
        "[a]: /u",
        "!",
        "<b>",
    ]:
        for s, t, i in [
            ("*", "*", 350),
            ("_", "_", 350),
            ("**", "**", 350),
            ("[", "](u)", 481),
            ("![", "](u)", 571),
            ('[x](u "', '" )', 481),
            ("", "\n===", 80),
        ]:
            for mid in ["\n", "  \n", "\\\n", "\n  "]:
                yield i, s + "abc" + mid + a + t + "\n"


def make(work):
    bank = {}
    for i, (topic, x) in enumerate(proposals()):
        if x.strip():
            bank.setdefault(x, (topic, i))
    raw = (
        sandbox_output(
            [work / "bin" / "md4c" / MD], input=("\0".join(bank) + "\0").encode(),
            readable=[work / "bin" / "md4c" / MD], timeout=30
        )
        .decode()
        .split("\0")
    )
    assert raw.pop() == ""
    ref = cmark(work)
    original = {y["text"]: y["id"] for y in authors()}
    return [
        dict(
            text=x, want=ref(x), alt=y, id=original.get(x, "g" + str(i)), section=topic
        )
        for (x, (topic, i)), y in zip(bank.items(), raw, strict=True)
        if normal(y) == normal(ref(x))
    ]


if __name__ == "__main__":
    f = make(Path(sys.argv[1]))
    print(len(f))
    save(Path(sys.argv[2] if len(sys.argv) > 2 else OUT) / "panel.json", f)
