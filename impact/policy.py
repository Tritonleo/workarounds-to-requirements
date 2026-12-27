"""Budget four. All inputs are drawn from the identical visible set, before outcomes."""
from math import log
from random import Random

SEEDS = range(32)
CAP = 24
NEW = ('LG','LL','GG')
ARMS = ('H','I','C','N','A',*NEW)


def priorities(rows, anchor):
    """Never receive a revision, historical failure, or execution result."""
    a = rows[anchor]
    guards = [i for i,r in rows.items() if r['role']=='P']
    rules = set(a['rules'])
    weight = {s:1+log((1+len(guards))/(1+sum(s in rows[i]['rules'] for i in guards)))
              for s in rules}
    local, global_ = {}, {}
    for i in guards:
        r = rows[i]
        # When widening: break just one required check. When narrowing: undo one violation.
        flip = a['want'] != r['want']
        same = a['spec'] == r['spec']
        broken = set(a['failed']) ^ set(r['failed'])
        one = flip and len(broken)==1
        local[i] = (same and one, same and flip, one, same,
                    -abs(len(broken)-1), r['near'])
        # Transfer a shared rule to another specification and a dissimilar input.
        # Downweight ubiquitous checks using only the visible set.
        common = rules & set(r['rules'])
        overlap = sum(weight[s] for s in sorted(common))/max(sum(weight[s] for s in sorted(rules)),1)
        global_[i] = (not same and bool(common), overlap + .55*(1-r['near']),
                      not same, r['want'])
    return local, global_


def choose(rows, anchor, observe, seed=0, budget=4, arm='LG'):
    assert arm in NEW and 1<=budget<=4
    local, broad = priorities(rows,anchor)
    ids = sorted(rows)
    Random(seed).shuffle(ids)
    trace = {}
    for role in ('T'+arm[0]+'T'+arm[1])[:budget]:
        if not trace:
            k = anchor
        elif role=='T':
            # Same second-target policy as N.
            k = max((i for i in ids if rows[i]['role']=='T'),
                    key=lambda i:(rows[i]['family']!=rows[anchor]['family'],rows[i]['score']))
        else:
            metric = local if role=='L' else broad
            k = max((i for i in ids if i in metric),key=metric.get)
        ids.remove(k)
        trace[k] = observe(k)
    return trace
