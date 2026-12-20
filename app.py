"""Tiny dependency-free API + dashboard server for the service usage dataset."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import json, urllib.request

ROOT = Path(__file__).parent
DATA_FILE = ROOT / 'data' / 'service-usage.json'
SOURCE_URL = 'https://hiring.id8devhub.com/datasets/service-usage.json'


def normalize(rows):
    """Normalize known rough edges and reject unusable records.

    - service names are case-folded (Payments-API -> payments-api)
    - exact duplicate day/service/region rows are deduplicated
    - null/negative latency and negative costs become None (unknown)
    - malformed rows and impossible counts are skipped
    """
    cleaned, seen = [], set()
    for raw in rows:
        try:
            date, service, region = str(raw['date']), str(raw['service']).strip().lower(), str(raw['region']).strip()
            requests, errors = int(raw['requests']), int(raw['errors'])
            if not service or not region or requests < 0 or errors < 0 or errors > requests:
                continue
            latency = raw.get('p95_ms')
            cost = raw.get('cost_usd')
            row = {'date': date, 'service': service, 'region': region,
                'requests': requests, 'errors': errors,
                'p95_ms': latency if isinstance(latency, (int, float)) and latency >= 0 else None,
                'cost_usd': round(float(cost), 2) if isinstance(cost, (int, float)) and cost >= 0 else None}
            # Drop exact duplicate observations, but preserve conflicting rows for review.
            fingerprint = tuple(row.items())
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            cleaned.append(row)
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(cleaned, key=lambda r: (r['date'], r['service']))


def load_data():
    if DATA_FILE.exists():
        return normalize(json.loads(DATA_FILE.read_text(encoding='utf-8')))
    # Bootstrap from the published source on first run; cache it for offline starts.
    with urllib.request.urlopen(SOURCE_URL, timeout=20) as response:
        raw = response.read()
    DATA_FILE.parent.mkdir(exist_ok=True)
    DATA_FILE.write_bytes(raw)
    return normalize(json.loads(raw))


def filter_rows(rows, params):
    """Apply the dashboard filters. `params` maps each query key to its first value."""
    service = params.get('service', 'all').strip().lower()
    start, end = params.get('from', ''), params.get('to', '')
    search = params.get('q', '').strip().lower()
    return [r for r in rows if (service == 'all' or r['service'] == service)
            and (not start or r['date'] >= start) and (not end or r['date'] <= end)
            and (not search or search in r['service'] or search in r['region'])]


def api_response(path, query, rows):
    """Return (status, payload) for an /api/ request.

    netlify/lib/api.mjs mirrors this for the Netlify deployment;
    tests/test_netlify_api.py checks the two give identical responses.
    """
    params = {key: values[0] for key, values in parse_qs(query).items()}
    if path == '/api/services':
        return 200, sorted({r['service'] for r in rows})
    filtered = filter_rows(rows, params)
    if path == '/api/summary':
        return 200, summary(filtered)
    if path == '/api/usage':
        return 200, filtered
    return 404, {'error': 'Not found'}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / 'static'), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith('/api/'):
            try:
                rows = load_data()
            except Exception as exc:
                self.send_json({'error': 'Dataset unavailable. Check your connection or place service-usage.json in data/.', 'detail': str(exc)}, 503)
                return
            status, payload = api_response(parsed.path, parsed.query, rows)
            return self.send_json(payload, status)
        return super().do_GET()

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store')
        self.end_headers(); self.wfile.write(body)


def summary(rows):
    requests = sum(r['requests'] for r in rows)
    errors = sum(r['errors'] for r in rows)
    costs = [r['cost_usd'] for r in rows if r['cost_usd'] is not None]
    latencies = [r['p95_ms'] for r in rows if r['p95_ms'] is not None]
    return {'requests': requests, 'error_rate': errors / requests * 100 if requests else 0,
            'cost_usd': round(sum(costs), 2), 'avg_p95_ms': round(sum(latencies)/len(latencies), 1) if latencies else None,
            'records': len(rows), 'missing_latency': sum(r['p95_ms'] is None for r in rows),
            'missing_cost': sum(r['cost_usd'] is None for r in rows)}

if __name__ == '__main__':
    # ASCII only: a non-UTF-8 console encoding (e.g. cp1252 on Windows) would crash on '→'.
    print('Service Ops Dashboard -> http://localhost:8000', flush=True)
    ThreadingHTTPServer(('0.0.0.0', 8000), Handler).serve_forever()
