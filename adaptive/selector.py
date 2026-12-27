"""Budgeted choices from legal rows only. No project names or outcome matrix in the policy."""
from itertools import combinations
from random import Random

BUDGET = 4
ARMS = ('H', 'F', 'R', 'U', 'C', 'U+A', 'P', 'A')
SEEDS = 32


def atoms(row, strength):
    """A (field,value) can occur at most once per row. Invalid pairs earn no gain."""
    single = sorted(row.items())
    return frozenset(combinations(single, strength))


class Pool:
    def __init__(self, features, human, hand):
        self.ids = list(features)
        self.fixed = {'H': tuple(human), 'F': tuple(hand)}
        for v in self.fixed.values():
            if len(set(v)) != len(v) or len(v) < BUDGET or not set(v) <= features.keys():
                raise ValueError('invalid reference suite')
        self.atoms = {s: {k: atoms(v, s) for k, v in features.items()} for s in (1, 2)}
        self.similarity = {}
        for i, a in self.atoms[1].items():
            for j, b in self.atoms[1].items():
                self.similarity[i, j] = len(a & b) / len(a | b)

    def run(self, arm, observe, seed=0, budget=BUDGET):
        """observe(id) is called exactly once per step, after committing the choice."""
        if arm not in ARMS or not 1 <= budget <= len(self.ids):
            raise ValueError((arm, budget))
        order = self.ids.copy()
        Random(seed).shuffle(order)
        space = self.atoms[1 if arm in ('U', 'U+A') else 2]
        covered, history = set(), {}
        for step in range(budget):
            if arm in self.fixed:
                k = self.fixed[arm][step]
            elif arm == 'R':
                k = order[0]
            else:
                gain = {i: len(space[i] - covered) for i in order}
                scale = max(gain.values()) or 1

                def score(i):
                    base = gain[i] / scale
                    if not history or arm in ('C', 'U'):
                        return base
                    # Approach a nonconforming neighborhood, move away from a passing one.
                    affinity = sum((2 * (0 if arm == 'P' else v) - 1) * self.similarity[i, j]
                                   for j, v in history.items())
                    return base + 0.6 * affinity / len(history)

                k = max(order, key=score)
            order.remove(k)
            covered.update(space[k])
            response = observe(k)
            if not 0 <= response <= 1:
                raise ValueError('invalid feedback')
            history[k] = response
        return history
