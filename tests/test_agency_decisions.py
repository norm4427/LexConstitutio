"""Agency decisions build (scripts/build_agency_decisions.py) with made-up GovInfo records: MODS fields, decision type and
outcome from GAO's own words, contracting agencies from counsel lines, FAR and Comp. Gen. citations, and the output files.
Run: python -m unittest discover -s tests -p "test_agency_decisions.py" """
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_agency_decisions as B

MODS = """<mods><titleInfo>
<title>B-297215; B-297215.2, Systems Plus, Inc., December 16, 2005</title></titleInfo>
<classification authority="sudocs">GA 1.13:B-297215</classification>
<originInfo><dateIssued encoding="w3cdtf">2005-12-16</dateIssued></originInfo>
<abstract>   Protest of agency&apos;s evaluation is
   denied.</abstract><extension><docClass>COMPTROLLERDECISION</docClass></extension></mods>"""

PROTEST = """<html><body><pre>TITLE: B-297215; B-297215.2, Systems Plus, Inc., December 16, 2005
BNUMBER: B-297215; B-297215.2
   DOCUMENT FOR PUBLIC RELEASE
   The decision issued on the date below was subject to a GAO Protective
   Order.

   Decision

   Matter of: Systems Plus, Inc.

   File: B-297215; B-297215.2

   Dennis Adelson, Esq., Department of Labor, and Kenneth Dodds, Esq., Small
   Business Administration, for the agencies.

   DIGEST

   Protest of agency's evaluation is denied.

   DECISION

   Systems Plus protests the award. See FAR sec. 15.404-1(a); FAR sec. 52.212-2.
   We deny the protest.

   See Acme Corp., B-290599, Jan. 1, 2002, and 74 Comp. Gen. 12.
   The protest is denied.
</pre></body></html>"""


class Parse(unittest.TestCase):
    def test_mods(self):
        m = B.mods_fields(MODS)
        self.assertEqual(m['date'], '2005-12-16')
        self.assertEqual(m['digest'], "Protest of agency's evaluation is denied.")
        self.assertEqual(m['cls'], 'COMPTROLLERDECISION')
        self.assertTrue(m['title'].startswith('B-297215; B-297215.2, Systems Plus'))

    def test_protest(self):
        r = B.parse_decision('GAOREPORTS-B-297215', MODS, PROTEST.encode())
        self.assertEqual(r['bn'], ['B-297215', 'B-297215.2'])
        self.assertEqual(r['party'], 'Systems Plus, Inc.')
        self.assertEqual(r['type'], 'protest')
        self.assertEqual(r['outcome'], 'denied')
        self.assertEqual(r['agencies'], ['labor', 'sba'])
        self.assertEqual(r['far'], ['15.404-1', '52.212-2'])
        self.assertEqual(r['cites'], ['B-290599'])
        self.assertEqual(r['cg'], ['74 Comp. Gen. 12'])
        self.assertTrue(r['redacted'])
        self.assertTrue(r['html'])

    def test_outcomes(self):
        o = lambda body, kind='protest': B.outcome('DIGEST\n\nx\n\nDECISION\n\n' + body, kind)
        self.assertEqual(o('We sustain the protest.'), 'sustained')
        self.assertEqual(o('The protest is dismissed.'), 'dismissed')
        self.assertEqual(o('We sustain the protest in part and deny it in part.\nThe protest is sustained in part and denied in part.'), 'mixed')
        self.assertEqual(o('We recommend that the agency reimburse Chant its protest costs.'), 'costs')
        self.assertEqual(o('We deny the request for reconsideration.', 'recon'), 'denied')
        self.assertEqual(o('We modify our prior decision.', 'recon'), 'modified')
        self.assertEqual(o('Nothing said plainly.'), '')
        self.assertEqual(o('We deny the claim.', 'claim'), '')

    def test_types(self):
        t = lambda dig, body='': B.decision_type('DIGEST\n\n' + dig + '\n\nDECISION\n\n' + body, dig)
        self.assertEqual(t('The agency may use its salaries and expenses appropriation for the dinner.'), 'approp')
        self.assertEqual(t('Employee may be reimbursed for relocation expenses.'), 'claim')
        self.assertEqual(t('Request for reconsideration of decision denying protest is denied.'), 'recon')
        self.assertEqual(t('Something else.'), 'other')

    def test_pdf_only_and_party_from_title(self):
        r = B.parse_decision('GAOREPORTS-B-227683-2', MODS.replace('B-297215; B-297215.2, ', 'B-227683.2, '), b'')
        self.assertFalse(r['html'])
        self.assertEqual(r['bn'], ['B-227683.2'])
        self.assertEqual(r['party'], 'Systems Plus, Inc.')

    def test_build(self):
        a = B.parse_decision('GAOREPORTS-B-297215', MODS, PROTEST.encode())
        b = dict(a, pkg='GAOREPORTS-B-290599', bn=['B-290599'], date='2002-01-01', outcome='sustained', cites=[])
        with tempfile.TemporaryDirectory() as d:
            I = B.build([a, b], [[16, '1936', 'p', 'd']], out=d, built='2026-12-20')
            self.assertEqual(I['gao']['total'], 2)
            self.assertEqual(I['gao']['years'], {'2002': [1, 1, 0, 0], '2005': [1, 0, 1, 0]})
            with open(os.path.join(d, 'gao', '2005.js')) as f:
                s = f.read()
            self.assertTrue(s.startswith('window.AG_GAO=window.AG_GAO||{};window.AG_GAO[2005]='))
            rows = json.loads(s[s.index(']=') + 2:].rstrip(';'))
            self.assertEqual(rows[0][8], ['B-290599'])
            self.assertEqual(len(rows[0]), 13)
            with open(os.path.join(d, 'gao', 'bnum.js')) as f:
                bm = json.loads(f.read().split('=', 1)[1].rstrip(';'))
            self.assertEqual(bm['B-297215.2'], [2005, 'GAOREPORTS-B-297215'])
            self.assertEqual(len(I['directory']), 13)


if __name__ == '__main__':
    unittest.main()
