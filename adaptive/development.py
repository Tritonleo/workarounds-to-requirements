"""Apply the frozen policy to legal input/action tuples from the development forms."""
import json
from pathlib import Path
import sys

from selector import ARMS, Pool, SEEDS

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent/'counterexamples'
sys.path.insert(0, str(OLD))
from generate import after, FIXED, greedy, space, TOPICS


def level(v, cap):
    if v == '':
        return 'empty'
    if v < 0:
        return 'negative'
    if v == 0:
        return 'zero'
    if v >= cap:
        return 'cap' if v == cap else 'over'
    return 'below' if v == cap-1 else 'inside'


def features(d, case):
    state, op = case
    end, _ = after(d, case)
    row = {'op': op}
    if d == 'REG':
        row.update(count=len(state), ascending=tuple(sorted(state)) == state,
                   width=(sum(len(TOPICS[i]) for i in state) + 3*(len(state)-1))//10)
        for i in range(len(TOPICS)):
            row[f'topic{i}'] = i in state
        for i in range(3):
            row[f'slot{i}'] = state[i] if i < len(state) else -1
    else:
        for i, cap in enumerate((40, 26, 36, 105)):
            row[f'slot{i}'] = level(state[i], cap)
        row.update(total=level(state[3], 100), updated=level(end[3], 100),
                   final=level(end[3], 105), direction=(end[1] > state[1])-(end[1] < state[1]),
                   bonus=level(state[3]-sum(state[:3]), 5) if state[0] != '' else 'empty')
    return row


def form_trials():
    matrix = json.loads((ROOT/'results/forms.json').read_text())
    for d, paths in matrix.items():
        cases = list(space(d))
        truth = json.loads((OLD/'results'/(d+'.json')).read_text())['paths']
        assert set(paths) == set(truth)
        for p, line in paths.items():
            assert len(line) == len(cases) and set(line) <= {'0','1'}
            assert ('1' in line) == bool(truth[p])
        # Check every case in the overlap with the two prior runs.
        for artifact in ['probes', 'ties']:
            old = json.loads((OLD/'results'/(artifact+'.json')).read_text())[d]
            for j, (s, action) in enumerate(old['tests']):
                k = cases.index((tuple(s), action))
                for p in paths:
                    flag = any(x['wanted'] != x['observed'] for x in old['paths'][p][j])
                    assert flag == (paths[p][k] == '1')
        hits = {k: {p for p in paths if paths[p][k] == '1'} for k in range(len(cases))}
        pool = Pool({i: features(d, c) for i,c in enumerate(cases)},
                    list(map(cases.index, greedy(d, cases))), list(map(cases.index, FIXED[d])))
        for seed in range(SEEDS):
            for arm in ARMS:
                ids = list(pool.run(arm, lambda k: len(hits[k])/len(paths), seed))
                found = [set.union(*(hits[k] for k in ids[:j])) for j in range(1,5)]
                yield dict(form=d, arm='G' if arm=='H' else arm, seed=seed,
                           ids=' '.join(map(str,ids)), responses=' '.join(str(len(hits[k])) for k in ids),
                           **{f'b{j+1}': len(v) for j,v in enumerate(found)},
                           missed=' '.join(p for p in paths if truth[p] and p not in found[-1]))
