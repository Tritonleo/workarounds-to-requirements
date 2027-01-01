"""Sensitivity: pay once per respondent, who resolves all their open bits."""

import sys
from collections import defaultdict

from oracle import observed
from policy import Problem, follow, simulate
from spec import TESTS
from verify import check_tree, independent, read, write


class Bundle(Problem):
    def _expand(self, state):
        label, edges = super()._expand(state)
        if label or not any(a.startswith("Q:") for a, _ in edges):
            return label, edges
        rows, phase = state
        assert phase == "open" and self.deadline == "now"
        groups = defaultdict(list)
        for i in rows:
            groups[self.rows[i][self.n :]].append(i)
        tests = [e for e in edges if not e[0].startswith("Q:")]
        return None, tests + [
            ("Q:bundle", {bits: (tuple(ids), phase) for bits, ids in groups.items()})
        ]


def replay(p, tree, row):
    return follow(
        p.k,
        tree,
        lambda a: (
            row[p.n :] if a == "Q:bundle" else row[TESTS[p.k].index(a.split(":")[1])]
        ),
    )


def audit_bundles(record):
    if not __debug__:
        raise ValueError("Run without -O")
    raw, answers = read("raw"), read("answers")
    out = []
    for fee in (1, 2, 5):
        for mode in ("mix", "front"):
            for k in TESTS:
                # Two separate downstream projects in attrs #1457.
                separate = k == "1457"
                p = (Problem if separate else Bundle)(k, mode, "now")
                tree = p.solve(4 * fee)
                if separate:
                    check_tree(p, tree, 4 * fee, 16)
                else:
                    costs = []
                    for row in p.rows:
                        y, trace = replay(p, tree, row)
                        assert (y == "accept") == independent(k, row) and y != "unknown"
                        actions = [a for a, v in trace]
                        assert len(actions) == len(set(actions))
                        if mode == "front":
                            assert actions[0] == "Q:bundle"
                        costs.append(
                            4 * (len(actions) + (fee - 1) * actions.count("Q:bundle"))
                        )
                    assert sum(costs) == tree.total and max(costs) == tree.peak
                x = observed(k, raw[k]["early"]["raw"], answers[k])
                y, trace = simulate(k, tree, x) if separate else replay(p, tree, x)
                asks = sum(a.startswith("Q:") for a, v in trace)
                out.append(
                    {
                        "price": fee,
                        "mode": mode,
                        "case": k,
                        "verdict": y,
                        "tests": len(trace) - asks,
                        "messages": asks,
                        "cost": len(trace) + asks * (fee - 1),
                    }
                )
                p.expand.cache_clear()
            data = [e for e in out if e["mode"] == mode and e["price"] == fee]
            print(
                fee,
                mode,
                {s: sum(e[s] for e in data) for s in ["tests", "messages", "cost"]},
            )
    write("bundle", out, record)


if __name__ == "__main__":
    audit_bundles("--record" in sys.argv)
