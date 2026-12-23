"""No trial court decision or misfiled copy is left in the courts of appeals index, and every moved one is where the list says."""
import glob, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import fix_circuit_courts as fc  # noqa: E402


def index():
    out = {}
    for f in glob.glob('docs/data/circuit-index/*.js'):
        s = open(f, encoding='utf-8').read()
        for e in json.loads(s[s.index(']=[') + 2:].rstrip().rstrip(';')):
            out[str(e['i'])] = (os.path.basename(f)[:-3], e)
    return out


class Courts(unittest.TestCase):
    def test_rule(self):
        self.assertTrue(fc.district('cadc', '366 F. Supp. 3d 32', 'Civil Action No. 14-263'))
        self.assertTrue(fc.district('cadc', '589 B.R. 217', 'Civil Action Nos. 16-1968 (EGS)'))
        self.assertFalse(fc.district('cadc', '911 F.3d 1195', 'No. 16-1028'))
        self.assertFalse(fc.district('cadc', '561 B.R. 316', '15-7019'))
        self.assertFalse(fc.district('ca2', '602 F. Supp. 3d 486', '09-0581-cv'))

    def test_index(self):
        I = index()
        left = [i for i, (k, e) in I.items() if fc.district(k.split('-')[0], e.get('c'), e.get('no')) or i in fc.DROP or i in fc.SAME]
        self.assertEqual(left, [])
        self.assertEqual({i: I[i][0] for i in fc.MOVE}, {i: m[1] for i, m in fc.MOVE.items()})
        s = open('docs/data/circuits.js', encoding='utf-8').read()
        self.assertEqual(json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['total'], len(I))


if __name__ == '__main__':
    unittest.main()
