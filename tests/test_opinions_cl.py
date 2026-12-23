"""scripts/build_opinions_cl.py: a decision read from the copy without scans (html_lawbox) is cut into its opinions, notes go with their marks,
and the copy with page numbers is chosen. Run: python tests/test_opinions_cl.py"""
import os, sys, unittest

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, 'scripts')
import build_opinions as b  # noqa: E402
import build_opinions_cl as m  # noqa: E402

PAGE = '''<div><center><b>1 U.S. 10 (1990)</b></center><center><h1>DOE<br>v.<br>ROE</h1></center>
<p><span class="star-pagination">*11</span> White, J., delivered the opinion of the Court, in which Rehnquist, C. J., joined. Scalia, J., filed a dissenting opinion, <i>post,</i> p. 14.</p>
<p><i>Ann Lee</i> argued the cause for petitioner.</p>
<p>Justice White delivered the opinion of the Court.</p>
<p>The <i>first</i> point.<sup>[1]</sup> It rests on ง 3.</p><p><span class="star-pagination">*12</span> Justice Scalia relies on four cases, <i>post,</i> dissenting from none of them, and they are all beside the point in every way that matters here.</p>
<p>Justice O'Connor, concurring.</p><p>I agree.</p>
<p><span class="star-pagination">*14</span> Justice Scalia, with whom Justice Kennedy joins, dissenting.</p><p>I would not.<sup>[1]</sup></p>
<h2>NOTES</h2><p>[1]  First note.</p><p>More of it.</p><p>[1]  Second note.</p></div>'''


class Lawbox(unittest.TestCase):
    def setUp(self):
        self.doc = b.parse_case(m.from_lawbox(PAGE), {'id': 'x', 'dec': '1990-01-01'}, type('L', (), {'find': lambda *a: [], 'resolve': lambda *a: None})())

    def test_opinions(self):
        self.assertEqual([(o['k'], o['a']) for o in self.doc], [('majority', 'Justice White'), ('concurrence', 'Justice O’Connor'), ('dissent', 'Justice Scalia')])
        self.assertEqual(self.doc[0]['p'][1][0], 'delivered the opinion of the Court.')

    def test_notes(self):
        self.assertEqual([[p[0] for p in o['fn'][0][1]] for o in (self.doc[0], self.doc[2])], [['First note.', 'More of it.'], ['Second note.']])

    def test_pages_and_characters(self):
        self.assertEqual([k[1] for o in self.doc for p in o['p'] for k in p[1]], ['12', '14'])
        self.assertIn('§ 3', self.doc[0]['p'][2][0])
        self.assertEqual(m.characters("a `quoted' word\x97and"), 'a ‘quoted’ word—and')

    def test_numbered_copy_first(self):
        case = {'id': 'y', 'n': 'Doe v. Roe', 'y': 1990}
        rec = [{'id': 1, 'name': 'Doe v. Roe', 'full': '', 'date': '1990-02-01'}, {'id': 2, 'name': 'Doe v. Roe', 'full': '', 'date': '1990-02-01'}]
        ops = {1: [{'tx': {'html': 'x' * 3000}}], 2: [{'tx': {'xml_harvard': 'x' * 2000}}]}
        self.assertEqual(m.pick(case, rec, ops)[0]['id'], 2)


if __name__ == '__main__':
    unittest.main()
