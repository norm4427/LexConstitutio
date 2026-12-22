"""Research guides (scripts/build_practice_guides.py): the built file matches its source, and bad references fail the build."""
import json, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
import build_practice_guides as B


class Build(unittest.TestCase):
    def test_up_to_date(self):
        self.assertEqual(open(B.OUT, encoding='utf-8').read(), B.render(B.build()))

    def test_drafts_until_approved(self):
        for g in json.load(open(B.SRC, encoding='utf-8'))['guides']:
            self.assertIn(g['status'], ('draft', 'approved'))

    def bad(self, text):
        src = json.load(open(B.SRC, encoding='utf-8'))
        src['guides'][0]['steps'][0]['p'].append(text)
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(src, f)
        try:
            with self.assertRaises(SystemExit):
                B.build(f.name)
        finally:
            os.unlink(f.name)

    def test_bad_references_fail(self):
        for t in ('[[case:1999/no-such]]', '[[doc:no-such]]', '[[adv:judicial/no-such]]', '[[rule:Bogus-4]]', '[[sct:99]]',
                  '[[page:https://example.com|x]]', '[[page:#/research-guides/no-such|x]]', '[[form:9]]', '[[usc:28]]', '[[case:1960/39'):
            self.bad(t)

    def test_case_without_short_name_fails(self):
        self.bad('[[case:1789-1850/5us137]]')


if __name__ == '__main__':
    unittest.main()
