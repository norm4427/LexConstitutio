"""The U.S. cites learned for "S. Ct." cases (scripts/us_cites.py). Run: python -m unittest tests.test_us_cites"""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_citator import cite_hits, site_cites  # noqa: E402


def js(name):
    s = (ROOT / 'docs/data' / name).read_text(encoding='utf8')
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


class Cites(unittest.TestCase):
    def setUp(self):
        self.learned = json.loads((ROOT / 'data/us-cites.json').read_text(encoding='utf8'))
        self.cases = {c['id']: c for c in js('scotus.js')['cases']}

    def test_known(self):
        self.assertEqual(self.learned['2021/19-1392'], '597 U.S. 215')
        self.assertEqual(self.learned['2017/17-965'], '585 U.S. 667')

    def test_pages_follow_decision_dates(self):
        # the reports print decisions in order, so a later page is never an earlier decision
        rows = sorted((*map(int, re.findall(r'\d+', cite)), self.cases[i]['dec'], i) for i, cite in self.learned.items())
        for a, b in zip(rows, rows[1:]):
            self.assertLessEqual(a[2], b[2], (a, b))

    def test_readers(self):
        text = 'Trump v. Hawaii, 585 U. S. 667, 138 S. Ct. 2392 (2018); 1 Cranch 137'
        self.assertEqual({h[2] for h in cite_hits(text)}, {'585 U.S. 667', '138 S. Ct. 2392', '5 U.S. 137'})
        self.assertIn('597 U.S. 215', site_cites([self.cases['2021/19-1392']])['2021/19-1392'])

    def test_parallel_reporter_without_cached_inference(self):
        key = '2019/18-9526'
        self.assertEqual(self.cases[key]['citUS'], '591 U.S. 894')
        self.assertEqual(site_cites([self.cases[key]])[key], ['591 U.S. 894', '140 S. Ct. 2452'])
        self.assertEqual(site_cites([dict(self.cases[key], sp=1)])[key], [])
        row, = [r for r in js('caseindex.js')['n'] if r[0] == key]
        self.assertEqual(row[7], '591 U.S. 894')

    def test_recent_years_have_lists(self):
        years = js('citator-index.js')
        for y in range(2017, 2023):
            self.assertIn(str(y), years)


if __name__ == '__main__':
    unittest.main()
