"""After selection only: independently rerun newly added upstream examples and audit the history."""

from pathlib import Path
import ast
import sys
import subprocess as sp
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import check_output as sandbox_output

from link import PREV  # noqa: F401
from core import read, save, cmark, normal, git
from observe import source, allowed, entry, load
from oracle import MD
from sweep import run
from measure import put
from pairs import candidates, model


def examples(repo, e):
    a = e["project"]
    s = e["f"]
    if a == "markdown":
        return [], ""
    file = {
        "marko": "tests/test_basic.py",
        "mistune": "tests/test_renderers.py",
        "markdown-it-py": "tests/test_port/fixtures/issue-fixes.md",
    }[a]
    new = git(repo, "show", s + ":" + file).decode()
    old = git(repo, "show", e["f0"] + ":" + file).decode()
    if a == "markdown-it-py":
        lines = new.splitlines(keepends=True)
        ids = [
            i
            for i, t in enumerate(lines)
            if t.rstrip() == "." and i >= len(old.splitlines())
        ]
        return [
            (i + 2, "".join(lines[i + 1 : j]), "".join(lines[j + 1 : k]))
            for i, j, k in zip(ids[::3], ids[1::3], ids[2::3], strict=True)
        ], file
    name = {
        "rt-mistune": "test_block_quote_content_ending_in_gt",
        "rt-marko": (
            "test_markdown_renderer_link_ref_def_in_container"
            if e["b"].startswith("2ecf")
            else "test_markdown_renderer_paragraph_continuation_block_start"
        ),
    }[e["group"]]
    fn = next(
        f
        for f in ast.walk(ast.parse(new))
        if isinstance(f, ast.FunctionDef) and f.name == name
    )
    vals = (
        next(n.iter for n in ast.walk(fn) if isinstance(n, ast.For))
        if a == "mistune"
        else fn.decorator_list[0].args[1]
    )
    samples = []
    for v in vals.elts:
        arg = v.elts[0] if isinstance(v, ast.Tuple) else v
        if ast.get_source_segment(new, arg) in old:
            continue
        samples.append((arg.lineno, ast.literal_eval(arg), ""))
    return samples, file


def replay(work, out):
    oracle = cmark(work)
    logs = {}
    for key, part, e, t, w, p in source(out):
        if part == "dev":
            continue
        tr = allowed(out, key, part, e, p)
        items, file = examples(work / e["project"], e)
        docs = [x for _, x, _ in items]
        rows = []
        if docs:
            alt = (
                sandbox_output(
                    [work / "bin" / "md4c" / MD],
                    input=("\0".join(docs) + "\0").encode(),
                    readable=[work / "bin" / "md4c" / MD], timeout=30,
                )
                .decode()
                .split("\0")
            )
            assert alt.pop() == ""
            ss = [e[k] for k in ["o", "b", "f0", "f"]]
            # Compare the round-trip to the same historical package's direct HTML.
            actual = [run(work, entry(e), s, e["runtime"], docs) for s in ss]
            direct = [run(work, e["project"], s, e["runtime"], docs) for s in ss]
            for i, (line, x, expected) in enumerate(items):
                rows.append(
                    dict(
                        file=file,
                        line=line,
                        text=x,
                        want=oracle(x),
                        alt=alt[i],
                        expected=expected,
                        direct=[r[i] for r in direct],
                        observed=[r[i] for r in actual],
                    )
                )
        hist = [x for x, y, _ in tr["entries"] if normal(oracle(x)) == normal(y)]
        audit = [
            run(work, entry(e), s, e["runtime"], hist)
            for s in [p["sha"], e["o"], e["b"], e["f0"], e["f"]]
        ]
        logs[key] = dict(
            rows=rows,
            history=[
                dict(text=x, want=oracle(x), obs=[r[i] for r in audit])
                for i, x in enumerate(hist)
            ],
        )
    save(out / "independent.json", logs)


def check(out, verify):
    logs = read(out / "independent.json")
    evidence = []
    audits = []
    for key, part, e, t, w, p in source(out):
        if part == "dev":
            continue
        tr = allowed(out, key, part, e, p)
        data = load(out, key)
        z = logs[key]
        for row in z["rows"]:
            ys = row["observed"]
            direct = row["direct"]
            expected = row["expected"]
            matches = "".join(str(int(normal(y) == normal(row["want"]))) for y in ys)
            native = (
                "".join(str(int(a == b)) for a, b in zip(ys, direct))
                if not expected
                else "".join(str(int(a.rstrip() == expected.rstrip())) for a in direct)
            )
            evidence.append(
                dict(
                    chain=key,
                    file=row["file"],
                    line=row["line"],
                    match=matches,
                    native=native,
                    dual=int(normal(row["want"]) == normal(row["alt"])),
                    exact=int(w["text"] == row["text"]),
                )
            )
        total = 0
        before = 0
        lost = 0
        returned = 0
        interventions = 0
        reachable = 0
        for r in z["history"]:
            x = r["text"]
            assert data["ref"][x] == r["want"]
            matches = "".join(
                str(int(y is not None and normal(y) == normal(r["want"])))
                for y in r["obs"]
            )
            total += int(matches[0] == "1")
            before += int(matches[1] == "1")
            lost += int(matches[1:3] == "10")
            returned += int(matches[1:] == "1001")
            for _, _, i, j, v in candidates(x, model(tr["conditions"])):
                interventions += 1
                reachable += int(x[:i] + v + x[j:] == w["text"])
        audits.append(
            dict(
                chain=key,
                eligible=len(z["history"]),
                source_ok=total,
                before_ok=before,
                lost=lost,
                returned=returned,
                raw_operations=interventions,
                exact_edits=reachable,
                upstream=len(z["rows"]),
                native=sum(
                    r["native"] == "1001" for r in evidence if r["chain"] == key
                ),
                agreed=sum(
                    r["match"] == "1001" and r["dual"]
                    for r in evidence
                    if r["chain"] == key
                ),
            )
        )
    put(out, "upstream", evidence, verify)
    put(out, "audit", audits, verify)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if sys.argv[2] != "--check":
        replay(Path(sys.argv[2]).resolve(), folder)
    check(folder, sys.argv[2] == "--check")
