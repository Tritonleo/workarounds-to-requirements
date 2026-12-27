"""Compile all source-linked generations and reviewer observations in reading order."""
from review import *
def main():
    rows=score(collect())
    text=['# Paper 2B · 逐题核对记录','',
    '以下收录 12 个案例的全部模型输出和评分。每个回答只对应一次本地推理。模型生成的备选解释、反证或软件能力未经验证，不能当作事实。第 1 行用于评估主目标，第 5 行单独记录处置方向。','',
    'A 是原操作摘要，B 增加任务背景，C 尽量删掉结果或故障提示。2 分为完整命中，1 分为部分命中，0 分为偏离目标或没有恢复到目标。对照标准见 rubric.md。','']
    for i in range(1,13):
        part=[x for x in rows if x['case_id']==f'P{i:02d}']
        ref=part[0]['gold']
        text.extend([f"## P{i:02d} · {ref['goal_zh']}",'',f"[{ref['project']} #{ref['number']}]({ref['issue']})　{ref['opened']}　{ref['evidence']}　{ref['pilot_group']}",'',ref['caution'],''])
        for cond in conditions:
            grp=sorted([x for x in part if x['condition']==cond],key=lambda x:models.index(x['model']))
            text+=[f"### {cond}　{names[cond]}",'',grp[0]['request']['messages'][0]['content'].split('\n材料\n',1)[1],'']
            for x in grp:
                modelname='Qwen3-4B' if x['model']=='qwen' else 'Ministral 3 8B'
                text.extend([f"**{modelname}　{x['score']} 分　{x['route']}**　评阅号 {x['id']}",'',x['note'],'','```text',x['response'],'```',''])
    (P/'evaluation/cases.md').write_text('\n'.join(text),encoding='utf-8')
if __name__=='__main__':main()
