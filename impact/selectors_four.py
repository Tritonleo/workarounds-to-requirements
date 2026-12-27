"""One pool and one callback interface for all arms."""

import sys
from policy import NEW, ARMS, choose
from versions import ROOT

sys.path.insert(0, str(ROOT.parent / "preserve"))
from selectors_new import Comparison, features, previous

METHODS = (*ARMS, "C+")


def visible(t, full=False):
    guards = t["ranked"] if full else t["guards"]
    return dict(
        targets=t["targets"],
        hand=t["hand"],
        fixed=t["fixed"],
        anchor=t["anchor"],
        B=guards,
        rows={k: t["rows"][k] for k in sorted(guards + t["targets"])},
    )


class Trial:
    def __init__(self, inputs):
        self.rows = inputs["rows"]
        self.anchor = inputs["anchor"]
        self.old = Comparison(inputs, "B")
        assert set(self.old.subset) == set(self.rows)
        # Additional static control: also expose the semantic annotations to pairwise coverage.
        enhanced = {}
        for k, r in self.rows.items():
            f = features(k, r)
            f["fields"].update(
                rules=tuple(r["rules"]),
                failure=tuple(r["failed"]),
                op=r["op"],
                same=r["spec"] == self.rows[self.anchor]["spec"],
            )
            enhanced[k] = f
        self.extra = previous.prev.Search(
            enhanced, inputs["hand"], inputs["fixed"], self.anchor
        )

    def run(self, arm, observe, seed=0, budget=4):
        if arm in NEW:
            return choose(self.rows, self.anchor, observe, seed, budget, arm)
        if arm == "C+":
            return self.extra.run("C", observe, seed, budget)
        if arm == "C":
            return self.old.run("C", observe, seed, budget)
        return self.old.select(arm, observe, seed, budget)
