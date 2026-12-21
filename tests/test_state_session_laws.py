"""State session laws in history lines (scripts/state_session_laws.py). The JavaScript parser is checked against the
same fixture in tests/state-laws.cjs. Run: python3 -m unittest tests.test_state_session_laws"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import state_session_laws as S  # noqa: E402

FIX = os.path.join(os.path.dirname(__file__), 'fixtures', 'state_law_lines.json')


class Lines(unittest.TestCase):
    def p(self, st, t):
        return [(x[0], x[1], x[2], x[3]) for x in S.parse(st, t)]

    def test_fixture(self):
        for x in json.load(open(FIX, encoding='utf-8')):
            self.assertEqual([list(y) for y in S.parse(x['st'], x['text'])], x['want'], x['text'])

    def test_states(self):
        self.assertEqual(self.p('il', '(Source: P.A. 102-982, eff. 7-1-23; 103-605, eff. 7-1-24.)'),
                         [('pa-102-982', 'P.A. 102-982', 2021, 'a'), ('pa-103-605', 'P.A. 103-605', 2023, 'a')])
        self.assertEqual(self.p('tx', 'Added by Acts 1987, 70th Leg., 2nd C.S., ch. 32, art. 2, Sec. 1. Amended by Acts 1999, 76th Leg., ch. 1459, Sec. 8.'),
                         [('70-2cs-ch32', 'Acts 1987, 70th Leg., 2nd C.S., ch. 32', 1987, 'e'), ('76-ch1459', 'Acts 1999, 76th Leg., ch. 1459', 1999, 'a')])
        self.assertEqual(self.p('nc', '1971, c. 235, s. 1; c. 855; 2013-393, s. 3'),
                         [('1971-c235', '1971 N.C. Sess. Laws c. 235', 1971, 'e'), ('1971-c855', '1971 N.C. Sess. Laws c. 855', 1971, 'a'),
                          ('sl-2013-393', 'S.L. 2013-393', 2013, 'a')])
        self.assertEqual(self.p('ks', 'History: L. 1947, ch. 103, § 2; Repealed, L. 1975, ch. 47, § 1; July 1')[1][3], 'r')
        self.assertEqual(self.p('oh', 'Effective: October 6, 2026; Latest Legislation: House Bill 195 - 136th General Assembly'),
                         [('ga136-hb195', 'House Bill 195, 136th General Assembly', 2025, 'a')])
        self.assertEqual(self.p('wv', 'Acts, 2011, 4^th Ex. Sess., Ch. 1.'), [('2011-es4-ch1', 'Acts 2011 4th Ex. Sess., Ch. 1', 2011, 'e')])
        self.assertEqual(self.p('nv', 'Added to NRS by 1975, 1345'), [])

    def test_buckets_match_js(self):
        self.assertEqual(S.bucket('1947-ch103'), S.fnv('1947-ch103') % 64)


if __name__ == '__main__':
    unittest.main()
