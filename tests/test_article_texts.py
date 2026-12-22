"""python -m unittest tests.test_article_texts: cutting an article out of a scan that starts and ends on shared pages."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import article_texts as t  # noqa: E402


class Cut(unittest.TestCase):
    ME = {'coll': 'x', 'volume': '9', 'pagerange': '138-139', 'title': 'Service Letter Law Held Valid'}
    BEFORE = {'coll': 'x', 'volume': '9', 'pagerange': '136-138', 'title': 'Fraud on the Mortgagee'}
    AFTER = {'coll': 'x', 'volume': '9', 'pagerange': '139-141', 'title': 'Taxation of Church Property'}
    PS = ['To hold the opposite view is to leave the door open for fraud.', 'Constitutional Law — Service Letter Law Held Valld. — The plaintiff resigned.',
          'The statute was upheld.', 'Taxation of Church Property. — A city taxed a church.']

    def cut(self, ps, *others):
        return t.cut(ps, self.ME, self.ME['title'], {('x', '9'): [self.ME, *others]})

    def test_neighbours_removed(self):
        ps, why = self.cut(self.PS, self.BEFORE, self.AFTER)
        self.assertEqual(ps, ['Service Letter Law Held Valld. — The plaintiff resigned.', 'The statute was upheld.'])

    def test_left_out_when_unsure(self):
        self.assertIsNone(self.cut(self.PS[2:], self.BEFORE)[0])
        self.assertIsNone(self.cut(self.PS[:3], self.AFTER)[0])

    def test_licences(self):
        for ok in ('CC BY 4.0', 'CC BY-NC 4.0', 'CC BY-SA 3.0', 'Public domain'):
            self.assertTrue(t.OPEN.match(ok))
        for no in ('', 'CC BY-NC-ND 4.0', 'CC BY-ND 4.0', 'In Copyright'):
            self.assertFalse(t.OPEN.match(no))

    def test_paragraphs(self):
        text = 'The power to pass upon stat-\nutes was estab-\nlished early.\n\n16 YALE LAW JOURNAL\n\nIt was a well-\nknown rule.\n'
        self.assertEqual(t.paragraphs(text), ['The power to pass upon statutes was established early.', 'It was a well-known rule.'])


if __name__ == '__main__':
    unittest.main()
