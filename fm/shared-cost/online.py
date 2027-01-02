"""Execute each chosen test on the newer release. No outcome table at decision time."""

import argparse
import json
import random
import tempfile
import zipfile
from pathlib import Path
from time import perf_counter_ns

from bench import CASES, Pipeline, acquire
from cases import ids, load_builds, make, obs, paths, prices
from game import ROOT, save


def online(cache, out, rounds=3):
    files = load_builds()
    rng = random.Random(7601)
    with out.open("w") as stream:
        for case in CASES:
            k = case["project"]
            pkg = acquire(cache, case["package"])
            w = acquire(cache, case["backends"][1])
            base = prices(files[k, "base"][0])
            g = make(base)
            old = g.old_plan(1)
            new = g.solve(1, g.safe_prefix())
            with tempfile.TemporaryDirectory(dir=cache) as env:
                env = Path(env) / "backend"
                with zipfile.ZipFile(w) as z:
                    z.extractall(env)
                for rep in range(1, rounds + 1):
                    cells = list(range(4))
                    rng.shuffle(cells)
                    for b in cells:
                        pair = ["old", "safe"]
                        rng.shuffle(pair)
                        for label in pair:
                            rec = execute(
                                cache, pkg, env, case["consumer"], g, b, old, new, label
                            )
                            rec.update(project=k, b=b, round=rep, solver=label)
                            print(
                                json.dumps(rec, sort_keys=True), file=stream, flush=True
                            )
                    print(k, rep, "done", flush=True)


def execute(cache, pkg, env, consumer, g, b, old, new, label):
    with tempfile.TemporaryDirectory(dir=cache) as folder:
        pipe = Pipeline(Path(folder), pkg, env, consumer)
        actions = []

        def ask(j):
            if j >= g.n:
                actions.append(j)
                return b >> (j - g.n) & 1
            for i in range(j + 1):
                if g.cl[1 << j] >> i & 1 and i not in actions:
                    actions.append(i)
                    pipe.observe(i)
            return pipe.observe(j)

        t = perf_counter_ns()
        if label == "old":
            y, _ = old.run(ask)
        else:
            node = new
            while node.action >= 0:
                node = node.children[ask(node.action)]
            y = node.action == -2
        elapsed = (perf_counter_ns() - t + 999) // 1000
        rec = pipe.record()
        rec.update(elapsed=elapsed, actions=ids(actions), accept=int(y))
        return rec


def check(file):
    logs = [json.loads(x) for x in file.read_text().splitlines()]
    files = load_builds()
    assert len(logs) == 72
    totals = []
    for case in CASES:
        k = case["project"]
        g = make(prices(files[k, "base"][0]))
        route, _ = paths(g, 1)
        bits = files[k, "new"][1]
        for b in range(4):
            i = g.rows.index((obs(bits), b))
            for rep in range(1, 4):
                row = {"project": k, "b": b, "round": rep, "accept": int(g.y[i])}
                for label in ("old", "safe"):
                    (z,) = [
                        a
                        for a in logs
                        if a["project"] == k
                        and a["round"] == rep
                        and a["b"] == b
                        and a["solver"] == label
                    ]
                    assert z["actions"] == ids(route(label, i)[0]) and z[
                        "accept"
                    ] == int(g.y[i])
                    assert all(
                        v == "-" or v == bits[j] for j, v in enumerate(z["bits"])
                    )
                    row[label + "_us"] = z["elapsed"]
                    row[label + "_path"] = z["actions"]
                totals.append(row)
    save("paired", totals)
    print("Confirmed", len(logs), "executions")


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    arg = argparse.ArgumentParser()
    arg.add_argument("--cache", type=Path)
    arg.add_argument("--record", action="store_true")
    arg.add_argument("--out", type=Path, default=ROOT / "results" / "online.jsonl")
    args = arg.parse_args()
    if args.cache:
        args.cache.mkdir(parents=True, exist_ok=True)
        if args.out.exists() and not args.record:
            raise ValueError("write to a new --out")
        online(args.cache.resolve(), args.out)
    check(args.out)
