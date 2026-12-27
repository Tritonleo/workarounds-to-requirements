"""No execution, repository or result access. Generic obligation and ranking functions."""
from random import Random
from hashlib import sha256
import re

CAP = 24
SEEDS = range(32)


def stable(text):
    return sha256(text.encode()).hexdigest()


def edit(x, y):
    i = 0
    while i < min(len(x),len(y)) and x[i].lower()==y[i].lower():
        i += 1
    return x[i:].lower(),y[i:].lower()


def suffix(x, y):
    return len(x)-len(edit(x[::-1],y[::-1])[0])


def shape(x):
    return re.sub('[0-9]', '0', re.sub('[A-Za-z]','a',x))


def proximity(x, y):
    def grams(s):
        return {s[i:i+2] for i in range(max(1,len(s)-1))}
    a,b = grams(shape(x)),grams(shape(y))
    return len(a & b)/len(a | b) + 1/(1+abs(len(x)-len(y)))


def relation(x, want, y, expected):
    """All priority features depend only on declared behavior. Never ask a version."""
    if isinstance(want, bool):
        opposite = want != expected
        return ('opposite' if opposite else 'same'), 2*opposite+proximity(x,y)
    other = edit(y,expected)!=edit(x,want)
    shared = suffix(x.lower(),y.lower())
    if y.lower()==want.lower() and want.lower()!=x.lower():
        return 'stable', 10.0+int(y==want)
    # Prefer similar endings governed by a different inflection.
    return ('exception' if other else 'parallel'), 1.25*min(5,shared)+other+0.15*proximity(x,y)


def rank(rows, limit=None):
    """Alternate high ranked obligations and controls; avoid spending all slots on one edit."""
    left = list(rows)
    used = set()
    order = []
    while left and (limit is None or len(order) < limit):
        k = max(left,key=lambda i:(rows[i]['score']+0.75*(rows[i]['op'] not in used),stable(i)))
        order.append(k)
        used.add(rows[k]['op'])
        left.remove(k)
    return order


def choose(rows, anchor, observe, seed=0, budget=4):
    """N. Fixed role quota; prioritize counterfactual obligations inside that quota."""
    assert 1<=budget<=4
    ids = sorted(rows)
    Random(seed).shuffle(ids)
    seen,trace = set(),{}
    for role in 'TPTP'[:budget]:
        if not trace:
            k = anchor
        elif role=='T':
            k = max((i for i in ids if rows[i]['role']=='T'),
                    key=lambda i:(rows[i]['family']!=rows[anchor]['family'],rows[i]['score']))
        else:
            k = max((i for i in ids if rows[i]['role']=='P'),
                    key=lambda i:rows[i]['score']+0.75*(rows[i]['op'] not in seen))
            seen.add(rows[k]['op'])
        ids.remove(k)
        trace[k] = observe(k)
    return trace
