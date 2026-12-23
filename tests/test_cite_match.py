"""Which OpenAlex records may give an article its citation count (scripts/cite_match.py)."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import cite_match as cm


def art(t, y, *authors):
    return {'t': t, 'y': y, 'a': list(authors)}


def work(t, y, src, *authors, c=10, kind='journal'):
    return {'display_name': t, 'publication_year': y, 'cited_by_count': c,
            'primary_location': {'source': {'display_name': src, 'type': kind} if src else None},
            'authorships': [{'author': {'display_name': n}} for n in authors]}


class CiteMatch(unittest.TestCase):
    def ok(self, a, w, journal='Oklahoma Law Review', repeats=()):
        return cm.is_match(a, w, journal, set(repeats))

    def test_longer_title_is_another_work(self):
        self.assertFalse(self.ok(art('Recent Developments', 1987),
                                 work('Recent Developments in Role Theory', 1986, 'Annual Review of Sociology', 'Bruce J. Biddle')))
        self.assertFalse(self.ok(art('In Their Own Words: Private Prisons and Carlson v. Green', 2011),
                                 work('In their own words: Patients and families define high-quality palliative care', 2010, 'Critical Care Medicine', 'J. Nelson')))

    def test_unsigned_needs_the_journal_or_a_distinctive_title(self):
        self.assertFalse(self.ok(art('Panel Discussion', 2001), work('Panel Discussion', 2001, 'Physics Today')))
        self.assertTrue(self.ok(art('Panel Discussion', 2001), work('Panel Discussion', 2001, 'Oklahoma law review')))
        self.assertTrue(self.ok(art('Designing Supreme Court Term Limits', 2022),
                                work('Designing Supreme Court Term Limits', 2021, 'SSRN Electronic Journal', 'Adam S Chilton', kind='repository')))

    def test_recurring_title_needs_the_same_year(self):
        a, w = art('The Statistics', 2025), work('The Statistics', 2024, 'Harvard Law Review')
        self.assertFalse(self.ok(a, w, 'Harvard Law Review', ['statistics']))

    def test_signed(self):
        a = art('Recent Developments in Equal Protection', 1990, 'Jane Smith')
        self.assertTrue(self.ok(a, work('Recent developments in equal protection', 1991, 'SSRN', 'J. Smith')))
        self.assertFalse(self.ok(a, work('Recent Developments in Equal Protection', 1990, 'X', 'John Doe')))
        self.assertFalse(self.ok(art('Equal Protection', 1990, 'Jane Smith'), work('Equal Protection', 1990, 'X', 'Robert Smith')))

    def test_series_by_one_author(self):
        self.assertFalse(self.ok(art('The Constitution in the Supreme Court: 1921-1930', 1986, 'David P. Currie'),
                                 work('The Constitution in the Supreme Court: 1910-1921', 1985, 'Duke Law Journal', 'David P. Currie')))

    def test_subtitle_left_out_and_typo(self):
        self.assertTrue(self.ok(art('Spiritual Treatment Exemptions', 2000, 'James G. Dwyer'),
                                work('Spiritual treatment exemptions: what we owe', 2000, 'PubMed', 'James Gerard Dwyer')))
        self.assertTrue(self.ok(art('The Redundant Free Exercise Clause and Its Critics', 2001, 'Mark V. Tushnet'),
                                work('The Redundant FreeExercise Clause and Its Critics', 2001, 'SSRN', 'Mark Tushnet')))


if __name__ == '__main__':
    unittest.main()
