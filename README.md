# Northstar · Service Ops Dashboard

A dependency-free Python API and responsive operations dashboard for the 30-day, eight-service usage dataset.

## Run

```bash
python app.py
```

Open http://localhost:8000. Python 3.9+; no package installation required. On first launch the server downloads the published JSON into `data/service-usage.json` and caches it for later/offline starts. If network access is unavailable, download the dataset from https://hiring.id8devhub.com/datasets/service-usage.json and save it at that path.

## What the page answers

- How much traffic is flowing?
- What share is failing? (weighted by request count, not an average of daily percentages)
- How much known spend is accumulating?
- Which service deserves attention? The service ranking and auto-generated signal use the selected date/service/search filters.

Includes service, date-range and text filters, a daily weighted error-rate chart, health ranking, and a latest-records table.

## API

- `GET /api/usage?service=all&from=2026-10-01&to=2026-10-30&q=`
- `GET /api/summary` (accepts the same filters)
- `GET /api/services`

## Data decisions / rough edges handled

- Canonicalized service names to lowercase, so `Payments-API` is grouped with `payments-api`; preserved the unusual 19 Oct row because its metrics differ from the normal payments observation.
- Removed exact duplicate observations (the duplicated 12 Oct payments row); conflicting same-day rows are retained for review.
- Treated null/negative p95 latency and negative cost as unknown rather than zero or valid values.
- Excluded malformed rows, negative request/error counts, and error counts greater than requests.
- Missing metrics remain visible as “Missing”/“—”; cost totals include only known costs. Error rate is request-weighted.

The source also has a date/service gap and unusual high search latency/error values near month end; those are retained as potentially real operational signals, not silently “fixed”.

## Tests

```bash
python -m unittest discover -s tests -v
```

## One thing I'd change

For production, I'd persist the normalized data in a database and calculate trend comparisons against a rolling baseline with alert thresholds agreed with service owners. The current insight is intentionally transparent and heuristic, not an incident detector.

## Deploy (Netlify)

`netlify.toml` configures everything; import the GitHub repo in Netlify and every push to `main` redeploys.

- **Build:** `python3 build.py` fetches the dataset and normalizes it with `app.py`'s code into `netlify/data/usage.json` (not committed). A failed fetch fails the build, so the previous deploy stays live.
- **Static site:** published from `static/`.
- **API:** `netlify/functions/api.mjs` serves the same `/api/*` endpoints. Its logic (`netlify/lib/api.mjs`) mirrors `api_response` in `app.py`; `tests/test_netlify_api.py` (needs Node) checks both return identical responses.

## Publish to a public Git repository

Create an empty public repository on your Git host, then from this directory:

```bash
git init
git add .
git commit -m "Build service operations dashboard"
git branch -M main
git remote add origin <your-public-repository-url>
git push -u origin main
```

The source dataset is downloaded at first run and cached locally; it is intentionally not committed, keeping the repo focused on application code and avoiding a stale copy of the source data.
