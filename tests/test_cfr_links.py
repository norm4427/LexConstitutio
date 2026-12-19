"""Annual CFR editions (scripts/build_cfr_editions.py) and CFR citations in opinions (scripts/build_cfr_links.py).
Run: python -m unittest discover -s tests -p "test_cfr_links.py"   (no network)"""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_cfr_editions as ed  # noqa: E402
import build_cfr_links as links  # noqa: E402


class Editions(unittest.TestCase):
    def test_ranges(self):
        R = ed.ranges
        self.assertEqual(R('Parts 50 to 51'), [[50, 51]])
        self.assertEqual(R('PARTS 1 TO 49'), [[1, 49]])
        self.assertEqual(R('Parts 1200 to End'), [[1200, ed.END]])
        self.assertEqual(R('Part 52 (§§\u200952.01 to 52.1018)'), [[52, 52]])
        self.assertEqual(R('§§ 1.0-1 to 1.60', '26'), [[1, 1]])
        self.assertEqual(R('Chapter 1 (Parts 1 to 51)', '48'), [[1, 51]])
        self.assertEqual(R('Chapters 3 to 6', '48'), [[300, 699]])
        self.assertEqual(R('Chapter 29 to End', '48'), [[2900, ed.END]])
        self.assertEqual(R('Chapter 101', '41'), [[101, 101]])
        self.assertEqual(R('Chapter I'), [])
        self.assertEqual(R(''), [])

    def test_dates(self):
        self.assertEqual(ed.iso('As of July 1, 2019'), '2019-07-01')
        self.assertEqual(ed.iso('Revised as of January 1, 2004'), '2004-01-01')
        self.assertEqual(ed.iso('Revised as of Oct. 1, 1998'), '1998-10-01')
        self.assertEqual(ed.iso('no date'), '')

    def test_title_page(self):
        head = '<CFRDOC><AMDDATE>Mar. 8, 2019</AMDDATE><FMTR><TITLEPG><TITLENUM>Title 40</TITLENUM><PARTS>Parts 50 to 51</PARTS>' \
               '<REVISED>Revised as of July 1, 2019</REVISED><DATE>As of July 1, 2019</DATE></TITLEPG>'
        self.assertEqual(ed.tag(head, 'PARTS'), 'Parts 50 to 51')
        self.assertEqual(ed.iso(ed.tag(head, 'DATE')), '2019-07-01')


class Citations(unittest.TestCase):
    PARTS = {'40': {'50', '52', '17'}, '29': {'1910', '541'}, '16': {'3'}}

    def hits(self, text):
        return {k: (v[0], sorted(v[1])) for k, v in links.scan(text, self.PARTS).items()}

    def test_forms(self):
        self.assertEqual(self.hits('See 40 C.F.R. § 52.21(b)(1) (2019).'), {'40/52': (1, ['52.21'])})
        self.assertEqual(self.hits('29 C. F. R. pt. 1910 and 29 CFR §541.203.'), {'29/1910': (1, []), '29/541': (1, ['541.203'])})
        self.assertEqual(self.hits('40 CFR Part 50, and 40 CFR 50.1.'), {'40/50': (2, ['50.1'])})

    def test_lists_and_ranges(self):
        self.assertEqual(self.hits('See 16 CFR §§3.21–3.56 (2021).'), {'16/3': (1, ['3.21', '3.56'])})
        self.assertEqual(self.hits('40 CFR §§ 50.1, 50.2 and 52.21.'), {'40/50': (1, ['50.1', '50.2']), '40/52': (1, ['52.21'])})

    def test_checks(self):
        self.assertEqual(self.hits('35 CFR 1.1 and 40 CFR 9999.1 and 51 CFR 2.'), {})   # reserved title, unknown part, no title 51
        self.assertEqual(self.hits('42 U.S.C. § 7401'), {})

    def test_sentence(self):
        t = 'The Act says so. See 40 C.F.R. § 50.1 (2020). Next sentence here.'
        a = t.index('40 C.F.R.')
        self.assertEqual(links.sentence(t, a, a + 18), 'See 40 C.F.R. § 50.1 (2020).')

    def test_years(self):
        self.assertEqual(links.year_of('scdb/1946-001'), 1946)
        self.assertEqual(links.year_of('2016/14-1538'), 2016)
        self.assertEqual(links.year_of('1900-1940/188us321'), 1940)


if __name__ == '__main__':
    unittest.main()
