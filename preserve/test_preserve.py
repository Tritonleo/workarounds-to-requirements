"""Offline checks for inference, paired evidence, and information boundaries."""
import unittest
from collections import Counter

from fields import expect
from generate import infer, load
from replay import sign
from selectors_new import ARMS, Comparison, previous


class Preserve(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = load('tasks')
        cls.pairs = load('pairs')

    def test_obligation_is_conditional(self):
        self.assertEqual([sign(False,a,b) for a,b in
                          [(False,True),(False,False),(True,False),(True,True),
                           ({'exception':'TypeError'},True)]],list('-=+x~'))
        self.assertEqual(sign(False,{'exception':'TypeError'},False),'+')
        for z in '=x~+':
            self.assertEqual(previous.verdict({'a':'T','b':'P'},{'a':'+','b':z}),'accept')
        self.assertEqual(previous.verdict({'a':'T','b':'P'},{'a':'+','b':'-'}),'reject')

    def test_derive_unseen_fields(self):
        opts = dict(format='MM.DD.YYYY',delimiters=['.'],strictMode=True)
        for op,opt,anchor,invalid in [('isDate',opts,'02.29.2024','02.29.2024.'),
                                      ('isFloat',{},'+.42','+.')]:
            self.assertTrue(expect(op,anchor,opt))
            r = infer(op,opt,anchor,True,{})
            self.assertNotIn(anchor,r)
            self.assertFalse(r[invalid]['want'])
            self.assertEqual(r[invalid]['rule'],'opposite')
            self.assertTrue(any(v['want'] for v in r.values()))
        self.assertFalse(expect('isDate','02.29.2023',opts))
        self.assertFalse(expect('isFloat','+e2',{}))

    def test_word_prior(self):
        rows = infer('plural',{},'city','cities',{'day':'days','pity':'pities'})
        self.assertEqual(rows['cities']['rule'],'stable')
        self.assertEqual(rows['day']['rule'],'exception')
        self.assertEqual(rows['Pity']['want'],'Pities')
        self.assertEqual(rows['pity']['rule'],'parallel')

    def test_pools(self):
        self.assertEqual(len({t['sha'] for t in self.tasks.values()}),65)
        self.assertEqual(Counter(len(t['G']) for t in self.tasks.values()),{24:64,20:1})
        for c,t in self.tasks.items():
            self.assertFalse(set(t['rows']) & t['audit'].keys())
            self.assertTrue(self.pairs[c].keys() <= t['rows'].keys() | t['audit'].keys())
            for key in ('B','G','U'):
                self.assertEqual(len(set(t[key])),len(t['G']))
                self.assertTrue(all(t['rows'][k]['role']=='P' for k in t[key]))
            self.assertEqual([t['rows'][k]['role'] for k in t['targets']],['T']*3)
            if t['project']=='validator.js':
                a = t['anchor']
                fresh = infer(t['operation'],t['options'],a,t['rows'][a]['want'],{})
                for k in t['G']+t['U']:
                    self.assertEqual(fresh[k]['want'],t['rows'][k]['want'])

    def test_callbacks_and_prefixes(self):
        self.assertIs(Comparison.run,previous.Planner.run)
        self.assertIs(Comparison.next_role,previous.Planner.next_role)
        for c in ('cd92fb3','b0d49bd','40e3a83'):
            t = self.tasks[c]
            # Only selected observations can be revealed. No audit, history or pair data required.
            visible = {k:v for k,v in t.items() if k in
                       ('targets','B','G','U','rows','anchor','fixed','hand')}
            for group,arms in ARMS.items():
                p = Comparison(visible,group)
                for arm in arms:
                    last = []
                    for budget in range(1,5):
                        seen = []
                        def observe(k):
                            self.assertIn(k,p.subset)
                            self.assertNotIn(k,seen)
                            self.assertLess(len(seen),budget)
                            seen.append(k)
                            return '+x=-'[len(seen)-1]
                        self.assertEqual(list(p.select(arm,observe,budget=budget)),seen)
                        self.assertEqual(seen[:-1],last)
                        self.assertEqual(len(seen),budget)
                        last = seen

    def test_live_and_history(self):
        for c,records in load('live').items():
            self.assertEqual(len(records),4)
            for k,x,y in records:
                w = self.tasks[c]['rows'][k]['want']
                self.assertEqual(self.pairs[c].get(k,[w,w]),[x,y])
        for c,steps in load('history').items():
            self.assertEqual(steps[0]['observed'],steps[2]['observed'])
            self.assertEqual(steps[1]['observed'],steps[3]['observed'])
            for k in steps[0]['observed']:
                if k in self.pairs[c]:
                    self.assertEqual([s['observed'][k] for s in steps[:2]],self.pairs[c][k])

    def test_development(self):
        for c,items in load('known_inputs').items():
            self.assertEqual(len(items),len({r['text'] for r in items}))
            pairs = load('known_pairs')[c]
            failed = {r['role'] for r,(a,b) in zip(items,pairs,strict=True)
                      if sign(r['want'],a,b) in ('-' if r['role']=='P' else '-x~')}
            self.assertIn('T' if c=='fefb29f' else 'P',failed)
            if c=='fefb29f':
                self.assertNotIn('P',failed)


if __name__=='__main__':
    unittest.main()
