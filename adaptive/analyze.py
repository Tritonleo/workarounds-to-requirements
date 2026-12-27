"""Recompute matched hits, budget curves, sensitivity and all decisions from the archived evidence."""
import argparse
import csv
import hashlib
import io
from math import comb
from statistics import mean

from cases import DATA, examples_by_id, load
from development import form_trials
from markup import normal
from selector import ARMS, SEEDS
from study import experiments, pool


def joined(items):
    return ' '.join(map(str, items))


def decisions(t, arm, seed):
    env = pool(t['start'])
    seen = env.run(arm, lambda k: int(k in t['before']), seed)
    hit = [j for j,k in enumerate(seen, 1) if k in t['targets']]
    n = len(env.ids)
    return dict(cohort=t['cohort'], project=t['project'], case=t['case'], section=t['section'],
                size=n, target=joined(t['targets']), arm=arm, seed=seed,
                ids=joined(seen), responses=joined(seen.values()),
                incidental=joined(k for k in seen if seen[k] and k not in t['targets']),
                first=hit[0] if hit else 0,
                **{f'b{j}': int(bool(hit) and hit[0] <= j) for j in range(1,5)})


def live_check(cases):
    examples = examples_by_id()
    for t, log in zip(cases, load('online.json'), strict=True):
        assert (log['case'], log['cohort']) == (t['case'], t['cohort'])
        assert joined(log['ids']) == decisions(t, 'A', 0)['ids']
        for source, key in [('before','observed'), ('after','repaired')]:
            for i, actual in zip(log['ids'], log[key], strict=True):
                if normal(actual) != normal(t[source].get(i, examples[i]['html'])):
                    raise ValueError((t['case'], source, i))


def summary(trials):
    sets = {}
    for r in trials:
        for group in ['all', r['project']]:
            key = (r['cohort'],group,r['arm'],r['seed'])
            sets.setdefault(key, []).append(r)
    for (c, g, a, seed), rows in sets.items():
        baseline = sets[c, g, 'A', seed]
        assert [x['case'] for x in rows] == [x['case'] for x in baseline]
        changes = [y['b4']-x['b4'] for x,y in zip(rows, baseline)]
        yield dict(cohort=c, group=g, arm=a, seed=seed, n=len(rows),
                   **{f'b{j}': sum(x[f'b{j}'] for x in rows) for j in range(1,5)},
                   A_wins=changes.count(1), A_losses=changes.count(-1),
                   any_error=sum(1 for x in rows if '1' in x['responses']),
                   incidental_only=sum(1 for x in rows if x['incidental'] and not x['b4']),
                   changed_sequence=sum(x['ids']!=y['ids'] for x,y in zip(rows,baseline)))


def by_seed(curves):
    for row in curves:
        if row['seed']:
            continue
        group = [r for r in curves if all(row[k] == r[k] for k in ('cohort','group','arm'))]
        out = {k: v for k,v in row.items() if k != 'seed'}
        counts = [r['b4'] for r in group]
        assert len(counts) == SEEDS
        diff = [r['A_wins']-r['A_losses'] for r in group]
        yield dict(**out, mean_b4=mean(counts), min_b4=min(counts), max_b4=max(counts),
                   A_better=sum(x>0 for x in diff), A_equal=diff.count(0), A_worse=sum(x<0 for x in diff))


def save(name, rows, check):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    target = DATA/(name+'.csv')
    raw = out.getvalue().encode('utf8')
    if check:
        if raw != target.read_bytes():
            raise ValueError('regenerated output differs: '+name)
    else:
        target.write_bytes(raw)


def verify_inputs():
    for line in (DATA.parent/'evidence.sha256').read_text().splitlines():
        digest, path = line.split(maxsplit=1)
        if hashlib.sha256((DATA.parent/path).read_bytes()).hexdigest() != digest:
            raise ValueError('unexpected input '+path)


def run(check):
    if check:
        verify_inputs()
    tasks = list(experiments())
    live_check(tasks)
    trials = [decisions(t,a,s) for t in tasks for s in range(SEEDS) for a in ARMS]
    curves = list(summary(trials))
    primary = list(by_seed(curves))
    save('trials', trials, check)
    save('curves', curves, check)
    save('summary', primary, check)
    save('forms', list(form_trials()), check)
    save('primary', [r for r in trials if not r['seed']], check)
    for group in ('commit','release'):
        subset = [r for r in primary if r['group']=='all' and r['cohort']==group]
        chance = sum(1 - comb(len(pool(t['start']).ids)-len(t['targets']),4)/comb(len(pool(t['start']).ids),4)
                     for t in tasks if t['cohort']==group)
        print(group, subset[0]['n'], 'four tests:', {x['arm']: x['b4'] for x in subset},
              'exact random expectation', round(chance,3))
    print('Verified', len(tasks)*4, 'live adaptive decisions and', len(trials), 'external histories.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true')
    run(p.parse_args().check)
