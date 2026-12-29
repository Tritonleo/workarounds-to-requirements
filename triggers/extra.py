"""Predeclared follow-up checks of the two independently documented changes."""

from pathlib import Path
import sys
import subprocess as sp
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import check_output as sandbox_output

from link import OUT
from core import read, save, cmark, normal
from oracle import MD
from sweep import run

EXT = {
    "typographer": ("markdown-it-py", "ba96f34", "2fcca3a", 12),
    "revert": ("markdown", "07dfa4e", "9933a0a", 481),
}


def follow(out, work, label):
    a, b, f, section = EXT[label]
    h = read(out / (a + "-screen.json"))["history"]
    x, y = [next(z for z in h if z["b"].startswith(r)) for r in (b, f)]
    e = dict(
        project=a,
        group=label,
        b=x["b"],
        o=x["o"],
        f0=y["o"],
        f=y["b"],
        index=x["index"],
        cutoff=x["cutoff"],
        runtime=a,
    )
    panel = read(out / "panel.json")
    if label == "typographer":
        docs = (
            ["\\(c)\n"]
            + [panel[i]["text"] for i in x["down"] if i in y["up"]]
            + [
                "![a \\* b](/u)\n",
                "![a &amp; b](/u)\n",
                "![a &lt; b](/u)\n",
                "[![a \\* b](x)](y)\n",
            ]
        )
    else:
        docs = [panel[x["up"][0]]["text"]]
        for name in ["`x`", "a `x`", "`a` and `b`", "prefix `ab` end"]:
            for line in [
                name,
                "[" + name + "]",
                "before [" + name + "] after",
                "[" + name + "](u)",
                "[" + name,
                "![" + name + "]",
                "[" + name + "][]",
            ]:
                docs.append(line + "\n\n[" + name + "]: /u\n")
    docs = list(dict.fromkeys(docs))
    ref = cmark(work)
    raw = (
        sandbox_output(
            [work / "bin" / "md4c" / MD], input=("\0".join(docs) + "\0").encode(),
            readable=[work / "bin" / "md4c" / MD], timeout=30
        )
        .decode()
        .split("\0")
    )
    assert raw.pop() == ""
    fixtures = [
        dict(id=label + str(i), text=t, section=section, want=ref(t), alt=u)
        for i, (t, u) in enumerate(zip(docs, raw, strict=True))
        if normal(ref(t)) == normal(u)
    ]
    assert fixtures[0]["text"] == docs[0]
    vs = [
        run(
            work,
            label if label == "typographer" else a,
            e[k],
            a,
            [r["text"] for r in fixtures],
        )
        for k in ("o", "b", "f0", "f")
    ]
    save(out / (label + "-extra.json"), dict(event=e, docs=fixtures, obs=vs))


def load_extra(out, label):
    v = read(out / (label + "-extra.json"))
    f = v["docs"]
    matches = [
        "".join(
            "?" if y is None else str(int(normal(y) == normal(r["want"]))) for y in ys
        )
        for r, ys in zip(f, zip(*v["obs"], strict=True), strict=True)
    ]
    e = v["event"]
    assert all(normal(r["alt"]) == normal(r["want"]) for r in f)
    if matches[0][:2] == "01" and "1001" in matches:
        return dict(e, t=0, w=matches.index("1001")), f, matches
    return None, f, matches


if __name__ == "__main__":
    for k in EXT:
        out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
        follow(out, Path(sys.argv[1]).resolve(), k)
        e, f, matches = load_extra(out, k)
        print(k, matches[0], matches.count("1001"), f[e["w"]]["text"] if e else "")
