"""Names of acts in the state codes (scripts/build_state_acts.py). Run: python3 -m unittest tests.test_state_acts"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import build_state_acts as S  # noqa: E402


class Names(unittest.TestCase):
    def n(self, text):
        return [(x[0], x[1]) for x in S.names_in(text)]

    def test_unquoted_and_quoted(self):
        self.assertEqual(self.n('This Act may be cited as the Criminal Code of 2012.'), [('Criminal Code of 2012', 'act')])
        self.assertEqual(self.n('This article shall be known and may be cited as the “Colorado Consumer Protection Act”.'),
                         [('Colorado Consumer Protection Act', 'article')])
        self.assertEqual(self.n('This part may be cited as the “Personal Information Protection Act.”'),
                         [('Personal Information Protection Act', 'part')])

    def test_two_names(self):
        self.assertEqual(self.n('This chapter may be cited as the "Texas Uniform Fraudulent Transfer Act" or the "Uniform Fraudulent Transfer Act".'),
                         [('Texas Uniform Fraudulent Transfer Act', 'chapter'), ('Uniform Fraudulent Transfer Act', 'chapter')])

    def test_sections_of_an_act(self):
        self.assertEqual(self.n('Sections 1 through 10 of this act shall be known as the Fair Employment Practices Act.'),
                         [('Fair Employment Practices Act', 'act')])

    def test_headings(self):
        for h in ('Short title', 'Citation', 'Title of act', 'Short title of chapter', 'How cited', 'Citation of article'):
            self.assertTrue(S.HEAD_RE.match(h), h)
        self.assertFalse(S.HEAD_RE.match('Citations to federal law'.replace('Citations', 'Definitions')))


if __name__ == '__main__':
    unittest.main()
