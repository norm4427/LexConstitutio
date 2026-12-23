"""The small files that Guide topics, statute pages, outlines, doctrine parts and clause pages open with (scripts/build_page_picks.py)
hold every article and case those pages name."""
import os, sys, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from build_browse import load_js
from build_page_picks import shard


class Picks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.articles = {a['id'] for a in load_js('../../site-data/articles/articles')['articles']}

    def holds(self, name, ids, key=None):
        have = load_js(f'picks/{name}')
        have = (have[key] if key else have)['a']
        self.assertEqual([i for i in ids if i in self.articles and i not in have], [])
        self.assertTrue(have or not ids)

    def test_articles(self):
        self.holds('guide', [x for t in load_js('guide')['topics'] for x in t['articles']])
        self.holds('outlines', [x for c in load_js('syllabi')['courses'] for w in c['weeks'] for x in w['a'] + (w.get('k') or [])])
        self.holds('doctrine', [x for p in load_js('advanced')['parts'] for s in p['sections'] for x in s['articles']])
        for c in load_js('constitution')['clauses']:
            self.holds(f'../clause/{c["id"]}', c['articles'])
        for b in load_js('books')['books']:
            self.holds(f'../book/{shard(b["id"])}', b['reviews'] + (b.get('sc') or []), b['id'])

    def test_cases(self):
        have = {c['id'] for c in load_js('picks/guide')['c']}
        self.assertEqual([x['id'] for t in load_js('guide')['topics'] for x in t['cases'] if x.get('id') and x['id'] not in have], [])
        have = {c['id'] for c in load_js('picks/games')['c']}
        self.assertEqual([i for i in load_js('flashcards')['cases'] if i not in have], [])

    def test_appeals(self):
        want = {(d['id'], c[0]) for d in load_js('doctrines')['d'] for c in d['cases']}
        got = load_js('doctrine-cases')
        self.assertEqual({(got['d'][n][0], c) for c, ns in got['c'].items() for n in ns}, want)
        self.assertEqual(set(load_js('split-ids')), {str(d[0]) for x in load_js('splits')['s'] for d in x['ds']})

    def test_justices(self):
        V, who = load_js('votes'), [j['id'] for j in load_js('justices')['justices']]
        name = [x[1] for x in V['j']]
        want = {j: [0, 0] for j in who}
        for r in V['c'].values():
            for side in (2, 3):
                for n, _ in r[side]:
                    if name[n] in want:
                        want[name[n]][0] += 1
                        want[name[n]][1] += side == 3
        for j in who:
            X = load_js(f'justice-cases/{j}')
            self.assertEqual(X['V']['n'], want[j], j)
            self.assertLessEqual({i for i in X['V']['c']} & {i for i in X['I']['c']}, {c['id'] for c in X['S']['cases']}, j)

    def test_overruled(self):
        O, names = load_js('overruled'), {c['id'] for c in load_js('overruled-cases')['cases']}
        self.assertEqual({p[k][0] for p in O['pairs'] for k in 'og' if p[k][0]} - names, set())

    def test_statutes(self):
        cases = {c['id'] for c in load_js('scotus')['cases']}
        for s in load_js('statutes')['statutes']:
            rows = load_js(f'statute-cases/{s["id"]}')['c']
            self.assertEqual([r[0] for r in rows], [i for i in s['cases'] if i in cases], s['id'])


if __name__ == '__main__':
    unittest.main()
