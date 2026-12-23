"""Panel names link to the right judge: the one in service on that court that day, and nobody when two judges fit."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import link_panels as lp  # noqa: E402

INFO = {'1': {'n': 'Edward Carnes', 'pos': [['ca11', '', '1992-09-10', '']]}, '2': {'n': 'Julie Carnes', 'pos': [['ca11', '', '2014-07-31', '']]},
        '3': {'n': 'William Pryor Jr.', 'pos': [['ca11', '', '2004-02-20', '']]}, '4': {'n': 'Jill Pryor', 'pos': [['ca11', '', '2014-09-10', '']]},
        '5': {'n': 'Robert Anderson III', 'pos': [['ca11', '', '1981-10-01', '']]}, '6': {'n': 'Stephen Anderson', 'pos': [['ca10', '', '1985-10-16', '']]}}
B = lp.bench(INFO)


class Panels(unittest.TestCase):
    def one(self, j, d, court='ca11', **kw):
        e = {'j': j, 'd': d, **kw}
        lp.link(e, court, B, INFO)
        return e

    def test_names(self):
        self.assertEqual(lp.names('Barron, Chief Judge, Kayatta and Dunlap'), ['Barron', 'Kayatta', 'Dunlap'])

    def test_panel(self):
        self.assertEqual(self.one('Carnes, Jill Pryor', '2018-05-01')['pi'], [4])                 # which Carnes is unclear
        self.assertEqual(self.one('Carnes and Quist', '2012-05-01')['pi'], [1])                   # Julie Carnes came later
        self.assertEqual(self.one('William Pryor, Chief Judge, and Jill Pryor', '2021-05-01', a='William Pryor'), {
            'j': 'William Pryor, Chief Judge, and Jill Pryor', 'd': '2021-05-01', 'a': 'William Pryor', 'pi': [3, 4], 'ai': 3})
        self.assertNotIn('pi', self.one('Carnes', '2012-05-01', 'ca9'))
        self.assertEqual(self.one('Anderson', '2010-03-31', pi=[6])['pi'], [5])                   # the other Anderson sat on the Tenth Circuit


if __name__ == '__main__':
    unittest.main()
