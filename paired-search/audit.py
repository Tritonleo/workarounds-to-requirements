"""Case-level interpretation, check remaining failures and audit all 67 source links."""
from collections import Counter
import argparse
import csv

from domains import CARDS, DATA
from evaluate import cases, table
from history import PROJECTS
from search import ARMS, SEEDS


def read(name):
    with (DATA/(name+'.csv')).open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))


def report(check):
    traces = {(t['case'],t['arm']):t for t in read('primary')}
    counts = {a:Counter() for a in ARMS}
    # Post-hoc sensitivity: change only the evidence counted, not which probes were selected.
    strata = {}
    local_rows = []
    location = []
    notes = ['# 67 项任务与复查入口','',
             '[主报告](README.md) · [全部输入](results/corpus.json) · [新旧输出](results/observations.json) · [测试轨迹](results/primary.csv)','',
             '编号链接到真实上游修复或规范适配。U 表示取自上游测试或说明，S 表示规范例，A 表示按问题描述另拟。每个编号的父版本和日期见[版本清单](results/selection.json)。','',
             '代表例一栏中，+ 表示从错到对，− 从对到错，= 两次都对，x 仍然同错，~ 两次都错但输出变化。改善只计主要求范围，退步含保护范围。后三列表示主种子下有没有同时找到改善和退步。','',
             '| 项目与修复 | 要求 | 来源 | 代表例 | 改善数 | 退步数 | 固定 I | 静态 C | 差异 D |',
             '| --- | --- | --- | --- | ---: | ---: | --- | --- | --- |']
    for rev,c,ids,focus,h,f,a,sign,plus,minus,left in cases():
        family = {k for k,x in ids.items() if x['family']==a}
        if a in plus:
            local = left & family
            restricted = {k for k in local if (ids[k]['config'] or {}).get('delimiter') != ', '}
            strata[c] = (left, local, restricted)
            for k in traces[c,'D']['chosen'].split():
                if k in local:
                    local_rows.append(dict(project=rev['project'],case=c,anchor=a,input=k,sign=sign[k],
                                           comma_space=int(k not in restricted)))
        old_ids = {k for k,x in ids.items() if x['edit']=='author'}
        location.append(dict(case=c,anchor_passed=int(a in plus),edits=len(family),
                             local_failures=len(left&family),local_losses=len(minus&family),
                             inherited_losses=len(minus&old_ids),all_losses=len(minus),
                             new_losses=len(minus-old_ids),strict_joint=int(bool(a in plus and minus)),
                             guard_joint=int(bool(a in plus and minus-focus))))
        for arm in ARMS:
            t = traces[c,arm]
            chosen = set(t['chosen'].split())
            q = counts[arm]
            q['edited'] += len([k for k in chosen if ids[k]['edit'] not in ('author','anchor')])
            q['delta_changed_order'] += int(t['chosen']!=traces[c,'D']['chosen'])
            if a not in plus:
                continue
            q['anchor_improved_tested'] += int(a in chosen)
            q['broad_left_found'] += int(bool(chosen & left))
            q['family_left_found'] += int(bool(chosen & left & family))
            q['residual_missed_after_confirmation'] += int(bool(a in chosen and left and not chosen & left))
        source,goal = CARDS[c][3:]
        url = 'https://github.com/'+PROJECTS[rev['project']][0]+'/commit/'+rev['sha']
        mark = ' | '.join('是' if int(traces[c,arm]['both']) else '—' for arm in ('I','C','D'))
        sym = sign[a].replace('-','−')
        notes.append(f"| [{rev['project']} {c}]({url}) | {goal} | {source.upper()} | `{a}` {sym} | "
                     f"{len(plus)} | {len(minus)} | {mark} |")
    text = '\n'.join(notes)+'\n'
    dest = DATA.parent/'cases.md'
    if check:
        assert text==dest.read_text(encoding='utf8')
    else:
        dest.write_text(text,encoding='utf8')
    table('scope',location,check)
    table('local_hits',local_rows,check)
    fields = ('broad','local','local_no_comma_space')
    rows = {(a,s):dict(arm=a,seed=s,**{f+'_n':sum(bool(g[i]) for g in strata.values())
                                   for i,f in enumerate(fields)}, **dict.fromkeys(fields,0))
            for a in ARMS for s in range(SEEDS)}
    for r in read('trials'):
        if r['case'] not in strata:
            continue
        chosen = set(r['chosen'].split())
        data = rows[r['arm'],int(r['seed'])]
        for f,pool in zip(fields,strata[r['case']],strict=True):
            data[f] += int(bool(chosen & pool))
    table('sensitivity',list(rows.values()),check)
    table('residuals',[dict(arm=a,**v) for a,v in counts.items()],check)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    report(p.parse_args().check)
