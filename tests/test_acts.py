"""Source credits, short titles and law ids (scripts/usc_credits.py) and the helpers of scripts/build_acts.py.
Run: python3 -m unittest tests.test_acts"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import usc_credits as U  # noqa: E402
import build_acts as B  # noqa: E402

NB = '\u202f'


class Credits(unittest.TestCase):
    def test_title_ix(self):
        r = U.parse_credit(f'(Pub. L. 92–318, title IX, §{NB}901, June 23, 1972, <a href="x">86 Stat. 373</a>; Pub. L. 93–568, §{NB}3(a), '
                           f'Dec. 31, 1974, 88 Stat. 1862; Pub. L. 96–88, title III, §{NB}301(a)(1), title V, §{NB}507, Oct. 17, 1979, 93 Stat. 677, 692.)')
        self.assertEqual(r['base']['law'], 'pl-92-318')
        self.assertEqual(r['base']['parts'], ['title IX'])
        self.assertEqual(r['base']['sec'], '901')
        self.assertEqual(r['base']['date'], '1972-06-23')
        self.assertEqual(r['base']['stat'], '86 Stat. 373')
        self.assertIsNone(r['added'])
        self.assertEqual([a['law'] for a in r['am']], ['pl-93-568', 'pl-96-88'])
        self.assertEqual(r['am'][0]['sec'], '3(a)')
        self.assertEqual(r['am'][1]['parts'], ['title III'])

    def test_as_added(self):
        r = U.parse_credit('(June 19, 1934, ch. 652, title II, § 230, as added Pub. L. 104–104, title V, § 509, Feb. 8, 1996, 110 Stat. 137; '
                           'amended Pub. L. 105–277, div. C, title XIV, § 1404(a), Oct. 21, 1998, 112 Stat. 2681–739.)')
        self.assertEqual(r['base']['law'], '1934-06-19-ch652')
        self.assertEqual((r['base']['parts'], r['base']['sec']), (['title II'], '230'))
        self.assertEqual(r['added']['law'], 'pl-104-104')
        self.assertEqual((r['added']['parts'], r['added']['sec']), (['title V'], '509'))
        self.assertEqual(r['am'][0]['parts'], ['div. C', 'title XIV'])
        self.assertEqual(r['am'][0]['stat'], '112 Stat. 2681')

    def test_revised_statutes_and_positive_law(self):
        r = U.parse_credit('(R.S. § 1979; Pub. L. 96–170, § 1, Dec. 29, 1979, 93 Stat. 1284.)')
        self.assertEqual((r['base']['law'], r['base']['sec']), ('rs', '1979'))
        r = U.parse_credit('(Pub. L. 89–554, Sept. 6, 1966, 80 Stat. 393.)')
        self.assertEqual((r['base']['law'], r['base']['parts'], r['base']['sec']), ('pl-89-554', [], ''))

    def test_formerly_and_renumbered(self):
        r = U.parse_credit('(Pub. L. 91–513, title II, § 419, formerly § 405A, as added Pub. L. 98–473, title II, § 503(a), Oct. 12, 1984, '
                           '98 Stat. 2069; renumbered § 419 and amended Pub. L. 101–647, title X, §§ 1002(b), Nov. 29, 1990, 104 Stat. 4827.)')
        self.assertEqual(r['base']['sec'], '419')
        self.assertEqual(r['added']['law'], 'pl-98-473')
        self.assertEqual(r['am'][0]['verb'], 'renumbered')

    def test_law_ids(self):
        self.assertEqual(U.leg_key('pl-104-186'), '104-186')
        self.assertEqual(U.leg_key('1929-06-18-ch28'), '1929-06-18 ch. 28')
        self.assertEqual(U.congress_of('1972-06-23'), 92)
        self.assertEqual(U.congress_of('1871-04-20'), 42)
        self.assertEqual(U.congress_of('2025-01-02'), 118)
        self.assertEqual(U.congress_of('2025-01-03'), 119)
        self.assertEqual(U.part_slug(['div. A', 'title V']), 'div-a/title-v')


class ShortTitles(unittest.TestCase):
    def one(self, text):
        r = U.short_titles('<p>' + text + '</p>')
        self.assertEqual(len(r), 1, r)
        return r[0]

    def test_title_scope(self):
        r = self.one('Pub. L. 104–104, title V, § 501, Feb. 8, 1996, 110 Stat. 133, provided that: “This title may be cited as the ‘Communications Decency Act of 1996’.”')
        self.assertEqual((r['law'], r['parts'], r['scope'], r['names']), ('pl-104-104', ['title V'], 'title', ['Communications Decency Act of 1996']))

    def test_bracketed_code_title_is_not_the_scope(self):
        r = self.one('Pub. L. 100–259, § 1, Mar. 22, 1988, 102 Stat. 28, provided that: “This Act [enacting sections 1687 and 1688 of this title] may be cited as the ‘Civil Rights Restoration Act of 1987’.”')
        self.assertEqual((r['law'], r['scope'], r['parts']), ('pl-100-259', 'act', []))

    def test_renaming_names_the_other_law(self):
        r = self.one('Pub. L. 107–255, Oct. 29, 2002, 116 Stat. 1734, provided “That title IX of the Education Amendments of 1972 (20 U.S.C. 1681 et seq.; Public Law 92–318) '
                     '[title IX of Pub. L. 92–318, enacting this chapter] may be cited as the ‘Patsy Takemoto Mink Equal Opportunity in Education Act’.”')
        self.assertEqual((r['law'], r['parts']), ('pl-92-318', ['title IX']))

    def test_enacting_clause_of_an_older_act(self):
        r = self.one('Pub. L. 94–435, title III, § 305(a), Sept. 30, 1976, 90 Stat. 1397, added immediately following the enacting clause of act July 2, 1890, the following: “That this Act [this section and sections 2 to 7 of this title] may be cited as the ‘Sherman Act’.”')
        self.assertEqual(r['law'], 'date:1890-07-02')

    def test_section_one_is_the_whole_act(self):
        r = self.one('Pub. L. 107–110, § 1, Jan. 8, 2002, 115 Stat. 1425, provided that: “This title [probably means Pub. L. 107–110, see Tables for classification] may be cited as the ‘No Child Left Behind Act of 2001’.”')
        self.assertEqual((r['law'], r['scope']), ('pl-107-110', 'act'))

    def test_as_added_by_keeps_the_base_law(self):
        r = self.one('Pub. L. 90–321, title VI, § 601, as added by Pub. L. 91–508, title VI, § 601, Oct. 26, 1970, 84 Stat. 1127, provided that: “This title may be cited as the ‘Fair Credit Reporting Act’.”')
        self.assertEqual((r['law'], r['parts']), ('pl-90-321', ['title VI']))

    def test_possessive_and_two_names(self):
        r = self.one('Pub. L. 118–106, § 1, Oct. 4, 2024, 138 Stat. 1591, provided that: “This Act may be cited as the ‘Confirmation Of Congressional Observer Access Act of 2024’ or the ‘COCOA Act of 2024’.”')
        self.assertEqual(r['names'], ['Confirmation Of Congressional Observer Access Act of 2024', 'COCOA Act of 2024'])
        r = self.one('Pub. L. 104–121, title I, § 101, Mar. 29, 1996, 110 Stat. 847, provided that: “This title may be cited as the ‘Senior Citizens’ Right to Work Act of 1996’.”')
        self.assertEqual(r['names'], ['Senior Citizens’ Right to Work Act of 1996'])

    def test_popularly_known(self):
        r = self.one('Pub. L. 95–555, Oct. 31, 1978, 92 Stat. 2076, which enacted subsec. (k) of this section and notes set out below, is popularly known as the “Pregnancy Discrimination Act”.')
        self.assertEqual((r['law'], r['names']), ('pl-95-555', ['Pregnancy Discrimination Act']))

    def test_section_of_a_dated_act(self):
        r = self.one('Section 77, formerly § 78, of act Aug. 27, 1894, as added by Pub. L. 94–435, title III, § 305(d), Sept. 30, 1976, 90 Stat. 1397; renumbered § 77 and amended Pub. L. 107–273, div. C, title IV, § 14102(c)(1)(B), Nov. 2, 2002, 116 Stat. 1921, provided that: “Sections 73, 74, 75, and 76 of this Act [enacting sections 8 to 11 of this title] may be cited as the ‘Wilson Tariff Act’.”')
        self.assertEqual((r['law'], r['names']), ('date:1894-08-27', ['Wilson Tariff Act']))


class References(unittest.TestCase):
    def test_names_the_text_uses(self):
        R = lambda t: [(x[0], x[1], x[5]) for x in U.ref_names('<p>' + t + '</p>')]
        self.assertEqual(R('The Civil Rights Act of 1964, referred to in subsec. (a), is Pub. L. 88–352, July 2, 1964, 78 Stat. 241, as amended.'),
                         [('Civil Rights Act of 1964', 'pl-88-352', [])])
        self.assertEqual(R('Title VII of the Civil Rights Act of 1964, referred to in subsec. (b), is title VII of Pub. L. 88–352, July 2, 1964, 78 Stat. 253.'),
                         [('Civil Rights Act of 1964', 'pl-88-352', ['title VII'])])
        self.assertEqual(R('The Sherman Act (15 U.S.C. 1 et seq.), referred to in text, is act July 2, 1890, ch. 647, 26 Stat. 209, as amended.'),
                         [('Sherman Act', '1890-07-02-ch647', [])])
        self.assertEqual(R('The Fair Labor Standards Act of 1938, as amended, referred to in subsec. (a), is act June 25, 1938, ch. 676, 52 Stat. 1060.'),
                         [('Fair Labor Standards Act of 1938', '1938-06-25-ch676', [])])

    def test_not_names(self):
        R = lambda t: U.ref_names('<p>' + t + '</p>')
        self.assertEqual(R('Act of March 28, 1958, referred to in subsec. (a), is act Mar. 28, 1958, Pub. L. 85–357, 72 Stat. 68.'), [])
        self.assertEqual(R('Section 76r of this title, referred to in subsec. (d), was in the original a reference to section 12 of Pub. L. 85–874.'), [])
        self.assertEqual(R('Section 504 of the Rehabilitation Act of 1973, referred to in subsec. (c), is section 504 of Pub. L. 93–112.'), [])
        self.assertEqual(R('The Disaster Relief and Emergency Assistance Act and the Robert T. Stafford Disaster Relief and Emergency Assistance Act, referred to in text, are Pub. L. 93–288, May 22, 1974, 88 Stat. 143.'), [])


class Definitions(unittest.TestCase):
    def test_terms_and_scope(self):
        b = [[0, '', 'For the purposes of this subchapter—'],
             [1, 'a', '<b>(a)</b> The term “person” includes one or more individuals'],
             [1, 'k', '<b>(k)</b> The terms “because of sex” or “on the basis of sex” include, but are not limited to'],
             [1, 'e', '<b>(e)</b> A labor organization shall be deemed to be engaged in an industry affecting commerce if']]
        self.assertEqual([(x[0], x[1], x[2]) for x in U.definitions(b)],
                         [('person', 'a', 'subchapter'), ('because of sex', 'k', 'subchapter'), ('on the basis of sex', 'k', 'subchapter')])

    def test_heading_and_nested_lead(self):
        b = [[0, '', 'As used in this chapter:'],
             [1, '1', '(1) Disability The term “disability” means, with respect to an individual—'],
             [1, 'i', '(i) Definitions In this subsection:'],
             [2, 'i/3', '(3) Access software The term “access software” means software'],
             [0, '', 'For the purposes of this chapter, the term “program or activity” and “program” mean all of the operations of—']]
        self.assertEqual([(x[0], x[1], x[2]) for x in U.definitions(b)],
                         [('disability', '1', 'chapter'), ('access software', 'i/3', 'subsection'), ('program or activity', '', 'chapter'), ('program', '', 'chapter')])


class Build(unittest.TestCase):
    def test_derivations(self):
        d = B.derivations('<p>Historical and Revision Notes Derivation U.S. Code Revised Statutes and Statutes at Large 5 U.S.C. 1009(e). June 11, 1946, ch. 324, § 10(e), 60 Stat. 243.</p><p>Standard changes are made.</p>')
        self.assertEqual([(x[0], x[4], x[5]) for x in d], [('1946-06-11-ch324', '10(e)', '60 Stat. 243')])
        c = B.codification_derivations('<p>R.S. § 1979 derived from act Apr. 20, 1871, ch. 22, § 1, 17 Stat. 13.Section was formerly classified to section 43 of Title 8.</p>')
        self.assertEqual([(x[0], x[3], x[5]) for x in c], [('1871-04-20-ch22', '1', '1979')])

    def test_initials_and_buckets(self):
        self.assertIn('HIPAA', B.initials('Health Insurance Portability and Accountability Act of 1996'))
        self.assertIn('RFRA', B.initials('Religious Freedom Restoration Act of 1993'))
        self.assertEqual(B.initials('Sherman Act'), set())
        # docs/app-acts.js computes the same file numbers (tests/acts.cjs)
        self.assertEqual((B.bucket('pl-92-318'), B.bucket('rs'), B.bucket('1946-06-11-ch324')), (78, 146, 228))

    def test_aliases_file(self):
        import json
        A = json.load(open(B.ALIASES, encoding='utf-8'))
        for grp in ('acts', 'parts', 'nicknames', 'sections'):
            for e in A[grp]:
                self.assertTrue(e['names'] and e['src'], e)
                self.assertTrue(e.get('law') or e.get('code'), e)


if __name__ == '__main__':
    unittest.main()
