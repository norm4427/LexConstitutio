"""Citation matching for administrative records (scripts/build_admin_cites.py) and the corpus reader (admin_corpus.py)."""
import collections, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import admin_corpus as A             # noqa: E402
import build_admin_cites as B        # noqa: E402


def records():
    R = B.Records()
    R.info = {'ag/bia/27-316': ('A-B-', 2018), 'ag/bia/27-300': ('Older', 2018), 'ag/bia/13-195': ('Lee', 1969), 'ag/bia/13-195b': ('Garcia', 1969),
              'ag/nlrb/351-95': ('Sunrise', 2007), 'ag/nlrb/375-n78': ('UPS', 2026), 'ag/mspb/x': ('Bryant', 2022), 'fr/rule': ('Final rule', 2024),
              'fr/next': ('Next rule', 2024), 'fr/guide': ('Guidance', 2024), 'fr/eo': ('An order', 2017), 'fr/ssr': ('SSR 96-8p', 1996), 'ag/oshrc/1': ('Dravo', 1980)}
    for rep, v, p, k in [('bia', 27, 316, 'ag/bia/27-316'), ('bia', 27, 300, 'ag/bia/27-300'), ('bia', 13, 195, 'ag/bia/13-195'), ('bia', 13, 195, 'ag/bia/13-195b'),
                         ('nlrb', 351, 95, 'ag/nlrb/351-95'), ('mspn', 2022, 1, 'ag/mspb/x')]:
        R.add(rep, v, p, k)
    R.start['nlrb'][('n', 375)] = {78: ['ag/nlrb/375-n78']}
    R.docket = collections.defaultdict(set, {'16317': {'ag/oshrc/1'}, '76-1': {'a', 'b'}})
    R.pages[89] = [(42062, 42327, 'fr/rule'), (42327, 42330, 'fr/next')]
    R.first[89, 50000] = ['fr/guide']
    R.eo, R.ssr = {13769: 'fr/eo'}, {'96-8': 'fr/ssr'}
    return R


class Cites(unittest.TestCase):
    def get(self, text, year=2025):
        return {k: v[0] for k, v in B.cites(records(), text.translate(B.DASH), year).items()}

    def test_reporters(self):
        self.assertEqual(self.get('Matter of A-B-, 27 I. & N. Dec. 316, 320 (A.G. 2018); 27 I & N Dec. at 319.'), {'ag/bia/27-316': 2})
        self.assertEqual(self.get('Sunrise, 351 N.L.R.B. 95, 96 (2007); UPS, 375 NLRB No. 78 (2026)', 2026), {'ag/nlrb/351-95': 1, 'ag/nlrb/375-n78': 1})
        self.assertEqual(self.get('Bryant, 2022 MSPB 1, ¶ 5'), {'ag/mspb/x': 1})

    def test_no_guessing(self):
        self.assertEqual(self.get('27 I. & N. Dec. at 319'), {})                       # never cited in full here
        self.assertEqual(self.get('27 I. & N. Dec. 317'), {})                          # not a first page
        self.assertEqual(self.get('27 I. & N. Dec. 316', 2010), {})                    # older than the decision
        self.assertEqual(self.get('Someone, 13 I. & N. Dec. 195'), {})                 # two decisions on the page, no name
        self.assertEqual(self.get('Matter of Garcia, 13 I. & N. Dec. 195'), {'ag/bia/13-195b': 1})

    def test_federal_register(self):
        self.assertEqual(self.get('89 Fed. Reg. 42,062, 42,070 (May 14, 2024)'), {'fr/rule': 1})
        self.assertEqual(self.get('89 Fed. Reg. at 42,100'), {'fr/rule': 1})
        self.assertEqual(self.get('89 Fed. Reg. 42,062 (May 14, 2003)'), {})           # the printed year disagrees
        self.assertEqual(self.get('89 FR 42327'), {'fr/next': 1})                      # shared page: the one that starts there
        self.assertEqual(self.get('89 Fed. Reg. 50,000 (2024)'), {'fr/guide': 1})
        self.assertEqual(self.get('89 Fed. Reg. 50,001'), {})

    def test_numbers(self):
        self.assertEqual(self.get('Exec. Order No. 13,769; Executive Order 13769; E.O. 13769'), {'fr/eo': 3})
        self.assertEqual(self.get('State Exec. Order No. 10-04'), {})
        self.assertEqual(self.get('SSR 96-8p, 1996 WL 374184; Social Security Ruling 96-8p; SSR 96-p'), {'fr/ssr': 2})
        self.assertEqual(self.get('Dravo Corp., 7 BNA OSHC 2095 (No. 16317, 1980)'), {'ag/oshrc/1': 1})
        self.assertEqual(self.get('X Corp., 7 BNA OSHC 2095 (No. 76-1, 1980)'), {})

    def test_sentence_keeps_reporter(self):
        t = 'We disagree. In re Compean, 25 I. & N. Dec. 1 (A.G. 2009), said more. Next.'
        i = t.index('25 I.')
        self.assertEqual(B.sentence(t, i, i + 17), 'In re Compean, 25 I. & N. Dec. 1 (A.G. 2009), said more.')


class Corpus(unittest.TestCase):
    def test_unpublished_state_set(self):
        """a state board whose index isn't on R2 yet is left out, and a federal one is an error"""
        import io, tempfile, urllib.error
        from unittest import mock

        def missing(url, tries=5):
            raise urllib.error.HTTPError(url, 404, 'Not Found', {}, io.BytesIO())
        with tempfile.TemporaryDirectory() as d, mock.patch.object(A, 'RAW', d), mock.patch.object(A, 'get', missing):
            with mock.patch.object(A, 'SETS', []):
                A.fetch_agency()
                self.assertEqual(A.sets(), [])
            with self.assertRaises(urllib.error.HTTPError):
                A.fetch_agency()

    def test_js(self):
        self.assertEqual(A.js('window.X=window.X||{};window.X[1994]=[["a = {b}"]];'), [['a = {b}']])
        self.assertEqual(A.js('(window.G = window.G || {})[2024] = {"a":["x"]}'), {'a': ['x']})

    def test_flat(self):
        self.assertEqual(A.flat(['See ', ['c:8/1158', '8 U.S.C. § 1158'], '.']), 'See 8 U.S.C. § 1158.')


if __name__ == '__main__':
    unittest.main()
