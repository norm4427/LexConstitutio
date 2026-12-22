"""Conservative matching of reviewed U.S. Reports dispositions."""
import unittest

from scripts.decision_below import resolve


class DecisionBelow(unittest.TestCase):
    def test_parallel_citations(self):
        cites = ["370 Md. 525", "805 A.2d 1016"]
        self.assertIsNone(resolve(cites, {}))
        self.assertIsNone(resolve(cites, {"370md525": {1, 2}}))
        self.assertIsNone(resolve(cites, {"370md525": {1}, "805a2d1016": {2}}))
        self.assertEqual(resolve(cites, {"370md525": {1, 2}, "805a2d1016": {2, 3}}), 2)

    def test_named_record_must_remain_in_primary_reporter(self):
        cites = ["94 N.J. 331", "463 A.2d 934"]
        with self.assertRaisesRegex(ValueError, "Recheck named entry"):
            resolve(cites, {"94nj331": {7386217}, "463a2d934": {2372587}})
        self.assertEqual(resolve(cites, {"94nj331": {7386217, 2372587}}), 2372587)
