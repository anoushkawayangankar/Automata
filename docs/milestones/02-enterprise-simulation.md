# Milestone 2: Enterprise Simulation Engine

Authorized scope: tenant-aware fictional manufacturing ERP, deterministic process/event generation, anomaly ground truth, protected APIs, functional dashboard and evidence-based validation. Milestone 3 is not authorized.

Implemented 17 enterprise models plus separate anomaly labels; composite organization/run references, decimal finance, inventory reconciliation, explicit migration, seeded Faker/NumPy generation, alternate procurement paths, sales activity, streamed CSV/JSON exports, protected/paginated/filtered APIs, bounded background execution and actual dashboard data.

## Measured default generation
See benchmarks/milestone-02-default.json for machine-readable evidence: one organization, 6 departments, 100 employees, 50 suppliers, 200 customers, 500 products, 500 inventory records, 5,144 requests, 5,000 orders, 5,542 receipts, 4,999 invoices, 4,895 payments, 4,948 sales and 80,992 business events. Generation took 0.851 seconds locally on Python 3.12; validation covered 123,289 records and 10,092 cases with zero errors. This is in-memory generation time, not database persistence performance.

414 labels: inventory shortage 60; amount mismatch 53; duplicate invoice 51; unusual amount 48; unusual pattern 45; repeated transactions 58; delivery delay 51; approval delay 48.

## Verification
Frontend lint, types and optimized production build passed locally. Backend local regression and simulation tests: 20 passed, 2 live-service tests skipped; Ruff lint/format and strict mypy passed. Docker remains unavailable locally. [CI run 50637129995](https://github.com/anoushkawayangankar/Automata/actions/runs/50637129995) passed all three jobs: migration upgrade/downgrade/re-upgrade, full-default PostgreSQL persistence, connectivity, frontend lint/types/build, Docker builds and Compose smoke tests. Final validation/authentication hardening passed [release CI 50637412858](https://github.com/anoushkawayangankar/Automata/actions/runs/50637412858) on 25db6b2da87eea995b11d2b94c4afa6d00ebb64a: 22 backend tests passed, plus all backend/frontend quality, migration and Compose gates. Release v0.2.0 was published on that commit. Known nonfatal warnings: upstream Starlette/httpx deprecation and Node 20 action-runtime deprecation.

## Limitations
Development-only single-tenant-key authorization, process-local non-durable worker, phase-based progress, simplified single-line USD purchasing and no production accounting. No real enterprise integration, process mining or ML training. Native Apple Silicon image execution remains unverified. See simulation-engine.md for full security and operational constraints.

## Context maintenance · 2026-12-20
Persistent project context and mandatory session routines were added after this release. The application implementation is unchanged. See [current state](../context/CURRENT_STATE.md) and [session log](../context/SESSION_LOG.md) for verified baseline, documentation checks and pending approval. Milestone 3 has not started.
