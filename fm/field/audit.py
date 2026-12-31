"""Offline reconstruction. Prices are elapsed seconds, never billing rates."""

import csv
import json
import re
from collections import defaultdict
from datetime import datetime as dt
from pathlib import Path
from statistics import median

from bench import SETS
from harvest import DATA, PROJECTS, write
from price import joint, shape


def read(name):
    with (DATA / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def seconds(row):
    t = (dt.fromisoformat(row["end"]) - dt.fromisoformat(row["start"])).total_seconds()
    assert t >= 0
    return int(t)


def pct(x, y):
    return round(100 * x / y, 2)


def ci(out):
    rows = read("jobs")
    runs = read("runs")
    assert len({x["job"] for x in rows}) == len(rows)
    assert set(x["run"] for x in rows) == set(x["run"] for x in runs)
    assert all(x["result"] in ["success", "skipped"] for x in rows)
    duration = {}
    ids = {}
    groups = defaultdict(dict)
    for x in rows:
        if x["result"] == "success":
            rid = int(x["run"])
            assert x["label"] not in groups[rid]
            groups[rid][x["label"]] = seconds(x)
            ids[x["job"]] = (rid, x["label"])
            duration[x["job"]] = seconds(x)
    detail = []
    summaries = []
    for c in PROJECTS:
        n, r, prev = c["pr"], c["run"], c["previous"]
        ok = [x for x in rows if int(x["run"]) == r and x["result"] == "success"]
        for j in rows:
            if int(j["run"]) in prev and j["result"] == "success":
                assert j["end"] < c["opened"]
        elapsed = (
            dt.fromisoformat(max(x["end"] for x in ok))
            - dt.fromisoformat(min(x["start"] for x in ok))
        ).total_seconds()
        labels = set(groups[r])
        matches = (
            labels.intersection(*(set(groups[p]) for p in prev)) if prev else set()
        )
        pred = {s: median(groups[p][s] for p in prev) for s in matches}
        actual = sum(groups[r][s] for s in matches)
        wape = (
            pct(sum(abs(pred[s] - groups[r][s]) for s in matches), actual)
            if matches
            else ""
        )
        for s in sorted(labels):
            detail.append([n, s, groups[r][s], pred.get(s, "")])
        summaries.append(
            [
                n,
                r,
                len(ok),
                sum(groups[r].values()),
                int(elapsed),
                len(matches),
                actual,
                sum(pred.values()) if matches else "",
                wape,
            ]
        )
    write(
        out / "ci.csv",
        "pr target completed runner_s span_s same_names same_s predicted_same_s wape_pct",
        summaries,
    )
    write(out / "jobs-heldout.csv", "pr label actual_s median_prior_s", detail)
    # Concrete sharing test at the job boundary. A full Linux job runs two test
    # steps in order on the same build. Evaluate the three named steps only.
    by = defaultdict(dict)
    for s in read("steps"):
        r, name = ids[s["job"]]
        assert int(s["run"]) == r
        by[r, name][s["step"]] = seconds(s)
    pc = next(c for c in PROJECTS if c["pr"] == 72320)
    r, prev = pc["run"], pc["previous"]
    compare = []
    for name in sorted(groups[r]):
        if not re.fullmatch("ubuntu-24.04(-arm)? py3[0-9]{2}", name):
            continue

        def parts(k):
            d = by[k, name]
            return (
                d["Build pandas"],
                d["Test (not single_cpu)"],
                d["Test (single_cpu)"],
            )

        obs = parts(r)
        if not all(name in groups[x] for x in prev):
            continue
        estimates = list(map(median, zip(*(parts(x) for x in prev))))
        carry = median(sum(parts(x)) for x in prev)
        compare.append(
            [
                name,
                *obs,
                sum(obs),
                *estimates,
                sum(estimates),
                sum(estimates) + estimates[0],
                carry,
            ]
        )
    write(
        out / "build.csv",
        "job build non_single single actual prior_build prior_non_single prior_single union flat carry",
        compare,
    )
    print("Workflow summaries", summaries)
    for idx in [8, 9, 10]:
        print(
            "pandas",
            len(compare),
            ["union", "flat", "carry"][idx - 8],
            pct(
                sum(abs(row[idx] - row[4]) for row in compare),
                sum(row[4] for row in compare),
            ),
        )
    # Astropy directly depends on the one matrix loader in the reusable workflow.
    # Include this once per batch. Treat this as an accounting sensitivity bound.
    r = 33752266864
    setup = groups[r]["tests / Load tox environments"]
    children = [v for k, v in groups[r].items() if k.startswith("tests / Python")]
    print(
        "Astropy loader, tests, total, repeated loader (s)",
        setup,
        len(children),
        setup + sum(children),
        setup * len(children) + sum(children),
    )


def version(s):
    return tuple((list(map(int, s.split("."))) + [0] * 3)[:3])


def allows(pol, py, v):
    assert re.fullmatch(">=3[.]1[12]", pol["requires"])
    if py < int(pol["requires"].split(".")[1]):
        return False
    # Exactly the observed requirement grammar. Cross-checked with packaging via check_spec.py.
    active = []
    for x in pol["numpy"]:
        m = re.fullmatch(
            r"numpy>=(\d+\.\d+(?:\.\d+)?)(?:; python_version (<|>=) '3\.14')?", x
        )
        assert m, x
        if not m[2] or ((py < 14) == (m[2] == "<")):
            active.append(m[1])
    assert len(active) == 1
    return version(v) >= version(active[0])


def drift(out):
    policies = json.loads((DATA / "policies.json").read_text())
    src = read("wheels")
    matrix = []
    totals = []
    for c in PROJECTS:
        n = c["pr"]
        pol = policies[str(n)]
        old, new = pol["base"], pol["head"]
        assert new == pol["merge"]
        assert old["numpy"] == new["numpy"]
        assert old["classifiers"] == list(range(11, 16 if n == 72320 else 15))
        assert new["classifiers"] == list(
            range(11 if n == 68435 else 12, 16 if n in [68435, 72320] else 15)
        )
        a = []
        for w in src:
            if w["uploaded"][:10] >= c["opened"][:10]:
                continue
            py, v = int(w["minor"]), w["numpy"]

            def support(p):
                return allows(p, py, v) and py in p["classifiers"]

            before, after = support(old), support(new)
            # Scope from the public proposal: the Astropy issue floated BOTH
            # removals. No accepted answer at opening time is assumed.
            proposed = (
                (before and py >= 12 and (n != 20223 or version(v) >= version("2.1")))
                if n != 68435
                else (before or (py == 15 and allows(old, py, v)))
            )
            # One step in the direction 'retain NumPy 2.0', keeping the agreed
            # interpreter floor. Only the disputed coordinate is expanded.
            envelope = proposed or (n == 20223 and before and py >= 12)
            flags = [
                before,
                proposed,
                after,
                envelope,
                after and not proposed,
                envelope and not after,
                before and not after,
                after and not before,
                allows(old, py, v) != allows(new, py, v),
            ]
            a.append(list(map(int, flags)))
            matrix.append([n, py, v, *a[-1]])
        totals.append([n, len(a), *map(sum, zip(*a))])
    fields = "old proposal final envelope missed_by_proposal envelope_extra removed added gate_changed"
    write(out / "matrix.csv", "pr minor numpy " + fields, matrix)
    write(out / "scope.csv", "pr available " + fields, totals)
    print("Projections", totals)
    wedge = read("wedge")
    assert len(wedge) == 6 and all(
        x["failures"] == x["errors"] == x["skipped"] == "0" for x in wedge
    )
    assert len({x["digest"] for x in wedge}) == 1
    assert {x["numpy"] for x in wedge} == {"2.0.0", "2.0.2", "2.1.0"}
    assert all(x["tests"] == "503" for x in wedge)


def local(out):
    data = read("local")
    assert len(data) == 126
    output = []
    for c in PROJECTS[:3]:
        n = c["pr"]
        sub = [x for x in data if int(x["pr"]) == n]

        def med(rev, g):
            a = [x for x in sub if x["revision"] == rev and x["group"] == g]
            assert sorted(x["block"] for x in a) == ["1", "2", "3"]
            assert len({x["ids_status_digest"] for x in a}) == 1
            return median(float(x["seconds"]) for x in a)

        old = {g: med("base", g) for g in SETS}
        new = {g: med("head", g) for g in SETS}
        for g in SETS:
            assert len({x["ids_status_digest"] for x in sub if x["group"] == g}) == 1
        pairs = [g for g in SETS if len(g) == 2]
        residuals = [sum(old[k] for k in g) - old[g] for g in pairs]
        setup = max(0, min(median(residuals), min(old[k] for k in "ABC")))
        errors = []
        for g in pairs + ["ABC"]:
            flat = sum(old[k] for k in g)
            union = flat - (len(g) - 1) * setup
            carry = old[g]
            absolute = [abs(y - new[g]) for y in [union, flat, carry]]
            errors.append([*absolute, new[g]])
            output.append(
                [
                    n,
                    g,
                    *[
                        round(s, 6)
                        for s in [setup, flat, union, carry, new[g], *absolute]
                    ],
                ]
            )
        actual = sum(new[k] for k in "ABC")
        print(
            n,
            "setup",
            round(setup, 3),
            "residuals",
            [round(x, 3) for x in residuals],
            "single sum, ABC, saved",
            round(actual, 3),
            round(new["ABC"], 3),
            pct(actual - new["ABC"], actual),
            "WAPE union/flat/carry",
            *[
                pct(sum(x[i] for x in errors), sum(x[3] for x in errors))
                for i in range(3)
            ],
        )
    write(
        out / "local-heldout.csv",
        "pr group setup flat union carry observed union_abs flat_abs carry_abs",
        output,
    )


def run(out):
    out.mkdir(exist_ok=True)
    ci(out)
    drift(out)
    local(out)
    shape(read("local"), out)
    together = read("joint")
    assert {x["ids_status_digest"] for x in together if x["group"] == "ABC"} == {
        x["digest"] for x in read("wedge")
    }
    joint(together, out)


if __name__ == "__main__":
    run(Path("results"))
