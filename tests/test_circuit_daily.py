"""Merging feed opinions into the circuit index (build_circuits.py --merge-daily). Run: python -m unittest tests.test_circuit_daily"""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
os.chdir(ROOT)
import build_circuits as bc  # noqa: E402


def entry(i, no, d):
    return {'i': i, 'n': 'A v. B', 'd': d, 'no': no, 'sc': [], 'op': ['majority']}


class Merge(unittest.TestCase):
    def test_merge(self):
        with tempfile.TemporaryDirectory() as t:
            root, docs = Path(t, 'raw'), Path(t, 'data')
            (root / 'daily').mkdir(parents=True)
            (docs / 'circuit-index').mkdir(parents=True)
            ix = docs / 'circuit-index/ca9-2026.js'
            ix.write_text('window.CIRCUIT_IX=window.CIRCUIT_IX||{};window.CIRCUIT_IX["ca9-2026"]='
                          + json.dumps([entry(101, '25-100', '2026-03-02')]) + ';', encoding='utf8')
            (docs / 'circuits.js').write_text('window.CIRCUITS={"updated":"x","courts":{},"total":1,"con":0};', encoding='utf8')
            (docs / 'circuit-sc-cites.js').write_text('window.CIRCUIT_SC={};', encoding='utf8')
            (root / 'daily/entries.json').write_text(json.dumps({'ca9-2026': [
                entry('dca925100', '25-100', '2026-03-03'),             # the opinion already listed
                entry('dca925100r20260901', '25-100', '2026-09-01'),    # en banc, six months later
                entry('dca925200', '25-200', '2026-09-02')]}), encoding='utf8')
            for _ in range(2):   # a second run adds nothing
                bc.do_merge_daily(str(root), str(docs))
                self.assertEqual([e['i'] for e in bc.read_index(str(ix))], ['dca925200', 'dca925100r20260901', 101])
            self.assertIn('"total":3', (docs / 'circuits.js').read_text(encoding='utf8'))


if __name__ == '__main__':
    unittest.main()
