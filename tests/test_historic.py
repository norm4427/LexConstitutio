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
