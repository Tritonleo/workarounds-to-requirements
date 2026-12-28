"""Join histories only to matching, earlier test configurations."""

from pathlib import Path
import sys
from link import PREV
from core import read, save, git, cmark, normal
from sweep import GROUPS, RT, identify
from extra import EXT, load_extra
from sample import sample, bank, evidence, classify, fixtures
from dependence import files, graph, weights
from predicates import extract
from records import report, eligible, specmd

BASE = PREV / "results"


def examples(work, e, p, ref):
    repo = work / e["project"]
    s = p["sha"]
    blobs = {}

    def doc(f):
        blobs[f] = git(repo, "rev-parse", s + ":" + f).decode().strip()
        return git(repo, "show", s + ":" + f).decode()

    g = e["group"]
    entries = []
    if g == "rt-mistune":
        assert "load_renderer(MarkdownRenderer())" in doc("tests/test_renderers.py")
        assert "assertEqual(result, html)" in doc("tests/__init__.py")
        cases = specmd(doc("tests/fixtures/renderer_markdown.txt"))
        for v in cases:
            x, y = v["markdown"], v["html"]
            if normal(ref(x)) == normal(ref(y)):
                entries.append((x, ref(y), 0))
    elif g == "rt-marko":
        test = doc("tests/test_basic.py")
        assert all(
            t in test
            for t in [
                "def test_markdown_renderer(self)",
                "tests/samples/syntax.md",
                "normalize_html(marko.convert(rerendered))",
                "marko.convert(text)",
            ]
        )
        x = doc("tests/samples/syntax.md")
        # This exact document was checked only for equivalence, not against an HTML string.
        entries = [(x, ref(x), 0)]
    elif g == "typographer":
        runner = doc("tests/test_port/test_fixtures.py")
        assert all(
            t in runner
            for t in [
                "def test_typographer",
                'enable("replacements")',
                'md.options["typographer"] = True',
                "typographer.md",
                "text.rstrip() == expected.rstrip()",
            ]
        )
        lines = doc("tests/test_port/fixtures/typographer.md").splitlines(True)
        sep = [i for i, x in enumerate(lines) if x.rstrip() == "."]
        assert len(sep) % 3 == 0
        for r in range(0, len(sep), 3):
            i, j, k = sep[r : r + 3]
            x, y = "".join(lines[i + 1 : j]), "".join(lines[j + 1 : k])
            if normal(ref(x)) == normal(y):
                entries.append((x, y, 0))
    else:
        if g == "rt-commonmark-java":
            assert "assertThat(fails).isEmpty()" in doc(
                "commonmark/src/test/java/org/commonmark/renderer/markdown/SpecMarkdownRendererTest.java"
            )
        entries = evidence(p)
    return entries, blobs


def source(out, selection=None):
    f = fixtures(BASE)
    if selection is None or "dev" in selection:
        for key, e, p in sample(BASE, ["mistune", "markdown", "markdown-it"]):
            yield (
                "dev-" + key,
                "dev",
                dict(e, group=e["project"]),
                f[e["t"]],
                f[e["w"]],
                p,
            )
    held = read(out / "panel.json")
    seen = set()
    for g in GROUPS + list(EXT):
        if g in GROUPS:
            rows = identify(out, g)[1]
            f = held
        else:
            e, f, _ = load_extra(out, g)
            rows = [e] if e else []
        for e in rows:
            if set((e["b"], e["f"])) & seen:
                continue
            seen.update((e["b"], e["f"]))
            if selection and g not in selection:
                continue
            p = next(
                (t for t in reversed(bank(BASE, e["project"])) if eligible(t, e)), None
            )
            yield (
                g + "-" + e["b"][:10],
                ("extra" if g in EXT else "test"),
                e,
                f[e["t"]],
                f[e["w"]],
                p,
            )


def prepare(work, out, online):
    dest = out / "admission"
    dest.mkdir(exist_ok=True)
    ref = cmark(work)
    for key, part, e, t, w, p in source(out):
        a = e["project"]
        repo = work / a
        target = dest / (key + ".json")
        if not p:
            print(key, "missing", flush=True)
            continue
        assert eligible(p, e)
        if part == "dev":
            tr = read(BASE / "traces" / (key.removeprefix("dev-") + ".json"))
            label, wt = classify(tr, p)
            hist, blobs = evidence(p), {}
            paths, lines, d = tr["files"], tr["lines"], tr["graph"]
        else:
            hist, blobs = examples(work, e, p, ref)
            paths = files(repo, a, e)
            if e["group"].startswith("rt-") and RT[a].endswith(".py"):
                paths = sorted(set(paths) | {RT[a]})
            lines = report(work, a, p, paths) if online else read(target)["lines"]
            d = graph(repo, e, p, lines, paths)
            wt = weights(d)
            label = "relative" if e["group"] == "rt-marko" else "line"
            if not hist or not any(r["level"] for r in d):
                label = "missing"
        cues = extract(repo, e, d)
        save(
            target,
            dict(
                sha=p["sha"],
                end=p["end"],
                blobs=blobs,
                entries=hist,
                files=paths,
                lines=lines,
                graph=d,
                weights=wt,
                conditions=cues,
                label=label,
            ),
        )
        print(
            key,
            label,
            len(hist),
            len(lines),
            sum(r["level"] > 0 for r in d),
            len(wt),
            len(cues),
            flush=True,
        )


def allowed(out, key, part, e, p):
    if p is None:
        return None
    tr = read(out / "admission" / (key + ".json"))
    assert (
        eligible(p, e) and tr["sha"] == p["sha"] and tr["end"] == p["end"] < e["cutoff"]
    )
    if part == "dev":
        assert tr["entries"] == [list(x) for x in evidence(p)]
        assert tr["weights"] == classify(tr, p)[1]
    else:
        assert tr["weights"] == weights(tr["graph"])
        assert tr["label"] in ("line", "relative", "missing")
        assert tr["label"] == "missing" or (
            tr["entries"] and any(v["level"] for v in tr["graph"])
        )
    for v in tr["graph"]:
        valid = {n for n, c in tr["lines"].get(v["path"], []) if c in (0, 2)}
        assert all(n in valid for _, n in v["lines"])
        assert bool(v["lines"]) == bool(v["level"])
    for q in tr["conditions"]:
        assert any(
            q["support"][0] == r["name"]
            and q["path"] == r["path"]
            and q["level"] == r["level"]
            for r in tr["graph"]
        )
        if part != "dev":
            assert q["level"] > 0
    return tr


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), "--online" in sys.argv)
