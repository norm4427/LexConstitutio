"""scripts/build_enacted.py: what a source credit asks for, and which provision of a Statutes at Large volume answers it."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_enacted as B
try:
    from lxml import etree
except ImportError:
    etree = None

VOL = '''<statutesAtLarge xmlns="http://schemas.gpo.gov/xml/uslm">
<pLaw><meta><docNumber>352</docNumber><congress>88</congress><publicPrivate>public</publicPrivate><approvedDate>1964-07-02</approvedDate></meta>
<main><page identifier="/us/stat/78/255">78 STAT. 255</page>
<section><heading><inline>discrimination because of race</inline></heading><num value="703">Sec. 703. </num>
<subsection><num value="a">(a)</num><content> It shall be an unlawful employment prac-<page identifier="/us/stat/78/256">78 STAT. 256</page>tice for an employer to discriminate.</content></subsection></section>
<section><num value="704">Sec. 704. </num><content>Title II of the Other Act is amended by adding at the end the following:
<quotedContent><section><num value="230">“Sec. 230. </num><content>No provider shall be treated as the publisher.”.</content></section></quotedContent></content></section></main></pLaw>
<pLaw><meta><docNumber>353</docNumber><congress>88</congress><publicPrivate>public</publicPrivate><approvedDate>1964-07-02</approvedDate></meta>
<main><section><num value="703">Sec. 703. </num><content>Another law on the same page with the same number.</content></section></main></pLaw></statutesAtLarge>'''


def rec(src, text='x'):
    return {'src': src, 'b': [[0, '', text]]}


class Targets(unittest.TestCase):
    def test_credit(self):
        g = B.targets('42', '2000e-2', rec('(Pub. L. 88–352, title VII, § 703, July 2, 1964, 78 Stat. 255; Pub. L. 92–261, § 8(a), (b), Mar. 24, 1972, 86 Stat. 109.)'))
        self.assertEqual((g['vol'], g['page'], g['num'], g['law'], g['quoted'], g['now']), ('78', '255', '703', 'pl-88-352', False, ''))

    def test_added(self):
        g = B.targets('47', '230', rec('(June 19, 1934, ch. 652, title II, § 230, as added Pub. L. 104–104, title V, § 509, Feb. 8, 1996, 110 Stat. 137; amended Pub. L. 105–277, div. C, title XIV, § 1404(a), Oct. 21, 1998, 112 Stat. 2681–739.)'))
        self.assertEqual((g['vol'], g['page'], g['num'], g['by'], g['law'], g['quoted']), ('110', '137', '230', '509', 'pl-104-104', True))

    def test_revised_statutes_and_repealed_left_out(self):
        self.assertIsNone(B.targets('42', '1983', rec('(R.S. § 1979; Pub. L. 96–170, § 1, Dec. 29, 1979, 93 Stat. 1284.)')))
        self.assertIsNone(B.targets('42', '1', dict(rec('(Pub. L. 88–352, title VII, § 703, July 2, 1964, 78 Stat. 255.)'), st='repealed')))


class Text(unittest.TestCase):
    def test_tidy(self):
        self.assertEqual(B.tidy('prac-\x01\n tice , and  well-known'), 'practice, and well-known')

    def test_unquote(self):
        self.assertEqual(B.unquote([[1, '“(a) First.'], [1, '“(b) The term ‘x’ means y.”.']]), [[1, '(a) First.'], [1, '(b) The term ‘x’ means y.']])

    def test_reads_alike(self):
        self.assertTrue(B.reads_alike([[0, 'Nothing in this Act shall limit the authority of a State.']], 'Nothing in this chapter shall limit the authority of a State.'))
        self.assertFalse(B.reads_alike([[0, 'The Commission shall meet on a regular basis.']], 'Whoever forges any bond shall be fined or imprisoned.'))


@unittest.skipUnless(etree, 'lxml is not installed')
class Volume(unittest.TestCase):
    def read(self, k, src, text=''):
        g = B.targets('42', k, rec(src, text))
        return B.read_volume('78', [g], etree.fromstring(VOL))

    def test_the_right_law(self):
        out, _ = self.read('2000e-2', '(Pub. L. 88–352, title VII, § 703, July 2, 1964, 78 Stat. 255; Pub. L. 92–261, § 8, Mar. 24, 1972, 86 Stat. 109.)')
        r = out['42/2000e-2']
        self.assertEqual(r['h'], 'Discrimination because of race')
        self.assertEqual(r['p'], [[1, '(a) It shall be an unlawful employment practice for an employer to discriminate.']])

    def test_quoted_text(self):
        out, _ = self.read('230', '(June 19, 1934, ch. 652, § 230, as added Pub. L. 88–352, § 704, July 2, 1964, 78 Stat. 256; amended Pub. L. 105–277, § 1, Oct. 21, 1998, 112 Stat. 2681.)')
        self.assertEqual((out['42/230']['a'], out['42/230']['p'][0][1]), (1, 'No provider shall be treated as the publisher.'))

    def test_wrong_page_and_wrong_text(self):
        self.assertEqual(self.read('5', '(Pub. L. 88–352, § 703, July 2, 1964, 78 Stat. 260; Pub. L. 92–261, § 8, Mar. 24, 1972, 86 Stat. 109.)')[0], {})
        out, why = self.read('5', '(Pub. L. 88–352, § 703, July 2, 1964, 78 Stat. 255.)', 'Whoever forges any bond of the United States shall be fined or imprisoned.')
        self.assertEqual((out, why['not the text the Code has']), ({}, 1))


if __name__ == '__main__':
    unittest.main()
