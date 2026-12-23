"""No trial court decision or misfiled copy is left in the courts of appeals index, and every moved one is where the list says."""
import glob, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import find_circuit_doubles as fd  # noqa: E402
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

    def test_doubles(self):
        """a joined copy opens at the kept decision, no kept copy was joined to another, and the rule keeps an amended opinion"""
        I = index()
        s = open('docs/data/circuit-moved.js', encoding='utf-8').read()
        moved = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
        wrong = [i for i, m in fc.SAME.items() if m[2] not in I or I[m[2]][0] != m[1] or moved.get(i) != m[1].replace('-', '/') + '/' + m[2]]
        self.assertEqual(wrong, [])
        L = {'1': ('ca9-2012', {'no': '11-55187', 'd': '2012-06-22', 'c': '682 F.3d 1238', 'n': 'Johnson v. Uribe'}),
             '2': ('ca9-2012', {'no': 'No. 11-55187', 'd': '2012-06-22', 'c': '700 F.3d 413', 'n': 'Johnson v. Uribe'}),
             '3': ('ca9-2012', {'no': 'No. 11-55187', 'd': '2012-06-23', 'c': '', 'n': 'Johnson v. Uribe'})}
        self.assertEqual(fd.candidates(L), [('1', '3'), ('2', '3')])
        self.assertTrue(fd.one_decision(True, True, .3, .99, 9000, 2500))
        self.assertFalse(fd.one_decision(False, True, .8, .88, 127, 116))
        self.assertFalse(fd.one_decision(True, False, .3, .99, 9000, 2500))

    def test_join(self):
        a = {'i': 2, 'n': 'Momentive v. BOKF', 'c': '', 'no': '15-1771', 'sc': ['x'], 'u': ''}
        fc.join(a, {'i': 1, 'n': 'In re MPM Silicones, LLC', 'c': '874 F.3d 787', 'no': 'Nos. 15-1771, 15-1772', 'sc': ['x', 'y'], 'u': 'pdf', 'rv': ['z', 3]}, '874 F.3d 787')
        self.assertEqual((a['n'], a['an'], a['c'], a['no'], a['sc'], a['u'], a['rv']),
                         ('In re MPM Silicones, LLC', 'Momentive v. BOKF', '874 F.3d 787', 'Nos. 15-1771, 15-1772', ['x', 'y'], 'pdf', ['z', 3]))


if __name__ == '__main__':
    unittest.main()
