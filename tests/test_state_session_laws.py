"""State session laws in history lines (scripts/state_session_laws.py). The JavaScript parser is checked against the
same fixture in tests/state-laws.cjs. Run: python3 -m unittest tests.test_state_session_laws"""
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import state_session_laws as S  # noqa: E402

FIX = os.path.join(os.path.dirname(__file__), 'fixtures', 'state_law_lines.json')
# real history items with the link the state's code prints beside them (Minnesota Statutes, Code of Virginia, California
# Codes, from the site's mirror Dec 23, 2026); 'same' says whether the printed link is the one links.json builds
LINKFIX = os.path.join(os.path.dirname(__file__), 'fixtures', 'state_law_links.json')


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

    def test_links_on_real_laws(self):
        def norm(u):
            u = re.sub(r'^http://', 'https://', u.strip().split('#')[0])
            return re.sub(r'\+hil$', '', re.sub(r'^https://(legacylis|lis)\.virginia\.gov/cgi-bin', 'https://legacylis.virginia.gov/cgi-bin', u, flags=re.I))
        F = json.load(open(LINKFIX, encoding='utf-8'))
        for x in F:
            P = S.parse(x['st'], x['text'])
            if x['st'] == 'ca':
                got = next((S.ca_link(law, y, x['text'], b, x['printed']) for law, _, y, _, _, b in P if S.ca_link(law, y, x['text'], b, x['printed'])), '')
            else:
                got = S.law_link(x['st'], P[0][0], P[0][2])
            self.assertEqual(got, x['link'], x['text'])
            self.assertEqual(bool(got) and got == norm(x['printed']), x['same'], x['text'])
        self.assertGreaterEqual(sum(x['same'] for x in F), 180)

    def test_link_patterns(self):
        self.assertEqual(S.law_link('mn', '2010-c240', 2010), 'https://www.revisor.mn.gov/laws/2010/0/240/')
        self.assertEqual(S.law_link('mn', '1sp2019-c4', 2019), 'https://www.revisor.mn.gov/laws/2019/1/4/')
        self.assertEqual(S.law_link('mn', 'ex1959-c85', 1959), 'https://www.revisor.mn.gov/laws/1959/1/85/')
        self.assertEqual(S.law_link('va', '2005-c839', 2005), 'https://legacylis.virginia.gov/cgi-bin/legp604.exe?051+ful+CHAP0839')
        self.assertEqual(S.law_link('va', '1962-c584', 1962), '')       # before the Legislative Information System
        self.assertEqual(S.law_link('va', '2025-c140', 2025), '')       # bill pages from 2025 need the bill number
        # states confirmed by the Dec 24, 2026 link check are used by the build
        self.assertEqual(S.law_link('wi', '2023-a19', 2023), 'https://docs.legis.wisconsin.gov/2023/related/acts/19')
        self.assertEqual(S.law_link('mi', '2024-act12', 2024), 'https://www.legislature.mi.gov/documents/2023-2024/publicact/pdf/2024-PA-0012.pdf')
        self.assertEqual(S.law_link('nj', '2023-c1', 2023), 'https://pub.njleg.gov/bills/2022/PL23/1_.PDF')
        # untested candidates are never used by the build
        self.assertEqual(S.law_link('dc', 'law-23-16', 2020), '')
        C = S.load_links(status=('candidate',))
        self.assertEqual(S.law_link('dc', 'law-23-16', 2020, C), 'https://code.dccouncil.gov/us/dc/council/laws/23-16')
        self.assertEqual(S.law_link('fl', 'ch-2001-45', 2001, C), 'https://laws.flrules.org/2001/45')
        self.assertEqual(S.law_link('fl', 'ch-81-142', 1981, C), '')

    def test_ca_bill_link(self):
        line = 'Amended (as amended by Stats. 2024, Ch. 497, Sec. 3) by Stats. 2025, Ch. 67, Sec. 2. (AB 1170) Effective January 1, 2026.'
        u = 'https://leginfo.legislature.ca.gov/faces/billNavClient.xhtml?bill_id=202520260AB1170'
        P = S.parse('ca', line)
        self.assertEqual([S.ca_link(law, y, line, b, u) for law, _, y, _, _, b in P], ['', u])
        self.assertEqual(S.ca_link('2009-es3-ch18', 2009, 'Stats. 2009, 3rd Ex. Sess., Ch. 18. (SB 89)', 37, u), '')

    def test_buckets_match_js(self):
        self.assertEqual(S.bucket('1947-ch103'), S.fnv('1947-ch103') % 64)


if __name__ == '__main__':
    unittest.main()
