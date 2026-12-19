"""Checks for scripts/build_fedreg.py and scripts/ecfr_refresh.py with made-up API answers (no network).

    python -m unittest discover -s tests -p "test_fedreg.py"
"""
import gzip, json, os, sys, tempfile, unittest, urllib.parse
import datetime as dt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_fedreg as fr  # noqa: E402
import ecfr_refresh as er  # noqa: E402


def eo(doc, num, title, signed, pub, pres='joe-biden', notes=''):
    return {'document_number': doc, 'subtype': 'Executive Order', 'executive_order_number': num, 'title': title,
            'signing_date': signed, 'publication_date': pub, 'citation': '86 FR 1', 'president': {'identifier': pres, 'name': 'Joseph R. Biden Jr.'},
            'disposition_notes': notes}


class FedRegTest(unittest.TestCase):
    def test_relations(self):
        self.assertEqual(fr.relations('Revokes: EO 13767, January 25, 2017; EO 13768, January 25, 2017\nSee: EO 14010, February 2, 2021'),
                         [('revokes', 13767), ('revokes', 13768), ('see', 14010)])
        self.assertEqual(fr.relations('Revoked by: EO 14148, January 20, 2025'), [('revoked', 14148)])
        self.assertEqual(fr.relations('Revoked in part by: EO 14000; Amended by: Executive Order 14001'), [('revoked-part', 14000), ('amended', 14001)])
        self.assertEqual(fr.relations('Supersedes in part: EO 12866, September 30, 1993'), [('supersedes-part', 12866)])
        self.assertEqual(fr.relations(''), [])
        self.assertEqual(fr.relations('Notice of January 13, 2021'), [])

    def test_split_large_ranges(self):
        calls = []

        def fetch(url):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            lo, hi = q['conditions[publication_date][gte]'][0], q['conditions[publication_date][lte]'][0]
            page = int(q['page'][0])
            calls.append((lo, hi, page))
            days = (dt.date.fromisoformat(hi) - dt.date.fromisoformat(lo)).days + 1
            count = days * 20     # 20 documents a day
            per = int(q['per_page'][0])
            start = (page - 1) * per
            res = [{'document_number': f'{lo}-{i}'} for i in range(start, min(count, start + per))]
            return json.dumps({'count': count, 'total_pages': -(-count // per), 'results': res}).encode()

        rows = fr.fetch_range([('[type][]', 'RULE')], ['document_number'], '2024-01-01', '2024-12-31', fetch)
        self.assertEqual(len(rows), 366 * 20)
        self.assertTrue(all((dt.date.fromisoformat(hi) - dt.date.fromisoformat(lo)).days + 1 <= fr.LIMIT // 20 or p == 1 for lo, hi, p in calls))

    def test_short_answer_is_an_error(self):
        def fetch(url):
            return json.dumps({'count': 5, 'total_pages': 1, 'results': [{'document_number': 'x'}]}).encode()
        with self.assertRaises(RuntimeError):
            fr.fetch_range([], ['document_number'], '2024-01-01', '2024-01-02', fetch)

    def test_build(self):
        pres = {
            2021: [eo('2021-01753', 13985, 'Advancing Racial Equity', '2021-01-20', '2021-01-25', notes='Revoked by: EO 14148, January 20, 2025'),
                   {'document_number': '2021-02000', 'subtype': 'Proclamation', 'proclamation_number': '10141', 'title': 'Ending Discriminatory Bans',
                    'signing_date': '2021-01-20', 'publication_date': '2021-01-25', 'citation': '86 FR 7005', 'president': {'identifier': 'joe-biden', 'name': 'Joseph R. Biden Jr.'}}],
            2025: [eo('2025-01901', 14148, 'Initial Rescissions of Harmful Executive Orders', '2025-01-20', '2025-01-28', pres='donald-trump',
                      notes='Revokes: EO 13985, January 20, 2021; EO 99999')],
        }
        pres[2025][0]['president']['name'] = 'Donald J. Trump'
        rules = {2025: [
            {'document_number': '2025-00001', 'type': 'Rule', 'title': 'Air Plan Approval', 'publication_date': '2025-02-03', 'effective_on': '2025-03-05',
             'citation': '90 FR 100', 'agencies': [{'slug': 'environmental-protection-agency', 'name': 'Environmental Protection Agency', 'parent_id': None}],
             'cfr_references': [{'title': 40, 'part': '52'}, {'title': 40, 'part': '52'}, {'title': None, 'part': 'x'}], 'regulation_id_numbers': ['2060-AV00']},
            {'document_number': '2025-00002', 'type': 'Proposed Rule', 'title': 'Proposed Standards', 'publication_date': '2025-01-10', 'effective_on': None,
             'comments_close_on': '2025-03-11', 'citation': '90 FR 50', 'agencies': [{'slug': 'environmental-protection-agency', 'name': 'Environmental Protection Agency'}],
             'cfr_references': [{'title': 40, 'part': '60'}]},
        ]}
        files = fr.build(pres, rules, '2026-12-18')
        idx = files['index.js'][2]
        self.assertEqual(idx['pres'], {2021: 2, 2025: 1})
        self.assertEqual(idx['rules'], {2025: [1, 1]})
        self.assertEqual([p[0] for p in idx['presidents']], ['joe-biden', 'donald-trump'])
        self.assertEqual(idx['eo'], [[2021, 13985, 13985], [2025, 14148, 14148]])
        self.assertEqual(idx['agencies'], [['environmental-protection-agency', 'Environmental Protection Agency', 0]])
        self.assertEqual(idx['cfr'], ['40'])
        r2021 = files['pres/2021.js'][2]
        order = next(r for r in r2021 if r[1] == 'eo')
        self.assertEqual(order[8], [['revoked', 14148]])          # stated in the notes
        r2025 = files['pres/2025.js'][2]
        self.assertEqual(r2025[0][8], [['revokes', 13985], ['revokes', 99999]])   # an EO not in the data keeps its link
        procl = next(r for r in r2021 if r[1] == 'proc')
        self.assertEqual(procl[2], '10141')
        self.assertEqual(procl[8], [])
        rules25 = files['rules/2025.js'][2]
        self.assertEqual([r[1] for r in rules25], ['P', 'R'])     # by publication date
        self.assertEqual(rules25[1][8], '40:52')                  # duplicates and bad references dropped
        self.assertEqual(rules25[0][6], '2025-03-11')             # comment deadline on proposals only
        self.assertEqual(rules25[1][6], '')
        self.assertEqual(files['cfr/40.js'][2]['52'][0][:4], ['2025-00001', 'R', '2025-02-03', '2025-03-05'])

    def test_inverse_relation_added(self):
        pres = {2021: [eo('a', 13985, 'A', '2021-01-20', '2021-01-25')],
                2025: [eo('b', 14148, 'B', '2025-01-20', '2025-01-28', notes='Revokes: EO 13985')]}
        files = fr.build(pres, {}, '2026-12-18')
        self.assertEqual(files['pres/2021.js'][2][0][8], [['revoked', 14148]])

    def test_write(self):
        with tempfile.TemporaryDirectory() as d:
            fr.write({'index.js': ('FR_INDEX', None, {'a': 1}), 'pres/2021.js': ('FR_PRES', '2021', [['x']])}, d)
            self.assertEqual(open(os.path.join(d, 'index.js'), encoding='utf-8').read(), 'window.FR_INDEX = {"a":1};\n')
            self.assertIn('window.FR_PRES["2021"] = [["x"]];', open(os.path.join(d, 'pres', '2021.js'), encoding='utf-8').read())


PART_XML = b'''<?xml version="1.0"?>
<DIV5 N="52" NODE="40:2.0.1.1.2" TYPE="PART"><HEAD>PART 52 - APPROVAL AND PROMULGATION OF IMPLEMENTATION PLANS</HEAD>
<AUTH><HED>Authority:</HED><PSPACE>42 U.S.C. 7401 et seq.</PSPACE></AUTH>
<DIV8 N="52.21" TYPE="SECTION"><HEAD>&#167; 52.21 Prevention of significant deterioration of air quality.</HEAD>
<P>(a) <I>Plan disapproval.</I> The provisions of this section are applicable.</P></DIV8></DIV5>'''


class EcfrRefreshTest(unittest.TestCase):
    def fake(self, routes):
        def fetch(url):
            for k, v in routes.items():
                if k in url:
                    if isinstance(v, Exception):
                        raise v
                    return v if isinstance(v, bytes) else json.dumps(v).encode()
            raise AssertionError('unexpected ' + url)
        return fetch

    def test_check_lists_parts_amended_after_the_text(self):
        titles = {'titles': [{'number': 40, 'latest_amended_on': '2026-12-19', 'latest_issue_date': '2026-12-19', 'up_to_date_as_of': '2026-12-19'},
                             {'number': 1, 'latest_amended_on': '2022-12-29', 'latest_issue_date': '2026-11-01', 'up_to_date_as_of': '2026-12-19'},
                             {'number': 35, 'reserved': True}]}
        versions = {'content_versions': [
            {'part': '52', 'amendment_date': '2026-12-19', 'issue_date': '2026-12-19'},
            {'part': '52', 'amendment_date': '2026-12-18', 'issue_date': '2026-12-18'},
            {'part': '60', 'amendment_date': '2026-12-18', 'issue_date': '2026-12-18'},
            {'part': None}]}
        seen = []

        def fetch(url):
            seen.append(url)
            return self.fake({'titles.json': titles, 'versions/title-40.json': versions})(url)

        st = {'checked': '', 'ecfr': '', 'titles': {}, 'pending': {'1': {'5': '2026-01-01'}}}
        pending = er.check(set(), st, '2026-12-17', fetch, dt.date(2026, 12, 20))
        self.assertEqual(pending, {'40': {'52': '2026-12-19', '60': '2026-12-18'}})
        self.assertEqual(st['pending'], {'40': {'52': '2026-12-19', '60': '2026-12-18'}})   # title 1: nothing newer, cleared
        self.assertEqual(st['titles']['40'], {'text': '2026-12-17', 'amended': '2026-12-19', 'issue': '2026-12-19'})
        self.assertNotIn('35', st['titles'])
        self.assertEqual(st['ecfr'], '2026-12-19')
        self.assertEqual(st['checked'], '2026-12-20')
        self.assertTrue(any('issue_date%5Bgte%5D=2026-12-18' in u for u in seen))
        self.assertFalse(any('title-1.json' in u for u in seen))      # issue date not after the text: no change log asked for

    def test_part_items(self):
        items = er.part_items(PART_XML, '52')
        self.assertEqual(items[0], ['h', 'Authority:'])
        self.assertIn(['h', '§ 52.21 Prevention of significant deterioration of air quality.'], items)
        self.assertIn(['p', '(a) Plan disapproval. The provisions of this section are applicable.'], items)
        self.assertIsNone(er.part_items(PART_XML, '53'))

    def test_update_keeps_history_and_snapshots(self):
        with tempfile.TemporaryDirectory() as d:
            old = (er.SRC, er.STRUCT, er.UPD, er.HIST)
            er.SRC, er.STRUCT, er.UPD, er.HIST = (os.path.join(d, x) for x in ('src', 'structure', 'updates', 'history'))
            try:
                os.makedirs(os.path.join(er.SRC, '40'))
                with open(os.path.join(er.SRC, '40', '52.json.gz'), 'wb') as f:
                    f.write(gzip.compress(b'[["p","old"]]'))
                os.makedirs(er.STRUCT)
                open(os.path.join(er.STRUCT, '40.json'), 'w').write('{}')
                gone = er.urllib.error.HTTPError('u', 404, 'Not Found', {}, None)
                fetch = self.fake({'part=52': PART_XML, 'part=99': gone})
                st = {'titles': {'40': {'text': '2026-12-17', 'issue': '2026-12-19'}}, 'pending': {'40': {'52': '2026-12-19', '99': '2026-12-19'}}}
                done = er.update(st['pending'], st, fetch)
                self.assertEqual(done, {'40': '2026-12-19'})
                new = json.loads(gzip.open(os.path.join(er.SRC, '40', '52.json.gz')).read())
                self.assertIn(['h', '§ 52.21 Prevention of significant deterioration of air quality.'], new)
                self.assertEqual(json.loads(gzip.open(os.path.join(er.HIST, '2026-12-17', '40', '52.json.gz')).read()), [['p', 'old']])
                self.assertTrue(os.path.exists(os.path.join(er.UPD, '2026-12-19', 'title-40', 'part-52.xml')))
                self.assertEqual(json.loads(gzip.open(os.path.join(er.SRC, '40', '99.json.gz')).read()), [])   # removed part: empty, shown reserved
                self.assertFalse(os.path.exists(os.path.join(er.STRUCT, '40.json')))
                er.mark_published(st, done)
                self.assertEqual(st['titles']['40']['text'], '2026-12-19')
                self.assertEqual(st['pending'], {})
            finally:
                er.SRC, er.STRUCT, er.UPD, er.HIST = old


if __name__ == '__main__':
    unittest.main()
