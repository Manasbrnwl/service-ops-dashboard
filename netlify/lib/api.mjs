// JavaScript mirror of filter_rows / summary / api_response in app.py, used by the
// Netlify function. tests/test_netlify_api.py runs both on the same requests and
// fails on any difference, so change them together.

const round = (x, digits) => Number(x.toFixed(digits));

export function filterRows(rows, params) {
  const service = (params.get('service') || 'all').trim().toLowerCase();
  const start = params.get('from') || '';
  const end = params.get('to') || '';
  const search = (params.get('q') || '').trim().toLowerCase();
  return rows.filter((r) => (service === 'all' || r.service === service)
    && (!start || r.date >= start) && (!end || r.date <= end)
    && (!search || r.service.includes(search) || r.region.includes(search)));
}

export function summary(rows) {
  const total = (xs) => xs.reduce((a, b) => a + b, 0);
  const requests = total(rows.map((r) => r.requests));
  const errors = total(rows.map((r) => r.errors));
  const costs = rows.map((r) => r.cost_usd).filter((v) => v != null);
  const latencies = rows.map((r) => r.p95_ms).filter((v) => v != null);
  return {
    requests,
    error_rate: requests ? (errors / requests) * 100 : 0,
    cost_usd: round(total(costs), 2),
    avg_p95_ms: latencies.length ? round(total(latencies) / latencies.length, 1) : null,
    records: rows.length,
    missing_latency: rows.filter((r) => r.p95_ms == null).length,
    missing_cost: rows.filter((r) => r.cost_usd == null).length,
  };
}

export function apiResponse(pathname, params, rows) {
  if (pathname === '/api/services') {
    return { status: 200, payload: [...new Set(rows.map((r) => r.service))].sort() };
  }
  const filtered = filterRows(rows, params);
  if (pathname === '/api/summary') return { status: 200, payload: summary(filtered) };
  if (pathname === '/api/usage') return { status: 200, payload: filtered };
  return { status: 404, payload: { error: 'Not found' } };
}
