"""Good-law signals in later state decisions (scripts/build_state_citator.py): what counts, what doesn't, and how it is labelled."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import build_state_citator as B  # noqa: E402


def one(t):
    r = B.read_text(t)
    return [(x[1][0], x[2], x[3]) for x in r]


class History(unittest.TestCase):
    def test_after_the_citation(self):
        self.assertEqual(one('We follow Taylor v. State, 420 S.W.2d 601, 608 (Tex. Crim. App. 1967), overruled on other grounds, Jackson v. State, 548 S.W.2d 685 (Tex. Crim. App. 1977). Next.'),
                         [('420|sw2d|601', 'Taylor v. State', 'overruled on other grounds, Jackson v. State, 548 S.W.2d 685 (Tex. Crim. App. 1977)')])
        self.assertEqual(one('See Clark v. State, 138 Ga. App. 266, 268 (3) (226 SE2d 89) (1976) (notice), disapproved on other grounds, Walker v. State, 146 Ga. App. 237 (1978); x'),
                         [('138|gaapp|266', 'Clark v. State', 'disapproved on other grounds, Walker v. State, 146 Ga. App. 237 (1978)')])

    def test_california(self):
        r = B.read_text('(People v. Doe (1980) 26 Cal.3d 1, 5 [160 Cal.Rptr. 1, 603 P.2d 1], overruled on another point in People v. Roe (1990) 50 Cal.3d 2.)')
        self.assertEqual((r[0][1], r[0][2]), (['26|cal3d|1', '160|calrptr|1', '603|p2d|1'], 'People v. Doe'))

    def test_a_court_that_overrules_is_not_overruled(self):
        self.assertEqual(one('This Court, in Middleton v. State, 476 S.W.2d 14, overruled Thurmond, supra, stating a rule.'), [])
        self.assertEqual(one('In Smith v. State, 625 S.W.2d 761, reversed the conviction.'), [])

    def test_history_belongs_to_the_nearest_case(self):
        self.assertEqual(one('Bell v. State, 938 S.W.2d 35 (1996); Teague v. State, 864 S.W.2d 505 (1993), overruled by Smith v. State, 871 S.W.2d 701.')[0][0], '864|sw2d|505')

    def test_labels(self):
        self.assertEqual(B.level('overruled by Malik v. State, 953 S.W.2d 234', 'h'), ('r', 'Overruled'))
        self.assertEqual(B.level("rev'd on other grounds, 250 Ga. 1", 'h'), ('p', 'Reversed on other grounds'))
        self.assertEqual(B.level('superseded by statute', 'h'), ('o', 'Superseded'))
        self.assertEqual(B.level('We overrule X to the extent it conflicts', 'w'), ('p', 'Overruled in part'))


class Own(unittest.TestCase):
    def test_words(self):
        self.assertEqual([x[1:3] for x in B.read_own('Accordingly, we overrule Cartwright v. State, 612 S.W.2d 609 (Tex. Crim. App. 1981).')], [[['612|sw2d|609'], 'Cartwright v. State']])
        self.assertEqual([x[1][0] for x in B.read_own('Cartwright v. State, 612 S.W.2d 609 (Tex. Crim. App. 1981), is hereby overruled.')], ['612|sw2d|609'])

    def test_not_these(self):
        for t in ('Appellant asks that we overrule Smith v. State, 612 S.W.2d 609.', 'We decline to hold that we overrule Smith v. State, 612 S.W.2d 609.',
                  'We overrule this ground of error on the authority of Gressett v. State, 669 S.W.2d 748.', 'We need not decide whether we overrule Smith v. State, 612 S.W.2d 609.'):
            self.assertEqual(B.read_own(t), [], t)


class Reviewed(unittest.TestCase):
    def test_the_decision_the_supreme_court_reviewed(self):
        import collections
        held = collections.defaultdict(dict, {'170|ohiost|427': {'1': ('State v. Mapp', '1960-03-23', 'oh', '')}, '166|ne2d|387': {'1': ('State v. Mapp', '1960-03-23', 'oh', '')},
                                              '98|ariz|18': {'2': ('State v. Miranda', '1965-04-22', 'az', ''), '3': ('Brown v. Jones', '1965-04-22', 'az', '')}})
        dist = lambda s: set(s.lower().split()) - {'v.', 'state', 'ohio', 'arizona'}  # noqa: E731
        f = lambda ks, n, y: B.review_of(ks, {'n': n, 'y': y}, held, dist)  # noqa: E731
        self.assertEqual(f(['170|ohiost|427', '166|ne2d|387'], 'Someone v. Ohio', 1961), '1')      # two citations agree
        self.assertEqual(f(['98|ariz|18'], 'Miranda v. Arizona', 1966), '2')                       # one citation and the name
        self.assertIsNone(f(['98|ariz|18'], 'Smith v. Arizona', 1966))
        self.assertIsNone(f(['98|ariz|18'], 'Miranda v. Arizona', 1990))

    def test_closing_line(self):
        m = B.BELOW.search('no error was shown. Pp. 3-5. 170 Ohio St. 427, 166 N. E. 2d 387, reversed.')
        self.assertEqual(([B.key(x) for x in B.CITE.finditer(m[1])], m[2]), (['170|ohiost|427', '166|ne2d|387'], 'reversed'))


if __name__ == '__main__':
    unittest.main()
