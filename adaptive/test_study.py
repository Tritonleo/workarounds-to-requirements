"""Counterexample search invariants and evidence checks. No network or external programs."""
import csv
import unittest

from cases import DATA, examples_by_id, tasks
from markup import normal
from selector import ARMS, atoms
from study import pool, experiments


class Checks(unittest.TestCase):
    def test_legal_pairs(self):
        rows = {0: {'x':0,'y':1}, 1: {'x':1,'y':0}}
        covered = set().union(*(atoms(x,2) for x in rows.values()))
        self.assertEqual(len(covered), 2)
        self.assertNotIn((('x',1),('y',1)), covered)

    def test_choice_uses_only_observations_so_far(self):
        env = pool(192)
        for arm in ARMS:
            log = []
            history = env.run(arm, lambda k: (log.append(k), int(len(log) == 2))[1])
            self.assertEqual(list(history), log)
            self.assertEqual(len(log), 4)
            for j in range(1,5):
                shorter = env.run(arm, lambda k: history[k], budget=j)
                self.assertEqual(list(shorter), log[:j])

    def test_feedback_has_effect(self):
        env = pool(571)
        self.assertEqual(env.run('A', lambda k: 0), env.run('P', lambda k: 0))
        self.assertNotEqual(list(env.run('A', lambda k: int(k == 588))), list(env.run('A', lambda k: 0)))
        for arm in ('U','C','P','R'):
            self.assertEqual(list(env.run(arm, lambda k: 1)), list(env.run(arm, lambda k: 0)))

    def test_target_only_cannot_improve_first_hit(self):
        for t in tasks():
            env = pool(t['start'])
            for seed in range(4):
                hits = []
                for arm in ('P','A'):
                    d = env.run(arm, lambda k: int(k in t['targets']), seed)
                    hits.append(next((i for i,b in enumerate(d.values(),1) if b), 0))
                self.assertEqual(*hits)

    def test_markup(self):
        self.assertEqual(normal('<p>a &amp; b<br />\n</p>'), normal('<p>a & b<br></p>'))
        self.assertNotEqual(normal('<code> a</code>'), normal('<code>a</code>'))
        self.assertNotEqual(normal('<p>a\u00a0b</p>'), normal('<p>a b</p>'))
        self.assertNotEqual(normal('<a href="foo">x</a>'), normal('<a href="bar">x</a>'))
        self.assertNotEqual(normal(None), normal(''))

    def test_cohorts(self):
        with (DATA/'screen.csv').open(encoding='utf8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len({r['sha'] for r in rows}), 264)
        self.assertEqual(sum(r['status'] in ('review','no-change') for r in rows),137)
        self.assertFalse(any(r['status']=='unavailable' for r in rows))
        self.assertEqual(len(examples_by_id()), 543)
        cases = list(experiments())
        commits = {t['case'] for t in cases if t['cohort']=='commit'}
        tags = {t['case'] for t in cases if t['cohort']=='release'}
        self.assertTrue(tags < commits)
        self.assertEqual((len(commits),len(tags)), (20,12))
        for t in cases:
            self.assertTrue(set(t['targets']) <= t['before'].keys()-t['after'].keys())
            self.assertTrue(set(t['targets']) <= set(pool(t['start']).ids))

    def test_marginal(self):
        env = pool(253)
        chosen = env.run('C', lambda k: 0)
        left = env.atoms[2].copy()
        covered = set()
        for k in chosen:
            self.assertEqual(len(left[k]-covered), max(len(x-covered) for x in left.values()))
            covered.update(left.pop(k))


if __name__ == '__main__':
    unittest.main()
