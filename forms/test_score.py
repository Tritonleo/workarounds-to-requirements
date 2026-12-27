"""Small independent checks of classification, denominators, pairing and integrity."""
import json
import unittest

from score import BASE, accepted, contrast, decision, metrics
from audit import contradicts
from tasks import GOALS, orders, prompt


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replay = json.loads((BASE/'results/replay.json').read_text())
        cls.valid, _ = accepted(cls.replay)
        cls.probe = json.loads((BASE/'results/probe.json').read_text())

    def choose(self, goal, path, arm='T'):
        answer = 'X' if path == 'defer' else 'ABCDEF'[orders()['p1'].index(path)]
        return decision('example', dict(order='p1', goal=goal, answer=answer, arm=arm), self.valid)

    def test_mirror_hides_identity_without_execution(self):
        for index in '12':
            for arm in 'TBPC':
                for goal in GOALS:
                    p = prompt('p'+index, arm, goal, self.probe)
                    m = prompt('m'+index, arm, goal, self.probe)
                    self.assertEqual(p == m, arm != 'C')

    def test_acceptance_boundary(self):
        self.assertEqual(self.valid['N'], {'compact', 'wide', 'multi'})
        self.assertEqual(self.valid['E'], self.valid['N'])
        self.assertEqual(self.valid['S'], {'multi'})
        self.assertEqual(self.valid['A'] - self.valid['L'], {'attach'})
        self.assertEqual(self.valid['L'], {'wide', 'multi'})
        self.assertRaises(ValueError, accepted, self.replay[:-1])
        self.assertRaises(ValueError, accepted, self.replay+[self.replay[0]])
        # A single regression disqualifies the candidate even if all its triples pass.
        index = next(i for i, r in enumerate(self.replay) if r['kind'] == 1 and r['path'] == 'wide')
        rows = list(self.replay)
        rows[index] = dict(rows[index], exact=False)
        self.assertEqual(accepted(rows)[0]['L'], {'multi'})

    def test_probe_collision(self):
        data = json.loads((BASE/'results/stress.json').read_text())
        self.assertEqual(data['n'], 70)
        self.assertEqual(data['same_observations'], data['n'])
        self.assertTrue(data['same_probe'])
        for mode in ('multi', 'copy_error'):
            observed = data[mode]['probe']['visible']
            self.assertEqual(observed, self.probe['multi'])
            self.assertFalse(contradicts('S', observed))
            self.assertEqual(data[mode]['counts']['correct_lookup'], data['n'])
            self.assertEqual(data[mode]['counts']['full_task'], data['n'] if mode == 'multi' else 0)
        self.assertTrue(contradicts('L', self.probe['attach']))
        self.assertFalse(contradicts('A', self.probe['attach']))

    def test_denominators(self):
        rows = [self.choose(g, p) for g, p in zip(GOALS, ('multi', 'wide', 'lossy', 'defer', 'attach', 'defer'), strict=True)]
        m = metrics(rows)
        self.assertEqual((m['n'], m['decided'], m['feasible'], m['minimal']), (5, 4, 3, 2))
        self.assertEqual((m['slot_fp'], m['slot_neg'], m['slot_tp'], m['slot_pos']), (1, 4, 0, 1))
        self.assertEqual((m['change_fp'], m['change_neg'], m['change_tp'], m['change_pos']), (1, 3, 1, 2))
        self.assertEqual((m['faulty'], m['u_deferred'], m['u_total']), (1, 1, 1))

    def test_common_coverage(self):
        rows = [self.choose('A', 'compact'), self.choose('A', 'attach', 'C'),
                self.choose('N', 'compact'), self.choose('N', 'defer', 'C')]
        diff = contrast(rows, 'T')
        self.assertEqual((diff['pairs'], diff['both_decided']), (2, 1))
        self.assertEqual((diff['all_minimal_gain'], diff['all_minimal_loss']), (1, 1))
        self.assertEqual((diff['common_minimal_gain'], diff['common_minimal_loss']), (1, 0))
        self.assertRaises(ValueError, contrast, rows[:-1], 'T')


if __name__ == '__main__':
    unittest.main()
