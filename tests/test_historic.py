"""Offline integrity checks on the published Thorpe texts."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs/data/historic"


def get(name):
    return (ROOT / (name + ".js")).read_text(encoding="utf8").strip().rstrip(";")


class Historical(unittest.TestCase):
    def test_editions(self):
        index = json.loads(get("index").split("=", 1)[1])
        self.assertEqual(len({x['id'] for x in index}), 61)
        for year, count in [(1791, 14), (1868, 37)]:
            group = [x for x in index if year in x['snapshots']]
            self.assertEqual(len(group), count)
            self.assertEqual(len({x['state'] for x in group}), count)
            for x in group:
                self.assertLessEqual(x['from'], year)
                self.assertGreater(x['until'] or 9999, year)
        for x in index:
            name = x['id']
            data = json.loads(get(name).split('["' + name + '"]=', 1)[1])
            self.assertGreater(len(data), 10, name)
            self.assertTrue(all(row["text"].strip() and "article" in row and "section" in row for row in data))
            if name == 'pa-1790':
                self.assertTrue(any(row['article'] == 'I' and row['section'] == '1' and 'legislative' in row['text'] for row in data))

    def test_scan_corrections(self):
        from scripts.build_historic import correct, tidy
        fixes = json.loads((ROOT.parents[2] / 'data/historic_fixes.json').read_text(encoding='utf8'))
        volumes = {row['id']: row['volume'] for row in json.loads(get("index").split("=", 1)[1])}
        seen = set()
        for fix in fixes:
            name, n = fix['edition'], fix['paragraph']
            with self.subTest(edition=name, paragraph=n):
                self.assertNotIn((name, n), seen)
                seen.add((name, n))
                self.assertEqual(fix['volume'], volumes[name])
                self.assertGreater(fix['page'], 0)
                self.assertNotEqual(fix['was'], fix['now'])
                rows = json.loads(get(name).split('["' + name + '"]=', 1)[1])
                self.assertEqual(rows[n]['text'], tidy(fix['now']))
                with self.assertRaises(ValueError):
                    correct(rows, [fix], volumes[name])
                rows[n]['text'] = fix['was']
                self.assertEqual(correct(rows, [fix], volumes[name])[n]['text'], fix['now'])
        self.assertIn('ought frequently to assemble', get('nh-1784'))
        self.assertIn('holden to answer', get('ct-1818'))

    def test_recurring_misreadings(self):
        from scripts.build_historic import tidy
        for bad, good in [('Xo person shall', 'No person shall'), ('laAvs Avhich the peoj^le', 'laws which the people'),
                          ('An}^ goA^ernor', 'Any governor'), ('Lo^an county', 'Lo^an county'), ('Avery county', 'Avery county')]:
            self.assertEqual(tidy(bad), good)
