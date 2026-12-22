"""Bills that did not become law (scripts/build_failed_bills.py): reading a BILLSTATUS record, the stage a bill reached,
the file numbers the page uses, and the Statutes menu line the upload adds.
Run: python3 -m unittest tests.test_failed_bills"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_failed_bills as B  # noqa: E402
import build_authority_statements as AS  # noqa: E402

FIX = os.path.join(HERE, 'fixtures', 'billstatus')


def look():
    s = open(os.path.join(ROOT, 'docs', 'data', 'constitution.js'), encoding='utf-8').read()
    K = json.loads(re.search(r'window\.\w+\s*=\s*(\{.*\});?\s*$', s, re.S).group(1))
    return AS.clause_lookup(K['clauses'])


class Parse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.look = look()

    def rec(self, name, t):
        with open(os.path.join(FIX, name), 'rb') as f:
            return B.parse(118, t, f.read(), self.look)

    def test_amendment_proposal(self):
        r, law = self.rec('118-hjres-11.xml', 'hjres')
        self.assertIsNone(law)
        self.assertEqual(r['id'], '118-hjres-11')
        self.assertEqual(r['cite'], 'H.J.Res. 11')
        self.assertIn('amend', r['flags'])
        self.assertIn('vote', r['flags'])          # "Motion to Report Measure Defeated by the Yeas and Nays: 17 - 19."
        self.assertEqual(r['stage'], 1)            # a committee acted on it
        self.assertTrue(r['text'] and r['text'][0][2] == '118hjres11ih')
        self.assertTrue(all(len(x) == 4 for x in r['rel']))
        self.assertEqual([a[0] for a in r['actions']], sorted(a[0] for a in r['actions']))

    def test_passed_house(self):
        r, law = self.rec('118-hr-21.xml', 'hr')
        self.assertIsNone(law)
        self.assertEqual(r['stage'], 2)            # passed the House, referred in the Senate
        self.assertEqual(r['pa'], 'Energy')
        self.assertTrue(r['summary'] and r['summary']['t'])
        self.assertTrue(r['amdt'] and r['amdt'][0][0] == 'hamdt')
        self.assertFalse(any(a[1].startswith('DEBATE') for a in r['actions']))   # the Library's steps, not floor lines

    def test_stage_words(self):
        self.assertTrue(B.PASS_H.search('Passed/agreed to in House: On passage Passed by recorded vote: 221 - 205'))
        self.assertTrue(B.PASS_S.search('Passed/agreed to in Senate: Passed Senate without amendment by Unanimous Consent.'))
        self.assertTrue(B.VETO.search('Vetoed by President.'))
        self.assertTrue(B.VETO.search('Pocket Vetoed by President.'))
        self.assertFalse(B.PASS_H.search('Motion to Report Measure Defeated by the Yeas and Nays'))


class Files(unittest.TestCase):
    def test_bucket(self):
        # docs/app-failed-bills.js uses the same numbers (tests/failed-bills.cjs)
        self.assertEqual(B.bucket('118-hr-21'), B.fnv('118-hr-21') % 64)
        self.assertEqual(B.bucket('pl-117-58'), B.fnv('pl-117-58') % 64)
        self.assertEqual(B.fnv('pl-92-318') % 256, 78)   # the act pages' own check (tests/acts.cjs)

    def test_menu_line(self):
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, 'site-menu.js')
            shutil.copy(os.path.join(ROOT, 'docs', 'site-menu.js'), p)
            if "'#/bills'" in open(p, encoding='utf-8').read():
                self.skipTest('the page is already in the menu')
            self.assertTrue(B.add_menu_line(p))
            s = open(p, encoding='utf-8').read()
            self.assertEqual(s.count("'#/bills'"), 1)
            self.assertLess(s.index("'#/acts'"), s.index("'#/bills'"))
            self.assertIn(r"on: /^#\/bills?(\/|\?|$)/", s)
            self.assertFalse(B.add_menu_line(p))          # only once
        finally:
            shutil.rmtree(d)


if __name__ == '__main__':
    unittest.main()
