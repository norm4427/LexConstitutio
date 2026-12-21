"""Argument-calendar case names in scripts/build_docket.pl.

The Supreme Court refresh runs on the PC (xpdf's pdftotext from Git Bash) and on GitHub Actions (poppler's pdftotext on
Ubuntu). The two lay the monthly calendar PDF out differently, so the order-of-argument number above each case ("(4)") and the
page footer ("Court convenes at 10 a.m.") can land on a case-name line. Names taken from the calendar (cases Oyez does not list
yet) must come out the same either way.

Run: python -m unittest tests.test_docket_calendar   (needs perl, which Git Bash and Ubuntu both have)
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'scripts', 'build_docket.pl')

# The December 2026 calendar (session beginning November 30) as poppler 24.02 `pdftotext -layout` gives it on GitHub's runner.
POPPLER = """                 SUPREME COURT OF THE UNITED STATES
                         OCTOBER TERM 2026

                 For the Session Beginning November 30, 2026



            Monday, November 30                                Monday, December 7

                    (1)                                                (1)
  25-183      CROWTHER V. BOARD OF                  25-840      INTERNATIONAL PARTNERS
              REGENTS OF UNIV. SYSTEM                           FOR ETHICAL CARE, INC.
              OF GEORGIA                                        V. FERGUSON



                     (2)
  25-842      WASSILY V. BLANCHE,
              ATT\u2019Y GEN.




             Tuesday, December 1                               Tuesday, December 8

                    (3)                                               (2)
  25-246      JOUPPI V. ALASKA                      25-1017     REPUBLICAN NATIONAL
                                                                COMMITTEE V. MI FAMILIA
                                                                VOTA




            Wednesday, December 2                             Wednesday, December 9

                    (4)                                                (3)
  25-238)     KHAYA V. COOK COUNTY                  26-426      DEPT. OF HOMELAND
  25-566)     GRANT V. HIGGINS                                  SECURITY V. D. V. D.
              (Consolidated \u2013 1 hr. for argument)



                                                                      (4)
                                                    25-965      GRAND V. CITY OF
                                                                UNIVERSITY HEIGHTS




Court convenes at 10 a.m.                                            Revised \u2013 December 1, 2026
\f"""

# A tighter layout of the same page (markers beside the docket number, consolidated names run together), as the PC's
# xpdf build can give it.
TIGHT = """                 SUPREME COURT OF THE UNITED STATES
                         OCTOBER TERM 2026
                 For the Session Beginning November 30, 2026
            Monday, November 30                                Monday, December 7
  25-183 (1)  CROWTHER V. BOARD OF                  25-840 (1)  INTERNATIONAL PARTNERS
              REGENTS OF UNIV. SYSTEM                           FOR ETHICAL CARE, INC.
              OF GEORGIA                                        V. FERGUSON
             Tuesday, December 1                               Tuesday, December 8
  25-246 (3)  JOUPPI V. ALASKA                      25-1017 (2) REPUBLICAN NATIONAL
                                                                COMMITTEE V. MI FAMILIA VOTA
            Wednesday, December 2                             Wednesday, December 9
  25-238)     KHAYA V. COOK COUNTY                  26-426 (3)  DEPT. OF HOMELAND
  25-566)     KHAYA V. COOK COUNTY GRANT V. HIGGINS             SECURITY V. D. V. D. (4)
              (Consolidated \u2013 1 hr. for argument)         25-965 (4)  GRAND V. CITY OF
                                                                UNIVERSITY HEIGHTS
Court convenes at 10 a.m.                                            Revised \u2013 December 1, 2026
"""

# Cases Oyez already lists keep Oyez's name; the two the calendar has to name are 25-566 and 26-426.
OYEZ = {
    '25-183': 'Crowther v. Board of Regents of the University System of Georgia',
    '25-840': 'International Partners for Ethical Care, Inc. v. Ferguson',
    '25-842': 'Wassily v. Blanche',
    '25-246': 'Jouppi v. Alaska',
    '25-1017': 'Republican National Committee v. Mi Familia Vota',
    '25-238': 'Viramontes v. Cook County, Illinois',
    '25-965': 'Grand v. City of University Heights, Ohio',
}
DOCKET_PAGE = '<table><tr><td>Title:</td><td>{}</td></tr></table>'


def build(calendar):
    work = tempfile.mkdtemp()
    try:
        raw = os.path.join(work, 'data', 'raw', 'docket')
        os.makedirs(raw)
        os.makedirs(os.path.join(work, 'docs', 'data'))
        with open(os.path.join(raw, 'cal-December2026.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(calendar)
        oyez = [{'docket_number': d, 'name': n, 'href': 'https://api.oyez.org/cases/2026/' + d, 'term': '2026', 'timeline': []}
                for d, n in OYEZ.items()]
        with open(os.path.join(raw, 'oyez-2026.json'), 'w', encoding='utf-8') as f:
            json.dump(oyez, f)
        with open(os.path.join(raw, 'dockets.txt'), 'w') as f:
            f.write('\n'.join(list(OYEZ) + ['25-566', '26-426']) + '\n')
        for d, title in (('25-566', 'Edward Grant, Petitioner v. Karen Higgins'),
                         ('26-426', 'Department of Homeland Security, et al., Applicants v. D. V. D., et al.')):
            with open(os.path.join(raw, 'd-%s.html' % d), 'w', encoding='utf-8') as f:
                f.write(DOCKET_PAGE.format(title))
        subprocess.run(['perl', SCRIPT], cwd=work, check=True, capture_output=True)
        with open(os.path.join(work, 'docs', 'data', 'docket.js'), encoding='utf-8') as f:
            s = f.read()
        return {c['d']: c for c in json.loads(s[s.index('=') + 1:].rstrip(';'))['cases']}
    finally:
        shutil.rmtree(work, ignore_errors=True)


@unittest.skipUnless(shutil.which('perl'), 'needs perl')
class CalendarNames(unittest.TestCase):
    def check(self, cases):
        self.assertEqual(cases['25-566']['n'], 'Grant v. Higgins')
        self.assertEqual(cases['26-426']['n'], 'Dept. of Homeland Security v. D. v. D.')
        for c in cases.values():
            self.assertNotRegex(c['n'], r'\(\d+\)|Court Convenes|Revised')
        self.assertEqual(cases['25-566']['sched'], '2026-12-02')
        self.assertEqual(cases['26-426']['sched'], '2026-12-09')
        self.assertEqual(cases['25-965']['sched'], '2026-12-09')

    def test_github_layout(self):
        self.check(build(POPPLER))

    def test_tight_layout(self):
        self.check(build(TIGHT))

    def test_both_layouts_agree(self):
        a, b = build(POPPLER), build(TIGHT)
        self.assertEqual({d: c['n'] for d, c in a.items()}, {d: c['n'] for d, c in b.items()})


if __name__ == '__main__':
    unittest.main()
