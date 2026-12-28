"""Recover local guards in the old and proposed production code. Never execute a guard."""

from difflib import SequenceMatcher
from hashlib import sha256
import ast
import re
from link import PREV  # noqa: F401
from core import git
from dependence import scopes

# Domain adapters map syntax to observable input properties. These are hypotheses.
MATCH = {
    "mod3": r"%\s*3\b|multiple_?of_?3|rule_of_three",
    "width": r"backtick|code_span|codespan|tick_count|code_delim|tick_run",
    "run": r"delim|empha|strong|underscore|asterisk|[Oo]pener|[Cc]loser|can_open|can_close",
    "flank": r"punct|flank|word_char|alnum|classify|whitespace|isspace|before_char|after_char",
    "indent": r"indent|offset|tabstop|column|expandtab|\btab\b|\\t|spaces?",
    "blank": r"blank|empty_?line|loose|tight|line_count|line_break|linebreak|newline|hard_break|\\n",
    "marker": r"bullet|ordered|marker|list_item|listitem|paragraph|start_number|heading|setext|fence|blockquote",
    "label": r"bracket|label|reference|link_text|linktext|image|ref_def|parse_link",
    "dest": r"dest|href|url|title|link_target|autolink",
    "escape": r"backslash|escape|escaped|unescape|\\\\",
}


def categories(s):
    return sorted(k for k, v in MATCH.items() if re.search(v, s, re.I))


def entries(source, py):
    if py:
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, (ast.If, ast.IfExp, ast.While, ast.Assert)):
                expr = node.test
                yield expr.lineno, expr.end_lineno, "guard", ast.unparse(expr)
            elif isinstance(node, (ast.Compare, ast.BoolOp)) or (
                isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod)
            ):
                yield node.lineno, node.end_lineno, "expr", ast.unparse(node)
            elif (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and re.search(r"\\[sdwSt]|\{\d|\(\?|\[\^", node.value)
            ):
                yield node.lineno, node.end_lineno, "pattern", node.value
    else:
        for i, line in enumerate(source.splitlines(), 1):
            s = line.split("//")[0].strip()
            if re.search(r"\b(if|while|case|for)\b|[!=]=|[<>]=?|[%?]|\\[sdt]", s):
                yield i, i, "lexical", s


def inspect(path, before, after, records):
    py = path.endswith(".py")
    aligned = [set(), set()]
    docs = [before, after]
    for kind, a, b, c, d in SequenceMatcher(
        None, before.splitlines(), after.splitlines(), autojunk=False
    ).get_opcodes():
        if kind != "equal":
            aligned[0].update(range(a + 1, b + 1))
            aligned[1].update(range(c + 1, d + 1))
    scored = {}
    active = {r["name"]: r for r in records if r["level"] > 0}
    if not active and path.endswith(".js"):
        # Legacy development cases with archived suite totals only.
        active = {r["name"]: r for r in records if r["relation"] == "edit"}
    if not active:
        return []
    for j, s in enumerate(docs):
        lines = s.splitlines()
        blocks = scopes(s) if py else {}
        routes = {k: [k] for k in active}
        if j and py:
            # Only propagate into new helper functions; no new line is labelled hit.
            old = scopes(before)
            for _ in range(4):
                for parent in sorted(list(routes)):
                    calls = blocks.get(parent, (0, 0, set()))[2]
                    for child in blocks:
                        if (
                            child not in old
                            and child not in routes
                            and child.split(".")[-1] in calls
                        ):
                            routes[child] = routes[parent] + [child]
        for lo, hi, kind, text in entries(s, py):
            if not aligned[j]:
                continue
            distance = min(max(lo - n, n - hi, 0) for n in aligned[j])
            if distance > 3:
                continue
            if py:
                owners = [k for k, (a, b, _) in blocks.items() if a <= lo <= b]
                name = max(owners, key=lambda k: k.count("."), default="<module>")
                rec = active.get(routes[name][0]) if name in routes else None
                if not rec:
                    continue
            else:
                # No cross-file borrowing. For JS/Java keep function/class level evidence.
                rec = min(
                    active.values(),
                    key=lambda v: min(
                        (abs(n - lo) for n, _ in v["lines"]), default=10**6
                    ),
                )
                name = rec["name"]
            local = categories(text)
            nearby = categories(
                name
                + " "
                + path.split("/")[-1]
                + " "
                + " ".join(lines[max(0, lo - 3) : hi + 1])
            )
            for axis in sorted(set(local + nearby)):
                values = sorted(
                    {
                        int(v)
                        for v in re.findall(r"(?<![\w.])\d{1,2}\b", text)
                        if int(v) <= 12
                    }
                )
                strength = (
                    (rec["level"] if len(routes[name]) == 1 else 1)
                    + 3 * (axis in local)
                    + 2 * (distance == 0)
                    + (kind in ("guard", "expr"))
                    + int(axis == "mod3") * 4
                )
                row = dict(
                    axis=axis,
                    path=path,
                    scope=name,
                    side=["O", "B"][j],
                    line=lo,
                    end=hi,
                    kind=kind,
                    near=distance,
                    local=axis in local,
                    level=rec["level"],
                    support=routes[name],
                    weight=strength,
                    numbers=values,
                    ops=sorted(set(re.findall(r"(?:<=|>=|!=|==|%|<|>)", text))),
                    digest=sha256(text.encode()).hexdigest()[:16],
                )
                key = (axis, name, j, lo)
                if key not in scored or strength > scored[key]["weight"]:
                    scored[key] = row
    return [scored[k] for k in sorted(scored)]


def extract(repo, event, graph):
    ans = []
    for p in sorted(
        set(s["path"] for s in graph if s["level"] or s["path"].endswith(".js"))
    ):

        def src(s):
            return (
                git(repo, "show", s + ":" + p).decode()
                if git(repo, "ls-tree", s, p)
                else ""
            )

        ans.extend(
            inspect(
                p,
                src(event["o"]),
                src(event["b"]),
                [q for q in graph if q["path"] == p],
            )
        )
    return ans


def model(rows):
    active = {}
    for r in rows:
        k = r["axis"]
        z = active.setdefault(k, dict(weight=0, sites=set(), numbers=set()))
        z["weight"] = max(z["weight"], r["weight"])
        if r["local"] and not r["near"]:
            z["numbers"].update(r["numbers"])
            z["sites"].add((r["path"], r["scope"]))
    return {
        k: (10 * z["weight"] + min(4, len(z["sites"])), tuple(sorted(z["numbers"])))
        for k, z in active.items()
    }
