"""Explanatory checks after four-probe selection. No pass, witness or oracle is re-admitted."""

import json
import re
from pathlib import Path
import sys
import subprocess as sp
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import check_output as sandbox_output

from core import APPS, read, save, git, normal, cmark
from sample import evidence, fixtures, classify, sample
from evaluate_rules import paths, last, grade, put, rank_history
from scan_rules import render
from oracle import MD
from records import specmd


def newly_asserted(out, work, e, ref):
    a = e["project"]
    if a == "markdown":
        return {
            v["text"]: v["path"] + "#L" + str(v["line"])
            for v in read(out / "inline/add.json")["official"]
            if v["f"] == e["f"]
        }
    if a not in ("mistune", "markdown-it"):
        return {}
    file = (
        "tests/fixtures/fix-commonmark.txt"
        if a == "mistune"
        else "test/fixtures/commonmark/good.txt"
    )

    def examples(s):
        text = git(work / a, "show", s + ":" + file).decode()
        if a == "mistune":
            return {x["markdown"]: x["html"] for x in specmd(text)}
        return dict(
            re.findall(r"^src line: \d+\n+\.\n(.*?)^\.\n(.*?)^\.$", text, re.M | re.S)
        )

    old = examples(e["f0"])
    return {
        x: file
        for x, v in examples(e["f"]).items()
        if x not in old and normal(v) == normal(ref(x))
    }


def capture(out, work, raw, e, past):
    ref = cmark(work)
    novel = newly_asserted(out, work, e, ref)
    documents = sorted(set([x for x, _, _ in evidence(past)]) | set(novel))

    def run(s):
        return render(work, e["project"], s, e["runtime"], documents)

    rows = dict(
        zip(
            documents,
            zip(
                *(
                    run(s)
                    for s in [past["sha"]] + [e[k] for k in ("o", "b", "f0", "f")]
                ),
                strict=True,
            ),
            strict=True,
        )
    )
    docs = sorted(set(documents) | set(raw["data"]))
    gold = (
        sandbox_output(
            [work / "bin" / "md4c" / MD], input=("\0".join(docs) + "\0").encode(),
            readable=[work / "bin" / "md4c" / MD], timeout=30
        )
        .decode()
        .split("\0")
    )
    assert gold.pop() == ""
    return dict(
        data=rows,
        ref={x: ref(x) for x in documents},
        novel=novel,
        md=dict(zip(docs, gold, strict=True)),
    )


def audit(out, mode, work, apps):
    checks = []
    additions = []
    f = fixtures(out)
    dest = out / "audit"
    dest.mkdir(exist_ok=True)
    for key, e, past in sample(out, apps):
        if not past:
            continue
        t, r = paths(out, key)
        group, weights = classify(read(t), past)
        if group == "missing":
            continue
        raw = read(r)
        path = dest / (key + ".json")
        if mode == "collect":
            save(path, capture(out, work, raw, e, past))
            print(key, flush=True)
            continue
        v = read(path)
        assert (
            set(v["ref"])
            == set(v["data"])
            == set(v["novel"]) | {x for x, _, _ in evidence(past)}
        )
        assert set(v["md"]) == set(raw["data"]) | set(v["data"])
        ref = v["ref"] | raw["ref"]
        assert all(v["ref"][x] == ref[x] for x in v["ref"])
        target, w = f[e["t"]], f[e["w"]]
        task = last.build(
            target["text"], target["section"], evidence(past), raw["ref"].__getitem__
        )
        hist = set(task["history"])
        review = dict(data={x: ys[1:] for x, ys in v["data"].items()}, ref=ref)
        review["data"][w["text"]] = raw["data"][w["text"]]
        for x in hist & raw["data"].keys():
            assert review["data"][x] == raw["data"][x]

        def score(x):
            return grade(review, w, x, x not in task["targets"])

        flags = {x: score(x) for x in hist}
        valid = {x for x, y in flags.items() if y["same"]}
        candidates = {x for x in raw["data"] if x != w["text"] or x in raw["ref"]}
        ok = {
            x for x in candidates if grade(raw, w, x, x not in task["targets"])["same"]
        }

        def agrees(x):
            return normal(v["md"][x]) == normal(ref[x])

        parent = next(
            (y["text"] for y in f if y["id"] == re.split("[.-]", w["id"])[0]), None
        )
        row = dict(
            chain=key,
            available=len(evidence(past)),
            eligible=len(hist),
            source_ok=sum(
                v["data"][x][0] is not None
                and normal(v["data"][x][0]) == normal(ref[x])
                for x in hist
            ),
            before_ok=sum(y["match"][0] == "1" for y in flags.values()),
            loss=sum(y["two"] for y in flags.values()),
            valid=len(valid),
            novel=len(v["novel"]),
            returned=sum(score(x)["match"] == "1001" for x in v["novel"]),
            confirmed=sum(score(x)["same"] and agrees(x) for x in v["novel"]),
            witness_asserted=int(w["text"] in v["novel"]),
            valid_union=len(ok),
            dual=sum(agrees(x) for x in ok),
            parent_in_history=int(parent in hist),
        )
        for n, wg in enumerate(({}, weights)):
            ranks = rank_history(task, wg)
            row[f"parent_rank{n}"] = next(
                (ranking.index(parent) + 1 for ranking in ranks if parent in ranking),
                "",
            )
            row[f"best_rank{n}"] = min(
                [
                    ranking.index(x) + 1
                    for ranking in ranks
                    for x in valid & set(ranking)
                ],
                default="",
            )
            selected = set(ranks[0][:12] + ranks[1][:12])
            row[f"top{n}"] = len(valid & selected)
            if n == 0:
                orig = selected
            else:
                row["changed"] = len(selected - orig)
        checks.append(row)
        for x, file in v["novel"].items():
            additions.append(
                dict(
                    chain=key,
                    path=file,
                    text=json.dumps(x, ensure_ascii=False),
                    **score(x),
                    dual=int(agrees(x)),
                    witness=int(x == w["text"]),
                )
            )
    if mode != "collect":
        put(out, "audit", checks, mode == "check")
        put(out, "upstream", additions, mode == "check")


if __name__ == "__main__":
    audit(
        Path(sys.argv[2]),
        sys.argv[1],
        Path(sys.argv[3]).resolve() if sys.argv[1] == "collect" else None,
        sys.argv[4:] or APPS,
    )
