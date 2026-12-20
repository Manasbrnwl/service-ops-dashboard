"""The Netlify function (netlify/lib/api.mjs) must answer exactly like app.api_response."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from app import api_response, normalize

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which('node')
JS = """
import { apiResponse } from %s;
let input = '';
for await (const chunk of process.stdin) input += chunk;
const { rows, cases } = JSON.parse(input);
process.stdout.write(JSON.stringify(cases.map(([path, query]) => apiResponse(path, new URLSearchParams(query), rows))));
""" % json.dumps((ROOT / 'netlify' / 'lib' / 'api.mjs').as_uri())

PATHS = ['/api/services', '/api/summary', '/api/usage', '/api/unknown']
QUERIES = ['', 'service=search', 'service=PAYMENTS-API', 'service=', 'service=all&q=zzz',
           'from=2026-10-10&to=2026-10-20', 'to=2026-10-01', 'q=south', 'q=+AP-', 'q=%20eu']

FIXTURE = normalize([
    {'date': '2026-10-01', 'service': 'Payments-API', 'region': 'ap-south-1', 'requests': 1000, 'errors': 7, 'p95_ms': 181.5, 'cost_usd': 12.345},
    {'date': '2026-10-01', 'service': 'search', 'region': 'eu-west-1', 'requests': 300, 'errors': 3, 'p95_ms': None, 'cost_usd': 0.1},
    {'date': '2026-10-15', 'service': 'search', 'region': 'eu-west-1', 'requests': 0, 'errors': 0, 'p95_ms': 90, 'cost_usd': -1},
    {'date': '2026-10-20', 'service': 'ledger', 'region': 'ap-south-1', 'requests': 777, 'errors': 1, 'p95_ms': 140, 'cost_usd': 0.2},
])


def run_js(rows, cases):
    done = subprocess.run([NODE, '--input-type=module', '-e', JS], input=json.dumps({'rows': rows, 'cases': cases}),
                          capture_output=True, text=True, encoding='utf-8', check=True)
    return json.loads(done.stdout)


@unittest.skipUnless(NODE, 'node is not installed')
class NetlifyParityTests(unittest.TestCase):
    def assert_parity(self, rows):
        cases = [[p, q] for p in PATHS for q in QUERIES]
        js = run_js(rows, cases)
        for (path, query), got in zip(cases, js):
            status, payload = api_response(path, query, rows)
            with self.subTest(path=path, query=query):
                self.assertEqual(got, json.loads(json.dumps({'status': status, 'payload': payload})))

    def test_fixture_matches_python(self):
        self.assert_parity(FIXTURE)

    def test_real_dataset_matches_python(self):
        data = ROOT / 'data' / 'service-usage.json'
        if not data.exists():
            self.skipTest('dataset not downloaded yet (run python app.py once)')
        self.assert_parity(normalize(json.loads(data.read_text(encoding='utf-8'))))


if __name__ == '__main__':
    unittest.main()
