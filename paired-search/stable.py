"""Post-hoc: full pool rerun on the tag pairs bracketing all eight joint opportunities."""
import argparse
from pathlib import Path
from collections import Counter
import tempfile

from domains import attributes, load, save
from evaluate import cases, record, table
from replay import build, observe, status
from search import ARMS, Search, SEEDS


def test_tags(work, out):
    tags, data = load('tags.json'), {}
    with tempfile.TemporaryDirectory(dir=work) as directory:
        for rev,c,ids,focus,h,f,a,old,p,m,left in cases():
            if not (p and m):
                continue
            versions = tags[c]
            vals = [observe(build(work,rev,tag['sha'],Path(directory)), rev['project'],list(ids.values()))
                    for tag in versions]
            data[c] = {k:[x,y] for k,x,y in zip(ids,*vals,strict=True) if status(ids[k],x,y)!='='}
            print(c, len(ids), flush=True)
    save(out,data)


def report(check):
    tags, data = load('tags.json'), load('stable.json')
    rows, opportunities = [], []
    for rev,c,ids,focus,h,f,a,_,p,m,left in cases():
        if not (p and m):
            continue
        before, after = tags[c]
        group = dict(project=rev['project'],case=c,old=before['tag'],new=after['tag'])
        feedback = dict.fromkeys(ids,'=')
        for k,v in data[c].items():
            feedback[k]=status(ids[k],*v)
        for k in p|m:
            assert feedback[k]==status(ids[k],before['out'][k],after['out'][k])
        # Only the same input and direction seen at the specific commit qualify for attribution.
        plus = {k for k in p if feedback[k]=='+'}
        loss = {k for k in m if feedback[k]=='-'}
        opportunities.append(dict(**group,positive=len(plus),negative=len(loss),
                                  same_anchor=int(a in plus),both=int(bool(plus and loss))))
        algo = Search({k:attributes(v) for k,v in ids.items()},h,f,a)
        for seed in range(SEEDS):
            for arm in ARMS:
                selected = list(algo.run(arm,feedback.__getitem__,seed))
                rows.append(record(group,arm,seed,selected,focus,a,feedback,plus,loss))
    table('stable_cases',opportunities,check)
    table('stable_trials',rows,check)
    print('Tagged opportunities with matching inputs and direction',sum(t['both'] for t in opportunities))
    print('Joint hits at seed 0',Counter(r['arm'] for r in rows if r['seed']==0 and r['both']))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--run',type=Path)
    cli.add_argument('--out',type=Path)
    cli.add_argument('--check',action='store_true')
    args = cli.parse_args()
    if args.run:
        test_tags(args.run.resolve(),args.out)
    else:
        report(args.check)
