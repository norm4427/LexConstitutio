"""Court decisions that set guidance aside (scripts/guidance_court.py): what may be published, and that the site's file matches the list."""
import json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import guidance_court as G            # noqa: E402


class Entry(unittest.TestCase):
    E = {'issued': '2015-07-22', 'fr': '', 'refs': ['c:29:1910'], 'outcome': 'v', 'why': 'p', 'court': 'cadc', 'case': '4259336', 'date': '2016-09-23',
         'quote': 'we grant the petitions for review and vacate OSHA’s Memorandum'}
    TEXT = 'See 29 C.F.R. § 1910.119. For the foregoing reasons, we grant the petitions *12 for review and vacate OSHA\'s Memorandum for failure to abide.'

    def test_passes(self):
        self.assertEqual(G.problems(self.E, self.TEXT, set()), [])
        self.assertEqual(G.problems({**self.E, 'quote': 'we grant the petitions for review … for failure to abide'}, self.TEXT, set()), [])

    def test_refused(self):
        for change in ({'quote': 'we vacate the Memorandum in full'}, {'quote': 'for failure to abide … we grant the petitions for review'}, {'refs': ['c:29:1926']}, {'refs': ['c:29:191']},
                       {'refs': ['29 CFR 1910']}, {'outcome': 'x'}, {'why': ''}, {'why': 'pz'}, {'fr': '2015-1'}, {'issued': 'July 2015'}, {'issued': '2017'}):
            self.assertTrue(G.problems({**self.E, **change}, self.TEXT, {'2014-17409'}), change)

    def test_act_numbering(self):
        e = {**self.E, 'refs': ['u:21:387j']}
        self.assertTrue(G.problems(e, self.TEXT + ' § 910(a)', set()))
        self.assertEqual(G.problems({**e, 'cited_as': {'u:21:387j': '910(a)'}}, self.TEXT + ' § 910(a)', set()), [])

    def test_addresses(self):
        self.assertEqual((G.address(self.E), G.store(self.E)), ('circuit/cadc/2016/4259336', 'circuit/op/cadc/2016/4259336.js'))
        self.assertEqual(G.address({**self.E, 'court': 'dcd'}), 'district-court/dcd/2016/4259336')
        self.assertEqual(G.address({**self.E, 'court': 'dcd', 'at': 'cadc'}), 'circuit/cadc/2016/4259336')
        self.assertEqual(G.store({'court': 'sc', 'case': '2005/04-623'}), 'scotus/op/2005_04-623.js')


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(G.LIST, encoding='utf-8') as f:
            cls.list = json.load(f)
        with open(G.SITE, encoding='utf-8') as f:
            s = f.read()
        cls.rows = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['rows']

    def test_same_rulings(self):
        self.assertEqual(sorted((e['name'], e['quote'], e.get('note', ''), e.get('later', '')) for e in self.list), sorted((r[10], r[12], r[13], r[14]) for r in self.rows))
        self.assertEqual([r[9] for r in self.rows], sorted((r[9] for r in self.rows), reverse=True))

    def test_no_ruling_twice(self):
        seen = [(r[8], r[0]) for r in self.rows]
        self.assertEqual(len(seen), len(set(seen)))

    def test_documents_are_on_the_guidance_page(self):
        docs = G.listed()
        self.assertTrue([r for r in self.rows if r[3]])
        self.assertEqual([r[3] for r in self.rows if r[3] and r[3] not in docs], [])

    def test_no_code_or_mail(self):
        for r in self.rows:
            self.assertFalse([x for x in r if re.search(r'https?:|<|@|  |^ | $', str(x))], r[10])


if __name__ == '__main__':
    unittest.main()
