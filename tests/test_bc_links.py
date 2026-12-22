"""python -m unittest tests.test_bc_links: old Boston College links go to a known page or to a title search, never the old site."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import bc_links as b  # noqa: E402

OLD = 'https://lawdigitalcommons.bc.edu/bclr/vol1/iss1/1'


class Links(unittest.TestCase):
    def test_known_and_unknown(self):
        self.assertEqual(b.new_link(OLD, 'x-1', 'A Title', 'Ann Lee', {'x-1': 'https://bclawreview.bc.edu/articles/9'}), 'https://bclawreview.bc.edu/articles/9')
        self.assertEqual(b.new_link(OLD, 'x-2', 'A Title', 'Ann Lee', {}), 'https://scholar.google.com/scholar?q=%22A%20Title%22%20Lee')
        self.assertEqual(b.new_link('https://doi.org/10.1/x', 'x-1', 'A Title', '', {'x-1': 'y'}), 'https://doi.org/10.1/x')

    def test_list(self):
        for key, u in b.pages().items():
            self.assertRegex(u, r'^https://(bclawreview\.bc\.edu/articles/\d+|lira\.bc\.edu/works?/[a-z-]+/[0-9a-z-]+)$', key)


if __name__ == '__main__':
    unittest.main()
