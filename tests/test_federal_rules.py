"""Federal local rules and jury instructions (docs/data/fed-rules/, scripts/build_federal_rules.py)."""
import json, os, re, sys, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_federal_rules as B


def load(name):
    with open(os.path.join(ROOT, 'docs', 'data', 'fed-rules', name + '.js'), encoding='utf-8') as f:
        s = f.read()
    return json.loads(re.sub(r'^.*?=(?=\{"(?!.*\]=\{))|^window\.FED_RULES_TEXT=.*?\]=', '', s, count=1).rstrip().rstrip(';'))


class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.X = load('index')
        with open(os.path.join(ROOT, 'data', 'federal-rules', 'ca11.json'), encoding='utf-8') as f:
            cls.C = json.load(f)

    def test_every_court_is_listed_once(self):
        courts = [c[0] for c in self.X['courts']] + [d[0] for c in self.X['courts'] for d in c[4]]
        self.assertEqual((len(self.X['courts']), len(courts)), (13, 13 + 94))
        self.assertEqual(len(set(courts)), len(courts))
        self.assertEqual([j[0] for j in self.X['jury']], [c[0] for c in self.X['courts']])
        urls = [r[2] for c in self.X['courts'] for r in [c] + c[4]] + [l[1] for j in self.X['jury'] for l in j[2]]
        for u in urls:
            self.assertRegex(u, r'^https?://[\w.-]+\.(uscourts\.gov|gov)(/|$)')

    def test_instructions_have_text_only_where_it_may_be_shown(self):
        for kind in ('civil', 'criminal'):
            closed = self.C['link_only'].get(kind, [])
            rows = [r for s in self.X['ca11'][kind]['secs'] for r in s[1]]
            self.assertEqual(len({r[0] for r in rows}), len(rows))
            for k, title, page, hist, full in rows:
                linked = any(k == c or k.startswith(c + '.') for c in closed)
                self.assertEqual(full, 0 if linked else 1, k)
                self.assertFalse(re.search(r'§$|\bin,|,,', title), title)
                self.assertEqual([h[0] for h in hist], sorted((h[0] for h in hist), reverse=True), k)
                T = load('ca11-' + B.part_of(kind, k))
                self.assertEqual(k in T, not linked, k)
                if not linked:
                    self.assertGreater(len(' '.join(T[k]['x'] + T[k]['a'])), 60, k)

    def test_every_link_is_in_its_text_and_every_rule_exists(self):
        d = os.path.join(ROOT, 'docs', 'data', 'fed-rules')
        rules = load('ca11-rules')
        self.assertEqual([r[0] for r in self.X['ca11']['rules']['rows']], list(rules))
        for f in os.listdir(d):
            if not f.startswith(('ca11-', 'ca10-', 'ca6-')):
                continue
            for k, t in load(f[:-3]).items():
                text = '\n'.join(t['x'] + t.get('a', []))
                for cite, href in t['l'].items():
                    self.assertIn(cite, text, k)
                    self.assertTrue(href.startswith('#/'), href)

    def test_jury_sets_left_as_links_say_who_wrote_them(self):
        notes = {j[0]: j[3] for j in self.X['jury']}
        for c in ('ca5', 'ca6', 'ca10'):
            self.assertRegex(notes[c], r'Written by .*judges.*law professor', c)
            self.assertFalse({'civil', 'criminal'} & set(self.X.get(c, {})), c)   # no text of these sets on the site: PLANS/federal-local-rules.md

    def test_tenth_circuit_rules(self):
        R, T = self.X['ca10'], load('ca10-rules')
        self.assertEqual([r[0] for r in R['rows']], list(T))
        heads = [b for t in T.values() for b in t['x'] if b.startswith('# ')]
        self.assertTrue(all(h.startswith('# 10th Cir. R. ') for h in heads))
        self.assertEqual(len(heads), sum(r[4] for r in R['rows']))
        self.assertIn('# 10th Cir. R. 46.5 Signing briefs, motions, and other papers; representations to court; sanctions', heads)
        self.assertEqual({r[0]: r[2] for r in R['rows'] if r[2]}, {'6': '6.1, 6.2 (removed)', '15': '15.3', '25': '25.3, 25.4', '30': '30.1',
                                                                    '42': '42.4 (new)', '46': '46.4, 46.5'})   # compared with the 2026 rules
        self.assertFalse([b[:60] for t in T.values() for b in t['x'] if re.match(r'(> )?(§|and |or )', b)])   # paragraphs broken mid-sentence
        for k, t in T.items():
            self.assertEqual(bool(t['x']), k not in R['transferred'], k)
            for cite, href in t['l'].items():
                self.assertNotRegex(href, r'^#/code/local-rules/ca10/(?!(' + '|'.join(map(re.escape, T)) + r')$)', cite)
        self.assertEqual(R['effective'], '2027-01-01')

    def test_sixth_circuit_rules(self):
        R, T = self.X['ca6'], load('ca6-rules')
        self.assertEqual([r[0] for r in R['rows']], list(T))
        heads = [b for t in T.values() for b in t['x'] if b.startswith('# ')]
        self.assertTrue(all(re.match(r'# 6 Cir\. (R\.|I\.O\.P\.) \d+(\.\d+)? \S', h) for h in heads), heads[:3])
        self.assertEqual(len(heads), sum(r[4] for r in R['rows']))
        self.assertIn('# 6 Cir. R. 3 Dismissal for Nonpayment of Fees', heads)   # left out of the court's own contents
        self.assertIn('# 6 Cir. I.O.P. 105 Complaints of Judicial Misconduct', heads)
        self.assertNotIn('# 6 Cir. R. 7 [Reserved]', heads)
        self.assertEqual(set(R['sets']), {'100', '200'})
        self.assertEqual(R['effective'], '2026-07-13')
        self.assertEqual(R['amended']['groups'], ['10', '25', '32', '46'])   # the court's notice of July 13, 2026
        self.assertEqual(R['proposed']['comments_due'], '2027-02-22')   # proposed November 23, 2026
        self.assertIn('Fed. R. App. P. 32(g) must immediately follow', ' '.join(T['32']['x']))
        self.assertNotIn('The NDA does not replace the proof of service', ' '.join(T['25']['x']))   # struck on July 13
        self.assertFalse([b[:60] for t in T.values() for b in t['x'] if re.match(r'(> )?(§|and |or |[\uf000-\uf0ff]|\d So in)|[a-z]', b)])   # broken paragraphs, lost bullets, stray footnotes
        self.assertIn('> (a) Direct Federal Appeals', T['8']['x'])   # a heading on its own line
        for k, t in T.items():
            for cite, href in t['l'].items():
                self.assertNotRegex(href, r'^#/code/local-rules/ca6/(?!(' + '|'.join(map(re.escape, T)) + r')$)', cite)

    def test_next_circuit_sources_are_the_courts_own(self):
        with open(os.path.join(ROOT, 'data', 'federal-rules', 'ca10.json'), encoding='utf-8') as f:
            T = json.load(f)
        for u in T['sources'].values():
            self.assertRegex(u, r'^https://www\.ca10\.uscourts\.gov/')
        self.assertRegex(T['rules_effective'], r'^\d{4}-\d\d-\d\d$')

    def test_circuit_rules_open_with_their_headings(self):
        heads = [b for t in load('ca11-rules').values() for b in t['x'] if b.startswith('# 11th')]
        self.assertEqual(len(heads), sum(r[4] for r in self.X['ca11']['rules']['rows']))
        self.assertIn('# 11th Cir. R. 28-2 Appellee’s Brief', heads)
        self.assertIn('# 11th Cir. R. 40-2 Time', heads)


class Reading(unittest.TestCase):
    def test_titles(self):
        self.assertEqual(B.title('Alibi 18 U.S.C. § 2'), 'Alibi, 18 U.S.C. § 2')
        self.assertEqual(B.title('Minor as Defined in 18 U.S.C. § 2256(8)'), 'Minor as Defined in 18 U.S.C. § 2256(8)')
        self.assertEqual(B.section('BASIC INSTRUCTIONS'), 'Basic instructions')

    def test_a_citation_does_not_end_a_paragraph(self):
        L = lambda x1, y, t: B.Line(72, y, x1, y + 14, t)
        out = B.paragraphs([L(500, 100, 'A motion is decided by one judge. See 11th Cir.'), L(200, 114, 'R. 27-1(d).')])
        self.assertEqual([t for _, t in out], ['A motion is decided by one judge. See 11th Cir. R. 27-1(d).'])


if __name__ == '__main__':
    unittest.main()
