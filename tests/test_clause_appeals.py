"""python -m unittest tests.test_clause_appeals: which opinions count as citing a clause (scripts/build_clause_appeals.py)."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import build_clause_appeals as b  # noqa: E402

SEC9 = 'U.S. Const. art. I, § 9'


class Meant(unittest.TestCase):
    def test_amendments_that_are_not_the_constitutions(self):
        for key, before, after in (
                ('am3', 'the FHFA and Treasury adopted the ', ' to the PSPAs on August 17, 2012.'),
                ('am3', 'he was allegedly served with the Trust’s ', ' Complaint, because'),
                ('am2', 'the parties drafted a ', ' to the Development Agreement.'),
                ('am2', 'See ', ' Found. v. U.S. Conference of Mayors, 274 F.3d 521'),
                ('am2', 'benefit increase he received under the Plan’s ', ',” which applied only to him')):
            self.assertFalse(b.meant(key, [(before, 'Amendment', after)]), before + after)

    def test_the_real_amendments(self):
        self.assertTrue(b.meant('am3', [('the ', 'Third Amendment', '’s protection against quartering of soldiers')]))
        self.assertTrue(b.meant('am2', [('argues his conviction violates the ', 'Second Amendment', '. We affirm.')]))
        self.assertTrue(b.meant('am2', [('the ', 'Second Amendment', ' Foundation, Inc.'), ('the right to keep and bear arms, ', 'U.S. Const. amend. II', '.')]))

    def test_a_whole_section_is_not_its_first_clause(self):
        self.assertFalse(b.meant('a1s9c1', [('violates the Ex Post Facto Clause. ', SEC9, '; see')]))
        self.assertFalse(b.meant('a1s8c1', [('“To regulate Commerce.” ', 'U.S. Const. art. I, § 8', ', cl. 3.')]))
        self.assertTrue(b.meant('a1s8c1', [('see ', 'U.S. Const. art. I, § 8, cl. 1', '.')]))
        self.assertTrue(b.meant('a1s8c1', [('Congress may tax for the general welfare. ', 'U.S. Const. art. I, § 8', '.')]))

    def test_the_same_opinion_once(self):
        row = lambda i, d, n: ['ca5', int(d[:4]), i, 'A v. B', d, 'No. 12-1', n]  # noqa: E731
        kept = b.one_per_opinion([row(1, '2013-06-21', 0), row(2, '2013-07-02', 0), row(3, '2016-01-02', 4)])
        self.assertEqual(sorted(r[2] for r in kept), [2, 3])


if __name__ == '__main__':
    unittest.main()
