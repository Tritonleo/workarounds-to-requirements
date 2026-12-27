"""No GUI or external data needed for the contract and scoring checks."""
import unittest

from analyze import BASE, hydrate, relaxed, failed_rows
from generate import DOMAINS, TOPICS, after, suites, space, coverage, greedy
from messages import make_prompt, violates
from hindsight import minimum_cover
from reference import judge, mismatch


class Contract(unittest.TestCase):
    def test_greedy_has_best_marginal_gain(self):
        for d in DOMAINS:
            pool = list(space(d))
            selected = greedy(d, pool)
            self.assertEqual(len(set(selected)), 4)
            self.assertEqual(selected, suites(d)['G'])
            seen = set()
            for case in selected:
                gain = len(coverage(d, case)-seen)
                self.assertEqual(gain, max(len(coverage(d, c)-seen) for c in pool))
                seen.update(coverage(d, case))
                pool.remove(case)

    def test_single_edit_preserves_bonus_or_neighbors(self):
        for d in DOMAINS:
            for v, op in space(d):
                w, flag = after(d, (v, op))
                if op == 'flag':
                    self.assertEqual((v, 1), (w, flag))
                elif d == 'TA':
                    self.assertEqual([w[0], w[2]], [v[0], v[2]])
                    self.assertEqual(w[3]-sum(w[:3]), v[3]-sum(v[:3]))
                    self.assertEqual(abs(w[1]-v[1]), 1)
                else:
                    self.assertEqual(sum(a != b for a,b in zip(v,w,strict=True)), 1)
                    self.assertEqual(len(w), len(set(w)))

    def test_metadata_and_columns(self):
        case = ((0,1,2), 'flag')
        cols = ('fixture','fixture@example.org','Fish','No',', '.join(TOPICS[:3]),'4','2025-05-06','2')
        self.assertEqual(mismatch('REG','quoted',case,0,cols), '')
        self.assertEqual(mismatch('REG','comma',case,0,cols+('junk',)), 'schema')
        self.assertEqual(mismatch('REG','comma',case,1,cols), 'metadata')
        self.assertEqual(mismatch('REG','comma',case,1,None), 'select_error')

    def test_hidden_view_detects_unmodified_grade_damage(self):
        case = ((39,20,36,100), 'edit')
        a = ('fixture','39','20','36','100','','No','')
        b = ('fixture','39','21','36','101','','No','')
        bad = ('fixture','39','21','21','101','','No','')
        self.assertEqual(judge('TA','entry',case,[(a,a),(b,b)]), [])
        self.assertEqual(judge('TA','entry',case,[(a,a),(b,bad)]), ['2.view.q3'])

    def test_log_and_choice(self):
        events = [[dict(wanted='0|0',observed='0|0')]]
        self.assertFalse(violates(events))
        events[0][0]['observed'] = 'file=ERR:columns,ui=0|0'
        self.assertTrue(violates(events))
        a,b = (make_prompt('REG',events,k).splitlines() for k in 'AB')
        self.assertEqual(a[:-1], b[:-1])
        self.assertNotEqual(a[-1], b[-1])
        self.assertEqual(relaxed(dict(judge='qwen', answer='B\n说明',pass_letter='B'))['reject'], 0)
        self.assertIsNone(relaxed(dict(judge='qwen', answer='AB',pass_letter='B'))['reject'])

    def test_retrospective_cover(self):
        self.assertEqual(minimum_cover([{'a','b'}, {'c'}, {'a','c'}, {'b'}]), (0,1))
        self.assertEqual(minimum_cover([set(), set()]), ())
        self.assertEqual(minimum_cover([{'a'}, {'a','b'}, {'b'}]), (1,))

    def test_snapshot_boundaries(self):
        for d in DOMAINS:
            data = hydrate(BASE/'results'/(d+'.json'))
            self.assertEqual(sum(bool(e) for e in data['paths'].values()), 7)
            if d == 'REG':
                self.assertEqual(len(failed_rows(data['paths']['comma'])), 75)
                self.assertFalse(data['paths']['pipe'])
            else:
                self.assertEqual(len(failed_rows(data['paths']['slider'])), 176)
                self.assertEqual(len(failed_rows(data['paths']['spin'])), 126)
                self.assertFalse(data['paths']['entry'])


if __name__ == '__main__':
    unittest.main()
