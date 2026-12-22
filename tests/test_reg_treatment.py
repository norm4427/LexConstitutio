"""Rulings on the validity of regulations (scripts/reg_treatment.py): what is gathered for reading, and what may be published."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import reg_treatment as T            # noqa: E402


class Gather(unittest.TestCase):
    def kinds(self, s):
        return [k for k, _, _ in T.passages(s)]

    def test_rulings(self):
        self.assertEqual(self.kinds('We therefore vacate the rule and remand.'), ['bad'])
        self.assertEqual(self.kinds('We hold that 38 C.F.R. § 3.358(c)(3) is therefore invalid.'), ['bad'])
        self.assertEqual(self.kinds('We agree with the district court that 36 C.F.R. § 261.10(b) is consistent with the statute.'), ['good'])

    def test_not_rulings(self):
        for s in ('We vacate the judgment of the Veterans Court on 38 C.F.R. § 3.156.', 'It is unlawful under Rule 10b-5 to mislead.',
                  'We hold that the petition is time-barred. The regulation, plaintiffs say, is invalid in part.'):
            self.assertNotIn('good', self.kinds(s))
            self.assertFalse([x for x in T.passages(s) if s[x[1]:x[2]].startswith('We')], s)


class Publish(unittest.TestCase):
    E = {'sections': ['713.7'], 'outcome': 'p', 'quote': 'we GRANT REVIEW of and VACATE 40 C.F.R. § 713.7(b)(2)'}
    TEXT = 'Accordingly, we GRANT REVIEW of and *12 VACATE 40 C.F.R. § 713.7 (b)(2) but DENY REVIEW of the rest.'

    def test_quotation(self):
        self.assertEqual(T.problems(self.E, self.TEXT, {'713.7'}), [])
        self.assertTrue(T.problems({**self.E, 'quote': 'we VACATE all of 40 C.F.R. § 713.7'}, self.TEXT, {'713.7'}))
        self.assertEqual(T.problems({**self.E, 'quote': 'we GRANT REVIEW of … but DENY REVIEW of the rest'}, self.TEXT, {'713.7'}), [])
        self.assertTrue(T.problems({**self.E, 'quote': 'but DENY REVIEW of the rest … we GRANT REVIEW of'}, self.TEXT, {'713.7'}))

    def test_regulation(self):
        self.assertTrue(T.problems(self.E, self.TEXT, {'713.9'}))
        self.assertTrue(T.problems(self.E, self.TEXT, None))


if __name__ == '__main__':
    unittest.main()
