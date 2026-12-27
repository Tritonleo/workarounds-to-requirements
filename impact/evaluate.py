"""Offline paired evaluation. Recovery records never enter Trial or observe."""

from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from random import Random
import sys
from versions import ROOT, DATA, load
from replay import sign
from policy import SEEDS, CAP
from selectors_four import Trial, METHODS, visible

CHECK = "--check" in sys.argv


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def write(path, content):
    if CHECK:
        if path.read_bytes() != content.encode():
            raise ValueError(f"Archive mismatch: {path.name}")
    else:
        path.write_bytes(content.encode())


def table(name, rows):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    write(DATA / (name + ".csv"), f.getvalue())


def eligible(r, obs, h):
    return r["role"] == "P" and r["want"] == h["witness"][2] and obs == h["w"]


def stage(complete, kept, chosen):
    if not complete:
        return "generation"
    if not kept:
        return "truncation"
    return "hit" if chosen else "selection"


def audit(t, h, obs):
    rows = t["rows"]
    goal = t["anchor"]
    assert h["target"] == [rows[goal]["spec"], rows[goal]["x"], rows[goal]["want"]]
    a, b = h["target"][2], h["witness"][2]
    assert h["w"] == [b, not b, not b, b]
    assert obs[goal] == h["t"] and h["t"][:2] == [not a, a]
    assert all(len(v) == 4 and all(type(x) is bool for x in v) for v in obs.values())
    assert set(rows) == set(obs) == set(t["targets"] + t["ranked"])
    assert len(t["guards"]) == len(set(t["guards"])) == CAP
    assert not set(t["targets"]) & set(t["ranked"])
    assert set(t["guards"]) <= set(t["ranked"])
    assert all(rows[k]["role"] == "P" for k in t["ranked"])
    assert all(rows[k]["role"] == "T" for k in t["targets"])
    for k in t["ranked"]:
        if [rows[k]["spec"], rows[k]["x"]] == h["witness"][:2]:
            assert obs[k] == h["w"] and rows[k]["want"] == b


def classify(t, h, obs):
    rows = t["rows"]
    hits = {i for i, r in rows.items() if eligible(r, obs[i], h)}
    exact = {k for k in hits if [rows[k]["spec"], rows[k]["x"]] == h["witness"][:2]}
    signs = {i: sign(r["want"], *obs[i][:2]) for i, r in rows.items()}
    loss = {i for i in t["ranked"] if signs[i] == "-"}
    assert exact <= hits <= loss
    return signs, hits, exact, loss


def sample(t, seed):
    fixed = list(dict.fromkeys(t["hand"][1:] + t["fixed"][2:]))
    remaining = sorted(set(t["ranked"]) - set(fixed))
    return dict(t, guards=fixed + Random(seed).sample(remaining, CAP - len(fixed)))


def trace(plan, arm, signs, seed):
    seen = []

    def observe(k):
        assert k in plan.rows and k not in seen and len(seen) < 4
        seen.append(k)
        return signs[k]

    returned = plan.run(arm, observe, seed)
    assert list(returned) == seen and len(seen) == 4 and seen[0] == plan.anchor
    assert signs[seen[0]] == "+"
    return seen


def run():
    tasks, observations, live, history, releases, screen = map(
        load, ("tasks", "observations", "live", "external", "releases", "screen")
    )
    assert (
        tasks.keys()
        == observations.keys()
        == history.keys()
        == live.keys()
        == releases.keys()
    )
    assert set(tasks) == {k[:7] for p in screen.values() for k in p["matches"]}
    details, witnesses, trials, tagged, stage_rows, randomized = [], [], [], [], [], []
    totals = defaultdict(Counter)
    for c, t in tasks.items():
        rows = t["rows"]
        h, obs = history[c], observations[c]
        audit(t, h, obs)
        assert h["shas"][3] in screen[h["project"]]["matches"][h["shas"][1]]
        signs, hits, exact, loss = classify(t, h, obs)
        cap = set(t["guards"])
        authored = {i for i in t["ranked"] if any("#L" in v for v in rows[i]["source"])}
        made = {i for i in t["ranked"] if "synthetic" in rows[i]["source"]}
        assert made | authored == set(t["ranked"])
        tags = releases[c]["rows"]
        stable = tags["witness"] == h["w"] and tags[t["anchor"]][:2] == h["t"][:2]
        rec = dict(
            case=c,
            project=t["project"],
            group=h["group"],
            full=len(t["ranked"]),
            synthetic=len(made),
            authored=len(authored),
            two_version=len(loss),
            confirmed=len(hits),
            synthetic_hit=len(hits & made),
            written_hit=len(hits & authored),
            exact=len(exact),
            kept=len(cap & hits),
            kept_exact=len(cap & exact),
            kept_two=len(cap & loss),
            goal_retained=int(h["t"][-1] == h["target"][2]),
            stable=int(stable),
        )
        details.append(rec)
        tagged.append(
            dict(
                case=c,
                versions=dump([v for k, v in releases[c]["revisions"]]),
                target=dump(tags[t["anchor"]]),
                witness=dump(tags["witness"]),
                eligible=int(stable),
            )
        )
        for k in sorted(loss):
            witnesses.append(
                dict(
                    case=c,
                    probe=k,
                    want=rows[k]["want"],
                    observed=dump(obs[k]),
                    exact=int(k in exact),
                    confirmed=int(k in hits),
                    kept=int(k in cap),
                    source=dump(rows[k]["source"]),
                    op=rows[k]["op"],
                    priority=t["ranked"].index(k) + 1,
                )
            )
        for pool in ("cap", "full", "release"):
            if pool == "release" and not stable:
                continue
            active = tags if pool == "release" else obs
            observed, confirmed, literal, old_loss = classify(t, h, active)
            inputs = visible(t, full=(pool == "full"))
            plan = Trial(inputs)
            accessible = confirmed & plan.rows.keys()
            for seed in SEEDS:
                for arm in METHODS:
                    keys = trace(plan, arm, observed, seed)
                    if pool == "cap" and arm == "LG" and seed == 0:
                        assert live[c] == [[i, *obs[i][:2]] for i in keys]

                    def first(among):
                        return next((n for n, k in enumerate(keys, 1) if k in among), 0)

                    at = first(confirmed)
                    why = stage(confirmed, accessible, at)
                    trials.append(
                        dict(
                            case=c,
                            pool=pool,
                            arm=arm,
                            seed=seed,
                            chosen=dump(keys),
                            signs="".join(observed[k] for k in keys),
                            roles="".join(rows[k]["role"] for k in keys),
                            two=first(old_loss),
                            confirmed=at,
                            exact=first(literal),
                            result=why,
                        )
                    )
                    if not seed:
                        if pool == "cap":
                            rec[arm] = at
                        stage_rows.append(
                            dict(
                                case=c,
                                arm=arm,
                                pool=pool,
                                reason=why,
                                available=len(accessible),
                                example=min(accessible or confirmed, default=""),
                                chosen_witness=keys[at - 1] if at else "",
                                step=at,
                            )
                        )
                    for group in ["all", "same"] if h["group"] == "same" else ["all"]:
                        for b in range(1, 5):
                            q = totals[group, pool, arm, seed, b]
                            q["cases"] += 1
                            q["generated"] += bool(confirmed)
                            q["reachable"] += bool(accessible)
                            q["joint"] += bool(at and at <= b)
                            q["literal"] += bool(literal.intersection(keys[:b]))
                            q["two"] += bool(old_loss.intersection(keys[:b]))
                            q["target"] += observed[keys[0]] == "+"
        # Post hoc cap sensitivity: fixed hand inputs and seed-zero selectors.
        for seed in SEEDS:
            plan = Trial(visible(sample(t, seed)))
            outcome = dict(
                case=c, sample=seed, reachable=int(bool(hits & plan.rows.keys()))
            )
            for arm in METHODS:
                picks = trace(plan, arm, signs, 0)
                outcome[arm] = int(bool(hits.intersection(picks)))
            randomized.append(outcome)
    table("cases", details)
    table("release_check", tagged)
    table("witnesses", witnesses)
    table("stages", stage_rows)
    table("trials", trials)
    table("primary", [r for r in trials if r["pool"] == "cap" and not r["seed"]])
    table("resample", randomized)
    summary = [
        dict(group=g, pool=p, arm=a, seed=s, budget=b, **v)
        for (g, p, a, s, b), v in totals.items()
    ]
    table("summary", summary)
    stability = []
    for group in ("all", "same"):
        for pool in ("cap", "full", "release"):
            for arm in METHODS:
                line = [totals[group, pool, arm, s, 4] for s in SEEDS]
                scores = [v["joint"] for v in line]
                stability.append(
                    dict(
                        group=group,
                        pool=pool,
                        arm=arm,
                        **line[0],
                        minimum=min(scores),
                        maximum=max(scores),
                        seed0_repeated=scores.count(scores[0]),
                    )
                )
    table("stability", stability)
    index(tasks, history, details)
    print(
        "Impact:",
        len(details),
        "changes,",
        len(trials),
        "traces,",
        len(witnesses),
        "two-version losses",
    )
    for pool in ("cap", "full", "release"):
        print(pool, [(a, totals["all", pool, a, 0, 4]["joint"]) for a in METHODS])


def index(tasks, history, details):
    def ref(app, sha):
        return "https://github.com/" + app + "/commit/" + sha

    def cite(v):
        if not v:
            return "重建"
        from goals import PROJECTS

        link = f"https://github.com/{PROJECTS[v['project']]}/blob/{v['sha']}/{v['path']}#L{v['line']}"
        return f"[{v['project']} L{v['line']}]({link})"

    lines = [
        "# 九项改动的外部证据",
        "",
        "[报告](README.md) · [锁定的四版本记录](results/external.json) · [逐条观察](results/observations.json) · [版本标签](results/release_check.csv)",
        "",
        "四列依次为改动的第一父版本、改动提交、后续恢复前的第一父版本及恢复提交。1 表示库返回真，0 表示返回假。目标在前两列由错变对。回归见证在四列依次为对、错、错、对。上游案例中的预期有时存在版本差异，见主报告。",
        "",
    ]
    labels = {
        "same": "同项目有两份测试",
        "cross": "跨项目参考",
        "disputed": "存在预期冲突",
        "reconstructed": "首例重建",
    }
    for r in details:
        c = r["case"]
        t, h = tasks[c], history[c]
        lines += [
            f"## {t['project']} {c} · {t['goal']}",
            "",
            f"{labels[r['group']]}。从引入到恢复相隔 {h['steps']} 次第一父链提交。目标来源 {cite(h['goal_source'])}，回归来源 {cite(h['source'])}。",
            "",
            "| 输入 | 期望 | "
            + " | ".join(f"[{s[:7]}]({ref(h['repo'], s)})" for s in h["shas"])
            + " |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for k, q, label in [("target", "t", "目标"), ("witness", "w", "回归")]:
            spec, x, want = h[k]
            request = (spec + " :: " + x).replace("|", r"\|")
            lines.append(
                f"| {label} `{request}` | {int(want)} | "
                + " | ".join(str(int(v)) for v in h[q])
                + " |"
            )
        lines += [
            "",
            f"保护池共 {r['full']} 条。其中 {r['confirmed']} 条符合四版本条件，截断后保留 {r['kept']} 条。"
            + (f"LG 第 {r['LG']} 步命中。" if r["LG"] else "LG 未命中。"),
            "",
        ]
    write(ROOT / "cases.md", "\n".join(lines))


if __name__ == "__main__":
    if CHECK:
        for line in (ROOT / "evidence.sha256").read_text().splitlines():
            digest, name = line.split(maxsplit=1)
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
                raise ValueError(name + " changed")
    run()
