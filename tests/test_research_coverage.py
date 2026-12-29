import csv
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_research_coverage import INVENTORY, link_check, official_rows, shard
from court_list import fill, rows, us_report
from reindex_article_statutes import repair


class Court(unittest.TestCase):
    def test_inventory(self):
        with INVENTORY.open(encoding='utf-8') as f:
            inventory = list(csv.DictReader(f, delimiter='\t'))
        self.assertEqual(Counter(int(r['term']) for r in inventory),
                         dict(enumerate([73, 63, 68, 66, 58, 60, 67, 74], 2018)))
        self.assertEqual(len({(r['term'], r['row']) for r in inventory}), 529)
        for r in inventory:
            page = ("<tr><td>{row}</td><td>{printed_date}</td><td>{docket}</td>"
                    "<td><a href='/opinions/file.pdf'>Test</a></td>"
                    "<td></td><td>{printed_cite}</td></tr>").format(**r)
            parsed = rows(page, int(r['term']) % 100)
            self.assertEqual([(c['dec'], c['cit']) for c in parsed], [(r['date'], r['cite'])])

    def test_printed_variants(self):
        self.assertEqual(us_report('608 U.S 278'), '608 U.S. 278')
        for bad in ('591 U.S. ___', '591 U.S.C. 894', '591 U.S. 894, 900'):
            self.assertFalse(us_report(bad))
        page = """<tr><td>61</td><td>7/9/20</td><td>18-9526</td>
          <td><a href="/opinions/preliminaryprint/591US2PP.pdf#page=453">McGirt</a></td>
          <td>G</td><td>591 U.&nbsp;S. 894</td></tr>"""
        case = dict(id='2019/18-9526', d='18-9526', t='2019', dec='2020-07-09',
                    cit='140 S. Ct. 2452', citUS='591 U.S. ___')
        self.assertEqual(fill(page, 19, [case]), [case['id']])
        self.assertEqual(case['citUS'], '591 U.S. 894')
        self.assertEqual(case['cit'], '140 S. Ct. 2452')
        self.assertEqual(fill(page, 19, [case]), [])
        self.assertEqual(rows(page, 20), [])
        self.assertEqual(rows(page.replace('7/9/20', '2/31/20'), 19), [])

    def test_shared_page_different_term_and_ambiguity(self):
        r = dict(term='2023', docket='141, Orig.', date='2024-06-21', cite='602 U.S. 943')
        c = dict(id='a', d='22O141', dec=r['date'], t='2022', cit=r['cite'])
        other = dict(c, d='23-100', id='b')
        result = official_rows([c, other], {'b'}, [r])
        self.assertEqual(result['review'][0]['issues'], ['different_term', 'no_reader_entry'])
        c['t'] = '2023'
        result = official_rows([c, dict(c, id='z')], {'a'}, [r])
        self.assertEqual(result['review'][0]['issues'], ['ambiguous'])
        self.assertEqual(official_rows([other], {'b'}, [r])['review'][0]['issues'], ['unmatched'])


class Links(unittest.TestCase):
    def test_asymmetry(self):
        result = link_check({('a', 'c'): 1, ('a', 'z'): 2}, {('a', 'c'): 3}, {'a'}, {'c'})
        self.assertEqual(result['unknown_ids'], [('a', 'z')])
        self.assertEqual(result['forward_only'], [('a', 'z')])
        self.assertEqual(result['count_conflicts'], [('a', 'c')])

    def test_reindex_validates_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / 'docs/data/stat-art'
            folder.mkdir(parents=True)
            articles = root / 'site-data/articles/articles.js'
            articles.parent.mkdir(parents=True)
            articles.write_text('window.CL_DATA={"articles":[{"id":"new","j":"journal"}]};')
            (folder / 'index.js').write_text('window.STAT_ART_INDEX={"t":{"42":1},"n":1,"j":["old"]};')
            old = folder / 'a-old.js'
            old.write_text('window.STAT_ART_A["old"]={"stub":[["42/1983",2]]};')
            source = folder / 't-42.js'
            for key, n in [('unknown', 2), ('new', 1), ('new', 2)]:
                source.write_text('window.STAT_ART["42"]=' + json.dumps({'1983': [[key, n, []]]}) + ';')
                if key != 'new' or n != 2:
                    with self.assertRaises(ValueError):
                        repair(root, write=True)
                    self.assertTrue(old.exists())
            self.assertEqual(repair(root), (2, 1))
            self.assertTrue(old.exists())
            repair(root, write=True)
            self.assertFalse(old.exists())
            self.assertEqual(shard(folder / 'a-journal.js'), {'new': [['42/1983', 2]]})
            self.assertEqual(repair(root), (0, 0))
