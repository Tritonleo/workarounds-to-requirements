"""Replay both phases offline. All P denominators are computed after selection."""
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import sys

from generate import DATA, ROOT, PROJECTS, load
from replay import sign
from selectors_new import ARMS, Comparison, previous
from strategy import SEEDS

CHECK = '--check' in sys.argv
pack = lambda x: json.dumps(x,ensure_ascii=False,separators=(',',':'))


def write(path,value):
    if CHECK:
        if path.read_bytes()!=value.encode():
            raise ValueError('archive differs: '+path.name)
    else:
        path.write_bytes(value.encode())


def table(name,rows):
    f = io.StringIO()
    out = csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
    write(DATA/(name+'.csv'),f.getvalue())


def known():
    base = ROOT.parent/'acceptance/results'
    ts,docs,prior = [json.loads((base/name).read_text()) for name in ('tasks.json','inputs.json','pairs.json')]
    raw,rows = load('known_pairs'),[]
    for c,items in load('known_inputs').items():
        visible = {docs[k]['text'] for k in ts[c]['visible']}
        held = {docs[k]['text']:k for k in ts[c]['hidden']}
        for item,pair in zip(items,raw[c],strict=True):
            s = item['text']
            assert s not in visible
            if s in held:
                k = held[s]
                assert item['want']==docs[k]['want']
                assert pair==prior[c].get(k,[item['want']]*2)
            rows.append(dict(case=c,role=item['role'],rule=item['rule'],text=pack(s),
                             sign=sign(item['want'],*pair),exact=held.get(s,''),want=pack(item['want']),
                             old=pack(pair[0]),new=pack(pair[1])))
    table('known',rows)
    print('Known',Counter((r['case'],r['role'],r['sign']) for r in rows))


def diagnostics(tasks, broad, selection, evidence):
    """Post hoc: extend N's P ordering for inspection, never grant it extra probes."""
    from random import Random
    from selectors_new import pool
    ranks, robustness, follow, full = [], [], [], []
    for c,t in tasks.items():
        counts = broad[c]['counts']
        full.append(dict(case=c,available=t['available'],passed=counts.get('=',0),
                         improved=counts.get('+',0),same_error=counts.get('x',0),
                         changed_error=counts.get('~',0),lost=counts.get('-',0),
                         failures=pack(broad[c]['loss'])))
        if not any(r['case']==c and r['all'] for r in evidence):
            continue
        for source in ('B','G','all'):
            rows = pool(t,source)
            ids = sorted(rows)
            Random(0).shuffle(ids)
            remaining = [i for i in ids if rows[i]['role']=='P']
            seen, order = set(), []
            while remaining:
                k = max(remaining,key=lambda i:rows[i]['score']+0.75*(rows[i]['op'] not in seen))
                remaining.remove(k)
                seen.add(rows[k]['op'])
                order.append(k)
            trace = Comparison(t,source).select('N',lambda k:'=')
            assert order[:2]==[k for k in trace if rows[k]['role']=='P']
            for r in evidence:
                if r['case']==c and r[source]:
                    k = json.loads(r['probe'])
                    ranks.append(dict(case=c,pool=source,probe=pack(k),rank_P=order.index(k)+1,
                                      candidates=len(order),selected_P=pack(order[:2]),op=rows[k]['op']))
    for p,arms in ARMS.items():
        for a in arms:
            stats = [s for s in selection if s['pool']==p and s['arm']==a and s['budget']==4]
            assert len(stats)==len(SEEDS)
            hits = [s['loss'] for s in stats]
            robustness.append(dict(pool=p,arm=a,reachable=stats[0]['reachable'],seeds=len(hits),
                                   zero=hits.count(0),one=hits.count(1),more=sum(v>1 for v in hits)))
    for c,steps in load('history').items():
        t = tasks[c]
        assert [s['sha'] for s in steps[:2]]==[t['parent'],t['sha']]
        for stage in steps:
            for k,out in stage['observed'].items():
                follow.append(dict(case=c,step=stage['label'],sha=stage['sha'],probe=pack(k),actual=pack(out)))
    table('ranking',ranks)
    table('stability',robustness)
    table('history',follow)
    table('untrimmed',full)


def report():
    tasks,raw,live,broad = map(load,['tasks','pairs','live','untrimmed'])
    assert tasks.keys()==raw.keys()==live.keys()==broad.keys()
    detail,trials,evidence = [],[],[]
    generators,totals = defaultdict(Counter),defaultdict(Counter)
    cohorts = Counter()
    names = ['B','G','U','H','I','all','audit']
    markdown = ['# 上游改动和可达反例','',
                '[主报告](README.md) · [原始输入和输出](reproduce.md) · [逐条回归](results/witnesses.csv)','',
                '目标首例的 + 为改善，= 为两版都对，x 为同错，~ 为不同错误，− 为回退。B、G、U 是等候选数的三组，H 和 I 是固定套件。各数字为测试到的保护回归输入条数。额外验收没有提供给选择器。末列只计事后未截断的生成空间。','',
                '| 提交 | 目标 | 首例 | B | G | U | H | I | 额外验收 | 未截断 |',
                '| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for c,t in tasks.items():
        v = t['rows']
        target = set(t['targets'])
        guards = set(v)-target
        assert not set(v) & t['audit'].keys()
        assert guards==set(t['B']+t['G']+t['U'])
        assert len(t['B'])==len(t['G'])==len(t['U'])<=24
        assert all(len(set(t[f]))==len(t[f]) for f in ('B','G','U','targets','fixed','hand'))
        assert all(k in t['B'] for k in t['hand'][1:]+t['fixed'][2:])
        assert all(v[k]['written'] for k in t['hand'][1:]+t['fixed'][2:])
        expected = {k:r['want'] for k,r in v.items()} | t['audit']
        signs = dict.fromkeys(expected,'=')
        for k,pair in raw[c].items():
            signs[k]=sign(expected[k],*pair)
            assert signs[k]!='='
        visible = {k:signs[k] for k in v}
        minus = {k for k,z in signs.items() if z=='-' and k not in target}
        plus = {k for k in target if signs[k]=='+'}
        sets = dict(B=set(t['B']),G=set(t['G']),U=set(t['U']),all=guards,
                    H=set(t['hand'])-target,I=set(t['fixed'])-target,audit=set(t['audit']))
        full = broad[c]
        assert sum(full['counts'].values())==t['available']
        assert minus & (sets['G']|sets['U']) <= full['loss'].keys()
        row = dict(case=c,project=t['project'],goal=t['goal'],day=t['day'],
                   anchor=signs[t['anchor']],target_gain=len(plus),candidates=len(sets['B']),
                   losses=len(minus),written=int(v[t['anchor']]['written']),
                   **{g:len(sets[g]&minus) for g in names},untrimmed=len(full['loss']))
        detail.append(row)
        url='https://github.com/'+PROJECTS[t['project']][0]+'/commit/'+t['sha']
        fields=[f"[{t['project']} {c}]({url})",t['goal'],row['anchor'].replace('-','−')]
        fields += [row[x] for x in ['B','G','U','H','I','audit','untrimmed']]
        markdown.append('| '+' | '.join(map(str,fields))+' |')
        for k in sorted(minus):
            x,y=raw[c][k]
            evidence.append(dict(case=c,probe=pack(k),old=pack(x),new=pack(y),want=pack(expected[k]),
                                 **{g:int(k in sets[g]) for g in names},
                                 origin=v[k]['origin'] if k in guards else 'audit'))
        groups=['all',t['project']]
        if plus:
            groups.append('improved')
        if minus & sets['audit']:
            groups.append('external_loss')
        if row['written']:
            groups.append('written_anchor')
        for category in groups:
            cohorts[category]+=1
            for g in names:
                keys = sets[g]
                q = generators[category,g]
                q['cases']+=1
                q['opportunities']+=bool(minus)
                q['reachable']+=bool(keys&minus)
                q['probes']+=len(keys)
                q['old_pass']+=sum(signs[k] in '=-' for k in keys)
                q['loss_inputs']+=len(keys&minus)
                q['new_loss_inputs']+=sum(k not in sets['B'] for k in keys & minus)
                q['reachable_outside_B']+=bool((keys&minus)-sets['B'])
                q['missed_by_B']+=bool(keys&minus and not sets['B']&minus)
                q['also_improved']+=bool(keys&minus and plus)
                if g in ['G','U']:
                    q['written_inputs']+=sum(v[k]['written'] for k in keys)
                    q['opposite']+=sum(v[k]['rule']=='opposite' for k in keys)
        for pool,arms in ARMS.items():
            p = Comparison(t,pool)
            # Restrict the callback to this pool, never consult the full table during selection.
            choices = {k:visible[k] for k in p.subset}
            for seed in SEEDS:
                for arm in arms:
                    tr = p.select(arm,choices.__getitem__,seed)
                    keys = list(tr)
                    assert len(set(keys))==len(keys)==4 and keys[0]==t['anchor']
                    if arm=='N' and pool=='all' and seed==0:
                        assert keys==[r[0] for r in live[c]]
                        for k,a,b in live[c]:
                            assert [a,b]==raw[c].get(k,[expected[k]]*2)
                    def first(w):
                        return next((i for i,k in enumerate(keys,1) if k in w),0)
                    pos,neg=first(plus),first(minus)
                    joint=max(pos,neg) if pos and neg else 0
                    trials.append(dict(case=c,pool=pool,arm=arm,seed=seed,chosen=pack(keys),
                                       roles=''.join(p.roles[k] for k in keys),signs=''.join(tr.values()),
                                       gain=pos,loss=neg,both=joint,decision=previous.verdict(p.roles,tr)))
                    for budget in range(1,5):
                        q=totals[pool,arm,seed,budget]
                        q['n']+=1
                        q['reachable']+=bool(minus&sets[pool])
                        q['target']+=int(0<pos<=budget)
                        q['loss']+=int(0<neg<=budget)
                        q['joint_possible']+=bool(minus&sets[pool] and plus)
                        q['joint']+=int(0<joint<=budget)
    table('cases',detail)
    table('witnesses',evidence)
    table('generation',[dict(group=g,source=s,**q) for (g,s),q in generators.items()])
    table('trials',trials)
    table('primary',[r for r in trials if not r['seed']])
    selection=[dict(pool=p,arm=a,seed=s,budget=b,**q) for (p,a,s,b),q in totals.items()]
    table('selection',selection)
    diagnostics(tasks,broad,selection,evidence)
    write(ROOT/'cases.md','\n'.join(markdown)+'\n')
    print('Cases',dict(cohorts),'total P losses',len(evidence), 'traces',len(trials))
    for a in selection:
        if a['budget']==4 and not a['seed']:
            print(a['pool'],a['arm'],a['target'],a['loss'],'/',a['reachable'],a['joint'])


if __name__=='__main__':
    if CHECK:
        for line in (ROOT/'evidence.sha256').read_text().splitlines():
            digest,name = line.split(maxsplit=1)
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
                raise ValueError(name+' changed')
    report()
    known()
