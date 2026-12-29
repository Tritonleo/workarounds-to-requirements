"""Separate release-level diagnostic. Keep the pre-existing witness fixed."""

from paths_scope import OUT  # noqa:F401
from supplement_scope import recoveries
from discovery import read, save, normal, git, seq, execute, reference, run, used
from pathlib import Path
import sys
from itertools import product

TAGS = ["v3.2.0", "v3.2.1", "v3.3.2", "v3.3.3"]


def collect(work, out):
    orig = next(e for e in recoveries(out) if e["group"] == "rt-mistune")
    repo = work / "mistune"
    o, b, f0, f = [
        git(repo, "rev-parse", t + "^{commit}").decode().strip() for t in TAGS
    ]
    history = seq(work, "mistune")
    assert (
        history.index(o)
        < history.index(orig["b"])
        <= history.index(b)
        < history.index(f0)
        < history.index(orig["f"])
        <= history.index(f)
    )
    assert not {b[:8], f[:8]} & used()
    cutoff = min(map(int, git(repo, "log", "--format=%at %ct", o + ".." + b).split()))
    docs = read(out / "panel.json")
    more = []
    for label, dest, title in product(
        [
            "a & b",
            "&amp;",
            "&copy;",
            "a > b",
            "a < b",
            'a "b"',
            "a 'b'",
            "\\*a\\*",
            "`a&b`",
            "a *&* b",
            "<i>a</i>",
        ],
        ["u", "a&b", "u?x=1&y=2"],
        ["", " 'x'"],
    ):
        for x in [
            f"![{label}]({dest}{title})\n",
            f"![{label}][a]\n\n[a]: {dest}{title}\n",
        ]:
            more.append(x)
    for i, (x, y, z) in enumerate(
        zip(more, reference.call(work, more), execute.alt(work, more), strict=True)
    ):
        if normal(y) == normal(z):
            docs.append(dict(id="img" + str(i), section=571, text=x, want=y, alt=z))
    values = [
        run(work, "rt-mistune", s, "mistune", [r["text"] for r in docs])
        for s in [o, b, f0, f]
    ]
    bits = [
        "".join(
            "?" if v is None else str(int(normal(v) == normal(d["want"]))) for v in vs
        )
        for d, vs in zip(docs, zip(*values, strict=True), strict=True)
    ]
    e = dict(
        o=o,
        b=b,
        f0=f0,
        f=f,
        part="release",
        pr=0,
        group="rt-mistune",
        runtime="mistune",
        project="mistune",
        cutoff=cutoff,
        index=history.index(o) + 1,
        w=orig["w"],
        losses=bits.count("1001"),
        targets=bits.count("0111"),
    )
    print(e, bits[e["w"]])
    save(
        out / "release.json",
        dict(
            event=e,
            extra=docs[len(docs) - sum(d["id"].startswith("img") for d in docs) :],
            bits=bits,
        ),
    )


def release(out):
    v = read(out / "release.json")
    e, obs = v["event"], v["bits"]
    docs = read(out / "panel.json") + v["extra"]
    assert (
        len(obs) == len(docs)
        and e["targets"] == obs.count("0111")
        and e["losses"] == obs.count("1001")
    )
    assert e["w"] == next(x for x in recoveries(out) if x["group"] == "rt-mistune")["w"]
    if e["targets"] and obs[e["w"]] == "1001":
        i = obs.index("0111")
        yield dict(e, t=i), docs[i]


if __name__ == "__main__":
    collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
