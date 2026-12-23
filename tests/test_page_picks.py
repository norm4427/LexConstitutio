"""The small files that Guide topics, statute pages, outlines, doctrine parts and clause pages open with (scripts/build_page_picks.py)
hold every article and case those pages name."""
import os, sys, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from build_browse import load_js


class Picks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.articles = {a['id'] for a in load_js('../../site-data/articles/articles')['articles']}

    def holds(self, name, ids):
        have = load_js(f'picks/{name}')['a']
        self.assertEqual([i for i in ids if i in self.articles and i not in have], [])
        self.assertTrue(have)

    def test_articles(self):
        self.holds('guide', [x for t in load_js('guide')['topics'] for x in t['articles']])
        self.holds('outlines', [x for c in load_js('syllabi')['courses'] for w in c['weeks'] for x in w['a'] + (w.get('k') or [])])
        self.holds('doctrine', [x for p in load_js('advanced')['parts'] for s in p['sections'] for x in s['articles']])
        self.holds('clauses', [x for c in load_js('constitution')['clauses'] for x in c['articles']])
        self.holds('books', [x for b in load_js('books')['books'] for x in b['reviews'] + (b.get('sc') or [])])

    def test_cases(self):
        have = {c['id'] for c in load_js('picks/guide')['c']}
        self.assertEqual([x['id'] for t in load_js('guide')['topics'] for x in t['cases'] if x.get('id') and x['id'] not in have], [])
        have = {c['id'] for c in load_js('picks/games')['c']}
        self.assertEqual([i for i in load_js('flashcards')['cases'] if i not in have], [])

    def test_statutes(self):
        cases = {c['id'] for c in load_js('scotus')['cases']}
        for s in load_js('statutes')['statutes']:
            rows = load_js(f'statute-cases/{s["id"]}')['c']
            self.assertEqual([r[0] for r in rows], [i for i in s['cases'] if i in cases], s['id'])


if __name__ == '__main__':
    unittest.main()
