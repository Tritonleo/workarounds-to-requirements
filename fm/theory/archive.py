"""Retrospective audit using only the published TOML records. Standard library, Python 3.10+."""

import csv
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
d = root / "acceptance/results"


def read(s):
    return json.loads((d / (s + ".json")).read_text())


t, docs, p = map(read, ("tasks", "inputs", "pairs"))


def csvread(s):
    with (d / (s + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def sign(c, x):
    want = docs[x]["want"]
    old, new = p[c].get(x, (want, want))  # archive omits only double passes
    if old == want:
        return "=" if new == want else "-"
    return "+" if new == want else "x" if old == new else "~"


def verdict(c, D, strict=False):
    benefit = False
    for x, (r, _) in D.items():
        v = sign(c, x)
        if r == "T":
            if v not in "+=":
                return "reject"
            benefit |= v == "+"
        elif (r == "P" or strict) and v == "-":
            return "reject"
    return "accept" if benefit else "defer"


def scope(x):
    return docs[x]["source"].rsplit("/", 1)[0]


raw = csvread("cases")
assert len(raw) == len(t) == len(p) == 43
prior = {
    r["case"]: r for r in csvread("primary") if r["arm"] == "A" and int(r["seed"]) == 0
}
out = []
for r in raw:
    c = r["case"]
    z = t[c]
    v = z["visible"]
    h = z["hidden"]
    a = v | h
    assert not v.keys() & h.keys()
    assert set(p[c]) <= set(a)
    assert (
        verdict(c, h) == r["gold"]
        and verdict(c, a) == r["union"]
        and verdict(c, h, True) == r["strict"]
    )
    chosen = prior[c]["chosen"].split()
    assert len(set(chosen)) == 4 and verdict(c, {i: v[i] for i in chosen}) == r["A"]
    B = {x for x, (role, _) in a.items() if role == "P" and sign(c, x) == "-"}
    M = {x for x, (role, _) in a.items() if role == "M" and sign(c, x) == "-"}
    V = B & v.keys()
    F = B & set(chosen)
    categories = {scope(x) for x in B}
    assert all("/" in docs[x]["source"] for x in B)
    out.append(
        dict(
            case=c,
            project=z["project"],
            hidden=r["gold"],
            union=r["union"],
            strict_union=verdict(c, a, True),
            A=r["A"],
            all_P_losses=len(B),
            visible_P_losses=len(V),
            hidden_P_losses=len(B - V),
            A_P_hits=len(F),
            M_losses=len(M),
            source_groups=len(categories),
            visible_groups=len({scope(x) for x in V}),
            groups=" ".join(sorted(categories)),
            known_loss_ids=" ".join(sorted(B)),
        )
    )


def count(p):
    return sum(bool(p(r)) for r in out)


summary = dict(
    tasks=len(out),
    A_accepted_but_hidden_not=count(
        lambda r: r["A"] == "accept" and r["hidden"] != "accept"
    ),
    hidden_vs_union=count(lambda r: r["hidden"] != r["union"]),
    union_vs_strict=count(lambda r: r["union"] != r["strict_union"]),
    with_M_loss=count(lambda r: r["M_losses"]),
    with_P_loss=count(lambda r: r["all_P_losses"]),
    reachable=count(lambda r: r["visible_P_losses"]),
    A_found=count(lambda r: r["A_P_hits"]),
    total_groups=sum(r["source_groups"] for r in out),
    visible_groups=sum(r["visible_groups"] for r in out),
    all_groups_visible=count(lambda r: 0 < r["source_groups"] == r["visible_groups"]),
    affected_at_most_two=count(lambda r: 0 < r["source_groups"] <= 2),
    hashes={
        f: hashlib.sha256((d / f).read_bytes()).hexdigest()
        for f in ["primary.csv", "inputs.json", "cases.csv", "pairs.json", "tasks.json"]
    },
)
dest = Path(__file__).parent
with (dest / "audit.csv").open("w", encoding="utf8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=out[0])
    w.writeheader()
    w.writerows(out)
(dest / "audit.json").write_text(json.dumps(summary, indent=2) + "\n")
print({k: v for k, v in summary.items() if k != "hashes"})
for r in out:
    if r["all_P_losses"]:
        print(*list(r.values())[:13])
