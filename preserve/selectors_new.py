"""Hold the input set fixed while swapping selectors. Reuse the original run methods."""
import importlib.util
from pathlib import Path
from strategy import choose, edit, shape

path = Path(__file__).resolve().parents[1]/'acceptance'/'policy.py'
spec = importlib.util.spec_from_file_location('adoption',path)
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
ARMS = {'B':('H','I','A','N'), 'G':('A','N'), 'U':('A','N'),
        'all':('H','I','C','D','A','N')}


def pool(task,group):
    p = set(task['targets'])
    for key in (('B','G','U') if group=='all' else [group]):
        p.update(task[key])
    return {k:task['rows'][k] for k in sorted(p)}


def features(s,v):
    y = v['want']
    contract = y if isinstance(y,bool) else edit(s,y)
    fields = dict(role=v['role'],size=min(10,len(s)//2),upper=s.isupper(),title=s.istitle(),
                  digits=min(sum(i.isdigit() for i in s),5),punct=min(sum(not i.isalnum() for i in s),4),
                  dot='.' in s,comma=',' in s,space=' ' in s,neg='-' in s,plus='+' in s,
                  lead=shape(s)[:1],num=s.isdecimal(),end=s[-2:].lower(),last=s[-1:].lower(),
                  relation=contract,changes=bool(y) if isinstance(y,bool) else s!=y)
    return dict(fields=fields,contract=contract,family=v['family'])


class Comparison(previous.Planner):
    def __init__(self,t,group):
        self.group = group
        self.subset = pool(t,group)
        self.roles = {k:r['role'] for k,r in self.subset.items()}
        # The old constructor required four T and a dummy M even though A selects at
        # most three T and never requests an M. Only adapt initialization for this domain.
        assert list(self.roles.values()).count('T')==3
        assert list(self.roles.values()).count('P')>=4
        self.anchor = t['anchor']
        hand,fixed = t['hand'],t['fixed']
        if 'H' not in ARMS[group]:
            # No fixed baselines in single-generator pools without those inputs.
            hand = fixed = list(self.subset)[:4]
        self.search = previous.prev.Search({k:features(k,r) for k,r in self.subset.items()},
                                          hand,fixed,t['anchor'])

    def select(self,arm,observe,seed=0,budget=4):
        assert arm in ARMS[self.group]
        if arm=='N':
            return choose(self.subset,self.anchor,observe,seed,budget)
        return self.run(arm,observe,seed,budget)
