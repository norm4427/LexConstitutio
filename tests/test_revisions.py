"""Tests for scripts/build_revisions.py (no network): what counts as a routine change, a layout artifact or a real edit,
and how the Court's Term pages are read. Run: python -m unittest tests.test_revisions"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import build_revisions as r  # noqa: E402

S = str.split


class Classify(unittest.TestCase):
    def test_routine(self):
        for a, b in [('598 U. S. ___,', '598 U. S. 175,'),                       # page filled in
                     ('ante, at 5', 'ante, at 582'),
                     ('(slip op., at 7)', ''),                                     # slip pin cite dropped
                     ('id., at (slip op., at 21),', 'ibid.'),
                     ('well- settled', 'well-settled'),                            # line-end hyphen
                     ('filed', 'fled'), ('fiat.', 'fat.'),                         # dropped ligature letters
                     ("itself.’”", "itself.' ”"),                                  # quote glyphs
                     ('(opinion of THOMAS,', '(opinion of Thomas,'),               # small capitals
                     ('No. 17–8151 [April 1, 2019]', '')]:
            self.assertEqual(r.classify(S(a), S(b)), 'r', (a, b))

    def test_layout(self):
        self.assertEqual(r.classify(S('Briefs of amici curiae urging affirmance were filed for the State'), []), 'x')
        self.assertEqual(r.classify(['equipment'], S('equip- Briefs of amici curiae were filed for X. ment')), 'x')
        self.assertEqual(r.classify(S('ALITO, J., concurring'), []), 'x')

    def test_edits(self):
        self.assertEqual(r.classify(['is'], ['are']), 'w')
        self.assertEqual(r.classify(S('(1971)).'), S('(1971); emphasis deleted).')), 'w')
        self.assertEqual(r.classify(S('United States,'), S('U. S.,')), 'w')
        self.assertEqual(r.classify(['state."'], ['state,"']), 'p')
        self.assertEqual(r.classify(['Attorney’s'], ["attorney's"]), 'p')

    def test_scrub_heads(self):
        ws = [(w, None) for w in S('the parties” Opinion of BREYER, J. 12 WASHINGTON STATE DEPT. OF LICENSING v. COUGAR DEN, INC. (internal')]
        self.assertEqual([w for w, _ in r.scrub(ws)], S('the parties” (internal'))
        ws = [(w, None) for w in S('THE CHIEF JUSTICE, joined by JUSTICE ALITO')]   # names in small capitals stay
        self.assertEqual(len(r.scrub(ws)), len(ws))

    def test_moved_text(self):
        a = [(w, 1) for w in S('one two three four five six seven eight nine ten')]
        b = [(w, 1) for w in S('one two three ten')]
        pool = r.grams([w for w, _ in a])
        ch = r.compare_stream(a, b, pool, pool)
        self.assertEqual([c[0] for c in ch], ['x'])                # still present elsewhere in the other version


class Pages(unittest.TestCase):
    ROW = ("<tr><td>12</td><td>2/25/25</td><td>23-621</td><td><a href='/opinions/24pdf/23-621_5ifl.pdf' title='x'>Lackey v. Stinnie</a></td>"
           "<td>JR</td><td><span>604 U.S. 192</span></td></tr>"
           "<tr><td>3</td><td>1/1/19</td><td>17-647</td><td><a href='/opinions/preliminaryprint/588US1PP_final.pdf#page=188'>Knick</a></td>"
           "<td>JR</td><td>588 U.S. 180</td></tr>")

    def test_rows(self):
        rows = r.term_rows(self.ROW, 24)
        self.assertEqual(rows[0], ('23-621', 'https://www.supremecourt.gov/opinions/24pdf/23-621_5ifl.pdf', '604 U.S. 192'))
        self.assertTrue(rows[1][1].endswith('588US1PP_final.pdf#page=188'))

    def test_kinds(self):
        slip = 'https://www.supremecourt.gov/opinions/18pdf/17-647_m648.pdf'
        self.assertEqual(r.slip_docket(slip), ('18', '17-647'))
        self.assertEqual(r.slip_docket('https://www.supremecourt.gov/opinions/22pdf/145orig_kjfl.pdf'), ('22', '145orig'))
        self.assertEqual(r.slip_docket('https://www.supremecourt.gov/opinions/24pdf/22-7466new_6479.pdf'), ('24', '22-7466'))
        self.assertIsNone(r.slip_docket('https://www.supremecourt.gov/opinions/20pdf/593us2r42_n7ip.pdf'))
        self.assertEqual(r.later_kind('https://www.supremecourt.gov/opinions/20pdf/593us2r42_n7ip.pdf', slip), 'pp')
        self.assertEqual(r.later_kind('https://www.supremecourt.gov/opinions/boundvolumes/587BV.pdf#page=23', slip), 'bv')
        self.assertEqual(r.later_kind('https://www.supremecourt.gov/opinions/18pdf/17-647_new_abcd.pdf', slip), 'rs')
        self.assertIsNone(r.later_kind(slip, slip))
        self.assertEqual(r.dkt_norm('145, Orig.'), '145orig')
        self.assertEqual(r.dkt_norm('22O145'), '145orig')


if __name__ == '__main__':
    unittest.main()
