# Milestone 2: Enterprise Simulation Engine

Authorized scope: tenant-aware fictional manufacturing ERP, deterministic process/event generation, anomaly ground truth, protected APIs, functional dashboard and evidence-based validation. Milestone 3 is not authorized.

Implemented 17 enterprise models plus separate anomaly labels; composite organization/run references, decimal finance, inventory reconciliation, explicit migration, seeded Faker/NumPy generation, alternate procurement paths, sales activity, streamed CSV/JSON exports, protected/paginated/filtered APIs, bounded background execution and actual dashboard data.

## Measured default generation
See benchmarks/milestone-02-default.json for machine-readable evidence: one organization, 6 departments, 100 employees, 50 suppliers, 200 customers, 500 products, 500 inventory records, 5,144 requests, 5,000 orders, 5,542 receipts, 4,999 invoices, 4,895 payments, 4,948 sales and 80,992 business events. Generation took 0.851 seconds locally on Python 3.12; validation covered 123,289 records and 10,092 cases with zero errors. This is in-memory generation time, not database persistence performance.

414 labels: inventory shortage 60; amount mismatch 53; duplicate invoice 51; unusual amount 48; unusual pattern 45; repeated transactions 58; delivery delay 51; approval delay 48.

## Verification
Frontend lint, types and optimized production build passed locally. Backend regression and simulation tests, lint, formatting and mypy are being finalized. Docker remains unavailable locally; CI verifies migrations, full-default PostgreSQL persistence, connectivity and Compose smoke tests. Final CI results will be recorded after publication.

## Limitations
Development-only single-tenant-key authorization, process-local non-durable worker, phase-based progress, simplified single-line USD purchasing and no production accounting. No real enterprise integration, process mining or ML training. Native Apple Silicon image execution remains unverified. See simulation-engine.md for full security and operational constraints.
