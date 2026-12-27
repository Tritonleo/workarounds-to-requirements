"""A constrained paired search. The only access to executions is the callback after selection."""
from itertools import combinations
from random import Random

ARMS = ('H','F','I','R','C','C0','S','D')
BUDGET, SEEDS = 4, 32


class Search:
    def __init__(self, inputs, authors, fixed, anchor):
        self.ids = list(inputs)
        self.anchor = anchor
        self.fixed = dict(H=authors, F=fixed, I=list(dict.fromkeys([anchor]+fixed))[:BUDGET])
        for ids in self.fixed.values():
            if len(set(ids)) != BUDGET or not set(ids) <= inputs.keys():
                raise ValueError('missing baseline')
        self.tokens = {k: frozenset(v['fields'].items()) for k,v in inputs.items()}
        # Exact bitsets for the frozen pair sets: bit_count gives the same cardinality.
        columns = {}
        self.pairs = {}
        for k,v in self.tokens.items():
            self.pairs[k] = sum(1 << columns.setdefault(pair,len(columns))
                                for pair in combinations(sorted(v),2))
        self.gains = {}
        self.families = {k:v['family'] for k,v in inputs.items()}
        self.expected = {k:v['contract'] for k,v in inputs.items()}
        self.cache = {}

    def relation(self, k, pivot):
        if (k,pivot) not in self.cache:
            a,b = self.tokens[k],self.tokens[pivot]
            sim = len(a & b) / len(a | b)
            local = self.families[k] == self.families[pivot]
            flip = self.expected[k] != self.expected[pivot]
            self.cache[k,pivot] = (sim,local,flip)
        return self.cache[k,pivot]

    def run(self, arm, observe, seed=0, budget=BUDGET):
        """One item costs a pair of executions. Outcomes are +, -, =, x, ~."""
        assert arm in ARMS and 1 <= budget <= BUDGET
        remaining = self.ids.copy()
        Random(seed).shuffle(remaining)
        trace, covered = {}, 0
        for step in range(budget):
            if arm in self.fixed:
                choice = self.fixed[arm][step]
            elif not step and arm in ('C','S','D'):
                choice = self.anchor
            elif arm == 'R':
                choice = remaining[0]
            else:
                if covered not in self.gains:
                    gains = {i: (v & ~covered).bit_count() for i,v in self.pairs.items()}
                    self.gains[covered] = gains, max(gains.values()) or 1
                gains, top = self.gains[covered]

                def value(k):
                    g = gains[k] / top
                    if arm in ('C','C0'):
                        return g
                    # Static goal: test near the reported input, vary the expected outcome.
                    sim, local, flip = self.relation(k, self.anchor)
                    base = g + 0.38*sim + 0.18*local + 0.12*flip
                    if arm == 'S':
                        return base
                    # For an observed repair or regression, generate contrastive neighbors.
                    # Unchanged failures carry no evidence about the direction of the patch.
                    changes = [i for i,s in trace.items() if s in ('+','-','~')]
                    if not changes or ('+' in trace.values() and '-' in trace.values()):
                        return base
                    def boundary(i):
                        similar, family, opposite = self.relation(k,i)
                        weight = 0.5 if trace[i]=='~' else 1.0
                        return weight * (0.6*similar + 0.8*family + 0.8*opposite)
                    return base + max(map(boundary, changes))

                choice = max(remaining, key=value)
            remaining.remove(choice)
            covered |= self.pairs[choice]
            outcome = observe(choice)
            if outcome not in ('+','-','=','x','~'):
                raise ValueError('invalid outcome')
            trace[choice] = outcome
        return trace
