"""Offline checks on feedback, the budget, and specific preserved output changes."""
from collections import Counter
from itertools import combinations
from random import Random
import unittest

from domains import load
from evaluate import cases
from replay import status
from search import ARMS, Search


class Feedback(unittest.TestCase):
    def test_directions(self):
        for truth, wrong, other in [('<p>a</p>', '<p>b</p>', '<p>c</p>'),
                                    ([['a','b']], [['a']], [['a'],['b']])]:
            for x, y, result in [(truth,truth,'='), (wrong,truth,'+'), (truth,wrong,'-'),
                                 (wrong,wrong,'x'), (wrong,other,'~')]:
                self.assertEqual(status({'want':truth}, x, y), result)

    def test_markup(self):
        p = '<p>a b</p>'
        self.assertEqual(status({'want':p}, p, '<p>a\nb</p>\n'), '=')
        code = '<pre><code>  x</code></pre>'
        self.assertEqual(status({'want':code}, code, code.replace('  x','x')), '-')


class Selection(unittest.TestCase):
    def setUp(self):
        self.inputs = {i: dict(fields=dict(x=i%2, y=i%3, z=i//3), family=i//2, contract=i%2)
                       for i in range(12)}
        self.search = Search(self.inputs, [1,2,3,4], [0,3,2,6], 0)

    def test_static_and_unchanged(self):
        for seed in range(4):
            for arm in ARMS:
                picks = list(self.search.run(arm, lambda _: '=', seed))
                self.assertEqual(len(set(picks)),4)
                if arm != 'D':
                    self.assertEqual(picks,list(self.search.run(arm,lambda _: '+',seed)))
            self.assertEqual(list(self.search.run('D',lambda _: 'x',seed)),
                             list(self.search.run('S',lambda _: '=',seed)))

    def test_callback_prefix(self):
        for results in ('+=-x', '~++=', '-x=='):
            requested = []
            def observe(k):
                self.assertNotIn(k,requested)
                requested.append(k)
                return results[len(requested)-1]
            trace = self.search.run('D',observe)
            self.assertEqual(list(trace),requested)
            for b in range(1,5):
                answers = iter(results[:b])
                short = self.search.run('D',lambda _:next(answers),budget=b)
                self.assertEqual(list(short.items()),list(trace.items())[:b])
        with self.assertRaises(ValueError):
            self.search.run('D',lambda _:'?')

    def test_pairwise_gain(self):
        pairs = {k:set(combinations(sorted(x['fields'].items()),2)) for k,x in self.inputs.items()}
        for seed in range(5):
            pool = list(pairs)
            Random(seed).shuffle(pool)
            chosen, covered = [], set()
            for i in range(4):
                k = 0 if not i else max(pool,key=lambda item:len(pairs[item]-covered))
                covered.update(pairs[k])
                pool.remove(k)
                chosen.append(k)
            self.assertEqual(chosen,list(self.search.run('C',lambda _:'=',seed)))


class Evidence(unittest.TestCase):
    def test_population(self):
        outcomes, opportunities = Counter(), Counter()
        for rev,key,ids,focus,h,f,a,sign,p,m,left in cases():
            outcomes.update(sign.values())
            opportunities[bool(p),bool(m)] += 1
            self.assertTrue(a in focus and p <= focus and not p & m)
        self.assertEqual(outcomes,{'=':53533, 'x':3821, '~':110, '+':1354, '-':82})
        self.assertEqual(opportunities,{(True,False):49,(False,True):3,(True,True):8,(False,False):7})

    def test_release_text_loss_and_transient_regression(self):
        data = load('corpus.json')['inputs']
        tags = load('tags.json')
        raw = load('observations.json')
        for case,k,after in [('018bb6c','m233.tab','-'),('e5696e5','m5.outside','=')]:
            self.assertEqual(status(data[k],*raw[case][k]),'-')
            self.assertEqual(status(data[k],*(v['out'][k] for v in tags[case])),after)
        self.assertIn('ar\naz\nfoo',tags['018bb6c'][1]['out']['m233.tab'])


if __name__ == '__main__':
    unittest.main()
