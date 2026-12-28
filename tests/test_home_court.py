"""The home page's argument list (scripts/build_home_court.py): days in order, only cases the docket lists, and it matches docket.js."""
import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import build_home_court as B

ROOT = os.path.join(os.path.dirname(__file__), '..')


def load(name):
    s = open(os.path.join(ROOT, 'docs/data', name), encoding='utf-8').read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])


class HomeCourt(unittest.TestCase):
    def test_build(self):
        k = {'cases': [{'d': '25-1', 'id': '2026/25-1', 'n': 'A v. B'}], 'sittings': [
            {'days': [{'date': '2027-01-12', 'cases': ['25-1', '25-9']}]}, {'days': [{'date': '2026-10-05', 'cases': ['25-1']}, {'date': '2026-10-06', 'cases': ['25-9']}]}]}
        self.assertEqual(B.build(k), {'n': 1, 'days': [['2026-10-05', [['2026/25-1', 'A v. B']]], ['2027-01-12', [['2026/25-1', 'A v. B']]]]})

    def test_file_is_current(self):
        self.assertEqual(load('home-court.js'), B.build(load('docket.js')))


if __name__ == '__main__':
    unittest.main()
