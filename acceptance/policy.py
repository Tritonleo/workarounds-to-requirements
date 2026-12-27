"""Budgeted choices and a common approval rule. No data or hidden tests imported."""
from pathlib import Path
from random import Random
import importlib.util

path = Path(__file__).resolve().parents[1] / 'paired-search' / 'search.py'
spec = importlib.util.spec_from_file_location('previous_search', path)
prev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prev)

ARMS = ('H', 'I', 'C', 'D', 'Q', 'A')
SEEDS = range(32)
BUDGET = 4
SIGNS = {'=', '+', '-', 'x', '~'}


def verdict(roles, trace, strict=False):
    """T must work, P must keep prior successes, M has no veto. Require evidence of benefit."""
    improved = False
    for k, sign in trace.items():
        role = roles[k]
        if role == 'T':
            if sign in ('-', 'x', '~'):
                return 'reject'
            improved |= sign == '+'
        elif (role == 'P' or strict) and sign == '-':
            return 'reject'
    return 'accept' if improved else 'defer'


class Planner:
    def __init__(self, inputs, authors, fixed, anchor):
        self.roles = {k: x['role'] for k, x in inputs.items()}
        self.search = prev.Search(inputs, authors, fixed, anchor)
        assert self.roles[anchor] == 'T'
        assert set(self.roles.values()) == set('TPM')
        assert all(list(self.roles.values()).count(c) >= 4 for c in 'TP')

    def next_role(self, trace):
        # If the reported problem is confirmed, check preservation immediately.
        targets = [v for k,v in trace.items() if self.roles[k] == 'T']
        guards = [v for k,v in trace.items() if self.roles[k] == 'P']
        if not targets:
            return 'T'
        if not guards:
            if len(targets) == 1 and targets[0] != '+':
                return 'T'
            return 'P'
        if len(targets) == 1:
            return 'T'
        # A failed guard comparison is uninformative about retained successes.
        if not set(guards) & {'=', '+'}:
            return 'P'
        # Look for a generalization failure or actual benefit if T is mixed or unproven.
        if '+' not in targets or len(set(targets)) > 1:
            return 'T'
        return 'P'

    def run(self, arm, observe, seed=0, budget=BUDGET):
        assert arm in ARMS and 1 <= budget <= BUDGET
        s = self.search
        if arm in ('H','C','D'):
            return s.run(arm, observe, seed, budget)
        if arm == 'I':
            # The four pre-selected cases already include the report.
            return s.run('F', observe, seed, budget)
        pool = s.ids.copy()
        Random(seed).shuffle(pool)
        trace, seen = {}, 0
        for step in range(budget):
            role = self.next_role(trace) if arm == 'A' else 'TPTP'[step]
            if not step:
                k = s.anchor
            else:
                options = [i for i in pool if self.roles[i] == role]
                gain = {i:(s.pairs[i] & ~seen).bit_count() for i in options}
                top = max(gain.values()) or 1

                def value(i):
                    sim, local, flip = s.relation(i, s.anchor)
                    # Preserve close counterexamples. On T, spend tests on a distinct example.
                    diverse = s.families[i] not in {s.families[j] for j in trace}
                    return (gain[i]/top + 0.6*sim + 0.35*flip
                            + (0.55*diverse if role == 'T' else 0.25*local))

                k = max(options, key=value)
            pool.remove(k)
            seen |= s.pairs[k]
            trace[k] = observe(k)
            if trace[k] not in SIGNS:
                raise ValueError('unknown observation')
        return trace
