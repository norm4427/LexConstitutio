"""The checked corrections to Oyez's case lines, questions and flashcards and votes (data/summary_fixes.json, data/flashcard_fixes.json, data/vote_fixes.json) are on
the site, in every copy, and every quotation in them is word for word in the opinion where the repo holds it."""
import glob, html, json, os, re, sys, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)
sys.path.insert(0, 'scripts')
import summary_fixes as sf
import vote_fixes as vf
from build_flashcards_terms import mask, tidy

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
        for p in glob.glob('docs/data/case/*.js') + glob.glob('docs/data/casesum/*.js') + glob.glob('docs/data/rs/t-*.js') + ['docs/data/games.js', 'docs/data/doctrine-evolution.js']:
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
            for e in F['backgrounds'].get(c['c'], {}).get('edits', []):
                if e['says'] not in e['to']:
                    self.assertNotIn(e['says'], c['b'], c['id'])
            self.assertNotRegex(c['b'], r'<h4>(Ruling|Background)</h4><p>\s*<', c['id'])

    def test_term_cards(self):
        for p in glob.glob('docs/data/fc-court-*.js'):
            D = sf.load(os.path.basename(p))[1]
            which = {c['c']: c['f'] for c in D['cards'] if c['k'] == 'which'}
            for c in D['cards']:
                if c['k'] != 'held':
                    continue
                text = re.split(r'<span class="fc-(?:sub|vote)|<p class="fc-src', c['b'])[0]
                self.assertEqual(text, tidy(text), c['c'])   # no bare "Yes." at the start, no ending cut off at "v."
                self.assertGreater(len(text), 25, c['c'])
                if c['c'] in which:
                    self.assertEqual(which[c['c']], 'Which case? ' + mask(text, D['cases'][c['c']]['n']), c['c'])
                u = F['terms'].get(c['c'], {})
                for e in u.get('edits', []):
                    if e['says'] not in e['to']:
                        self.assertNotIn(e['says'], c['b'], c['c'])
                if u.get('reworded'):
                    self.assertIn('Corrected by AI.', c['b'], c['c'])

    def test_dispositions_match_their_dockets(self):
        from build_case_shards import bucket
        fixes = {i: f for i, f in J['cases'].items() if f.get('docket')}
        self.assertEqual(len({f['docket'] for f in fixes.values()}), len(fixes))
        self.assertTrue(set('16-273 22-425 14-1458 14-1516 20-1541 20-449 24-413 20-429 15-486 '
                            '19-1212 20-794 20-37 20-138 19-1328 22-592 16-1017'.split())
                        <= {f['docket'] for f in fixes.values()})
        for i, f in fixes.items():
            docket = f['docket']
            self.assertEqual(C[i]['d'], docket, i)
            if C[i].get('dec'):
                self.assertEqual(C[i]['dec'], f['order_date'], i)
            self.assertIn(f['source'], [f'https://www.supremecourt.gov/docketfiles/{docket}.htm',
                                        f'https://www.supremecourt.gov/docket/docketfiles/html/public/{docket}.html'])
            line = C[i]['ds']
            self.assertEqual(line, sf.new_line(f), i)
            self.assertIn('Corrected by AI', line)
            self.assertIn(f['order_date'], line)
            self.assertIn(docket, line)
            shard = sf.load(f'case/{bucket(i)}.js')[1][i]
            self.assertEqual(shard['ds'], line)
            self.assertEqual(shard.get('dec'), C[i].get('dec'), i)
        for path in ['flashcards.js'] + glob.glob('docs/data/fc-court-*.js'):
            for card in sf.load(os.path.basename(path))[1]['cards']:
                f = fixes.get(card['c'])
                if f and 'from Supreme Court docket' in card['b']:
                    self.assertEqual(card['b'].count(f['source']), 1, card['id'])

    def test_reported_dissenters(self):
        from build_case_shards import bucket
        expected = {
            '1991/91-311': {'John Paul Stevens', 'Antonin Scalia', 'Anthony Kennedy'},
            '1963/503': {'Byron White', 'William O. Douglas', 'Hugo Black'},
            '1991/91-5052': {'John Paul Stevens', 'Harry Blackmun'},
            'scdb/1952-034': {'William O. Douglas', 'Sherman Minton', 'Fred M. Vinson'},
            '2004/03-10198': {'Clarence Thomas', 'Antonin Scalia', 'William Rehnquist'},
        }
        v = vf.read(vf.PATH)[1]
        fixes = json.load(open('data/vote_fixes.json', encoding='utf-8'))['cases']
        idx = {j[0]: k for k, j in enumerate(v['j'])}
        for i, names in expected.items():
            row, f = v['c'][i], fixes[i]
            self.assertEqual({v['j'][j][0] for j, flag in row[3]}, names, i)
            self.assertEqual(len({j for j, flag in row[2] + row[3]}), 8 if i.startswith('1991/') else 9, i)
            self.assertEqual(vf.corrected(row, f, idx), row)
            self.assertEqual(sf.load(f'casex/{bucket(i)}.js')[1][i]['v'], row, i)
            self.assertTrue(f['says'] and '#page=' in f['source'])

    def test_amistad_dissent_without_separate_opinion(self):
        from build_case_shards import bucket
        cid = '1789-1850/none'
        self.assertEqual([k for k, c in C.items() if c.get('cit') == '40 U.S. 518'], [cid])
        v = vf.read(vf.PATH)[1]
        with open('data/vote_fixes.json', encoding='utf-8') as src:
            fix = json.load(src)['cases'][cid]
        idx = {j[0]: i for i, j in enumerate(v['j'])}
        row = v['c'][cid]
        self.assertEqual(row[:2], [7, 1])
        self.assertEqual(row[3], [[idx['Henry Baldwin'], 0]])
        self.assertEqual([j for j, flag in row[2] if flag == 1], [idx['Joseph Story']])
        self.assertEqual(len({j for j, _ in row[2] + row[3]}), 8)
        self.assertEqual(vf.corrected([8, 0, row[2] + row[3], []], fix, idx), row)
        self.assertEqual(vf.corrected(row, fix, idx), row)
        self.assertEqual(sf.load(f'casex/{bucket(cid)}.js')[1][cid]['v'], row)
        self.assertEqual([r[4] for r in sf.load('caseindex.js')[1]['n'] if r[0] == cid], ['7–1'])

    def test_grossman_missing_author_vote(self):
        from build_case_shards import bucket
        cid = '1900-1940/267us87'
        v = vf.read(vf.PATH)[1]
        idx = {j[0]: k for k, j in enumerate(v['j'])}
        with open('data/vote_fixes.json', encoding='utf-8') as src:
            fix = json.load(src)['cases'][cid]
        original = [7, 0, [[j, 0] for j in (57, 62, 65, 66, 69, 70, 71)], []]
        self.assertEqual(fix['source'], 'https://www.govinfo.gov/content/pkg/USREPORTS-267/pdf/USREPORTS-267-87.pdf#page=21')
        row = vf.corrected(original, fix, idx)
        self.assertEqual(row, [8, 0, original[2] + [[idx['William Howard Taft'], 1]], [], 1])
        self.assertEqual(vf.corrected(row, fix, idx), row)
        self.assertEqual(v['c'][cid], row)
        self.assertEqual(sf.load(f'casex/{bucket(cid)}.js')[1][cid]['v'], row)
        with self.assertRaises(ValueError):
            vf.corrected(original, dict(fix, now='9-0'), idx)
        with self.assertRaises(ValueError):
            vf.corrected([1, 1, [], [], 0, [57, idx['William Howard Taft']]], dict(fix, now='2-1'), idx)

    def test_currie_order_author_and_matthews_absence(self):
        from build_case_shards import bucket
        cid = 'scdb/1888-001'
        self.assertEqual(C[cid]['cit'], '129 U.S. 44')
        with open('data/vote_fixes.json', encoding='utf-8') as src:
            fix = json.load(src)['cases'][cid]
        v = vf.read(vf.PATH)[1]
        idx = {name: j for j, (name, _) in enumerate(v['j'])}
        # Legacy 07 lists Matthews, with no row for Fuller. No. 107 follows No. 106 on p. 44.
        original = [8, 0, [[j, 0] for j in (35, 37, 40, 43, 45, 46, 47, 48)], []]
        row = vf.corrected(original, fix, idx)
        self.assertEqual(row, v['c'][cid])
        self.assertEqual(row, sf.load(f'casex/{bucket(cid)}.js')[1][cid]['v'])
        self.assertEqual(vf.corrected(row, fix, idx), row)
        self.assertEqual(row[:2], [8, 0])
        self.assertEqual([j for j, flag in row[2] if flag == 1], [idx['Melville Fuller']])
        self.assertEqual(set(map(tuple, row[2])) - {(idx['Melville Fuller'], 1)},
                         set(map(tuple, original[2])) - {(idx['Stanley Matthews'], 0)})
        with self.assertRaises(ValueError):
            vf.corrected([8, 0, [[idx['Melville Fuller'], 0]] + original[2][1:], []], fix, idx)
        with self.assertRaises(ValueError):
            vf.corrected(original, dict(fix, now='9-0'), idx)
        # 129 U.S. [iii] n. 1 names three exceptions to Matthews's absence.
        self.assertEqual({C[k]['cit'] for k, r in v['c'].items()
                          if C.get(k, {}).get('cit', '').startswith('129 U.S. ')
                          and any(j == idx['Stanley Matthews'] for side in r[2:4] for j, _ in side)},
                         {'129 U.S. 397', '129 U.S. 464', '129 U.S. 465'})

    def test_barnard_and_reporter_exclusions(self):
        from build_case_shards import bucket
        cid = 'scdb/1870-040'
        self.assertEqual(C[cid]['cit'], '77 U.S. 383')
        v = vf.read(vf.PATH)[1]
        idx = {name: j for j, (name, _) in enumerate(v['j'])}
        with open('data/vote_fixes.json', encoding='utf-8') as src:
            fix = json.load(src)['cases'][cid]
        row = v['c'][cid]
        self.assertEqual(row[:2], [5, 2])
        self.assertEqual([v['j'][j][0] for j, flag in row[2] if flag == 1], ['David Davis'])
        self.assertEqual({v['j'][j][0] for j, _ in row[3]}, {'Joseph P. Bradley', 'William Strong'})
        self.assertEqual(len({j for j, _ in row[2] + row[3]}), 7)
        original = [6, 2, [[idx['Samuel Nelson'], 0]] + row[2], row[3]]
        self.assertEqual(vf.corrected(original, fix, idx), row)
        self.assertEqual(vf.corrected(row, fix, idx), row)
        self.assertEqual(sf.load(f'casex/{bucket(cid)}.js')[1][cid]['v'], row)
        self.assertEqual([r[4] for r in sf.load('caseindex.js')[1]['n'] if r[0] == cid], ['5–2'])
        # The memorandum at 77 U.S. v distinguishes "after" from "between".
        for k, r in v['c'].items():
            cite = C.get(k, {}).get('cit', '')
            if not cite.startswith('77 U.S. '):
                continue
            page = int(cite.split()[-1])
            voters = {j for side in r[2:4] for j, _ in side}
            if page > 141:
                self.assertNotIn(idx['Salmon P. Chase'], voters, k)
            if 141 < page < 410:
                self.assertNotIn(idx['Samuel Nelson'], voters, k)

    def test_collector_and_chase_absence(self):
        # 78 U.S. vii excludes Chase from every judgment reported in this volume.
        v = vf.read(vf.PATH)[1]
        collector = '1850-1900/78us113'
        row = v['c'][collector]
        self.assertEqual(row[:2], [7, 1])
        self.assertEqual([v['j'][j][0] for j, k in row[2] if k == 1], ['Samuel Nelson'])
        self.assertEqual([v['j'][j][0] for j, k in row[3]], ['Joseph P. Bradley'])
        volume = [i for i in v['c'] if C.get(i, {}).get('cit', '').startswith('78 U.S. ')]
        self.assertIn(collector, volume)
        for i in volume:
            self.assertNotIn('Salmon P. Chase', [v['j'][j][0] for side in v['c'][i][2:4] for j, k in side], i)

    def test_mississippi_arkansas_opinion(self):
        # 415 U.S. 289, 294 names Blackmun as author and Douglas as dissenter.
        key = '1973/48_orig'
        self.assertEqual(C[key]['cit'], '415 U.S. 289')
        votes = vf.read(vf.PATH)[1]
        major, minor, yes, no = votes['c'][key]
        self.assertEqual([major, minor], [8, 1])
        self.assertEqual([votes['j'][j][0] for j, f in yes if f == 1], ['Harry Blackmun'])
        self.assertEqual([(votes['j'][j][0], f) for j, f in no], [('William O. Douglas', 3)])

    def test_mississippi_arkansas_scdb_order(self):
        try:
            import pandas as pd
        except ImportError:
            self.skipTest('The SCDB builder needs pandas')
        from scdb_lib import match
        # SCDB 2026_01 gives the same identifiers to the signed opinion and a 9-0 row.
        rows = pd.DataFrame([dict(caseId=i, caseName='MISSISSIPPI v. ARKANSAS', term=1973,
                                  docket='48 ORIG', dateDecision='2/26/1974',
                                  usCite='415 U.S. 289', sctCite='94 S. Ct. 1046')
                             for i in ('1973-059', '1973-060')])
        for order in (rows, rows.iloc[::-1]):
            self.assertEqual(match(order, [C['1973/48_orig']]), {'1973-059': '1973/48_orig'})

    def test_votes(self):
        from build_case_shards import bucket
        V = vf.read(vf.PATH)[1]
        idx = {name: j for j, (name, _) in enumerate(V['j'])}
        with open('data/vote_fixes.json', encoding='utf-8') as src:
            X = json.load(src)['cases']
        for i, f in X.items():
            r = V['c'][i]
            self.assertEqual(f'{r[0]}-{r[1]}', f['now'], i)
            self.assertEqual([len(r[2]), len(r[3])], r[:2], i)
            # A correct split can hide swapped sides or a miscredited opinion.
            # In Lynch, White wrote the dissent and Burger and Blackmun joined.
            majority, dissent = dict(r[2]), dict(r[3])
            self.assertEqual(len(majority.keys() | dissent.keys()), sum(r[:2]), i)
            for name, wrote in f.get('dissent', {}).items():
                self.assertEqual(dissent.get(idx[name]), 3 if wrote else 0, (i, name))
            for name, wrote in f.get('majority', {}).items():
                flag = 1 if name == f.get('author') else 2 if wrote else 0
                self.assertEqual(majority.get(idx[name]), flag, (i, name))
            for name in f.get('absent', []):
                self.assertNotIn(idx[name], majority.keys() | dissent.keys(), (i, name))
            if f.get('author'):
                self.assertEqual([V['j'][j][0] for j, k in r[2] if k == 1], [f['author']], i)
            self.assertEqual(vf.corrected(r, f, idx), r, i)
            self.assertEqual(sf.load(f'casex/{bucket(i)}.js')[1][i]['v'], r, i)

    def test_search_result_votes(self):
        with open('data/vote_fixes.json', encoding='utf-8') as src:
            fixes = json.load(src)['cases']
        index = {r[0]: r[4] for r in sf.load('caseindex.js')[1]['n'] if r[0] in fixes}
        seen = set()
        for path in glob.glob('docs/data/sx/d-*.js'):
            with open(path, encoding='utf-8') as src:
                text = src.read()
            self.assertEqual(vf.search_votes(text, fixes), text, path)
            for vote, cid in re.findall(r'vote (\d+–\d+)","([^"]+)"', text):
                if cid in fixes:
                    self.assertEqual(vote, fixes[cid]['now'].replace('-', '–'), cid)
                    self.assertEqual(vote, index[cid], cid)
                    seen.add(cid)
        self.assertEqual(seen, set(fixes))

    def test_search_vote_only_changes_reviewed_pair(self):
        text = '[["A","vote 6–2","a",1],["B","vote 6–2","b",1],["C","vote 7–1","c",1]]'
        fix = {'was': '6-2', 'now': '5-2'}
        self.assertEqual(vf.search_votes(text, {'a': fix, 'c': fix}), text.replace('6–2', '5–2', 1))

    def test_statistics_tab_counts_the_same_votes(self):
        V, seen = vf.read(vf.PATH)[1]['c'], 0
        with open('data/vote_fixes.json', encoding='utf-8') as src:
            orders = {k for k, f in json.load(src)['cases'].items() if 'order_author' in f}
        for p in glob.glob('docs/data/stcases-*.js'):
            rows = vf.read(p)[1]
            # Full opinions require a corresponding correction in scdb_lib.with_vote_fixes.
            self.assertTrue(orders.isdisjoint(r[1] for r in rows))
            seen += len(rows)
            self.assertEqual([(r[1], r[5:7]) for r in rows if r[1] in V and [r[5] or 0, r[6]] != V[r[1]][:2]], [])
        self.assertGreater(seen, 27000)
        for t in vf.read('docs/data/stats.js')[1]['terms']:
            self.assertEqual(sum(int(k.split('-')[1]) * n for k, n in t['splits'].items()), sum(a[4] for a in t['A']), t['t'])   # dissenting votes
            self.assertEqual(sum(t['C']), t['n'], t['t'])

    def test_term_card_copies(self):
        """the sentences corrected on the term cards are corrected in the case summaries too"""
        for p in glob.glob('docs/data/casesum/*.js'):
            s = open(p, encoding='utf-8').read()
            D = json.JSONDecoder().raw_decode(s, s.index('Object.assign(window.CASESUM,') + 29)[0]
            for i, blocks in D.items():
                for b in blocks:
                    if b[0] == 'Ruling' and b[1] == 'Oyez':
                        for e in F['terms'].get(i, {}).get('edits', []):
                            if e['says'] not in e['to'] and e['to']:
                                self.assertNotIn(html.unescape(e['says']), b[2], i)


if __name__ == '__main__':
    unittest.main()
