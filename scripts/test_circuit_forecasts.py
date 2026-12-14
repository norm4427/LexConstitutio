"""Boundary, leakage and published-data checks for the circuit forecasts."""
from datetime import date
import unittest

import circuit_forecasts as cf


class CircuitForecastTests(unittest.TestCase):
    def test_outcome(self):
        e = {'d': '2021-01-01', 'rv': ['case', 3]}
        asof = date(2023, 1, 1)
        self.assertEqual(cf.outcome(e, {'case': '2023-01-01'}, asof), 1)
        self.assertEqual(cf.outcome(e, {'case': '2023-01-02'}, date(2024, 1, 1)), 0)
        self.assertIsNone(cf.outcome(e, {'case': '2021-03-01'}, date(2022, 12, 31)))
        self.assertIsNone(cf.outcome(e, {}, asof))
        self.assertIsNone(cf.outcome(e, {'case': '2020-12-01'}, asof))
        self.assertIsNone(cf.outcome({'d': '2009-01-01'}, {}, asof))
        self.assertEqual(cf.outcome({'d': e['d']}, {}, asof), 0)

    def test_citation_bins(self):
        dates = {i: '2022-01-01' for i in range(11)}
        dates[11] = '2023-01-01'
        for n, g in ((0, 0), (4, 0), (5, 1), (9, 1), (10, 2)):
            e = {'d': '2022-04-01', 'sc': list(range(n)) * 2 + [11, 99]}
            self.assertEqual(cf.group(e, dates), g)
            self.assertEqual(cf.group(dict(e, cn=1), dates), g + 3)

    def test_forecast_year_excludes_recent_outcomes(self):
        rows = [(2019, 1, 0), (2020, 2, 1)]
        m = cf.fit(rows, 2023)
        self.assertEqual(cf.fit(rows + [(2021, 3, 1), (2023, 3, 0)], 2023), m)
        self.assertEqual(m['groups'][0]['p'], m['base'])
        self.assertLess(m['groups'][1]['p'], m['base'])
        self.assertGreater(m['groups'][2]['p'], m['base'])

    def test_rebuild_and_validation(self):
        result = cf.build()
        test = result['test']
        self.assertGreater(test['n'], test['hits'])
        self.assertGreater(test['hits'], 0)
        for measure in ('brier', 'logLoss'):
            self.assertLess(test['model'][measure], test['baseline'][measure])
        for year, model in result['models'].items():
            self.assertEqual(model['last'], year - 3)
            self.assertEqual(sum(g['hits'] for g in model['groups']), model['hits'])
            self.assertEqual(sum(g['n'] for g in model['groups']), model['n'])
        self.assertTrue(result['examples'])
        published = cf.read(cf.DATA / 'circuit-forecasts.js')
        self.assertEqual(published, cf.json.loads(cf.json.dumps(result)))


if __name__ == '__main__':
    unittest.main()
