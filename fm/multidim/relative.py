"""Check all transcribed old supports against all reachable extensions in the clipped domain."""

import csv
from collections import Counter, defaultdict
from itertools import product
from math import inf

from evidence import ALL, UP, lower, reject, veto
from grid import OUT, balls, cuts, measured
from solver import audit, bits, early, oracle


def points(u, policies):
    needed = 0
    for i in bits(policies):
        available = u & UP[i]
        for j in bits(available):
            if not any(j != z and UP[z] >> j & 1 for z in bits(available)):
                needed |= 1 << j
    return needed


def rowset(d):
    return sum(1 << j for j in range(4) if d & (15 << (4 * j)))


def run():
    families = defaultdict(set)
    source = Counter()
    for r in list(csv.reader((OUT / "corpus.csv").open()))[1:]:
        source["".join(str(min(4, int(x))) for x in r[2:6])] += 1
    for rec in csv.DictReader((OUT / "relative.csv").open()):
        assert rec["old"] == rec["verified_old"] and rec["new"] == rec["verified_new"]
        base = reject(list(map(int, rec["old"])))
        new = reject(list(map(int, rec["new"])))
        assert not base & ~new
        families[rec["old"]].add(new & ~base)
    assert set(source) == set(families)
    questions = sum(cuts(4, 4), [])
    checks = 0
    with (OUT / "conditional.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "signature",
                "files",
                "worlds",
                "d",
                "q0",
                "q1",
                "minimum_kept",
                "minimum_cost_at_full",
                "cost_at_min_k",
            ]
        )
        for sig, states in sorted(families.items()):
            u = ALL ^ reject(list(map(int, sig)))
            assert states == {reject(h) & u for h in measured()}
            assert all(lower(u, z) for z in states)
            ws = sorted(states)
            ans = [veto(w) for w in ws]
            acts = [(1 << i, [(w >> (4 * i)) & 15 for w in ws]) for i in range(4)]
            choose, verify = oracle(ans, acts, questions, [1] * 4)
            # Derive mandatory bit positions from unit symmetric differences.
            singleton = {i: [] for i in range(16)}
            for ai, x in enumerate(ws):
                for bi, y in enumerate(ws[:ai]):
                    if (x ^ y).bit_count() == 1:
                        singleton[(x ^ y).bit_length() - 1].append(ans[ai] ^ ans[bi])
            for d in [0, 1, 2]:
                reach = balls(4, 4, d, d)
                solver = early(choose, questions, reach)
                groups = {ALL}
                for m in questions:
                    for half in (m, ALL ^ m):
                        g = 0
                        for i in bits(half):
                            g |= reach[i]
                        groups.add(g)
                for hs in groups:
                    essential = points(u, hs)
                    diff = sum(
                        1 << i for i, vs in singleton.items() if any(v & hs for v in vs)
                    )
                    assert essential == diff
                    k = rowset(essential).bit_count()
                    assert choose(hs, k, 0)[0] < inf
                    if k:
                        assert choose(hs, k - 1, 1)[0] == inf
                    checks += 1
                for pre, post in product(range(2), repeat=2):
                    k = next(i for i in range(5) if solver(ALL, i, pre, post)[0] < inf)
                    b, t = solver(ALL, 4, pre, post)
                    low, small = solver(ALL, k, pre, post)
                    assert audit(t, ALL, questions, reach, 4, pre, post, verify) == b
                    assert (
                        audit(small, ALL, questions, reach, k, pre, post, verify) == low
                    )
                    writer.writerow(
                        [sig, source[sig], len(ws), d, pre, post, k, b, low]
                    )
    print("Checked", checks, "support, drift and group cases")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    run()
