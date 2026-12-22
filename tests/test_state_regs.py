"""python -m unittest discover -s tests -p test_state_regs.py"""
import os, sys, unittest

import lxml.html

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_state_regs as B


class Codes:
    def key(self, sec):
        return 'sd23/' + sec if sec == '23-3-42' else None


class Text(unittest.TestCase):
    def test_uncap(self):
        self.assertEqual(B.uncap('DISPOSAL OF PCB WASTE IN THE STATE', {'PCB', 'waste', 'is'}), 'Disposal of PCB Waste in the State')
        self.assertEqual(B.uncap('Scope of rules'), 'Scope of rules')
        self.assertEqual(B.uncap("DRIVER'S LICENSES; PART II"), "Driver's Licenses; Part II")

    def test_superscripts(self):
        d = lxml.html.fromstring('<p>ft<sup>3</sup> on the 1<sup>st</sup> Uses<sup>a</sup> x<sup>Q</sup></p>')
        B.raise_sup(d)
        self.assertEqual(d.text_content(), 'ft³ on the 1st Usesᵃ x^(Q)')

    def test_cited(self):
        got = B.cited(['Law Implemented:SDCL 23-3-42, 99-9-9; section 23-3-42; § 2:01:02:02.01.'], Codes())
        self.assertEqual(got, ['Law Implemented: SDCL ', ['sd23/23-3-42', '23-3-42'], ', 99-9-9; section 23-3-42; § ', ['@02:01:02:02.01', '2:01:02:02.01'], '.'])

    def test_nd_links(self):
        got = B.nd_links('See chapter 23-3-42, section 2-02-01-01.1 and North Dakota Century Code section 23-3-42 or chapter 23-3-42.', Codes())
        self.assertEqual(got, ['See chapter 23-3-42, section ', ['@2-02-01-01.1', '2-02-01-01.1'], ' and North Dakota Century Code section ', ['sd23/23-3-42', '23-3-42'], ' or chapter 23-3-42.'])

    def test_wv_links(self):
        got = B.wv_links('W. Va. Code §23-3-42 and rule §64-12-5; see §64-12-6.', '64-12', Codes())
        self.assertEqual(got, ['W. Va. Code §', ['sd23/23-3-42', '23-3-42'], ' and rule §', ['@64-12-5', '64-12-5'], '; see §', ['@64-12-6', '64-12-6'], '.'])

    def test_table_spans(self):
        t = lxml.html.fromstring('<table><tr><td colspan="2">A<br>B</td><td>C</td></tr><tr><td></td></tr></table>')
        self.assertEqual(B.rows(t), [['row', [['A B', 2, 1], 'C']]])


if __name__ == '__main__':
    unittest.main()
