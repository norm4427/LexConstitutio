"""The checked corrections to Oyez's case lines, questions and flashcards (data/summary_fixes.json, data/flashcard_fixes.json) are on
the site, in every copy, and every quotation in them is word for word in the opinion where the repo holds it."""
import glob, json, os, re, sys, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)
sys.path.insert(0, 'scripts')
import summary_fixes as sf

J = json.load(open('data/summary_fixes.json', encoding='utf-8'))
F = json.load(open('data/flashcard_fixes.json', encoding='utf-8'))
C = {c['id']: c for c in sf.load('scotus.js')[1]['cases']}
CARDS = sf.load('flashcards.js')[1]['cards']


class SummaryFixes(unittest.TestCase):
    def test_lines_and_questions_are_corrected(self):
        self.assertEqual([i for i, f in J['cases'].items() if C[i].get('ds') == f['was']], [])
        self.assertEqual([i for i, f in J['questions'].items() if C[i].get('q') == f['was']], [])

    def test_dropped_lines_leave_the_official_holding(self):
        self.assertEqual([i for i, f in J['cases'].items() if f.get('use') and not C[i].get('h')], [])

    def test_ai_words_say_so(self):
        for i, f in J['cases'].items():
            if f.get('quote') and C[i].get('ds'):
                self.assertIn('written by AI', C[i]['ds'], i)

    def test_no_copy_keeps_an_old_line(self):
        old = {json.dumps(t, ensure_ascii=False) for f in J['cases'].values() for t in (f['was'], sf.said(f['was'])) if len(t) > 60}
        old -= {json.dumps(t, ensure_ascii=False) for c in C.values() if c.get('ds') for t in (c['ds'], sf.said(c['ds']))}   # a companion case's own line
        left = []
        for p in glob.glob('docs/data/case/*.js') + glob.glob('docs/data/casesum/*.js') + glob.glob('docs/data/rs/t-*.js') + ['docs/data/games.js']:
            left += [(p, m) for m in sf.LITERAL.findall(open(p, encoding='utf-8').read()) if m in old]
        self.assertEqual(left[:3], [])

    def test_quotations_are_in_the_opinion(self):
        norm = lambda t: re.sub(r"[\s“”\"‘’'`]+", '', t).replace('—', '-').replace('–', '-').lower()
        n = 0
        for i, f in J['cases'].items():
            p = f"docs/data/op/{i.replace('/', '_')}.js"
            if f.get('quote') and os.path.exists(p):
                s = open(p, encoding='utf-8').read()
                n += 1
                ops = json.loads(s[s.index('={"v"') + 1:].rstrip().rstrip(';'))['ops']
                court = ' '.join(x[0] if isinstance(x, list) else x for o in ops if o['k'] not in ('dissent', 'concurrence') for x in o['p'])
                self.assertIn(norm(f['quote']), norm(court), i)
        self.assertGreater(n, 20)

    def test_flashcards(self):
        for c in CARDS:
            v = F['votes'].get(c['c'])
            if v and 'fc-sec' in c['b']:
                self.assertIn(v['to'].replace('&', '&amp;'), c['b'], c['id'])
            for e in F['rulings'].get(c['c'], {}).get('edits', []):
                if e['says'] not in e['to']:
                    self.assertNotIn(e['says'], c['b'], c['id'])
            self.assertNotRegex(c['b'], r'<h4>Ruling</h4><p>\s*<', c['id'])


if __name__ == '__main__':
    unittest.main()
