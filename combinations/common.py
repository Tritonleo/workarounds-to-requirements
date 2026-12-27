"""Inputs from published specifications and a corpus predating this experiment."""

import json
import re
import sys
from collections import Counter
from functools import lru_cache

from builds import ROOT, git

sys.path.insert(0, str(ROOT.parent / "adaptive"))
from corpus import SUITES, features as features
from markup import normal

sys.path.insert(0, str(ROOT.parent / "paired-search"))
from domains import cmark as cmark

normal = lru_cache(120000)(normal)


def base():
    return json.loads((ROOT.parent / "adaptive/results/examples.json").read_bytes())


TOPICS = {i: start for start, (end, _) in SUITES.items() for i in range(start, end + 1)}
NAMES = {r["section"].lower(): TOPICS[r["example"]] for r in base()}


def provenance(work, reference):
    out = {}

    def add(id_, k, s, y, source):
        if not s.strip() or "\0" in s or s in out:
            return
        if normal(reference(s)) != normal(y):
            assert source in ("archive-spec", "fixture")
            return
        out[s] = dict(id=id_, section=k, text=s, want=y, source=source)

    for r in base():
        add(
            "m" + str(r["example"]),
            TOPICS[r["example"]],
            r["markdown"],
            r["html"],
            "spec",
        )
    for tag in [
        "0.31.2",
        "0.29.0",
        "0.28.3",
        "0.27.1",
        "0.26.1",
        "0.25.2",
        "0.24.1",
        "0.23.0",
        "0.22.0",
        "0.21.0",
        "0.20.0",
        "0.19.0",
        "0.18.3",
    ]:
        data = (
            git(work / "cmark", "show", tag + ":test/spec.txt")
            .decode()
            .splitlines(True)
        )
        fence = (
            "`" * 32 if any(x.startswith("`" * 32 + " example") for x in data) else "."
        )
        start = fence + (" example" if fence != "." else "")
        i = 0
        chapter = None
        while i < len(data):
            line = data[i].rstrip("\n")
            i += 1
            if re.match("^#{1,6} ", line):
                chapter = NAMES.get(line.lstrip("# ").strip().lower())
            if line != start:
                continue
            j = data.index(".\n", i)
            end = data.index(fence + "\n", j + 1)
            if chapter:
                s, y = (
                    "".join(g).replace("→", "\t")
                    for g in (data[i:j], data[j + 1 : end])
                )
                add(tag + "#L" + str(i + 1), chapter, s, y, "archive-spec")
            i = end + 1
    # Additional project-authored checks: witnesses only, never target or pool seeds.
    # Only short ordinary formatting, no option-dependent / raw HTML examples.
    from builds import REPOS

    def fixture(key, x, y):
        if 0 < len(x) <= 140 and not re.search(r"[<\x00]|://|[a-z]+:", x, re.I):
            add(key, None, x, y, "fixture")

    for f in ["coverage", "regressions"]:
        data = git(
            work / "md4c", "show", REPOS["md4c"][2] + ":test/" + f + ".txt"
        ).decode()
        for match in re.finditer(r"(?ms)^`{32} example\n(.*?)^\.\n(.*?)^`{32}$", data):
            s, y = match.groups()
            if "`" * 32 not in s + y and "→" not in s + y:
                fixture(f + "#L" + str(data.count("\n", 0, match.start()) + 2), s, y)
    data = git(
        work / "goldmark", "show", REPOS["goldmark"][2] + ":_test/extra.txt"
    ).decode()
    for m in re.finditer(
        r"(?ms)^//(?:- ){8}-//\n(.*?)^//(?:- ){8}-//\n(.*?)(?=^//(?:= ){23}=//|\Z)",
        data,
    ):
        if "options:" in data[: m.start()].lower():
            break
        x, y = m.groups()
        fixture(
            "extra#L" + str(data.count("\n", 0, m.start()) + 2), x.removesuffix("\n"), y
        )
    extra = json.loads(
        (ROOT.parent / "paired-search/results/corpus.json").read_bytes()
    )["inputs"]
    for key, r in extra.items():
        m = re.fullmatch(r"m(\d+)\..+", key)
        if m:
            add(key, TOPICS[int(m[1])], r["text"], r["want"], "prior")
    return list(out.values())


def symptoms(want, out):
    """Direction of structural difference. Empty for a matching render."""
    a, b = normal(want), normal(out)
    if a == b:
        return []

    def tags(tokens):
        return Counter(k for k, _ in tokens if not k.startswith(("#", "/")))

    x, y = tags(a), tags(b)
    delta = ["-" + k for k in x - y] + ["+" + k for k in y - x]
    if delta:
        return sorted(delta)
    if [k for k, v in a] != [k for k, v in b]:
        return ["order"]
    if any(t != u for t, u in zip(a, b) if not t[0].startswith("#")):
        return ["attributes"]
    return ["text"]
