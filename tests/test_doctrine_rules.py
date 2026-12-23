"""How courts state the rule: every statement is of a case the doctrine lists as leading and that has not been overruled."""
import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
from build_case_passages import load_js  # noqa: E402
import build_doctrine_rules as B  # noqa: E402


class Rules(unittest.TestCase):
    def test_statements(self):
        R, D = load_js(B.OUT), load_js('docs/data/doctrines.js')
        lead = {d['id']: {c for c, s in d['cases'] if s & 1} for d in D['d']}
        gone = {p['o'][0] for p in load_js('docs/data/overruled.js')['pairs']}
        self.assertGreater(len(R), 60)
        for i, rows in R.items():
            for c, text, n, _ in rows:
                self.assertIn(c, lead[i])
                self.assertNotIn(c, gone, f'{i}: overruled since; run scripts/build_doctrine_rules.py')
                self.assertGreaterEqual(n, B.MIN)
                self.assertFalse(B.LEANS.search(text), text)


if __name__ == '__main__':
    unittest.main()
