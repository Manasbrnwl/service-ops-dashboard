import unittest
from app import normalize, summary

class DataHandlingTests(unittest.TestCase):
    def test_normalizes_case_deduplicates_and_marks_bad_measurements_missing(self):
        rows = [
            {'date':'2026-10-01','service':'Payments-API','region':'ap-south-1','requests':100,'errors':2,'p95_ms':None,'cost_usd':-4},
            {'date':'2026-10-01','service':'payments-api','region':'ap-south-1','requests':100,'errors':2,'p95_ms':None,'cost_usd':-4},
        ]
        result = normalize(rows)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['service'], 'payments-api')
        self.assertIsNone(result[0]['cost_usd'])
        self.assertIsNone(result[0]['p95_ms'])

    def test_summary_uses_weighted_error_rate_and_ignores_missing_cost(self):
        rows = [
            {'requests':100,'errors':10,'cost_usd':2,'p95_ms':100},
            {'requests':300,'errors':3,'cost_usd':None,'p95_ms':None},
        ]
        result = summary(rows)
        self.assertAlmostEqual(result['error_rate'], 3.25)
        self.assertEqual(result['cost_usd'], 2)
        self.assertEqual(result['missing_latency'], 1)

if __name__ == '__main__': unittest.main()
