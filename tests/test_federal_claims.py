"""Court of Federal Claims opinions (scripts/federal_claims.py): the clerk's docket entries, names, subjects and the caption."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import claims_older as O
import federal_claims as F


class Entry(unittest.TestCase):
    def test_what_the_court_did(self):
        for s, want in (
                ('REPORTED OPINION granting 41 Motion to Dismiss - Rule 12(b)(6). The Clerk is directed to enter judgment. Signed by Judge Marian Blank Horn. (es) Copy to parties.',
                 (1, 'Marian Blank Horn', 'Granting Motion to Dismiss - Rule 12(b)(6)')),
                ('UNREPORTED OPINION and ORDER: GRANTING 10 Motion to Dismiss; DENYING 12 Motion to Strike. Signed by Senior Judge Robert H. Hodges, Jr. (si) Service on parties made.',
                 (0, 'Robert H. Hodges, Jr.', 'Granting Motion to Dismiss; denying Motion to Strike')),
                ('REPORTED OPINION. Signed by Chief Judge Patricia E. Campbell-Smith. (TQ)', (1, 'Patricia E. Campbell-Smith', ''))):
            self.assertEqual(F.entry(s), want)

    def test_later_ruling(self):
        self.assertEqual(F.undone('**REVERSED AND REMANDED PURSUANT TO 161 C.A.F.C. MANDATE, DATED MARCH 17, 2023. ** REPORTED OPINION'), ('reversed and remanded', 'March 17, 2023'))
        self.assertIsNone(F.undone("REPORTED OPINION denying Plaintiffs' Post-Remand Motion to Enforce the Mandate"))


class Case(unittest.TestCase):
    def test_name(self):
        self.assertEqual(F.named('ALBERT et al v. USA', ['']), 'Albert v. United States')
        self.assertEqual(F.named('SECURITYPOINT HOLDINGS, INC. v. USA', ['Plaintiff SecurityPoint Holdings, Inc. sued.']), 'SecurityPoint Holdings, Inc. v. United States')

    def test_subject(self):
        self.assertEqual(F.subject('513', 'Taking - Rails to Trails'), 'Takings › Rails to trails')
        self.assertEqual(F.subject('138', 'Contract - (Pre Award) Injunctions'), 'Bid protests › Before the award')
        self.assertEqual(F.subject('', ''), 'Other claims')

    def test_caption_goes_counsel_stays(self):
        def p(t):
            return ['p', [[t, False]], 1]
        items = [p('In the United States Court of Federal Claims'), p('JOHN DOE, * Plaintiff,'), p('Jane Roe, Boston, MA, for plaintiff.'), ['h', [['OPINION AND ORDER', False]], 1], p('This is a takings case.')]
        self.assertEqual([F.plain(x[1]) for x in F.body(items)[0]], ['Jane Roe, Boston, MA, for plaintiff.', 'OPINION AND ORDER', 'This is a takings case.'])


class Older(unittest.TestCase):
    """scripts/claims_older.py: the reports' markup"""
    def test_text(self):
        op = '<opinion type="majority"><author id="a">SiNNott, Judge,</author><p>delivered the opinion of the court:</p><p>The tax was paid in Sep<page-number citation-index="1" label="241">*241</page-number>tember.<footnotemark>1</footnotemark></p><p>It was <em>void.</em></p><footnote label="1"><p>. So held.</p></footnote></opinion>'
        items, notes = O.text({'cites': ['68 Ct. Cl. 237'], 'ops': [{'type': '020lead', 'author': 'Sinnott', 'text': op}, {'type': '010combined', 'author': '', 'text': '<p>again</p>'}]})
        self.assertEqual([(F.plain(x[1]), x[2]) for x in items], [('Sinnott, Judge, delivered the opinion of the court:', 237), ('The tax was paid in September.¹', 237), ('It was void.', 241)])
        self.assertEqual([F.plain(n) for n in notes], ['¹ So held.'])

    def test_name(self):
        self.assertEqual(O.named({'name': 'Pelly', 'full': '', 'date': '1955-01-01'}), 'Pelly v. United States')
        self.assertEqual(O.named({'name': 'Union Bank v. United States. Goldenberg v. United States', 'full': '', 'date': '1961-01-18'}), 'Union Bank v. United States')

    def test_vaccine_cases_are_left_out(self):
        self.assertTrue(O.vaccine({'date': '1999-01-01', 'name': 'Doe v. Secretary of Health & Human Services', 'full': '', 'docket': ''}))
        self.assertFalse(O.vaccine({'date': '1975-10-30', 'name': 'Central States Health & Life Co. v. United States', 'full': '', 'docket': 'No. 276-74'}))

    def test_volume(self):
        self.assertEqual([F.volume('5', s) for s in ('Fed. Cl. 1', 'Cl.Ct. 1', 'Ct. Cl. 1', 'C. Cls. 1')], [5, 1005, 2005, 2005])


if __name__ == '__main__':
    unittest.main()
