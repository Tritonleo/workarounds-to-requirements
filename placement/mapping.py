"""Static, approximate links from changed transformations to character intervals."""

from bridge_local import PRE  # noqa: F401
import ast
from difflib import SequenceMatcher
import re
from functools import lru_cache
from core import git
from dependence import scopes
from predicates import categories
from pairs import candidates

CALLS = {
    "rstrip",
    "strip",
    "lstrip",
    "replace",
    "stripTrailing",
    "trim",
    "replaceAll",
    "replaceFirst",
    "split",
    "rsplit",
    "splitlines",
    "join",
    "startswith",
    "endswith",
    "removeprefix",
    "removesuffix",
    "partition",
    "sub",
    "subn",
    "substring",
    "charAt",
    "find",
    "rfind",
    "index",
    "count",
    "expandtabs",
}


def literal(v):
    return v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else ""


def implicit(path, a, b, records):
    active = {
        r["name"]: r["level"] for r in records if r["level"] and r["path"] == path
    }
    if not active:
        return []
    added = set()
    for op, _, _, i, j in SequenceMatcher(
        None, a.splitlines(), b.splitlines(), autojunk=False
    ).get_opcodes():
        if op != "equal":
            added.update(range(i + 1, j + 1))
    if not added:
        return []
    rows = []

    def emit(lo, scope, route, op, arg, text):
        features = set(categories(text + " " + scope))
        if op in {
            "rstrip",
            "strip",
            "lstrip",
            "stripTrailing",
            "trim",
            "removesuffix",
            "removeprefix",
        }:
            features.add("edge")
        if op in {"splitlines", "join", "split", "rsplit", "expandtabs"} or "\n" in arg:
            features.add("blank")
        if "[" in arg or "]" in arg:
            features.add("label")
        if "`" in arg:
            features.add("width")
        if "\\" in arg:
            features.add("escape")
        if op == "format" and "]:" in arg:
            features.add("definition")
        if "block_start" in scope.lower() or "line_start" in text:
            features.add("continuation")
        rows.append(
            dict(
                path=path,
                line=lo,
                scope=scope,
                via=route,
                level=active[route[0]],
                op=op,
                arg=arg[:40],
                features=sorted(features),
            )
        )

    if not path.endswith(".py"):
        for i, line in enumerate(b.splitlines(), 1):
            if i in added:
                for m in re.finditer(r'\.(\w+)\(\s*(?:"([^"]*)")?', line):
                    if m[1] in CALLS:
                        emit(i, min(active), [min(active)], m[1], m[2] or "", line)
        return rows
    old, blocks = scopes(a), scopes(b)
    routes = {k: [k] for k in active}
    for _ in range(4):
        for k in sorted(routes):
            for child in blocks:
                if (
                    child not in old
                    and child not in routes
                    and child.split(".")[-1] in blocks.get(k, (0, 0, set()))[2]
                ):
                    routes[child] = routes[k] + [child]
    for node in ast.walk(ast.parse(b)):
        if not hasattr(node, "lineno") or not added.intersection(
            range(node.lineno, node.end_lineno + 1)
        ):
            continue
        owners = [k for k, (lo, h, _) in blocks.items() if lo <= node.lineno <= h]
        scope = max(owners, key=lambda s: s.count("."), default="<module>")
        if scope not in routes:
            continue
        op = arg = ""
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in CALLS
        ):
            op = node.func.attr
            if node.args:
                arg = literal(node.args[0])
        elif isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice):
            op = "slice"
            arg = ast.unparse(node.slice)
        elif isinstance(node, ast.JoinedStr):
            op = "format"
            arg = "".join(literal(v) for v in node.values)
        elif (
            isinstance(node, ast.BinOp)
            and isinstance(node.op, ast.Add)
            and (literal(node.left) or literal(node.right))
        ):
            op = "concat"
            arg = literal(node.left) + literal(node.right)
        if op:
            emit(node.lineno, scope, routes[scope], op, arg, ast.unparse(node))
    return sorted(rows, key=lambda r: (r["path"], r["line"], r["op"], r["arg"]))


def extract(repo, e, tr):
    ans = []
    for path in sorted(set(r["path"] for r in tr["graph"] if r["level"])):

        def src(s):
            return (
                git(repo, "show", s + ":" + path).decode()
                if git(repo, "ls-tree", s, path)
                else ""
            )

        ans.extend(implicit(path, src(e["o"]), src(e["b"]), tr["graph"]))
    return ans


@lru_cache(25000)
def spans(x):
    return tuple((m.start(), m.end(), m[0]) for m in re.finditer(r"(?m)^.+$", x))


def positions(x, ops, profile):
    # Each match yields the trigger span and a separate intervention span.
    for j, op in enumerate(ops):
        arg = op["arg"]
        method = op["op"]
        fs = op["features"]
        for a, b, s in spans(x):
            if "edge" in fs:
                left = method in ("lstrip", "removeprefix")
                body = s.lstrip() if left else s.rstrip()
                if not body:
                    continue
                k = b - len(body) if left else a + len(body) - 1
                if x[k] in arg and not x[k].isspace():
                    wrapper = (
                        "> "
                        if "quote" in op["scope"].lower()
                        else "- "
                        if "list" in op["scope"].lower()
                        else " "
                    )
                    yield (
                        94
                        + op["level"]
                        + 5 * int(bool(re.search(r"</[A-Za-z]+>$", body))),
                        "edge",
                        k,
                        k + 1,
                        a,
                        a,
                        wrapper,
                        j,
                    )
                elif (
                    (not arg or "\n" in arg or " " in arg)
                    and b < len(x) - 1
                    and x[b : b + 2] != "\n\n"
                ):
                    yield (51, "space", b, b + 1, b, b, "  ", j)
            if (
                method
                in (
                    "replace",
                    "replaceAll",
                    "replaceFirst",
                    "sub",
                    "subn",
                    "split",
                    "partition",
                    "count",
                    "find",
                    "rfind",
                    "index",
                    "startswith",
                    "endswith",
                )
                and arg
                and len(arg) <= 5
                and arg.strip()
            ):
                at = s.find(arg)
                if at >= 0:
                    pos = a + at
                    yield (
                        76 + op["level"],
                        "literal",
                        pos,
                        pos + len(arg),
                        pos,
                        pos,
                        arg,
                        j,
                    )
            if "definition" in fs:
                m = re.search(r"\[[^\]\n]+\]:", s)
                if m:
                    yield (85, "definition", a + m.start(), a + m.end(), a, a, "  ", j)
            if "continuation" in fs and a > 0 and re.match(r"^\s*[-*_\x60#>+=~]", s):
                m = re.search(r"[-*_\x60#>+=~]", s)
                yield (
                    81,
                    "continuation",
                    a + m.start(),
                    a + m.end(),
                    a + m.start(),
                    a + m.start(),
                    m[0],
                    j,
                )
    for key, axis, i, j, v in candidates(x, profile):
        # Ignore edits to literal markup and avoid treating arbitrary line ends as guards.
        pre = x[:i].split("\n")[-1]
        post = x[j:].split("\n")[0]
        if (pre.strip().startswith("<") or post.strip().startswith("<")) and axis in (
            "blank",
            "indent",
            "marker",
        ):
            continue
        local = int(bool(re.search(r"[\[\]*_>\x60!]|\d+[.)]", pre[-20:] + post[:20])))
        weight = (
            36
            + min(27, key[0] // 6)
            + local * 5
            + key[1] * 9
            + int(axis == "mod3" and key[1]) * 9
        )
        yield (weight, axis, i, j, i, j, v, -1)
