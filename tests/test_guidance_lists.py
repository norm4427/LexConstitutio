"""Agencies' own guidance lists (scripts/build_guidance_lists.py): reading each site's markup, dates, references, and the published files."""
import json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_guidance_lists as G


class Reads(unittest.TestCase):
    def test_dates(self):
        for a, b in (('10/25/2004', '2004-10-25'), ('2021-01-15', '2021-01-15'), ('October 1, 2020', '2020-10-01'), ('2013', '2013'), ('2017-02', '2017-02'),
                     ('-/-/-', ''), ('13/40/2020', ''), ('1/1/0201', ''), ('', '')):
            self.assertEqual(G.iso(a), b, a)

    def test_epa(self):
        head = 'Document Name,Original Issue Date,Date Added to this List,Identifier,Topics,Description/Summary,URL\n'
        r = G.parse_epa(head + '"Kit Car Policy (pdf)(3 pp, 128 K)",7/8/1994,2/28/2020,325-1994,"Clean Air Act, Vehicles",About kit cars.,https://www.epa.gov/kit\n,,,,,,\n', 'Enforcement')
        self.assertEqual(r, [['Kit Car Policy', 'https://www.epa.gov/kit', 'Enforcement', '1994-07-08', '', '325-1994', 'Clean Air Act, Vehicles', 'About kit cars.']])
        self.assertEqual(G.parse_epa(head + 'X (TNW Memo),1/1/1980,,,,,https://www.epa.gov/x\n', 'Water')[0][:4:3], ['X (TNW Memo)', '1980'])
        with self.assertRaises(ValueError):
            G.parse_epa('A,B\n1,2\n', 'Water')

    def test_hud(self):
        r = G.parse_hud('<tr><td>2014-01</td><td>No link</td></tr><tr><td>95-4</td><td><a href="/a.doc">HOME <b>Program</b></a></td></tr>'
                        '<tr><td>2023-12</td><td><a href="/b.pdf"><strong>SUBJECT:</strong> Vouchers</a></td><td>Superseded by 2024-1</td></tr>', 'Housing', 'Notice')
        self.assertEqual([(x[0], x[3], x[5], x[8]) for x in r], [('HOME Program', '1995', '95-4', ''), ('Vouchers', '2023', '2023-12', 'w')])

    def test_references(self):
        self.assertEqual(G.refs_of('see 40 C.F.R. Part 85, 29 CFR 1910.120 and 42 U.S.C. § 7401; CFR 264; 99 CFR 1'), {'c:40:85', 'c:29:1910', 'u:42:7401'})

    def test_tidy(self):
        r = G.tidy([['B', '/x y', '', '2001', '', '', '', 'B.'], ['B', '/x y', '', '2001', '', '', '', ''], ['A [Rescinded 2/14/2025 by GC 25-05]', 'https://z.gov/1', '', '2024', '', '', '', 'd'],
                    ['C', 'javascript:alert(1)', '', '', '', '', '', '']], 'https://www.hud.gov')
        self.assertEqual([(x[0][0], x[1], x[7], x[8]) for x in r], [('A', 'https://z.gov/1', 'w', 'd'), ('B', '~/x%20y', '', '')])


class Published(unittest.TestCase):
    def test_files(self):
        load = lambda f: json.loads((lambda s: s[s.index(']=' if '[\"' in s[:60] else '=') + (2 if '[\"' in s[:60] else 1):])(open(os.path.join(G.OUT, f), encoding='utf-8').read()).rstrip().rstrip(';'))
        I, R = load('index.js'), load('refs.js')
        self.assertEqual(list(I), list(G.AGENCIES))
        for k, a in I.items():
            rows = load(k + '.js')
            self.assertEqual(len(rows), a['n'], k)
            self.assertTrue(all(len(r) == 8 and r[0] and re.match(r'~/|https?://', r[1]) and '<' not in r[1] for r in rows), k)
            self.assertEqual([r[3] for r in rows], sorted((r[3] for r in rows), reverse=True), k)
            self.assertFalse([r[0] for r in rows if re.search(r'</?[a-z]+>|&(amp|nbsp|#\d+);', r[0])], k)
            self.assertEqual(len([f for f in os.listdir(G.OUT) if re.fullmatch(k + r'-\d+\.js', f)]), -(-len(rows) // G.STEP), k)
            self.assertTrue(all(i < len(rows) for v in R.values() for i in v.get(k, [])), k)


if __name__ == '__main__':
    unittest.main()
