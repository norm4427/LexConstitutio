"""Offline gates only. No model or service calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import lab_methods as lab


class ReviewTest(unittest.TestCase):
    def test_numbers(self):
        for amount, source, ok in [('12', '2012', False), ('12', '12.5', False), ('5', '12.5', False),
                                   ('1,200', '1200', True), ('1200', '1,200', True), ('42', '42 U.S.C.', True),
                                   ('4.5', '4.6', False), ('100', '100,000', False)]:
            with self.subTest(amount=amount, source=source):
                problem = lab.C.rule_problem('facts', f'The fee was set at {amount} dollars.', source, {'jur': ''})
                self.assertEqual(not problem, ok)

    def test_benchmark_integrity(self):
        gold = lab.gold_records()
        self.assertEqual(len(gold), 115)
        self.assertEqual(sum(g['y'] == 'y' for g in gold.values()), 56)
        number, g = next((k, v) for k, v in gold.items() if v['y'] == 'y')
        row = dict(n=number, m=g['m'], y=True, model='probe', old=True, new=True, ro={'checks': []})
        scores = lab.measure([row], gold)
        self.assertEqual(scores['probe', 'both']['tp'], 1)
        self.assertEqual(scores['probe', 'evidence']['fn'], 1)
        for bad in ([row, row], [dict(row, y=False)], [dict(row, new='NO')]):
            with self.assertRaises(ValueError):
                lab.measure(bad, gold)

    def test_missing_invented_or_misplaced_quote_dropped(self):
        quote = 'the plain meaning of this provision is clear'
        text = 'We hold that ' + quote + '. ' + 'An explanation follows. ' * 10
        for words, para, keep in [('', 1, False), ('the plain meaning was never clear', 1, False),
                                  (quote, 7, False), (quote, 1, True)]:
            checks = [dict(p=para, method='text', verdict='own', quote=words)]
            with tempfile.TemporaryDirectory() as tmp, patch.multiple(lab.M, OUT=tmp, PAUSE=tmp+'/pause',
                    queue=lambda: ['example'], parse=lambda _: ('a', {'ops': []})), \
                    patch.object(lab.C, 'resplit', return_value=[('majority', '', ['Heading', text])]), \
                    patch.object(lab, 'new', return_value=(True, {})), \
                    patch.object(lab, 'old', return_value=(True, {'checks': checks})):
                lab.M.generate2(1, 'probe')
                item = json.loads((Path(tmp) / 'two_checks.jsonl').read_text())
                self.assertEqual(item['ops'][0]['t'], [[2, 'text', quote]] if keep else [])
