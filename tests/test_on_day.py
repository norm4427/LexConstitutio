"""The home page's "On this day" facts (data/court_history.txt, scripts/build_on_day.py): every day has one, every link opens
a page, a decision named without another year was handed down that day, and the published files are current."""
import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import build_on_day as B

ROOT = os.path.join(os.path.dirname(__file__), '..')
path = lambda p: os.path.join(ROOT, p)


class OnDay(unittest.TestCase):
    def setUp(self):
        self.facts = B.read(open(path(B.SOURCE), encoding='utf-8').read())
        self.cases = {c['id']: c for c in B.load_js(path('docs/data/scotus.js'))['cases']}
        self.justices = {j['id']: j for j in B.load_js(path('docs/data/justices.js'))['justices']}

    def test_every_day(self):
        self.assertEqual(len(self.facts), 366)
        self.assertEqual(B.broken_links(self.facts, self.cases, self.justices), [])

    def test_rejects_bad_lines(self):
        whole = open(path(B.SOURCE), encoding='utf-8').read()
        for bad in (whole + '01-01 | 1900 | Twice. | Roe v. Wade\n', whole.replace('02-29 | ', '02-30 | '), whole + 'no bars\n'):
            with self.assertRaises(ValueError):
                B.read(bad)

    def test_decision_dates(self):
        """A case decided in the fact's year, in the fact's month, was decided on that day (or the fact is about another step)."""
        other = {'07-30', '12-17', '05-11', '06-28', '09-11', '11-17', '11-19', '12-11', '07-29'}     # arguments and other steps
        for day, (year, fact, *_) in self.facts.items():
            for _, kind, i in B.LINK.findall(fact):
                dec = self.cases[i].get('dec', '') if kind == 'case' else ''
                if dec[:7] == f'{year}-{day[:2]}' and day not in other:
                    self.assertEqual(dec, f'{year}-{day}', (day, i))

    def test_files_are_current(self):
        for m in range(1, 13):
            s = open(path(f'docs/data/on-day/{m:02d}.js'), encoding='utf-8').read()
            got = json.loads(s[s.index(']=') + 2:-1])
            self.assertEqual(got, {k[3:]: v for k, v in self.facts.items() if int(k[:2]) == m})


if __name__ == '__main__':
    unittest.main()
