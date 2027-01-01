"""Verify the 2011 Constitutional Commentary symposium title fixes across metadata and article indexes."""
import csv
import glob
import html
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EXPECTED = {
    'concomm-11061': {
        't': "Individual Autonomy and Free Speech: Editor's Note",
        'a': ['Dale Carpenter'],
        'y': 2011,
        'v': 27,
        'fp': 249,
        'art_shard': '65',
    },
    'concomm-10841': {
        't': 'Autonomy and Free Speech',
        'a': ['C. Edwin Baker'],
        'y': 2011,
        'v': 27,
        'fp': 251,
        'art_shard': 'a6',
    },
    'concomm-11340': {
        't': 'A Thinker-Based Approach to Freedom of Speech',
        'a': ['Seana Valentine Shiffrin'],
        'y': 2011,
        'v': 27,
        'fp': 283,
        'art_shard': '61',
    },
    'concomm-10368': {
        't': "Seana Shiffrin's Thinker-Based Freedom of Speech: A Response",
        'a': ['Vincent Blasi'],
        'y': 2011,
        'v': 27,
        'fp': 309,
        'art_shard': '3a',
    },
}


def load_js(rel_path):
    with open(os.path.join(ROOT, rel_path), encoding='utf-8') as f:
        s = f.read()
    i = s.index(']=') + 2 if ']=' in s[:80] else s.index('=') + 1
    return json.loads(s[i:].rstrip().rstrip(';'))


class ConcommTitlesTest(unittest.TestCase):
    def test_articles_source_and_refs(self):
        articles = load_js('site-data/articles/articles.js')['articles']
        by_id = {a['id']: a for a in articles}
        for aid, want in EXPECTED.items():
            rec = by_id[aid]
            self.assertEqual(rec['t'], want['t'])
            self.assertEqual(rec['a'], want['a'])
            self.assertEqual(rec['y'], want['y'])
            self.assertEqual(rec['v'], want['v'])
            self.assertEqual(rec['fp'], want['fp'])

        refs = {r['id']: r for r in load_js('docs/data/article-refs.js')}
        for aid, want in EXPECTED.items():
            self.assertEqual(refs[aid]['t'], want['t'])
            self.assertEqual(refs[aid]['a'], want['a'])
            self.assertEqual(refs[aid]['y'], want['y'])

    def test_article_shards_and_cards(self):
        for p in glob.glob(os.path.join(ROOT, 'docs/data/art/*.js')):
            shard = load_js(os.path.relpath(p, ROOT))
            for aid, rec in shard.items():
                if aid in EXPECTED:
                    self.assertEqual(rec['t'], EXPECTED[aid]['t'], p)
                    self.assertEqual(rec['a'], EXPECTED[aid]['a'], p)
                    self.assertEqual(rec['fp'], EXPECTED[aid]['fp'], p)
                for key in ('_rel', '_mb'):
                    for row in rec.get(key) or []:
                        if row[0] in EXPECTED:
                            self.assertEqual(row[1], EXPECTED[row[0]]['t'], f'{p}:{aid}:{key}')

        found_cards = set()
        for p in glob.glob(os.path.join(ROOT, 'docs/data/art-cards/2011-*.js')):
            for rec in load_js(os.path.relpath(p, ROOT)):
                aid = rec.get('id')
                if aid in EXPECTED:
                    self.assertEqual(rec['t'], EXPECTED[aid]['t'], p)
                    self.assertEqual(rec['a'], EXPECTED[aid]['a'], p)
                    self.assertEqual(rec['fp'], EXPECTED[aid]['fp'], p)
                    found_cards.add(aid)
        self.assertEqual(found_cards, set(EXPECTED))

    def test_shortrefs_seo_and_csv(self):
        free_speech = load_js('docs/data/doctrine-arts/free-speech.js')
        fs_by_id = {r['id']: r for r in free_speech}
        for aid, want in EXPECTED.items():
            if aid in fs_by_id:
                self.assertEqual(fs_by_id[aid]['t'], want['t'])

        for aid, want in EXPECTED.items():
            seo_path = os.path.join(ROOT, 'docs/data/seo/a', want['art_shard'] + '.json')
            with open(seo_path, encoding='utf-8') as f:
                seo = json.load(f)
            title, desc, body = seo[aid]
            self.assertIn(want['t'][:30], title)
            self.assertIn(want['t'], desc)
            self.assertIn(want['t'], html.unescape(body))

        with open(os.path.join(ROOT, 'docs/downloads/articles.csv'), encoding='utf-8-sig') as f:
            rows = {r['id']: r for r in csv.DictReader(f)}
        for aid, want in EXPECTED.items():
            self.assertEqual(rows[aid]['title'], want['t'])
            self.assertEqual(rows[aid]['authors'], '; '.join(want['a']))


if __name__ == '__main__':
    unittest.main()
