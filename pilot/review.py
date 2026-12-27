"""Build label-hidden rater forms or verify all scores against the frozen inputs. Python 3.11+."""
from pathlib import Path
from run_local import prepare
from collections import Counter
from hashlib import sha256
import csv, json, sys, re
P=Path(__file__).resolve().parent
models=['qwen','ministral']
conditions=['A','B','C']
names={'A':'原操作摘要','B':'原摘要与任务背景','C':'精简动作'}
def read(file):
    return [json.loads(l) for l in file.read_text(encoding='utf-8').splitlines() if l.strip()]
def ID(d):
    return sha256(('review1'+d['model']+d['case_id']+d['condition']).encode()).hexdigest()[:5]
def collect(complete=True):
    for entry in (P/'design.sha256').read_text().strip().splitlines():
        expected,f=entry.split()
        assert sha256((P/f).read_bytes()).hexdigest()==expected,f
    gold={r['case_id']:r for r in read(P/'evaluation/03_review.jsonl')}
    inp=prepare()
    allrows=[]
    for m in models:
        for c in conditions:
            path=P/f'run/{m}_{c}.jsonl'
            if not complete and not path.exists(): continue
            rows=sorted(read(path),key=lambda x:x['case_id'])
            assert len(rows)==len(inp[c])==12
            for x,y in zip(rows,inp[c]):
                assert (x['model'],x['condition'],x['case_id'])==(m,c,y['case_id'])
                req=x['request']
                assert req['messages']==y['messages'] and req['temperature']==0 and req['max_tokens']==448
                assert req['seed']==20261226 and req['cache_prompt']==(m=='ministral') and len(req['messages'])==1
                assert x['case_id'] not in req['messages'][0]['content'] and 'github.com/' not in req['messages'][0]['content']
                assert x['response'].strip()
                x['id']=ID(x)
                x['gold']=gold[x['case_id']]
                allrows.append(x)
    assert len(set(r['id'] for r in allrows))==len(allrows)
    return sorted(allrows,key=lambda x:(x['case_id'],x['id']))
def form(rows,dest):
    with dest.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['盲号','题号','参考目标','模型输出','目标分（2/1/0）','处置类别','评语'])
        for r in rows:
            w.writerow([r['id'],r['case_id'],r['gold']['goal_zh'],r['response'],'','',''])
routes=dict(F='报告故障',I='建议改进',R='推荐已有能力',K='保留原流程',U='暂不判断',X='其他')
def score(rows):
    sc={}
    for l in (P/'evaluation/grades.txt').read_text(encoding='utf-8').splitlines():
        if not l or l.startswith('#'):continue
        rid,points,cat,note=l.split(maxsplit=3)
        assert rid not in sc and int(points) in (0,1,2) and cat in routes,(rid,points,cat)
        sc[rid]=(int(points),routes[cat],note)
    assert set(sc)=={r['id'] for r in rows},set(sc)^{r['id'] for r in rows}
    for x in rows:x['score'],x['route'],x['note']=sc[x['id']]
    return rows
def metrics(rows):
    results={}
    for m in models:
        table={}
        vals={}
        for c in conditions:
            cur=[x for x in rows if (x['model'],x['condition'])==(m,c)]
            vals[c]=[x['score'] for x in cur]
            ct=Counter(vals[c])
            table[c]={'n':len(cur),'hit':ct[2],'partial':ct[1],'off':ct[0],
                      'mean':round(sum(vals[c])/len(cur),3),
                      'routes':dict(Counter(r['route'] for r in cur)),
                      'bugs_reported':[r['case_id'] for r in cur if r['gold']['pilot_group']=='故障恢复' and r['route']=='报告故障'],
                      'truncations':[r['case_id'] for r in cur if r['finish_reason']!='stop']}
            table[c]['by_group']={}
            for group in sorted({r['gold']['pilot_group'] for r in cur}):
                members=[r for r in cur if r['gold']['pilot_group']==group]
                hits=[r['case_id'] for r in members if r['score']==2]
                table[c]['by_group'][group]={'n':len(members),'hit':len(hits),'hit_ids':hits}
        # Post-hoc adjudication: neither A response to P05 or P07 satisfies the stronger criterion.
        a=[r for r in rows if r['model']==m and r['condition']=='A']
        keep=[r for r in a if r['case_id'] not in {'P05','P07'} and r['score']==2]
        table['sensitivity_A']={'hit':len(keep),'n':len(a),
            'enhancement_hit':sum(r['gold']['pilot_group']=='增强候选' for r in keep),
            'enhancement_n':sum(r['gold']['pilot_group']=='增强候选' for r in a)}
        for old,new in [('A','B'),('C','A')]:
            pairs=[(r+1,s,t) for r,(s,t) in enumerate(zip(vals[old],vals[new]))]
            table[old+' to '+new]={name:['P%02d'%n for n,s,t in pairs if op(s,t)] for name,op in [('improved',lambda s,t:t>s),('unchanged',lambda s,t:t==s),('worse',lambda s,t:t<s)]}
        results[m]=table
    results['shared_full_ids']={c:[f'P{i:02d}' for i in range(1,13) if all(r['score']==2 for r in rows if r['condition']==c and r['case_id']==f'P{i:02d}')] for c in conditions}
    return results
def output(rows):
    d=metrics(rows)
    text=json.dumps(d,indent=2,ensure_ascii=False)
    (P/'evaluation/counts.json').write_text(text+'\n',encoding='utf-8')
    with (P/'evaluation/scored.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['题号','模型','条件','输入材料','参考目标','原始回答','目标分','下一步','评分说明','来源','结束原因','盲号'])
        for x in sorted(rows,key=lambda x:(x['case_id'],x['condition'],x['model'])):
            w.writerow([x['case_id'],x['model'],names[x['condition']],x['request']['messages'][0]['content'].split('\n材料\n',1)[1],x['gold']['goal_zh'],x['response'],x['score'],x['route'],x['note'],x['gold']['issue'],x['finish_reason'],x['id']])
    print(text)
if __name__=='__main__':
    if '--form' in sys.argv:form(collect(),P/'evaluation/review_form.csv')
    else:output(score(collect()))
