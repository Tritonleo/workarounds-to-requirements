"""Optional independent evidence screen on three bounded, published fixture sets."""

import tempfile
from versions import save, git as read_git
from pathlib import Path
import re, sys, json, ast, subprocess, collections
from versions import build, invoke

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import check_output as sandbox_output


def git(app, *args):
    return read_git(work / app, "--no-replace-objects", *args)


P = "picomatch"
M = "minimatch"
S = "node-semver"
EXECUTABLE_FIXTURE_COMMITS = {
    M: "7ed71cdc1fbb656f1a423f9586596ba2aa862fef",
    S: "9c8692ae05416e9dbe88d95ffe2b80e6964550fe",
}


def verified_fixture_commit(app):
    expected = EXECUTABLE_FIXTURE_COMMITS[app]
    if not re.fullmatch(r"[0-9a-f]{40}", expected):
        raise ValueError(f"{app} fixture commit must be a full object ID")
    actual = git(app, "rev-parse", "--verify", expected + "^{commit}")
    if actual != expected:
        raise RuntimeError(f"{app} fixture commit resolved to an unexpected object")
    return actual


def pico(sha):
    result = []
    for fname in git(P, "ls-tree", "--name-only", sha, "test/").splitlines():
        if not re.fullmatch(
            "test/(bash|bash.spec|brackets|braces|stars|globstars|extglobs[a-z-]*|dots-invalid|dotfiles|wildmat|negation|issue-related|qmarks|minimatch|non-globs|posix-classes|slashes-posix|parens|special-characters).js",
            fname,
        ):
            continue
        for i, line in enumerate(git(P, "show", sha + ":" + fname).splitlines(), 1):
            match = re.fullmatch(
                r"\s*assert\((!?)isMatch\(('(?:[^'\\]|\\.)*'), ('(?:[^'\\]|\\.)*')\)\);?",
                line,
            )
            if match:
                neg, x, q = match.groups()
                x, q = ast.literal_eval(x), ast.literal_eval(q)
                if (
                    0 < len(x) <= 38
                    and 0 < len(q) <= 32
                    and x.isascii()
                    and q.isascii()
                    and x.isprintable()
                    and q.isprintable()
                    and q.count("*") <= 5
                ):
                    result.append([q, x, {}, not neg, fname + ":" + str(i)])
    return result


def mini():
    sha = verified_fixture_commit(M)
    source = git(M, "show", sha + ":test/patterns.js")
    if "export default patterns" in source:
        source = source[source.index("var files =") :].replace(
            "export default patterns", "module.exports = patterns"
        )
    (base / "p.cjs").write_text(source)
    program = """const patterns=require('./p.cjs'),o=[];patterns.forEach((c,i)=>{if(typeof c==='function')return c();if(!Array.isArray(c))return;const [q,ex,opt={},list,opts]=c;if(opts?.skip || opts?.todo || Object.keys(opt||{}).some(k=>!['dot','nocase','nonegate','noext','noglobstar','matchBase'].includes(k)))return;for(const x of list||patterns.files)o.push([q,x,opt||{},ex.includes(x),'patterns#'+i])}); console.log(JSON.stringify(o))"""
    return [
        r
        for r in json.loads(
            sandbox_output(
                ["node", "--permission", "--allow-fs-read=" + str(base), "-e", program],
                cwd=base,
                readable=[base], timeout=15,
            )
        )
        if len(r[0]) <= 32
        and len(r[1]) <= 38
        and r[0].count("*") <= 5
        and r[0].isascii()
        and r[1].isascii()
    ]


def sem():
    sha = verified_fixture_commit(S)
    res = []
    for g in ["include", "exclude"]:
        src = git(S, "show", sha + ":test/fixtures/range-" + g + ".js")
        (base / "p.cjs").write_text(src)
        for i, r in enumerate(
            json.loads(
                sandbox_output(
                    [
                        "node",
                        "--permission",
                        "--allow-fs-read=" + str(base),
                        "-e",
                        "console.log(JSON.stringify(require('./p.cjs')))",
                    ],
                    cwd=base,
                    readable=[base], timeout=15,
                )
            )
        ):
            if len(r) < 3 or isinstance(r[2], dict):
                res.append(
                    [r[0], r[1], r[2] if len(r) > 2 else {}, g == "include", g + str(i)]
                )
    return res


def log(app, start, tip):
    path = {
        P: ["lib"],
        M: ["src", "minimatch.js"],
        S: ["semver.js", "classes", "functions/satisfies.js", "internal/re.js"],
    }[app]
    return git(
        app,
        "log",
        "--first-parent",
        "--reverse",
        "--format=%H %s",
        start + ".." + tip,
        "--",
        *path,
    ).splitlines()


def screen(app, start, tip, rows):
    commits = log(app, start, tip)
    result = dict(fixture_rows=len(rows), commits={}, matches={})
    neg = collections.defaultdict(list)
    values = {}

    def run(c):
        if c not in values:
            values[c] = invoke(build(work, base, app, c), app, [r[:3] for r in rows])
            assert len(values[c]) == len(rows)
        return values[c]

    for line in commits:
        c, title = line.split(" ", 1)
        record = result["commits"][c] = {}
        if re.search(
            "redos|CVE|exploit|security|backtrack|slow|performance|dos attack|polynomial|GHSA",
            title,
            re.I,
        ):
            record["skip"] = True
            continue
        old = run(git(app, "rev-parse", c + "^1"))
        new = run(c)
        wins = []
        losses = []
        for j, (a, b) in enumerate(zip(old, new)):
            if a != b and isinstance(a, bool) and isinstance(b, bool):
                if b == rows[j][3]:
                    wins.append(j)
                else:
                    losses.append(j)
        record.update(gains=len(wins), losses=len(losses))
        for j in wins:
            for cc, imps in neg.pop(j, []):
                result["matches"].setdefault(cc, {}).setdefault(c, []).append(j)
        if wins:
            for j in losses:
                neg[j].append((c, wins))
    print(app, len(commits), len(result["matches"]), flush=True)
    return result


def main():
    m = mini()
    p = pico("2677de2")
    s = sem()
    return {
        P: screen(P, "2dcf16f", "2677de2", p + [r for r in m if not r[2]]),
        M: screen(M, "20b4b56", EXECUTABLE_FIXTURE_COMMITS[M], m + p),
        S: screen(S, "ce969d1", EXECUTABLE_FIXTURE_COMMITS[S], s),
    }


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(dir=work) as directory:
        base = Path(directory)
        save(Path(sys.argv[2]) / "screen.json", main())
