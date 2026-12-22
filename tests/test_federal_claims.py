"""Court of Federal Claims opinions (scripts/federal_claims.py): the clerk's docket entries, names, subjects and the caption."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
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


if __name__ == '__main__':
    unittest.main()
