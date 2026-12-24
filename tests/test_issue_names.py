"""Issue names: the Supreme Court Database's coding notes stay out of the name, in issues.js and the case pages' copy of it."""
import json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from issue_names import split_label, split_labels


def load(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        s = f.read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


class IssueNames(unittest.TestCase):
    def test_split(self):
        for label, name, note in [
            ('national supremacy: state tax (cf. state tax) Note: in the context of conflicts.', 'national supremacy: state tax', 'Cf. state tax. In the context of conflicts.'),
            ('campaign spending (cf. governmental corruption): Note: financing costs', 'campaign spending', 'Cf. governmental corruption. Financing costs.'),
            ('illegitimates, rights of (cf. juveniles): typically inheritance', 'illegitimates, rights of: typically inheritance', 'Cf. juveniles.'),
            ('federal pre-emption of state law. cf. state regulation. rarely unions.', 'federal pre-emption of state law', 'Cf. state regulation. rarely unions.'),
            ('arbitration (other than labor relations (cf. union arbitration)', 'arbitration (other than labor relations)', 'Cf. union arbitration.'),
            ('jurisdiction on appeal (cf. 753)', 'jurisdiction on appeal', ''),
            ('foreign territories Note: prior to 2014 Release 01, id = 10595', 'foreign territories', ''),
            ('retroactivity (of newly announced rights)', 'retroactivity (of newly announced rights)', ''),
        ]:
            self.assertEqual(split_label(label), (name, note))

    def test_published_names(self):
        d = load('docs/data/issues.js')
        for code, name in d['i'].items():
            self.assertNotRegex(name, r'Note:|\bcf\.', code)
            self.assertEqual(name.count('('), name.count(')'), code)
        self.assertEqual(split_labels(d['i'], d['n']), (d['i'], d['n']))   # splitting again changes nothing
        self.assertLessEqual(set(d['n']), set(d['i']))
        t = load('docs/data/casex/t.js')['issues']
        self.assertEqual((t['i'], t['n']), (d['i'], d['n']))


if __name__ == '__main__':
    unittest.main()
