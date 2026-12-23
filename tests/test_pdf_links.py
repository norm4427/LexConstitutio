"""python -m unittest tests.test_pdf_links: old University of Pennsylvania links go to the article's page in the new archive, or go."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import pdf_links as p  # noqa: E402

OLD = 'https://scholarship.law.upenn.edu/cgi/viewcontent.cgi?article=1&context=jcl'
KEY, PAGE = next((k, v) for k, v in p.penn_pages().items() if k.startswith('pajcl-'))


class Links(unittest.TestCase):
    def test_articles(self):
        arts = [{'id': KEY, 'u': OLD}, {'id': KEY, 'u': 'https://doi.org/10.1/x', 'pdf': OLD}, {'id': 'x-1', 'u': 'https://doi.org/10.1/x', 'oa': OLD, 'oav': 'publishedVersion'}]
        self.assertEqual(p.fix_penn(arts), 3)
        self.assertEqual(arts, [{'id': KEY, 'u': PAGE}, {'id': KEY, 'u': 'https://doi.org/10.1/x', 'oa': PAGE, 'oav': 'publishedVersion'}, {'id': 'x-1', 'u': 'https://doi.org/10.1/x'}])

    def test_web(self):
        m = {'web': [{'u': OLD, 't': 'A Title'}, {'u': OLD, 't': 'scholarship.law.upenn.edu/cgi'}, {'u': 'https://www.law.upenn.edu/live/1', 't': 'Other'}]}
        self.assertEqual(p.fix_web([m]), 2)
        self.assertEqual([x['u'] for x in m['web']], ['https://scholar.google.com/scholar?q=%22A%20Title%22', 'https://www.law.upenn.edu/live/1'])

    def test_list(self):
        for key, u in p.penn_pages().items():
            self.assertRegex(u, r'^https://repository\.law\.upenn\.edu/Documents/Detail/[^/\s]+/\d+$', key)


if __name__ == '__main__':
    unittest.main()
