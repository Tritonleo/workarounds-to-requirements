"""Post-hoc visibility of vetoes, line-ending sensitivity and repeated release groups."""
from collections import defaultdict
import csv
from statistics import mean

from common import DATA, read, sign
from evaluate import table, accuracy, summary
from policy import ARMS, verdict


def rows(name):
    with (DATA/(name+'.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def canonical(x):
    # Keep the mandatory removal of the initial newline. Permit CRLF inside a TOML string.
    if isinstance(x,dict):
        return {k:canonical(v) for k,v in x.items()}
    if isinstance(x,list):
        if x and x[0]=='str':
            return ['str',x[1].replace('\r\n','\n')]
        return [canonical(v) for v in x]
    return x


def analyze(prefix):
    tasks,docs,raw = read('tasks.json'),read('inputs.json'),read(prefix+'pairs.json')
    labels = {r['case']:r for r in rows(prefix+'cases')}
    main = {(r['case'],r['arm']):r for r in rows(prefix+'primary')}
    reachable, margins = [], []
    groups = defaultdict(list)
    for c,v in raw.items():
        t,y = tasks[c], labels[c]
        roles = {k:x[0] for k,x in (t['visible']|t['hidden']).items()}
        signs = {k:sign(docs[k]['want'],*v[k]) if k in v else '=' for k in roles}
        flex = {k:sign(canonical(docs[k]['want']),*map(canonical,v[k])) if k in v else '='
                for k in roles}
        def subset(values,ids):
            return {k:values[k] for k in ids}
        public = subset(signs,t['visible'])
        hidden = subset(signs,t['hidden'])
        gold = y['gold']
        flex_gold = verdict(roles,subset(flex,t['hidden']))
        row = dict(case=c,gold=gold,visible_all=verdict(roles,public),flex_gold=flex_gold)
        for label,scope in [('visible',public),('hidden',hidden)]:
            for r in 'TPM':
                row[label+'_'+r] = sum(roles[k]==r for k in scope)
                row[label+'_'+r+'_loss'] = sum(roles[k]==r and z=='-' for k,z in scope.items())
            row[label+'_T_fail'] = sum(roles[k]=='T' and z in 'x~-' for k,z in scope.items())
        for a in ARMS:
            tr = main[c,a]
            keys = tr['chosen'].split()
            row[a+'_P_loss'] = int(any(roles[k]=='P' and signs[k]=='-' for k in keys))
            groups['line_endings',a].append((verdict(roles,subset(flex,keys)),flex_gold))
            if gold=='reject' and row['visible_all']=='reject':
                groups['reachable_veto',a].append((tr['decision'],gold))
            if int(y['lost_guard']) and not int(y['failed_target']):
                groups['guard_only',a].append((tr['decision'],gold))
            if row['visible_P_loss']:
                groups['visible_P_loss',a].append((tr['decision'],gold))
        reachable.append(row)
    for (g,a),cases in sorted(groups.items()):
        margins.append(dict(group=g,arm=a,**summary(cases)))
    table(prefix+'exposure',reachable)
    table(prefix+'sensitivity',margins)
    print(prefix or 'commit','reference vs all visible',
          sum(r['gold']=='reject' and r['visible_all']=='reject' for r in reachable),
          'reachable rejections, changed by CRLF policy',
          [r['case'] for r in reachable if r['gold']!=r['flex_gold']])
    if prefix:
        pairs = defaultdict(list)
        for c,r in labels.items():
            pairs[r['project'],r['before'],r['after']].append(c)
        weights = []
        for (app,old,new),ids in sorted(pairs.items()):
            counts = {a:sum(accuracy(labels[c][a],labels[c]['gold']) for c in ids) for a in ARMS}
            weights.append(dict(project=app,before=old,after=new,n=len(ids),**counts))
        table('release_groups',weights)
        print(len(weights),'distinct tag pairs. Equal weight per pair:',
              {a:round(mean(r[a]/r['n'] for r in weights),4) for a in ARMS})


if __name__=='__main__':
    analyze('')
    analyze('release_')
