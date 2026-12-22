"""Notes of decisions by issue: every file has its topics, and every quotation is word for word in the opinion."""
import json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
import build_issue_notes as B


def load(key):
    with open(f"{B.OUT}/{key.replace('/', '_')}.js", encoding='utf-8') as f:
        s = f.read()
    return json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))


class Notes(unittest.TestCase):
    def setUp(self):
        with open('data/notes_topics.json', encoding='utf-8') as f:
            self.spec = json.load(f)

    def test_page_lists_the_same_sections(self):
        with open('docs/app-code.js', encoding='utf-8') as f:
            m = re.search(r"const BY_ISSUE = \[([^\]]*)\]", f.read())
        self.assertEqual(sorted(re.findall(r"'([^']+)'", m.group(1))), sorted(self.spec))

    def test_quotations_are_verbatim(self):
        n = 0
        for key, spec in self.spec.items():
            d = load(key)
            self.assertTrue({h for h, _ in d['t']} <= {t[0] for t in spec['topics']})
            for _, rows in d['t']:
                for r in rows:
                    p = 'docs/data/op/' + r[0].replace('/', '_') + '.js'
                    if r[4] and os.path.exists(p):
                        self.assertIn(r[4], '\n'.join(x[0] for o in B.P.load_op(p)[1]['ops'] if o['k'] in B.OWN for x in o['p']))
                        n += 1
        self.assertGreater(n, 20)

    def test_split_words(self):
        B.P._V = {'district': 900, 'dis': 20, 'trict': 20, 'in': 9000, 'to': 9000, 'into': 900}
        self.assertTrue(B.split_word('a dis trict court'))
        self.assertFalse(B.split_word('look in to it'))


if __name__ == '__main__':
    unittest.main()
