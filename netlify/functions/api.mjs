// Serves /api/services, /api/summary and /api/usage on Netlify.
// ../data/usage.json is written at build time by build.py (normalized with app.py's code).
import rows from '../data/usage.json' with { type: 'json' };
import { apiResponse } from '../lib/api.mjs';

export default async (req) => {
  const url = new URL(req.url);
  const { status, payload } = apiResponse(url.pathname, url.searchParams, rows);
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
  });
};

export const config = { path: '/api/*' };
