"""Hearings for the bills that did not become law (scripts/build_bill_hearings.py, and how build_failed_bills.py adds
them): reading GovInfo's MODS record of a printed hearing, grouping hearings by bill, and the stage and flags a bill
gets from a hearing. Run: python3 -m unittest tests.test_bill_hearings"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_bill_hearings as H  # noqa: E402
import build_failed_bills as B  # noqa: E402

FIX = os.path.join(HERE, 'fixtures', 'chrg')


def rec(pkg):
    with open(os.path.join(FIX, pkg + '.xml'), 'rb') as f:
        return H.parse(pkg, f.read())


class Parse(unittest.TestCase):
    def test_legislative_hearing(self):
        r = rec('CHRG-118hhrg51692')
        self.assertEqual(r['c'], 118)
        self.assertTrue(r['t'].startswith('LEGISLATIVE HEARING ON H.R. 1246'))
        self.assertEqual(r['d'], ['2023-03-24'])
        self.assertEqual(r['cm'], [['H', 'Committee on Natural Resources', 'Subcommittee on Indian and Insular Affairs']])
        self.assertEqual(r['pg'], 28)
        self.assertFalse(r['nom'])
        self.assertIn([118, 'hr', 1246, 'C'], r['b'])     # on the cover
        self.assertIn([118, 'hr', 1532, 'C'], r['b'])
        self.assertIn([118, 's', 108, 'B'], r['b'])       # only in the text
        self.assertNotIn([118, 's', 108, 'C'], r['b'])

    def test_markup(self):
        r = rec('CHRG-118hhrg51804')
        self.assertIn('MARK-UP OF H.R. 140', r['t'])
        self.assertEqual({(c, t, n) for c, t, n, x in r['b'] if x == 'C'}, {(118, 'hr', 140), (118, 'hr', 1162)})

    def test_mend_line_breaks(self):
        words = {'REHABILITATION', 'SERVICES', 'AFRICAN', 'AMERICAN'}
        self.assertEqual(H.mend('VA BLIND REHABILI- TATION SERVICES', words), 'VA BLIND REHABILITATION SERVICES')
        self.assertEqual(H.mend('AFRICAN- AMERICAN HISTORY', words), 'AFRICAN-AMERICAN HISTORY')
        self.assertEqual(H.mend('VA-DOD COLLABORATION', words), 'VA-DOD COLLABORATION')

    def test_committee_label(self):
        self.assertEqual(H.committee_label(rec('CHRG-118hhrg51692')),
                         'House Committee on Natural Resources, Subcommittee on Indian and Insular Affairs')
        self.assertEqual(H.committee_label({'cm': [['S', 'Special Committee on Aging', '']]}), 'Special Committee on Aging')


class ByBill(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.path = os.path.join(self.d, 'hearings.jsonl')
        nom = {'id': 'CHRG-118shrg1', 'c': 118, 't': 'NOMINATION OF A JUDGE', 'd': ['2023-05-01'], 'ch': 'SENATE',
               'cm': [['S', 'Committee on the Judiciary', '']], 'b': [[118, 'hr', 1532, 'B']], 'nom': True, 'pg': 10}
        with open(self.path, 'w', encoding='utf-8') as f:
            for r in [rec('CHRG-118hhrg51692'), rec('CHRG-118hhrg51804'), nom]:
                f.write(json.dumps(r) + '\n')
        self.old = H.CACHE
        H.CACHE = self.path

    def tearDown(self):
        H.CACHE = self.old
        for f in os.listdir(self.d):
            os.remove(os.path.join(self.d, f))
        os.rmdir(self.d)

    def test_groups(self):
        b = H.by_bill(self.path)
        self.assertEqual([x[0] for x in b['118-hr-1246']['on']], ['CHRG-118hhrg51692'])
        self.assertEqual(b['118-hr-1246']['in'], [])                 # a cover bill is not listed again as "in"
        self.assertEqual([x[0] for x in b['118-s-108']['in']], ['CHRG-118hhrg51692'])
        self.assertEqual(b['118-s-108']['on'], [])
        self.assertEqual(b['118-hr-1532']['in'], [])                 # the nomination hearing is left out
        row = b['118-hr-140']['on'][0]
        self.assertEqual(row[:3], ['CHRG-118hhrg51804', 'FULL COMMITTEE BUSINESS MEETING: MARK-UP OF H.R. 140 AND H.R. 1162', '2023-02-28'])
        self.assertEqual(row[3], 'House Committee on Oversight and Accountability')

    def test_add_to_record(self):
        b = H.by_bill(self.path)
        r = {'id': '118-hr-1246', 'stage': 0, 'flags': []}
        B.add_hearings(r, b)
        self.assertEqual(r['stage'], 1)                              # a hearing on it is committee action
        self.assertEqual(r['flags'], ['heard', 'stage-from-hearing'])
        self.assertEqual(r['hear']['nin'], 0)
        r = {'id': '118-hr-1246', 'stage': 2, 'flags': ['vote']}
        B.add_hearings(r, b)
        self.assertEqual((r['stage'], r['flags']), (2, ['vote', 'heard']))
        r = {'id': '118-s-108', 'stage': 0, 'flags': []}
        B.add_hearings(r, b)
        self.assertEqual((r['stage'], r['flags'], r['hear']['nin']), (0, [], 1))   # a mention changes nothing
        r = {'id': '118-hr-9999', 'stage': 0, 'flags': []}
        B.add_hearings(r, b)
        self.assertNotIn('hear', r)

    def test_appropriations_cover(self):
        row = ['CHRG-108shrg39104111', 'DISTRICT OF COLUMBIA APPROPRIATIONS FOR FISCAL YEAR 2005', '2004-05-19', 'Senate Committee on Appropriations', 90]
        hear = {'108-s-2836': {'on': [row], 'in': []}, '108-s-2826': {'on': [row], 'in': []}}
        r = {'id': '108-s-2836', 'title': 'Crossroads of the American Revolution National Heritage Area Act of 2004', 'stage': 0, 'flags': []}
        B.add_hearings(r, hear)
        self.assertEqual((r['hear']['on'], r['hear']['nin'], r['stage'], r['flags']), ([], 1, 0, []))
        r = {'id': '108-s-2826', 'title': 'District of Columbia Appropriations Act, 2005', 'stage': 0, 'flags': []}
        B.add_hearings(r, hear)
        self.assertEqual((len(r['hear']['on']), r['stage']), (1, 1))

    def test_index_letters(self):
        # the page reads the first letter of each flag (docs/app-failed-bills.js: h and s)
        self.assertEqual(''.join(f[0] for f in ['amend', 'heard', 'stage-from-hearing']), 'ahs')


if __name__ == '__main__':
    unittest.main()
