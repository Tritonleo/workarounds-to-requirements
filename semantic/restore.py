"""Post hoc sensitivity check of two missing historical interfaces. Never replace the main records."""

from pathlib import Path
from collections import defaultdict
from capture import collect, development
from measure import examine, put
import subprocess
import sys
import tempfile
from shared import read, save, HERE, authors, chains
from screening import observed, summarize, changes
import sources


def fill(work, folder, reference):
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        root = Path(tmp)
        for path in ("mistune", "markdown-it", "deps", "versions"):
            (root / path).symlink_to(work / path)
        for p in (HERE / "supplement").glob("package*.json"):
            (root / p.name).write_bytes(p.read_bytes())
        subprocess.run(
            [
                "npm",
                "ci",
                "--ignore-scripts",
                "--cache",
                work / "cache",
                "--no-audit",
                "--no-fund",
            ],
            check=True,
            cwd=root,
        )
        (root / "runner.cjs").write_bytes((HERE / "runner.cjs").read_bytes())
        (root / "runner.py").write_bytes((HERE / "supplement/runner.py").read_bytes())
        sources.HERE = root
        try:
            for a in ("mistune", "markdown-it"):
                d = read(folder / (a + ".json"))
                patch = {
                    k: observed(root, a, *k.split("/"), authors())
                    for k, v in d["values"].items()
                    if v.get("valid", "0") == "0"
                }
                save(folder / ("patch-" + a + ".json"), patch)
            # Fixed m.html (escape off) at all four points of the extra Mistune chain.
            collect(root, folder / "supplement", reference, "test", audit(folder))
        finally:
            sources.HERE = HERE


def audit(folder):
    extra = []
    for a in ("mistune", "markdown-it"):
        d = read(folder / (a + ".json"))
        f = authors()
        before, stats = summarize(a, d, f)
        patch = read(folder / ("patch-" + a + ".json"))
        assert set(patch) == {
            k for k, v in d["values"].items() if v.get("valid", "0") == "0"
        }
        vals = {**d["values"], **patch}
        h = [
            {k: r[k] for k in ("runtime", "date", "o", "b", "omit")}
            for r in d["history"]
        ]
        revised = dict(values=vals, history=changes(h, vals, len(f)))
        after, updated = summarize(a, revised, f)
        print(
            a,
            stats["tested"],
            updated["tested"],
            len(chains(before)),
            len(chains(after)),
            "unchanged",
            before == after,
        )
        assert {e["b"] for e in chains(before)} <= {e["b"] for e in chains(after)}
        extra.extend(
            (e["b"][:10], e, f[e["t"]], f[e["w"]], None)
            for e in chains(after)
            if e not in chains(before)
        )
        if before != after:
            print(
                "Changed events",
                [(x["b"][:10], x["f"][:10]) for x in after if x not in before],
            )

    assert len(extra) == 1
    return extra


def verify(folder, check):
    bonus = audit(folder)
    origin = {x["text"] for _, _, t, w, _ in development() for x in (t, w)}
    out = defaultdict(list)
    for item in bonus:
        examine(folder / "supplement", item, origin, set(), out, False)
    for name, rows in out.items():
        if rows:
            for row in rows:
                row["group"] = "supplement"
            put(folder / "supplement", name, rows, check)
    print("Supplement", [(r["method"], r["hit"]) for r in out["primary"]])


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if len(sys.argv) > 2:
        fill(Path(sys.argv[2]).resolve(), folder, Path(sys.argv[3]).resolve())
    verify(folder, len(sys.argv) == 2)
