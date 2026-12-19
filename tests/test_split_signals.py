"""Exercise scripts/build_split_signals.py on a small made-up docs/data and shard folder (python -m unittest tests.test_split_signals)."""
import json
import tempfile
import types
import unittest
from pathlib import Path
from scripts.build_split_signals import build


def js(path, name, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'{name}={json.dumps(obj)};', encoding='utf8')


def data(path):
    s = path.read_text(encoding='utf8')
    return json.loads(s[s.index('=') + 1:].rstrip(';'))


HOLD = ('We join the Fifth and Seventh Circuits and hold that section 924(c) requires proof that the defendant knew the firearm '
        'was loaded at the time of the offense.')
STRUCK = 'We hold that 18 U.S.C. § 999(a) is unconstitutional as applied to the defendant under the Second Amendment.'


class TestSplitSignals(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docs, shards = root / 'docs', root / 'shards'
            ix = [{'i': 101, 'n': 'United States v. Able', 'd': '2020-05-01', 'c': '950 F.3d 100', 'no': '19-1', 'op': ['majority', 'dissent'], 'pi': [1, 2, 3, 4, 5, 6, 7]},
                  {'i': 102, 'n': 'United States v. Baker', 'd': '2021-06-01', 'c': "800 F. App'x 12", 'no': '20-2', 'op': ['majority'], 'pi': [1, 2, 3]},
                  {'i': 103, 'n': 'United States v. Able', 'd': '2020-09-01', 'c': '960 F.3d 5', 'no': '19-1', 'op': ['dissent'], 'pi': [1, 2, 3, 4, 5, 6, 7, 8]}]
            (docs / 'circuit-index').mkdir(parents=True)
            (docs / 'circuit-index' / 'ca9-2020.js').write_text(
                'window.CIRCUIT_IX=window.CIRCUIT_IX||{};window.CIRCUIT_IX["ca9-2020"]=' + json.dumps([ix[0], ix[2]]) + ';', encoding='utf8')
            (docs / 'circuit-index' / 'ca4-2021.js').write_text(
                'window.CIRCUIT_IX=window.CIRCUIT_IX||{};window.CIRCUIT_IX["ca4-2021"]=' + json.dumps([ix[1]]) + ';', encoding='utf8')
            split = {'id': 'sp101', 'q': 'Whether 18 U.S.C. § 999(a) violates the Second Amendment as applied to the defendant.', 'kind': 'constitutional',
                     'sides': [{'p': 'Section 924(c) requires proof that the defendant knew the firearm was loaded.', 'c': ['ca9', 'ca5', 'ca7']},
                               {'p': 'No such proof is required.', 'c': ['ca4']}],
                     'sc': [], 'how': {}, 'pd': [], 'd': '2021', 'k': [], 'cn': 1,
                     'ds': [[101, 'ca9', '2020-05-01', 'United States v. Able', '950 F.3d 100', 0, 'The circuits are split on this question.'],
                            [102, 'ca4', '2021-06-01', 'United States v. Baker', "800 F. App'x 12", 1, 'We decline to follow the Ninth Circuit.']]}
            js(docs / 'splits.js', 'window.SPLITS', {'updated': '2026-12-11', 'n': 1, 's': [split]})
            js(docs / 'certwatch-2026.js', 'window.CERTWATCH_2026', [
                {'d': '26-5', 'n': 'Baker v. United States', 'cc': 'ca4', 'cx': 'ca4-2021/102', 'kd': '2026-08-01', 'st': 'P', 'ur': 1, 'rs': 1},
                {'d': '25-9', 'n': 'United States v. Able', 'cc': 'ca9', 'cx': 'ca9-2020/101', 'kd': '2025-08-01', 'st': 'D', 'sd': '2025-10-06', 'us': 1}])
            # a later opinion cites Able as en banc, and the order denying rehearing en banc in the same case with a dissent
            (docs / 'csc').mkdir()
            (docs / 'csc' / '2008.js').write_text(json.dumps(
                ['See United States v. Able, 950 F.3d 100, 104 (9th Cir. 2020) (en banc).',
                 'United States v. Able, 960 F.3d 5 (9th Cir. 2020) (Smith, J., dissenting from denial of rehearing en banc).',
                 'Baker, 800 F. App\'x 12 (4th Cir. 2020) (en banc).']), encoding='utf8')    # wrong year: not counted
            # the opinion shard of Able, for the test sentence and the statute
            sh = shards / 'ca9' / '2020' / '101.js'
            sh.parent.mkdir(parents=True)
            sh.write_text('window.OPINIONS=window.OPINIONS||{};window.OPINIONS["c/101"]=' + json.dumps(
                {'v': 1, 'ops': [{'k': 'majority', 'p': ['UNITED STATES COURT OF APPEALS FOR THE NINTH CIRCUIT, EN BANC',
                                                          'Some facts about the case that run long enough to be a paragraph here. ' + HOLD + ' ' + STRUCK]}]}) + ';',
                          encoding='utf8')
            a = types.SimpleNamespace(docs_data=str(docs), shards=str(shards), out=str(root / 'out'))
            build(a)
            sig = data(docs / 'split-signals.js')['s']['sp101']
            flags = data(docs / 'circuit-flags.js')['b']
            self.assertEqual(flags['101'][0], 'c')            # cited "(en banc)" wins over the caption
            self.assertEqual(flags['103'], ['d', 1])
            self.assertNotIn('102', flags)
            self.assertEqual(sig['i']['c'], [3, 1])
            self.assertEqual([p[0] for p in sig['i']['p']], ['26-5', '25-9'])
            self.assertEqual(sorted(sig['i']['g']), [['25-9', 'us'], ['26-5', 'ur']])
            self.assertEqual(sig['i']['e'], [['101', 'b'], ['101', 'd']])
            self.assertEqual(sig['i']['f'][0], 0)
            self.assertEqual(sig['i']['f'][2], '101')
            self.assertEqual(sig['t'], [[0, '101', HOLD]])
            # 3 circuits beyond the first (capped at 3) + pending petition 2 + SG petitioner 3 + statute 3 + en banc 2
            self.assertEqual(sig['v'], 3 + 2 + 3 + 3 + 2)


if __name__ == '__main__':
    unittest.main()
