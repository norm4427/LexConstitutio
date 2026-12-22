"""python -m unittest discover -s tests -p test_track_state_regs.py"""
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_state_regs as B
import track_state_regs as T


def p(*words):
    return [['p', list(words), 0]]


class Fake:
    def __init__(self, files):
        self.files = files

    def get(self, key):
        return self.files.get(key)


class Track(unittest.TestCase):
    def build(self, day, chapters, listed=None):
        """Write a small Nevada build: {chapter: [(section, heading, body, gone)]}"""
        out = os.path.join(B.OUT, 'nv')
        toc = [['', [[c, 'Chapter', len(s), ''] for c, s in chapters.items()]]]
        B.write(os.path.join(out, 'toc.json'), toc)
        for c, s in chapters.items():
            B.write(os.path.join(out, 'ch', c + '.json'), {'n': 1, 's': [[n, h, 0, g, ''] for n, h, b, g in s]})
            B.write(os.path.join(out, 'tx', c + '.0.json'), [[n, [], b, []] for n, h, b, g in s])
        B.write(os.path.join(B.RAW, 'nv', 'chapters.json'), [[c, '', '', ''] for c in listed or chapters])
        B.write(B.INDEX, {'nv': {'got': day}})

    def publish(self):
        out = os.path.join(B.OUT, 'nv')
        for d, _, fs in os.walk(out):
            for f in fs:
                with open(os.path.join(d, f), encoding='utf-8') as x:
                    self.store.files['regs/nv/' + os.path.relpath(os.path.join(d, f), out).replace(os.sep, '/')] = json.load(x)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.was = B.OUT, B.RAW, B.INDEX, T.MOST
        B.OUT, B.RAW, B.INDEX = (os.path.join(self.tmp.name, x) for x in ('out', 'raw', 'index.json'))
        T.MOST = 1
        self.store = Fake({})
        self.first = {'1': [('1.1', 'Scope', p('One fee.'), 0), ('1.2', 'Fees', p('The fee is $5.'), 0), ('1.3', 'Old', p('Goes away.'), 0), ('1.4', 'Moves', p('Same words.'), 0)],
                      '2': [('2.1', 'Other', p('Text.'), 0)]}
        self.build('2027-01-01', self.first)
        T.track('nv', self.store)
        self.publish()

    def tearDown(self):
        B.OUT, B.RAW, B.INDEX, T.MOST = self.was
        self.tmp.cleanup()

    def test_start(self):
        self.assertNotIn('regs/nv/log.json', self.store.files)
        self.assertEqual(self.store.files['regs/nv/digest.json']['since'], '2027-01-01')

    def test_changes(self):
        self.build('2027-02-01', {'1': [('1.1', 'Scope', p('One ', ['nv/1', 'fee']) + [], 0), ('1.2', 'Fees', p('The fee is $6.'), 0), ('1.3', 'Repealed', [], 1), ('1.5', 'Moves', p('Same words.'), 0), ('1.6', 'New', p('Fresh.'), 0)]}, ['1', '2'])
        T.track('nv', self.store)
        self.publish()
        log = self.store.files['regs/nv/log.json']
        self.assertEqual([(x[0], x[1], x[4]) for x in log[0]['c']], [('m', '1.2', ''), ('r', '1.3', ''), ('a', '1.6', ''), ('n', '1.4', '1.5')])
        old = self.store.files['regs/nv/old/1.json']
        self.assertEqual(old['1.2'], [['2027-02-01', 'Fees', p('The fee is $5.')]])
        self.assertEqual(sorted(old), ['1.2', '1.3', '1.4'])
        self.assertIn('2.1', self.store.files['regs/nv/digest.json']['s'])   # chapter 2 was listed but not downloaded
        self.build('2027-03-01', {'1': [('1.1', 'Scope', p('One fee.'), 0), ('1.2', 'Fees', p('The fee is $7.'), 0)], '2': self.first['2']})
        T.track('nv', self.store)
        self.publish()
        self.assertEqual([x[0] for x in self.store.files['regs/nv/old/1.json']['1.2']], ['2027-03-01', '2027-02-01'])
        self.assertEqual([x['to'] for x in self.store.files['regs/nv/log.json']], ['2027-03-01', '2027-02-01'])

    def test_new_parser(self):
        self.store.files['regs/nv/digest.json']['v'] = 'other'
        self.build('2027-02-01', {'1': [('1.1', 'Scope', p('Different.'), 0)]})
        T.track('nv', self.store)
        self.publish()
        self.assertNotIn('regs/nv/log.json', self.store.files)

    def test_version(self):
        self.assertNotEqual(T.version('nv'), T.version('sd'))


if __name__ == '__main__':
    unittest.main()
