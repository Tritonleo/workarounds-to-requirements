"""Offline competitive replay and audit. Hidden results are not accessible to policies."""
from collections import Counter, defaultdict
from functools import lru_cache
import csv
import hashlib
import io
import sys

from common import DATA, ROOT, read, sign, tokens
from policy import ARMS, BUDGET, SEEDS, Planner, verdict
from prepare import PROJECTS

CHECK = '--check' in sys.argv
WORDS = {'accept':'接受','reject':'拒绝','defer':'暂缓'}


def write(path, text):
    if CHECK:
        if path.read_bytes()!=text.encode():
            raise ValueError('archive differs: '+path.name)
    else:
        path.write_text(text,encoding='utf8')


def table(name, rows):
    out = io.StringIO()
    writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    write(DATA/(name+'.csv'),out.getvalue())


def accuracy(pred, gold):
    return pred!='defer' and (pred=='accept') == (gold=='accept')


def summary(rows):
    n = len(rows)
    approved = sum(g=='accept' for _,g in rows)
    fa = sum(p=='accept' and g!='accept' for p,g in rows)
    fr = sum(p=='reject' and g=='accept' for p,g in rows)
    abstain = sum(p=='defer' for p,g in rows)
    correct = sum(accuracy(p,g) for p,g in rows)
    binary = sum((p=='accept')==(g=='accept') for p,g in rows)
    assert correct+fa+fr+abstain==n
    return dict(n=n,gold_accept=approved,gold_reject=sum(g=='reject' for p,g in rows),
                correct=correct,false_accept=fa,false_reject=fr,defer=abstain,
                coverage=round((n-abstain)/n,5),
                selective=round(correct/(n-abstain),5) if n>abstain else '',
                binary_correct=binary,withheld_good=sum(g=='accept' and p!='accept' for p,g in rows))


def score(tasks,docs,raw,live=None):
    assert raw.keys() == tasks.keys()
    if live is not None:
        assert live.keys()==tasks.keys()
    cases, tests, evidence = [], [], []
    grouped = defaultdict(list)
    changes = defaultdict(Counter)
    primary = {}
    @lru_cache(None)
    def feature(k,r,f):
        return tokens(docs[k],r,f)

    for c,t in tasks.items():
        visible,hidden = t['visible'],t['hidden']
        assert not visible.keys() & hidden.keys()
        ids = visible | hidden
        assert len(ids)==len({docs[k]['text'] for k in ids})
        roles = {k:r for k,(r,f) in ids.items()}
        assert set(t['novel']) <= hidden.keys()
        assert set(raw[c]) <= ids.keys()
        status = {k:'=' for k in ids}
        for k,pair in raw[c].items():
            status[k] = sign(docs[k]['want'],*pair)
            assert status[k]!='='
        pool = {k:status[k] for k in visible}
        held = {k:status[k] for k in hidden}
        novel = {k:v for k,v in held.items() if roles[k]!='T' or k in t['novel']}
        gold = verdict(roles,held)
        benefits = [k for k,v in held.items() if roles[k]=='T' and v=='+']
        left = [k for k,v in held.items() if roles[k]=='T' and v in 'x~-']
        losses = [k for k,v in held.items() if roles[k]=='P' and v=='-']
        def count(r,area):
            return sum(v=='-' and roles[k]==r for k,v in area.items())
        row = dict(case=c,project=t['project'],goal=t['goal'],source=t['src'],pure=t['pure'],
                   visible=len(pool),hidden=len(held),anchor=pool[t['anchor']],gold=gold,
                   benefit=len(benefits),failed_target=len(left),lost_guard=len(losses),
                   visible_loss=count('P',pool),optional_loss=count('M',status),
                   first_failure=next(iter(left+losses),''),
                   novel=verdict(roles,novel),union=verdict(roles,status),
                   strict=verdict(roles,held,True))
        cases.append(row)
        for k,v in status.items():
            if roles[k]=='T' or v in '+-~':
                evidence.append(dict(case=c,input=k,scope='visible' if k in pool else 'hidden',
                                     role=roles[k],sign=v,novel=int(k in t['novel'])))
        planner = Planner({k:feature(k,*x) for k,x in visible.items()},t['manual'],t['fixed'],t['anchor'])
        for seed in SEEDS:
            suites = {arm:planner.run(arm,pool.__getitem__,seed) for arm in ARMS}
            if not seed and live is not None:
                assert list(suites['A'])==[k for k,_,_ in live[c]]
                for k,x,y in live[c]:
                    assert sign(docs[k]['want'],x,y)==pool[k]
                    if pool[k]!='=':
                        assert raw[c][k]==[x,y]
            for arm,trace in suites.items():
                keys = list(trace)
                assert len(keys)==BUDGET and set(keys)<=pool.keys()
                decision = verdict(roles,trace)
                if not seed:
                    primary[c,arm] = decision
                tests.append(dict(case=c,arm=arm,seed=seed,chosen=' '.join(keys),
                                  roles=''.join(roles[k] for k in keys),signs=''.join(trace.values()),
                                  decision=decision,correct=int(accuracy(decision,gold)),
                                  strict=verdict(roles,trace,True)))
                for b in range(1,BUDGET+1):
                    observed = {k:trace[k] for k in keys[:b]}
                    pred = verdict(roles,observed)
                    grouped['all',seed,b,arm].append((pred,gold))
                for group,ref in [('union',row['union']),('novel',row['novel']),
                                  (t['project'],gold),('main_definite',gold if gold!='defer' else None),
                                  ('human',gold if t['pure'] else None),
                                  ('benefit',gold if benefits else None),
                                  ('stable_guard',gold if benefits and not left else None)]:
                    if ref is not None:
                        grouped[group,seed,BUDGET,arm].append((decision,ref))
                grouped['M_veto',seed,BUDGET,arm].append((verdict(roles,trace,True),gold))
                grouped['M_strict_both',seed,BUDGET,arm].append((verdict(roles,trace,True),row['strict']))
                a = suites['A']
                a_dec = verdict(roles,a)
                q = changes[seed,arm]
                q['order_changed'] += int(keys!=list(a))
                q['set_changed'] += int(trace.keys()!=a.keys())
                q['decision_changed'] += int(a_dec!=decision)
                q['A_win'] += int(accuracy(a_dec,gold) and not accuracy(decision,gold))
                q['A_loss'] += int(not accuracy(a_dec,gold) and accuracy(decision,gold))
    stats = [dict(group=g,seed=s,budget=b,arm=a,**summary(r))
             for (g,s,b,a),r in sorted(grouped.items())]
    compares = [dict(seed=s,other=a,**val) for (s,a),val in sorted(changes.items())]
    for row in cases:
        row.update({a:primary[row['case'],a] for a in ARMS})
    return dict(cases=cases,trials=tests,summary=stats,comparisons=compares,witnesses=evidence)


def paper(data,tasks):
    rows = ['# 逐项验收与建议','',
            '[研究结论](README.md) · [留出验收](results/cases.csv) · [四次用例](results/primary.csv) · [输入和输出](reproduce.md)','',
            '首列指向真实上游提交。T 改为留出目标中从错变对的数量，T 败为新版仍不合格的目标数，P 退为原本合格的保护项在新版失败的数量。暂缓表示现有证据不足以支持采纳。最后六列按主种子评分。','',
            '| 上游改动 | 要求 | T 改 | T 败 | P 退 | 验收 | H | I | C | D | Q | A |',
            '| --- | --- | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |']
    for r in data['cases']:
        c,app = r['case'],r['project']
        url = 'https://github.com/'+PROJECTS[app]+'/commit/'+tasks[c]['sha']
        words = [WORDS[r[f]] for f in ('gold',*ARMS)]
        row = [f'[{app} {c}]({url})',r['goal'],r['benefit'],r['failed_target'],r['lost_guard'],*words]
        rows.append('| '+' | '.join(map(str,row))+' |')
    write(ROOT/'cases.md','\n'.join(rows)+'\n')


def main():
    if CHECK:
        for line in (ROOT/'evidence.sha256').read_text().splitlines():
            digest,name = line.split(maxsplit=1)
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
                raise ValueError(name+' changed')
    tasks,docs,tags = read('tasks.json'),read('inputs.json'),read('tags.json')
    assert tags.keys()==tasks.keys()
    for prefix in ('','release_'):
        subset = tasks if not prefix else {c:t for c,t in tasks.items() if tags[c]['sha']}
        results = score(subset,docs,read(prefix+'pairs.json'),None if prefix else read('live.json'))
        if not prefix:
            paper(results,tasks)
        else:
            for r in results['cases']:
                r.update({k:tags[r['case']][k] for k in ['before','after']})
        for name,rows in results.items():
            table(prefix+name,rows)
        table(prefix+'primary',[r for r in results['trials'] if r['seed']==0])
        print(prefix or 'commits',len(results['trials']),'traces',
              Counter(r['gold'] for r in results['cases']))
        for r in results['summary']:
            if r['group']=='all' and r['budget']==BUDGET and not r['seed']:
                print(r['arm'],r['correct'],r['false_accept'],r['false_reject'],r['defer'],r['binary_correct'])


if __name__ == '__main__':
    main()
