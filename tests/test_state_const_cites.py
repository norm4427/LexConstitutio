"""scripts/build_state_const_cites.py: which constitution and section an opinion cites, and the passage shown.
    python -m unittest discover -s tests -p test_state_const_cites.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_state_const_cites as b  # noqa: E402

KEYS = b.load_keys()


def found(st, text, date='2005-01-01', kind='majority'):
    return {k: v[0] for k, v in b.scan_case(st, [(kind, [text])], date, KEYS[st]).items()}


class Cites(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(found('il', 'Ill. Const. 1970, art. I, § 6. Section 13 of article IV of the Illinois Constitution of 1970 bars it.'), {'I-6': 1, 'IV-13': 1})
        self.assertEqual(found('ma', 'It violates art. 12 of the Massachusetts Declaration of Rights. We construe art. 12 broadly.'), {'P1-12': 2})
        self.assertEqual(found('nh', 'N.H. CONST. pt. I, art. 15; and Part II, Article 73-a.'), {'I-15': 1, 'II-73-a': 1})
        self.assertEqual(found('vt', 'Chapter I, Article 11 of the Vermont Constitution. Article 11 protects privacy.'), {'I-11': 2})
        self.assertEqual(found('nj', 'N.J. Const. art. VI, § 2, ¶ 3; N.J. Const. art. I, par. 7.'), {'VI-2.3': 1, 'I-7': 1})
        self.assertEqual(found('va', 'Va. Const. art. I, § 11.'), {'I-11': 1})

    def test_other_numberings(self):
        self.assertEqual(found('ky', 'Section 2 of the Kentucky Constitution forbids it.'), {'2': 1})
        self.assertEqual(found('al', 'Section 45, Ala. Const. 1901, limits a bill to one subject.'), {'IV-45': 1})
        self.assertEqual(found('mt', 'Article II, Section 10 of the Montana Constitution.'), {'II-100': 1})
        self.assertEqual(found('md', 'Article 24 of the Maryland Declaration of Rights.'), {'DR-24': 1})
        self.assertEqual(found('ks', 'Section 10 of the Kansas Constitution Bill of Rights.'), {'BR-10': 1})
        self.assertEqual(found('wv', 'W. Va. Const. art. III, § 10.'), {'III-10': 1})
        self.assertEqual(found('ca', 'Calif. Const., art. I, § 13.'), {'I-13': 1})
        self.assertEqual(found('or', 'Ore. Const. art. I, § 9.'), {'I-9': 1})
        self.assertEqual(found('va', 'W. Va. Const. art. III, § 1.'), {})

    def test_recitals(self):
        self.assertEqual(found('ca', 'Retired judge, assigned by the Chief Justice pursuant to article VI, section 6 of the California Constitution.'), {})
        self.assertEqual(found('fl', 'We have jurisdiction. Art. V, § 3(b)(3), Fla. Const. The search violated article I, section 12, Florida Constitution.'), {'I-12': 1})

    def test_renumbered(self):
        t = 'Article VII, section 1, Constitution of Nebraska.'
        self.assertEqual(found('ne', t, '1968-01-01'), {})
        self.assertEqual(found('ne', t, '1990-01-01'), {'VII-1': 1})
        self.assertEqual(found('pa', 'as in Pa. Const. art. 5, § 16 (1874).', '1979-01-01'), {})

    def test_suffixes(self):
        self.assertEqual(found('il', "Ill. Const. 1970, art. I, § 8.1 (crime victims' rights)."), {'I-8.1': 1})
        self.assertNotIn('I-8', found('va', 'Va. Const. art. I, § 8-A.'))

    def test_scanned_numerals(self):
        self.assertEqual(found('ga', 'Ga. Const. of 1983, Art. VI, Sec. II, Par. Ill.'), {'VI-2.3': 1})

    def test_other_constitutions(self):
        self.assertEqual(found('va', 'the Commerce Clause, U.S. Const. art. I, § 8, and nothing in the Virginia Constitution'), {})
        self.assertEqual(found('sc', 'S.C. Const. art. I, § 10; N.C. Const. art. I, § 20.'), {'I-10': 1})
        self.assertEqual(found('va', 'under article III, § 10 of the West Virginia Constitution'), {})
        self.assertEqual(found('ma', 'the due process clause of art. 14 of the Amendments to the Constitution of the United States'), {})
        self.assertEqual(found('ma', 'the Fourth Amendment, art. 14, and G. L. c. 276, § 2, require'), {})
        self.assertEqual(found('ma', 'art. 8 of the Amendments to the Constitution of the Commonwealth provides'), {'AM-8': 1})

    def test_older_constitutions(self):
        self.assertEqual(found('il', 'section 13 of article IV of the 1870 constitution'), {})
        self.assertEqual(found('ga', 'Art. I, Sec. I, Par. I, of the Georgia Constitution of 1976'), {})
        self.assertEqual(found('va', 'Va. Const. art. I, § 11.', '1972-01-01'), {})
        self.assertEqual(found('va', 'Article I, § 11 of the 1971 Constitution of Virginia.', '1972-01-01'), {'I-11': 1})
        # South Carolina renumbered article I in 1971; article III kept its numbers
        self.assertEqual(found('sc', 'Article I, Section 5 of the South Carolina Constitution', '1955-01-01'), {})
        self.assertEqual(found('sc', 'Article III, Section 17 of the South Carolina Constitution', '1955-01-01'), {'III-17': 1})
        self.assertEqual(found('nh', 'Const., Part II, art. 75 [76]'), {})

    def test_passage(self):
        t = 'The first point fails. A search needs a warrant. N.H. CONST. pt. I, art. 19. The next point is different.'
        a = t.index('pt. I')
        self.assertEqual(b.passage(t, a, a + 14), 'A search needs a warrant. N.H. CONST. pt. I, art. 19.')
        long = 'word ' * 300 + 'under Part I, Article 19 of our constitution ' + 'word ' * 300
        a = long.index('Part I')
        p = b.passage(long, a, a + 18)
        self.assertTrue(p.startswith('… word') and p.endswith('word …') and 'Part I, Article 19' in p and len(p) < 450)

    def test_dedupe(self):
        r = [['1', '2001-06-08', 'Powell v. Commonwealth', '261 Va. 512', 1, 1, 9, 's', '001'], ['2', '2001-06-08', 'Powell v. Com.', '552 S.E.2d 344', 1, 1, 0, 's', '001; 002'],
             ['3', '2001-06-08', 'Doe v. Roe', '', 1, 1, 0, 's', '9']]
        self.assertEqual(sorted(x[0] for x in b.dedupe(r)), ['1', '3'])


if __name__ == '__main__':
    unittest.main()
