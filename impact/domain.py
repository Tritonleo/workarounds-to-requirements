"""Finite contracts for the benchmark. No repository, pair table or test outcome access."""

import re


def rules(spec):
    if spec.startswith("^") or spec.endswith(".x") or re.match(r"^\d+\.\d+\.\d+", spec):
        return [
            "version",
            "prerelease",
            "caret" if spec.startswith("^") else "range",
            "zero-major" if spec.startswith("^0.") else "positive-major",
        ]
    flags = {
        k
        for text, k in [
            ("/", "path"),
            ("*", "star"),
            ("**", "recursive"),
            (".", "dot"),
            ("(", "group"),
            ("|", "choice"),
            ("!(", "exclude"),
            ("@(", "exact"),
            ("?(", "optional"),
            ("+(", "repeat"),
            ("{", "choice"),
            ("[", "class"),
        ]
        if text in spec
    }
    if re.search(r"\.[a-z]+$", spec):
        flags.add("extension")
    if spec.startswith("/"):
        flags.add("absolute")
    return sorted(flags or {"literal"})


def check(*conditions):
    failed = [label for label, ok in conditions if not ok]
    return not failed, failed


def caret(spec, x):
    # Only full numeric lower bounds, includePrerelease true. Next compatibility
    # interval starts at the first prerelease of the next incompatible version.
    v, _, pre = x.partition("-")
    version = tuple(map(int, v.split(".")))
    a, b, c = low = tuple(map(int, spec[1:].split(".")))
    high = (a + 1, 0, 0) if a else ((0, b + 1, 0) if b else (0, 0, c + 1))
    return check(
        ("floor", version > low or (version == low and not pre)),
        ("ceiling", version < high),
    )


def numeric(spec, x):
    a, b, c = map(int, spec[1:].split("."))
    for i, j, k in dict.fromkeys(
        [
            (a, b, c),
            (a, b, c + 1),
            (a, b + 1, c),
            (0, 1, 2),
            (0, 0, 1),
            (1, 2, 3),
            (2, 0, 0),
        ]
    ):
        q = f"^{i}.{j}.{k}"
        top = (i + 1, 0, 0) if i else ((0, j + 1, 0) if j else (0, 0, k + 1))
        for v in [(i, j, k), (i, j, k + 1), top, (top[0], top[1], top[2] + 1)]:
            for suffix in ("", "-pre", "-rc1"):
                value = ".".join(map(str, v)) + suffix
                kind = "floor" if v == (i, j, k) else "ceiling" if v == top else "near"
                yield (
                    q,
                    value,
                    *caret(q, value),
                    ("local-" if q == spec else "transfer-") + kind,
                )


def contract(spec, x):
    """Only evaluate the constructions below. There is no fallback to either program."""
    if spec.startswith("../*."):
        base = x.removeprefix("../")
        return check(
            ("parent", x.startswith("../")),
            ("depth", "/" not in base),
            ("visible", not base.startswith(".")),
            ("extension", base.endswith(spec[4:])),
        )
    if spec.startswith("**/") and "(" not in spec:
        return check(
            ("filename", x.rstrip("/").split("/")[-1] == spec[3:]),
            ("trailing", not x.endswith("/")),
            ("visible", not any(p.startswith(".") for p in x.split("/"))),
        )
    if spec.endswith("/**"):
        root = spec[:-3]
        return check(
            ("base", x == root or x.startswith(root + "/")),
            ("visible", not any(p.startswith(".") for p in x.split("/"))),
        )
    if spec == "./*":
        name = x.removeprefix("./")
        return check(
            ("nonempty", bool(name)),
            ("depth", "/" not in name),
            ("visible", not name.startswith(".")),
        )
    if spec == "@(*|.*)":
        return check(("depth", "/" not in x), ("file", x not in ("", ".", "..")))
    if spec == "?(x-!(y)|z)":
        return check(
            ("depth", "/" not in x),
            ("branch", x == "z" or x.startswith("x-")),
            ("exclude", x != "x-y"),
        )
    m = re.fullmatch(r"(\*\*/|/)!\(\*\.([a-z]+)\)\.(.+)", spec)
    if m:
        prefix, excluded, ext = m.groups()
        directory, _, name = x.rpartition("/")
        stem, sep, suffix = name.rpartition(".")
        exts = (
            ext.removeprefix("@(")
            .removesuffix(")")
            .strip("{}")
            .replace("|", ",")
            .split(",")
        )
        return check(
            ("parent", prefix == "**/" or (x.startswith("/") and not directory)),
            ("visible", not any(p.startswith(".") for p in x.split("/"))),
            ("extension", bool(sep) and suffix in exts),
            ("exclude", not stem.endswith("." + excluded)),
        )
    raise ValueError((spec, x))


def paths(spec, x):
    # Local neighbors: file/dir, dotfile, literal/extension, repeated and missing segments.
    d, slash, f = x.rpartition("/")
    prefix = d + slash
    edits = [
        ("append", x + "/"),
        ("drop", x.rstrip("/")),
        ("path", "dir/" + x),
        ("path", prefix + "dir/" + f),
        ("hidden", prefix + "." + f),
        ("hidden", prefix + f.lstrip(".")),
        ("token", prefix + "a"),
        ("token", prefix + "x-y"),
        ("token", prefix + "z"),
        ("path", x + "/leaf"),
    ]
    # Generic token and character edits.
    for i, ch in enumerate(f):
        edits.extend(
            [
                ("delete", prefix + f[:i] + f[i + 1 :]),
                ("repeat", prefix + f[:i] + ch + f[i:]),
            ]
        )
    parts = f.split(".")
    if len(parts) > 1:
        for i in range(len(parts)):
            edits.append(("segment", prefix + ".".join(parts[:i] + parts[i + 1 :])))
            edits.append(
                ("segment", prefix + ".".join(parts[:i] + ["more"] + parts[i:]))
            )
    for kind, y in edits:
        if y and "//" not in y and not y.endswith("/.") and not y.endswith("/.."):
            yield spec, y, *contract(spec, y), kind

    # Syntactically different expressions of the same suffix language. Cross the
    # representation with all deletions of one segment so prefix and suffix interact.
    if "!(" in spec and re.search(r"\.[a-z]+$", spec):
        base, ext = spec.rsplit(".", 1)
        for family, form in [
            ("wrap", "@(" + ext + ")"),
            ("union", "{" + ext + ",other}"),
            ("choice", "@(" + ext + "|other)"),
        ]:
            q = base + "." + form
            for y in [x] + [z for op, z in edits if op in ("repeat", "segment")]:
                yield q, y, *contract(q, y), family
    # Transfer to other rules, with both accepting and rejecting examples.
    for pre in ("", "lib/"):
        for name in ("k", "ab"):
            for kind, q, ok, bad in [
                ("single", "*", name, "." + name),
                ("single", "?", name[0], name + "z"),
                ("hidden-rule", ".*", "." + name, name),
                ("extension", "*.js", name + ".js", name + ".txt"),
                ("alternative", "@(" + name + "|z)", name, name + "t"),
                ("literal-group", "@(" + name + ")", name, name + "t"),
                ("optional", "?(" + name + ")", name, name + "t"),
                ("repeated", "+(" + name + ")", name * 2, name + "t"),
                ("negated", "a!(x)", "a" + name, "ax"),
                ("suffix-star", "@(" + name + ")*", name, "t" + name),
                ("suffix-char", "@(" + name + ")?", name + "t", name),
                ("suffix-group", "+(" + name + ")?(q)", name, name + "t"),
                ("class", "[a-k]", "a", "z"),
                ("recursive", "**/" + name, "sub/" + name, "sub/." + name),
            ]:
                for value, want in [(ok, True), (bad, False)]:
                    yield pre + q, pre + value, want, [] if want else [kind], kind
    for q, y, b, label in [
        (".", ".", True, "literal"),
        ("..", "..", True, "literal"),
        ("a/b", "a/b", True, "literal"),
        ("a/b", "b", False, "literal"),
        ("./x", "x", True, "relative"),
        ("a/*", "a/.x", False, "hidden-rule"),
        ("*/b", "a/b", True, "path-rule"),
        ("*/b", "a/x/b", False, "path-rule"),
    ]:
        yield q, y, b, [] if b else [label], label


def generate(spec, x):
    return numeric(spec, x) if spec.startswith("^") else paths(spec, x)
