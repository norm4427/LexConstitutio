"""Kaplan-Meier and Term helpers of scripts/build_survival.py.  Run: python -m unittest discover -s tests -p test_survival.py"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import build_survival as B  # noqa: E402


class KaplanMeier(unittest.TestCase):
    def test_hand_worked(self):
        # 5 precedents: one overruled after 1 year, one still standing after 2, two overruled after 3, one standing after 5
        steps = B.kaplan_meier([(1, 1), (2, 0), (3, 1), (3, 1), (5, 0)])
        self.assertEqual([s[0] for s in steps], [1, 3])
        self.assertAlmostEqual(steps[0][1], 0.8)
        self.assertAlmostEqual(steps[1][1], 0.8 / 3)      # 3 at risk at year 3, 2 overruled
        self.assertEqual(steps[1][4], 3)
        for t, s, lo, hi, n in steps:
            self.assertTrue(0 <= lo <= s <= hi <= 1)

    def test_censoring_is_not_an_event(self):
        self.assertEqual(B.kaplan_meier([(4, 0), (9, 0)]), [])
        self.assertEqual(B.at([], 50), 1.0)

    def test_summary(self):
        rows = [(t, 1) for t in (5, 10, 20)] + [(100, 0)] * 97
        x = B.summarize(rows, 'o')
        self.assertEqual((x['n'], x['e'], x['q']), (100, 3, [5, 10, 20]))
        self.assertEqual(x['m'][1], [25, 300, 97])          # 3% within 25 years, in basis points; 97 still at risk
        self.assertEqual(x['t'], 100)
        self.assertNotIn('k', B.summarize(rows[:2] + rows[3:], 'o'))   # two events: no curve

    def test_term(self):
        self.assertEqual(B.term_of('1972/71-5139', 1973), 1972)
        self.assertEqual(B.term_of('scdb/1886-306', 1887), 1886)
        self.assertEqual(B.term_of('1850-1900/163us537', 1896), 1895)   # a span, not a Term
        self.assertEqual(B.term_of('1789-1850/5us137', 1803), 1802)


if __name__ == '__main__':
    unittest.main()
