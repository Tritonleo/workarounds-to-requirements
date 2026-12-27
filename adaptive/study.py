"""Replay fixed-budget selection. Old-version residuals only reach the callback one row at a time."""
from functools import lru_cache

from cases import examples_by_id, tasks, load, failures
from corpus import SUITES, features
from markup import normal
from selector import Pool


@lru_cache(maxsize=None)
def pool(first):
    ex = examples_by_id()
    last, picked = SUITES[first]
    return Pool({i: features(ex[i]['markdown']) for i in range(first, last+1)},
                range(first,first+4), picked)


def experiments():
    tags = load('releases.json')
    ex = examples_by_id()
    for t in tasks():
        yield dict(t, cohort='commit')
        versions = tags[t['case']]
        old, new = [failures(versions[stage]['delta'], ex) for stage in ('old','new')]
        matched = [i for i in t['targets'] if i in old and i not in new and old[i] is not None
                   and normal(old[i]) == normal(t['before'][i])]
        if matched:
            yield dict(t, cohort='release', parent=versions['old']['sha'], sha=versions['new']['sha'],
                       before=old, after=new, targets=matched)
