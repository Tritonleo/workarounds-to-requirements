"""Approximate syntactic dependency graph. Only production files and prior coverage."""

import ast
import re
from pathlib import Path
from difflib import SequenceMatcher
from core import git, APPS

RULES = {
    "list": r"(?<![a-z])list|listitem|(?:bullet|ordered|listmarker|list_item)",
    "quote": r"quote|blockquote",
    "heading": r"heading|atx|setex|header",
    "break": r"(?:thematic|horiz|\bhr\b|hrule)",
    "link": r"link|destination|url|href|bracket|label",
    "ref": r"ref(erence)?(?:_|\b|def|link)|definition",
    "image": r"image|alt_text",
    "code": r"code|fence|backtick",
    "em": r"emphas|strong|delim|asterisk|underscore",
    "escape": r"escape|backslash|punct",
    "space": r"indent|blank|whitespace|spaces|tabstop|\btab\b|prefix|continu",
    "line": r"newline|linebreak|softbreak|hardbreak|line_break|endline",
    "paragraph": r"paragraph|lazy",
}


def labels(names):
    text = " ".join(
        re.sub(r"([a-z])([A-Z])", r"\1_\2", v).lower().strip("_") for v in names
    )
    return sorted(k for k, v in RULES.items() if re.search(v, text))


def files(repo, a, event):
    paths = (
        git(
            repo,
            "diff",
            "--name-only",
            "--no-renames",
            event["o"],
            event["b"],
            "--",
            *APPS[a][3],
        )
        .decode()
        .splitlines()
    )
    return [
        p
        for p in paths
        if p.endswith((".py", ".js", ".java"))
        and not re.search(
            r"/(?:ext|extensions|plugins|directives|tests|cli)/|/renderers/(markdown|rst)\.py",
            p,
        )
    ]


def scopes(s):
    tree = ast.parse(s)
    scope = {}

    def collect(node, prefix):
        for c in ast.iter_child_nodes(node):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = (prefix + "." if prefix else "") + c.name
                calls = {
                    getattr(v.func, "attr", getattr(v.func, "id", ""))
                    for v in ast.walk(c)
                    if isinstance(v, ast.Call)
                }
                scope[name] = (c.lineno, c.end_lineno, calls - {""})
                collect(c, name)
            else:
                collect(c, prefix)

    collect(tree, "")
    return scope


def locations(s, blocks, positions):
    groups = {}
    for n in sorted(positions):
        owners = [k for k, (i, j, _) in blocks.items() if i <= n <= j]
        key = max(owners, key=lambda u: u.count("."), default="<module>")
        groups.setdefault(key, []).append(n)
    return groups


def extract(path, source, old, new, observed):
    # Only identical lines can carry coverage from the report to O.
    src = source.splitlines()
    a, b = old.splitlines(), new.splitlines()
    to_src = {
        j + d + 1: i + d + 1
        for i, j, n in SequenceMatcher(
            None, src, a, autojunk=False
        ).get_matching_blocks()
        for d in range(n)
    }
    prior = {i for i, k in observed if k in (0, 2)}
    active = {n: v for n, v in to_src.items() if v in prior and a[n - 1].strip()}
    if path.endswith(".py"):
        before, after = scopes(old), scopes(new)
    else:

        def group(lines):
            if path.endswith(".java"):
                return {Path(path).stem: (1, len(lines), set())}
            starts = [
                (i, m[1])
                for i, line in enumerate(lines, 1)
                if (m := re.search(r"^(?:module.exports = )?function (\w+)\(", line))
            ]
            return {
                n: (
                    i,
                    (starts[j + 1][0] - 1 if j + 1 < len(starts) else len(lines)),
                    set(),
                )
                for j, (i, n) in enumerate(starts)
            }

        before, after = group(a), group(b)
    oldpos, newpos = set(), set()
    for op, i, j, k, l2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        oldpos.update(range(i + 1, j + 1))
        newpos.update(range(k + 1, l2 + 1))
    ga, gb = locations(old, before, oldpos), locations(new, after, newpos)
    touched = set(ga) | set(gb)
    records = []
    impacted = {u.rsplit(".", 1)[-1] for u in touched}
    for key in sorted(set(before) | touched):
        i, j, calls = before.get(key, (0, 0, set()))
        direct = key in touched
        caller = bool(calls & impacted)
        callee = any(
            key.split(".")[-1] in before.get(v, (0, 0, set()))[2] for v in touched
        )
        if not (direct or caller or callee):
            continue
        local = set(ga.get(key, []))
        extent = local if key == "<module>" else set(range(i, j + 1))
        mapped = sorted(extent & active.keys())
        hit = sorted(local & active.keys())
        level = 3 if hit else 2 if mapped and direct else 1 if mapped else 0
        names = [Path(path).stem.replace("_", " "), *key.split(".")]
        changes = [a[v - 1] for v in local] + [b[v - 1] for v in gb.get(key, [])]
        primary = labels(names)
        extra = labels(
            re.findall(r"[A-Za-z_]+", " ".join(v.split("#")[0] for v in changes))
        )
        records.append(
            dict(
                path=path,
                name=key,
                relation="edit" if direct else ("caller" if caller else "callee"),
                level=level,
                rules=primary,
                other=sorted(set(extra) - set(primary)),
                changed=sorted(local),
                lines=[[n, active[n]] for n in mapped],
            )
        )
    return records


def graph(repo, e, h, lines, paths):
    trees = {
        s: set(git(repo, "ls-tree", "-r", "--name-only", s).decode().splitlines())
        for s in (e["o"], e["b"], h["sha"])
    }

    def show(s, p):
        return git(repo, "show", s + ":" + p).decode() if p in trees[s] else ""

    return [
        r
        for p in paths
        for r in extract(
            p, show(h["sha"], p), show(e["o"], p), show(e["b"], p), lines.get(p, [])
        )
    ]


def weights(records, static=False):
    strengths = {}
    for r in records:
        scale = (2 if r["relation"] == "edit" else 1) if static else r["level"]
        if not scale:
            continue
        for k in r["rules"] + r["other"]:
            strengths[k] = max(
                strengths.get(k, 0), scale * (2 if k in r["rules"] else 1)
            )
    return strengths
