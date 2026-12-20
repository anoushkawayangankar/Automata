# Enterprise simulation engine

## Architecture
The internal simulated ERP is the first integration boundary. Configuration → deterministic generator → independent validator → one database transaction → completed run. Creation commits a pending run and returns HTTP 202. A single bounded background thread performs generation and persistence without blocking the async event loop. One active run is allowed per server process; another request returns 409. Progress is phase based (pending 0%, running 5%, completed 100%), not a fabricated continuous estimate. Failed runs store a generic error and no partial business data.

Faker and NumPy use isolated seeded instances. UUID5 identities derive from run/table/row position; therefore repeated configurations in different run IDs have equivalent business content after normalizing IDs and their references. With the same run ID, generated rows are exactly equal. Wall-clock run timings and validation timestamps are operational evidence, not deterministic business features. Dependency versions are locked. Default seed: 42; history: 2025-01-01 through 2025-12-31. Periods span 120–730 days. Workflow delays are 1–48 hours; larger explicitly modelled delivery/approval delays represent alternative paths. Starts reserve 110 days for completion, so the configured year is an observation window and new cases do not start uniformly in its final months.

Procurement follows request creation/review/approval, order creation/sending, delivery, invoice receipt/validation/approval, payment scheduling/completion, and closure. Rejected requests are additional cases, preserving exactly the requested PO count. Approximately 1% of non-anomalous orders cancel; 12% of deliveries are split into two receipts; high values require additional approval; 8% of payments incur a five-day delay. Anomalous invoice mismatches are rejected without payment. No taxes, FX, partial invoicing, production BOMs, or general ledger are modelled. Each PO contains one line. All amounts are USD Decimal values. Inventory opens at 1,000 units per product; receipts add stock and fulfilled sales consume it. Shortages create pending sales without negative inventory.

## Reproduce
```sh
cd apps/backend
uv sync --frozen --python 3.12
uv run python -m app.simulation.benchmark
```

The benchmark generates the default in memory, prints measured counts/timing and validation, and exits nonzero for invalid data. The CI default-dataset integration test also persists the full run on PostgreSQL. Small profile: SimulationConfig.small() (3 departments, 9 employees, 4 suppliers, 8 customers, 10 products, 40 purchase orders).

## Development API
Set SIMULATION_ENABLED=true and SIMULATION_API_KEY to a locally generated key of at least 32 characters. Never commit the key. Default disabled; missing/short key returns 503. Every endpoint, including reads and exports, requires Authorization: Bearer <key>. The configured SIMULATION_ORGANIZATION_ID determines the only accessible tenant. No request can choose another organization. Invalid keys return 401; foreign/missing run IDs return 404.

- POST /api/v1/simulation/runs: validated configuration; returns pending run with ID.
- GET /api/v1/simulation/runs/{id}: status, progress, configuration, measured summary.
- GET /api/v1/simulation/runs/{id}/summary: completed counts and validation evidence.
- GET /api/v1/simulation/runs/{id}/records/{resource}: departments, suppliers, customers, products, purchase-orders, invoices, inventory, business-events.
- Pagination: limit 1–200 (default 50); offset 0–1,000,000. Exact status filter where supported; business events also support case_id and activity. Unsupported filters return 422. Ordering is stable by ID or timestamp/ID.
- GET /api/v1/simulation/runs/{id}/events/export?format=csv|json: authenticated, completed runs only, streamed in batches of 500.

```sh
curl -X POST http://localhost:8000/api/v1/simulation/runs \
  -H "Authorization: Bearer $SIMULATION_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"seed":42,"purchase_orders":40,"products":10,"employees":9,"departments":3,"suppliers":4,"customers":8}'
```

The Enterprise Simulation dashboard accepts an in-memory key, editable configuration, seed, dates and anomaly rate. It submits runs, polls phase progress, shows actual summaries and paginated tables, filters activities, loads existing run IDs, and downloads exports. Keys are never placed in URLs or persistent browser storage.

## Security and operational limitations
This is explicitly development-only authorization, not enterprise identity, tenant RBAC, or row-level security. One environment key maps to one tenant. Configure a separate key/process for another organization; do not expose the API publicly. SQL constraints prevent cross-tenant/run references; application queries enforce read scope. Deploying multiple processes bypasses the process-local concurrency limit. The in-process worker is not a durable queue: process termination can leave pending/running runs requiring operator investigation. Memory use scales with the bounded dataset (maximum 10,000 orders); all generated rows are validated before transactional insertion. Exports stream database rows but browser downloads buffer the file. No retention/delete API or total stored-run quota exists. A production worker, authenticated tenancy, retention policy, rate limiting and crash recovery are prerequisites for external deployment.
