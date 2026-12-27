"""Score paired traces. Separate task-family evidence from the exact target."""
from collections import Counter, defaultdict
import argparse
import csv
from functools import lru_cache
import hashlib
import io
from statistics import mean

from cards import CARDS
from domains import DATA, attributes, load, packed, prepare
from replay import status
from search import ARMS, Search, SEEDS


@lru_cache(None)
def feature(text):
    import json
    return attributes(json.loads(text))


def join(ids):
    return ' '.join(ids)


def table(name, rows, check):
    data = io.StringIO()
    w = csv.DictWriter(data, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    path = DATA/(name+'.csv')
    if check:
        if path.read_bytes() != data.getvalue().encode():
            raise ValueError(name+' differs')
    else:
        path.write_bytes(data.getvalue().encode())


def cases():
    corpus = load('corpus.json')
    obs = load('observations.json')
    assert set(obs)==set(CARDS)=={r['sha'][:7] for r in load('selection.json')}
    for revision in load('selection.json'):
        key = revision['sha'][:7]
        ids, focus, h, f, a = prepare(corpus,key)
        outcomes = {k:status(ids[k],*pair) for k,pair in obs[key].items()}
        assert '=' not in outcomes.values() and outcomes.keys() <= ids.keys()
        outcomes = {k:outcomes.get(k,'=') for k in ids}
        plus = {k for k,v in outcomes.items() if v=='+' and k in focus}
        minus = {k for k,v in outcomes.items() if v=='-'}
        remaining = {k for k in focus if outcomes[k] in ('-','x','~')}
        yield revision,key,ids,focus,h,f,a,outcomes,plus,minus,remaining


def record(group, arm, seed, chosen, focus, anchor, outcomes, plus, minus):
    def first(test):
        return next((i for i,k in enumerate(chosen,1) if test(k)),0)
    target = first(plus.__contains__)
    loss = first(minus.__contains__)
    exact = first(lambda k: k==anchor and k in plus)
    adjacent = first(lambda k:k in minus and k not in focus)
    uncorrected = first(lambda k:k in focus and outcomes[k] in ('-','x','~'))
    def both(i,j):
        return max(i,j) if i and j else 0
    return dict(**group,arm=arm,seed=seed,chosen=join(chosen),signs=''.join(outcomes[k] for k in chosen),
                target=target,loss=loss,both=both(target,loss),exact=exact,strict=both(exact,loss),
                neighbor=adjacent,strict_neighbor=both(exact,adjacent),residual=uncorrected)


def analyze(check, full):
    trials, summary, witness = [], [], []
    actual = load('live.json')
    raw = load('observations.json')
    assert set(actual) == set(raw)
    traces = {}
    if check and not full:
        with (DATA/'trials.csv').open(encoding='utf8') as f:
            for r in csv.DictReader(f):
                traces[r['case'],r['arm'],int(r['seed'])]=r['chosen'].split()
    for rev,c,ids,focus,h,f,a,feedback,plus,minus,left in cases():
        main, guards, _, source, goal = CARDS[c]
        algo = Search({k:feature(packed(v)) for k,v in ids.items()},h,f,a)
        group = dict(project=rev['project'],case=c)
        summary.append(dict(**group,goal=goal,source=source,anchor=a,anchor_sign=feedback[a],
                            inputs=len(ids),main=len(focus),improved=len(plus),incidental=feedback_count(feedback,'+')-len(plus),
                            lost=len(minus),guard_lost=len(minus-focus),still_wrong=len(left),
                            strict_success=int(a in plus and not left),unchanged_wrong=feedback_count(feedback,'x'),
                            changed_wrong=feedback_count(feedback,'~')))
        for k in sorted(plus|minus):
            witness.append(dict(**group,input=k,sign=feedback[k],scope='main' if k in focus else 'guard',
                                edit=ids[k]['edit'],anchor=int(k==a)))
        for seed in range(SEEDS):
            for arm in ARMS:
                if not seed or full or not check:
                    history = algo.run(arm,feedback.__getitem__,seed)
                    chosen = list(history)
                else:
                    chosen = traces[c,arm,seed]
                assert len(set(chosen))==len(chosen)==4 and set(chosen)<=ids.keys()
                if arm=='D' and seed==0:
                    assert chosen==[s[0] for s in actual[c]]
                    for k,old,new in actual[c]:
                        assert status(ids[k],old,new)==feedback[k]
                        if feedback[k] != '=':
                            assert [old,new] == raw[c][k]
                trials.append(record(group,arm,seed,chosen,focus,a,feedback,plus,minus))
    table('cases',summary,check)
    table('witnesses',witness,check)
    table('primary',[r for r in trials if r['seed']==0],check)
    table('trials',trials,check)
    results = aggregate(trials)
    table('curves',results,check)
    table('summary',summarize(results),check)
    print(len(summary),'cards,',sum(t['inputs'] for t in summary),'pairs,',len(trials),'traces')
    print('Opportunities',Counter((bool(t['improved']),bool(t['lost'])) for t in summary))
    print('Anchor',Counter(t['anchor_sign'] for t in summary),'no remaining violations after anchor improvement',
          sum(t['strict_success'] for t in summary))
    for x in results:
        if x['seed']==0 and x['budget']==4 and x['group']=='all':
            print(x['arm'],x['target'],x['loss'],x['both'],x['exact'],x['strict'],x['strict_neighbor'],x['residual'])


def feedback_count(mapping, sign):
    return sum(x==sign for x in mapping.values())


METRICS = ('target','loss','both','exact','strict','neighbor','strict_neighbor','residual')


def aggregate(trials):
    groups = defaultdict(list)
    for r in trials:
        for g in ['all',r['project']]:
            groups[g,r['seed'],r['arm']].append(r)
    out = []
    for (g,s,a),rows in groups.items():
        d = groups[g,s,'D']
        assert all(x['case']==y['case'] for x,y in zip(rows,d,strict=True))
        for b in range(1,5):
            totals = {m:sum(0<r[m]<=b for r in rows) for m in METRICS}
            differences = [int(0<y['both']<=b)-int(0<x['both']<=b) for x,y in zip(rows,d)]
            out.append(dict(group=g,seed=s,arm=a,budget=b,n=len(rows),**totals,
                            D_wins=differences.count(1),D_losses=differences.count(-1),
                            different=sum(x['chosen'].split()[:b]!=y['chosen'].split()[:b] for x,y in zip(rows,d))))
    return out


def summarize(curves):
    groups = defaultdict(list)
    for r in curves:
        groups[r['group'],r['arm'],r['budget']].append(r)
    out = []
    for key,rows in groups.items():
        assert len(rows)==SEEDS and rows[0]['seed']==0
        values = [r['both'] for r in rows]
        changes = [r['D_wins']-r['D_losses'] for r in rows]
        out.append(dict(**rows[0],**{'avg_'+m:mean(r[m] for r in rows) for m in METRICS},
                        min_both=min(values),max_both=max(values),D_better=sum(i>0 for i in changes),
                        D_equal=changes.count(0),D_worse=sum(i<0 for i in changes)))
    return out


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    cli.add_argument('--full',action='store_true',help='also replay every randomized history')
    args = cli.parse_args()
    if args.check:
        for line in (DATA.parent/'evidence.sha256').read_text().splitlines():
            digest,name = line.split(maxsplit=1)
            if hashlib.sha256((DATA.parent/name).read_bytes()).hexdigest()!=digest:
                raise ValueError('evidence snapshot changed: '+name)
    analyze(args.check,args.full)
