"""Doctrine pages' full lists and the question-presented carry-over (python -m unittest tests.test_doctrine_lists).

1. question_doctrines (scripts/build_doctrines.py) on made-up cases: a decided case keeps the doctrines assigned at grant in
   data/pending_doctrines.json (bit 32, with the minor doctrine's parent); an entry of [] stops the phrase rules; the rules
   (bit 64) apply only from the cut-off Term; an old case under a reused docket number is left alone.
2. build_article_doctrines.build on a made-up doctrine-lists folder: rows turned around per article, reading list first.
3. The committed data: each doctrine's capped list in doctrines.js is the start of its full list, the counts agree, every
   full-list case has a record, and the case and article panels hold exactly the full lists' rows.
"""
import ast
import collections
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

from scripts.build_article_doctrines import build as build_articles

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'docs' / 'data'


def load_js(path):
    s = Path(path).read_text(encoding='utf-8')
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def question_doctrines():
    """The function's own source from build_doctrines.py (the script builds everything when imported)."""
    tree = ast.parse((ROOT / 'scripts' / 'build_doctrines.py').read_text(encoding='utf-8'))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'question_doctrines')
    ns = {'collections': collections, 're': re}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), 'build_doctrines.py', 'exec'), ns)
    return ns['question_doctrines']


class TestQuestionDoctrines(unittest.TestCase):
    def test_carry_over(self):
        qd = question_doctrines()
        cases = [
            {'id': '2026/26-100', 'd': '26-100', 'q': 'Whether the Second Amendment protects ...'},   # assigned at grant
            {'id': '2026/26-200', 'd': '26-200', 'q': 'Whether the Fourth Amendment requires ...'},   # assigned [] at grant
            {'id': '2025/25-300', 'd': '25-300', 'q': 'Whether the Fourth Amendment requires ...'},   # rule, Term 2025
            {'id': '2019/18-400', 'd': '18-400', 'q': 'Whether the Fourth Amendment requires ...'},   # rule, too old
            {'id': '1926/26-100', 'd': '26-100', 'q': ''},                                             # reused docket number
        ]
        pend = {'26-100': {'d': ['home-search']}, '26-200': {'d': []}}
        parent = {'home-search': 'fourth-amendment'}
        known = {'fourth-amendment', 'second-amendment', 'home-search'}
        rules = lambda q: ['fourth-amendment'] if 'Fourth Amendment' in (q or '') else []
        got = qd(cases, pend, parent, known, rules, '2025')
        self.assertEqual(got['2026/26-100'], {'home-search': 32, 'fourth-amendment': 32})
        self.assertNotIn('2026/26-200', got)
        self.assertEqual(got['2025/25-300'], {'fourth-amendment': 64})
        self.assertNotIn('2019/18-400', got)
        self.assertNotIn('1926/26-100', got)


class TestArticleDoctrines(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            lists, out = Path(d) / 'lists', Path(d) / 'out'
            lists.mkdir()
            (lists / 'free-speech.js').write_text('window.DOCL_free_speech=' + json.dumps({'c': [], 'r': {}, 'a': [['x-1', 4], ['x-2', 2]]}) + ';')
            (lists / 'equal-protection.js').write_text('window.DOCL_equal_protection=' + json.dumps({'c': [], 'r': {}, 'a': [['x-1', 1]]}) + ';')
            per = build_articles(str(lists), str(out))
            self.assertEqual(per['x-1'], [['equal-protection', 1], ['free-speech', 4]])
            self.assertEqual(per['x-2'], [['free-speech', 2]])
            files = sorted(os.listdir(out))
            self.assertEqual(len(files), 16)
            rows = {}
            for f in files:
                rows.update(load_js(out / f))
            self.assertEqual(rows['x-1'], per['x-1'])


class TestCommittedData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = load_js(DATA / 'doctrines.js')
        cls.L = {d['id']: load_js(DATA / 'doctrine-lists' / (d['id'] + '.js')) for d in cls.D['d']}

    def test_full_lists_extend_first_view(self):
        for d in self.D['d']:
            L = self.L[d['id']]
            self.assertEqual(len(L['c']), d['nCases'], d['id'])
            self.assertEqual(len(L['a']), d['nArticles'], d['id'])
            self.assertEqual(L['c'][:len(d['cases'])], d['cases'], d['id'])
            self.assertEqual([a for a, _ in L['a'][:len(d['articles'])]], d['articles'], d['id'])
            for cid, _ in L['c']:
                self.assertTrue(cid in self.D['cases'] or cid in L['r'], (d['id'], cid))
            self.assertFalse(set(L['r']) & set(self.D['cases']), d['id'])
            self.assertEqual({int(k): v for k, v in d['nSrc'].items()},
                             {b: n for b in (1, 2, 4, 8, 32, 64, 128) if (n := sum(1 for _, s in L['c'] if s & b))}, d['id'])

    def test_reviewed_citations(self):
        from scripts.doctrine_candidates import candidates
        reviewed = json.loads((ROOT / 'data/doctrine_citations.json').read_text(encoding='utf-8'))
        proposed = {x['id']: x['matches'] for x in candidates()}
        for cid, matches in reviewed.items():
            for did, leads in matches.items():
                self.assertGreaterEqual(len(set(leads)), 2)
                self.assertTrue(set(leads) <= set(proposed[cid][did]), (cid, did))
        self.assertIn('procedural-due-process', reviewed['1975/74-891'])
        self.assertNotIn('second-amendment', reviewed.get('1978/77-1844', {}))
        for d in self.D['d']:
            did = d['id']
            expected = {cid: tags[did] for cid, tags in reviewed.items() if did in tags}
            self.assertEqual(d.get('cited', {}), expected, did)
            self.assertEqual({cid for cid, bits in self.L[did]['c'] if bits & 128}, set(expected), did)
        panels = {cid: rows for p in (DATA / 'case-doctrines').glob('*.js') for cid, rows in load_js(p).items()}
        for cid, tags in reviewed.items():
            self.assertEqual(set(tags), {row[0] for row in panels[cid] if row[1] & 128}, cid)

    def test_panels_match_lists(self):
        want_c, want_a = set(), set()
        for did, L in self.L.items():
            want_c |= {(cid, did) for cid, _ in L['c']}
            want_a |= {(aid, did, b) for aid, b in L['a']}
        got_c = {(cid, r[0]) for f in os.listdir(DATA / 'case-doctrines') for cid, rs in load_js(DATA / 'case-doctrines' / f).items() for r in rs}
        got_a = {(aid, r[0], r[1]) for f in os.listdir(DATA / 'art-doctrines') for aid, rs in load_js(DATA / 'art-doctrines' / f).items() for r in rs}
        self.assertEqual(got_c, want_c)
        self.assertEqual(got_a, want_a)


if __name__ == '__main__':
    unittest.main()
