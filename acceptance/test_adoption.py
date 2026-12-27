"""Check observable-only decisions, equality of budgets and acceptance examples."""
from collections import Counter
from itertools import product
import unittest

from common import read, sign, tokens
from diagnostics import rows
from evaluate import summary
from policy import ARMS, SIGNS, Planner, verdict


class Rule(unittest.TestCase):
    def test_exhaustive(self):
        for t,u,p,m in product(SIGNS,repeat=4):
            r = dict(a='T',b='T',c='P',d='M')
            seen = dict(a=t,b=u,c=p,d=m)
            if p=='-' or {t,u} & {'-','~','x'}:
                decision = 'reject'
            elif '+' in (t,u):
                decision = 'accept'
            else:
                decision = 'defer'
            self.assertEqual(verdict(r,seen),decision)
            self.assertEqual(verdict(r,seen,True),'reject' if m=='-' else decision)

    def test_defer_is_not_full_credit(self):
        out = summary([('defer','defer'),('reject','accept'),('accept','reject'),
                       ('defer','accept'),('accept','accept')])
        self.assertEqual((out['correct'],out['binary_correct'],out['defer']),(1,2,2))
        self.assertEqual((out['false_accept'],out['false_reject'],out['withheld_good']),(1,1,2))


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = read('tasks.json')
        cls.docs = read('inputs.json')
        cls.raw = read('pairs.json')

    def test_split_and_controls(self):
        self.assertEqual(len(self.tasks),43)
        self.assertEqual(sum(t['pure'] for t in self.tasks.values()),37)
        for case,t in self.tasks.items():
            self.assertEqual(case,t['sha'][:7])
            inputs = list(t['visible'])+list(t['hidden'])
            self.assertEqual(len({self.docs[k]['text'] for k in inputs}),len(inputs))
            self.assertEqual(sum(r=='T' for r,f in t['hidden'].values()),4)
            self.assertTrue(set(t['novel']) <= t['hidden'].keys())
            for name in ('fixed','manual'):
                self.assertEqual(len(set(t[name])),4)
                self.assertTrue(set(t[name])<=t['visible'].keys())
            self.assertEqual([t['visible'][k][0] for k in t['fixed']],list('TTPP'))
            self.assertEqual([t['visible'][k][0] for k in t['manual']],list('TPPP'))

    def test_feedback_and_prefix(self):
        t = self.tasks['4d09672']
        features = {k:tokens(self.docs[k],*v) for k,v in t['visible'].items()}
        p = Planner(features,t['manual'], t['fixed'],t['anchor'])
        for arm in ARMS:
            histories = []
            for value in ['+','=','~','x','-']:
                calls = []
                def observe(k):
                    self.assertIn(k,features)
                    self.assertNotIn(k,calls)
                    calls.append(k)
                    return value
                trace = p.run(arm,observe)
                self.assertEqual(calls,list(trace))
                self.assertEqual(len(trace),4)
                histories.append(calls)
                for b in (1,2,3):
                    self.assertEqual(calls[:b],list(p.run(arm,lambda _:value,budget=b)))
            if arm not in ('A','D'):
                self.assertTrue(all(v==histories[0] for v in histories))
            if arm=='A':
                self.assertEqual(p.roles[histories[0][1]],'P')
                self.assertEqual(p.roles[histories[1][1]],'T')
                self.assertTrue(all('P' in [p.roles[k] for k in v[:3]] for v in histories))

    def test_hidden_witnesses(self):
        for c,k,expected in [('4d09672','s106','-'),('5a9d3a4','s355','-'),
                             ('f4f0b84','f4f0b84.j','~'),('fefb29f','fefb29f.h','~')]:
            self.assertIn(k,self.tasks[c]['hidden'])
            self.assertEqual(sign(self.docs[k]['want'],*self.raw[c][k]),expected)
        self.assertEqual(self.raw['f4f0b84']['f4f0b84.b'][1]['start'],['time','00:01:00.000500'])

    def test_sampling_units(self):
        self.assertEqual(Counter(r['gold'] for r in rows('cases')),{'accept':29,'reject':11,'defer':3})
        self.assertEqual(len(rows('release_groups')),14)
        self.assertEqual(sum(int(r['n']) for r in rows('release_groups')),35)
        for prefix,n in [('',43),('release_',35)]:
            data = rows(prefix+'trials')
            self.assertEqual(len(data),n*len(ARMS)*32)
            self.assertEqual(len({(r['case'],r['arm'],r['seed']) for r in data}),len(data))
            self.assertTrue(all(len(set(r['chosen'].split()))==4 for r in data))


if __name__=='__main__':
    unittest.main()
