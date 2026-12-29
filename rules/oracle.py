"""Independent verification panel. Neither policy gets this list or the winner labels."""

from pathlib import Path
import subprocess as sp
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import check_output as sandbox_output

from core import cmark, COMBOS, read, save, normal

MD = "f9e5eb232b95b737373ae706648cb75bd259ed1a"


def panel(work):
    base = read(COMBOS / "results/fixtures.json")
    bank = {f["text"]: f for f in base}
    for f in base:
        if f["source"] == "prior":
            continue
        x = f["text"]
        lines = x.rstrip("\n").split("\n")
        # Whole document compositions, decided independently of patch symbols
        # and of the generator's single-slot operations.
        for n, s in enumerate(
            [
                "> " + "> ".join(x.splitlines(True)),
                "- " + "  ".join(x.splitlines(True)),
                "1. " + "   ".join(x.splitlines(True)),
                "Intro\n" + x + "Next\n",
                "> note\n" + x + "\nend\n",
                "- note\n\n" + x + "\n- end\n",
                "    " + x,
                "\t" + x,
                "  " + x,
                x.rstrip("\n"),
                x.rstrip("\n") + "\n===\n",
                x.rstrip("\n") + "\n***\n",
                "a *" + lines[0] + "* b\n",
                "[" + lines[0] + "](u)\n",
                "[x]: /u\n\n" + x + "[x]\n",
                "_a_  \n" + x + "  next\n",
                "## " + lines[0] + " ##\n",
                "- a\n\n\t" + x,
            ]
        ):
            if s.strip():
                bank.setdefault(
                    s,
                    dict(
                        id=f["id"] + "-wrap" + str(n),
                        section=f["section"],
                        text=s,
                        source="context",
                    ),
                )
    docs = list(bank)
    raw = sandbox_output(
        [work / "bin" / "md4c" / MD], input=("\0".join(docs) + "\0").encode(),
        readable=[work / "bin" / "md4c" / MD], timeout=30
    )
    compare = raw.decode().split("\0")
    assert compare.pop() == ""
    ref = cmark(work)
    out = []
    for x, y in zip(docs, compare, strict=True):
        v = bank[x]
        if normal(y) != normal(ref(x)):
            continue
        if "want" in v:
            assert normal(v["want"]) == normal(ref(x))
        else:
            v["want"] = ref(x)
        out.append(dict(v, independent=y))
    return out


if __name__ == "__main__":
    from collections import Counter

    data = panel(Path(sys.argv[1]))
    print(Counter(r["source"] for r in data))
    save(Path(sys.argv[2]) / "panel.json", data)
