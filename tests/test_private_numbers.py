"""Social Security numbers printed in opinions are taken out; dockets, contracts and rules of the same form stay. All numbers here are made up."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
from private_numbers import OUT, mask

OUT_OF = ['Plaintiff Doe, SS 987-65-4321, was', 'John Q. Doe, USNR, 987-65-4321, reported', 'Social Security Number 987654321 of', '(SSN 987-65-\u20104321)'.replace('-\u2010', '-'),
          'Social Security Account No. 987 65 4321.', 'social security numbers 987 \u2014 65-4321', 'Taxpayer I.D. #987-65-4321)',
          'State Employees’ Retirement Board, File No. 987-65-4321, dated', 'Doe v. Acme, Inc., No. 987-65-4321 (Minn. Workers’ Comp. Ct. App.', 'In re Doe, No. 987-65-4321 (HHS Appeals Council, Oct. 18, 1979)', 'The Social Security Card I have is No. 987 65 4321.']
BROKEN = ['Doe 987-65-xxxx Dallas', 'Doe, SSN 987-6A-4321, and', 'Doe, SSN: 987-A0-4321. R', 'Social Security Number: 987- 65 -43 21']
STAY = ['OAR 660-08-0030(1)', 'Wash. Admin. Code \u00a7 388-77-0610.', 'Contract No. 500-87-0034', 'SOAH Docket No. 520-08-1234.', '465 U.S. 367, 372\u201373-1234-cv(L)', 'account number 012-25-0165.',
        'the number 000-00-0000 shall', '["500-92-0019"],["Contract Number 500-87-0034"]', 'Slip Op. at 123 -24- 1234', 'Reid, 964 P.2d at 123 -24- 1234', 'IK83-04-0075 and 177-07-1234', 'Doe v. State, 353 – 60 – 1234', 'call 555-123-4567', 'Social Security Act of 1935, 42 U.S.C. 1395']


class T(unittest.TestCase):
    def test_out(self):
        for s in OUT_OF:
            self.assertIn(OUT, mask(s), s)
            self.assertNotIn('4321', mask(s), s)

    def test_broken(self):
        for s in BROKEN:
            self.assertIn(OUT, mask(s), s)
            self.assertNotIn('987', mask(s), s)

    def test_stay(self):
        for s in STAY:
            self.assertEqual(mask(s), s)


if __name__ == '__main__':
    unittest.main()
