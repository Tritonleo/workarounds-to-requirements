"""Post-selection, independent corroboration on upstream test literals."""

from bridge_local import OUT
from pathlib import Path
import ast
import sys
from cohort import cases
from core import git, read, save, normal
from sweep import run
from reference import call
from execute import alt, data
from measure import put


def upstream(work, e):
    a = e["project"]
    path = {"marko": "tests/test_basic.py", "mistune": "tests/test_renderers.py"}[a]
    name = {
        "mistune": "test_literal_link_brackets",
        "marko": "test_markdown_renderer_list_before_indented_code",
    }[a]

    def fetch(s):
        doc = git(work / a, "show", s + ":" + path).decode()
        fn = next(
            (
                n
                for n in ast.walk(ast.parse(doc))
                if isinstance(n, ast.FunctionDef) and n.name == name
            ),
            None,
        )
        if fn is None:
            return {}
        values = (
            fn.decorator_list[0].args[1]
            if a == "marko"
            else next(n.iter for n in ast.walk(fn) if isinstance(n, ast.For))
        )
        return {ast.literal_eval(c): c.lineno for c in values.elts}

    old = fetch(e["f0"])
    return [(x, path, n) for x, n in fetch(e["f"]).items() if x not in old]


def capture(work, out):
    result = {}
    for key, part, e, t, w, p in cases(out):
        if part == "dev":
            continue
        assert data(out, key)["selected"]
        snaps = [e[i] for i in ("o", "b", "f0", "f")]
        literal = upstream(work, e) if e["group"].startswith("rt-") else []
        rows = [(w["text"], "independent", 0)] + literal
        docs = [x for x, _, _ in rows]
        one, two = call(work, docs), alt(work, docs)
        direct = [run(work, e["project"], s, e["runtime"], docs) for s in snaps]
        actual = [run(work, e["group"], s, e["runtime"], docs) for s in snaps]
        result[key] = [
            dict(
                text=x,
                source=file,
                line=n,
                want=one[i],
                alt=two[i],
                values=[v[i] for v in actual],
                direct=[v[i] for v in direct],
            )
            for i, (x, file, n) in enumerate(rows)
        ]
    save(out / "corroboration.json", result)


def check(out, verify):
    raw = read(out / "corroboration.json")
    audit = []
    for key, part, e, t, w, p in cases(out):
        if part == "dev":
            continue
        for row in raw[key]:
            direct = row["direct"]
            values = row["values"]
            assert all(x is not None for x in direct + values)

            def fmt(xs):
                return "".join(str(int(x)) for x in xs)

            match = fmt(normal(y) == normal(row["want"]) for y in values)
            native = (
                fmt(x == y for x, y in zip(values, direct))
                if e["group"].startswith("rt-")
                else ""
            )
            if row["source"] == "independent":
                assert (
                    row["text"] == w["text"]
                    and values == data(out, key)["data"][w["text"]]
                    and match == "1001"
                )
            audit.append(
                dict(
                    chain=key,
                    file=row["source"],
                    line=row["line"],
                    dual=int(normal(row["want"]) == normal(row["alt"])),
                    match=match,
                    native=native,
                    literal=fmt(x.strip() == row["want"].strip() for x in values),
                )
            )
    put(out, "audit", audit, verify)


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    if "--check" not in sys.argv:
        capture(Path(sys.argv[2]).resolve(), folder)
    check(folder, "--check" in sys.argv)
