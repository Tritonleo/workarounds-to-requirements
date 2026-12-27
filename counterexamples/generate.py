"""Black-box test generation from a finite domain and edit relations, without application access."""
from itertools import permutations, product, combinations
from random import Random

TOPICS = ('MDE', 'AI4SE', 'SE4AI', 'Empirical SE', 'Software Testing')
DOMAINS = ('REG', 'TA')
SEEDS = 32
BUDGET = 4
# Each case is (starting tuple, action). A correction changes one topic or Q2 plus the sum.
FIXED = {
    'REG': [((0,), 'flag'), ((0, 1, 2), 'edit'), ((4,), 'edit'), ((0, 3, 4), 'flag')],
    'TA': [((30, 20, 30, 80), 'edit'), ((40, 25, 35, 105), 'flag'),
           ((-5, 0, 0, -5), 'edit'), (('', '', '', ''), 'flag')]
}


def after(domain, case):
    v, op = case
    if op == 'flag':
        return v, 1
    if domain == 'REG':
        i = int(len(v) == 3)
        new = next(k for k in range(len(TOPICS)) if k not in v)
        return v[:i] + (new,) + v[i+1:], 0
    a, b, c, total = v
    delta = -1 if total == 105 or b == 26 else 1
    return (a, b + delta, c, total + delta), 0


def space(domain):
    if domain == 'REG':
        for n in (1, 3):
            yield from product(permutations(range(len(TOPICS)), n), ('flag', 'edit'))
        return
    yield ('', '', '', ''), 'flag'
    for i, val in product(range(3), (-10, -5, -1)):
        for op in ('flag', 'edit'):
            yield tuple(val if j in (i, 3) else 0 for j in range(4)), op
    for a, b, c, bonus in product((0, 30, 39, 40), (0, 20, 25, 26), (0, 30, 35, 36), (0, 1, 4, 5)):
        t = a+b+c+bonus
        if t <= 105:
            for op in ('flag', 'edit'):
                yield (a, b, c, t), op


def coverage(domain, case):
    v, op = case
    changed, _ = after(domain, case)
    edges = {('op', op)}
    if domain == 'REG':
        size = sum(len(TOPICS[i]) for i in v) + 3*(len(v)-1)
        edges.update({('arity', len(v)), ('arity-op', len(v), op),
                      ('order', tuple(sorted(v)) == v), ('length', size//10)})
        for i, val in enumerate(v):
            edges.add(('at', i, val))
        edges.update(('pair', x, y) for x, y in combinations(v, 2))
        if op == 'edit':
            i = int(len(v) == 3)
            edges.add(('replace', v[i], changed[i]))
    elif v[0] == '':
        # All four slots are absent at once.
        edges.update(('empty', i) for i in range(4))
        edges.add(('empty-edit', op))
    else:
        for i, x in enumerate(v):
            sign = 'negative' if x < 0 else 'positive' if x else 'zero'
            edges.add(('sign', i, sign))
        t, extra = v[3], v[3]-sum(v[:3])
        band = 'minus' if t < 0 else 'overflow' if t > 100 else 'regular'
        edges.update({('band', band), ('band-op', band, op), ('bonus', extra > 0)})
        if extra == 5:
            edges.add(('max-bonus',))
        if t in (-10, 0, 100, 101, 105):
            edges.add(('boundary', t))
        if op == 'edit':
            edges.add(('direction', changed[1] > v[1]))
    return edges


def greedy(domain, pool):
    options = {case: coverage(domain, case) for case in pool}
    chosen, covered = [], set()
    for _ in range(BUDGET):
        best = max(options, key=lambda c: len(options[c] - covered))
        covered.update(options.pop(best))
        chosen.append(best)
    return chosen


def suites(domain):
    pool = list(space(domain))
    assert len(set(pool)) == len(pool) and set(FIXED[domain]).issubset(pool)
    result = {'F': FIXED[domain], 'G': greedy(domain, pool)}
    for seed in range(SEEDS):
        result[f'R{seed}'] = Random(seed).sample(pool, BUDGET)
    return result
