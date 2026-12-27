"""Post-hoc sensitivity to the first draw and to substituting all-pass feedback."""
from collections import defaultdict
from copy import copy
from random import Random
from statistics import mean
import argparse
import csv

from analyze import joined, save
from cases import DATA
from study import experiments, pool
from selector import SEEDS


def anchored(t, seed, arm):
    # Initial marginal gains are all identical. Swap the first sampled row with the
    # preselected F anchor. The remaining order is uniform conditional on that anchor.
    env = copy(pool(t['start']))
    anchor = env.fixed['F'][0]
    idx = list(range(len(env.ids)))
    Random(seed).shuffle(idx)
    i, j = idx[0], env.ids.index(anchor)
    env.ids = env.ids.copy()
    env.ids[i], env.ids[j] = env.ids[j], env.ids[i]
    result = list(env.run(arm, lambda k: int(k in t['before']), seed))
    assert result[0] == anchor
    return result


def diagnostic(check):
    with (DATA/'trials.csv').open(encoding='utf8') as f:
        results = {(r['cohort'],r['case'],int(r['seed']),r['arm']): r for r in csv.DictReader(f)}
    traces, effects, collateral = [], [], []
    grouped = defaultdict(lambda: [0]*SEEDS)
    for t in experiments():
        cohort, case = t['cohort'], t['case']
        if cohort == 'commit' and t['regressions']:
            new_errors = set(t['after']) - set(t['before'])
            eligible = new_errors.intersection(pool(t['start']).ids)
            for arm in ('H','F','C','P','A'):
                rows = [results[cohort,case,s,arm] for s in range(SEEDS)]
                seen = [bool(eligible.intersection(map(int, r['ids'].split()))) for r in rows]
                collateral.append(dict(case=case,arm=arm,total=len(new_errors),
                                       in_section=joined(sorted(eligible)),seed0=int(seen[0]),
                                       found=sum(seen),both=sum(b and r['b4']=='1' for b,r in zip(seen,rows))))
        for seed in range(SEEDS):
            a, p = [results[cohort,case,seed,arm] for arm in ('A','P')]
            if p['ids'] != a['ids']:
                first = next(j for j,(x,y) in enumerate(zip(p['ids'].split(),a['ids'].split())) if x != y)
                assert '1' in a['responses'].split()[:first]
                effects.append(dict(cohort=cohort, case=case, seed=seed, diverge=first+1,
                                    real=a['ids'], passed=p['ids'], gain=int(a['b4'])-int(p['b4'])))
            for arm in ('C','P','A'):
                run = anchored(t, seed, arm)
                hit = int(bool(set(run).intersection(t['targets'])))
                traces.append(dict(cohort=cohort,case=case,seed=seed,arm=arm,ids=joined(run),hit=hit))
                grouped[cohort,arm][seed] += hit
    save('regressions', collateral, check)
    save('feedback', effects, check)
    save('anchored', traces, check)
    summary = []
    for (cohort,arm), values in grouped.items():
        threshold = sum(int(r['b4']) for (c,_,s,a),r in results.items() if c==cohort and s==0 and a=='F')
        summary.append(dict(cohort=cohort,arm=arm,baseline=threshold,seed0=values[0],avg=mean(values),
                            low=min(values),high=max(values),better=sum(x>threshold for x in values),
                            equal=values.count(threshold),worse=sum(x<threshold for x in values)))
    save('anchor_summary', summary, check)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true')
    diagnostic(p.parse_args().check)
