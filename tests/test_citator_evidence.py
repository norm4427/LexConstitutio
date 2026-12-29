"""Offline regression for the two independent Supreme Court citation indices."""
import copy
import unittest
from scripts.citator_evidence import audit, reconcile


class EvidenceTest(unittest.TestCase):
    def test_scope_counts_and_idempotence(self):
        records = {'A': {'n': 90, 'dp': 6, 'p': 2, 's': 'o',
                         'f': [['o', 'B', 2024, 'text']],
                         'l': [['B', 2024, 8, 'o', 'text'], ['C', 2022, 4, 'f', 'yes'],
                               ['D', 2023, 3, 'd', 'different'], ['E', 2012, 1, 'd', 'unplaced']]}}
        where = {'A': {'B': 'd', 'C': 'x', 'D': 'mc'}}
        self.assertEqual(len(reconcile(records, where)), 2)
        rec = records['A']
        self.assertEqual((rec['n'], rec['dp'], rec['p'], rec['s']), (90, 6, 1, 'g'))
        self.assertNotIn('f', rec)
        self.assertEqual([r[3] for r in rec['l']], list('ccdd'))
        self.assertEqual(rec['l'][0][4], 'text')
        snapshot = copy.deepcopy(records)
        self.assertEqual(reconcile(records, where), [])
        self.assertEqual(records, snapshot)

    def test_verified_override_and_remaining_reason(self):
        rec = {'n': 2, 's': 'r', 'l': [['B', 2026, 3, 'o', 'late'], ['C', 1993, 83, 'o', 'earlier']]}
        reconcile({'A': rec}, {'A': {'B': 'c', 'C': 'md'}})
        self.assertEqual(rec['s'], 'r')
        self.assertEqual(rec['f'], [['o', 'C', 1993, 'earlier']])

    def test_no_separate_only_labels_in_published_lists(self):
        counts, conflicts = audit()
        self.assertGreater(counts['listed'], 200000)
        self.assertLess(counts['unplaced'], counts['listed'] // 10)
        self.assertEqual(conflicts[:5], [])
