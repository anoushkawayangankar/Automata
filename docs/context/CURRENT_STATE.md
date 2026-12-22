# Current state

Last reviewed: 2026-12-22. Current development baseline: **Milestone 3 ingestion complete and released as v0.3.0**. Milestone 4 is not authorized.

## Verified revision and release
Latest verified application commit: `4c20e6c895705dd4d38eb6c10ef98aeabab7059c`, release `v0.3.0` (annotated tag; its peeled target is that commit). Previous application release `v0.2.0` targets `25db6b2da87eea995b11d2b94c4afa6d00ebb64a`. Previous release: `v0.1.0` at `58c45ef1b3eb5ada671391d06fc0ad4b933c5283`. Application baseline and release evidence remain stable anchors; the context-maintenance commit is identified by `git log -1` after publication, rather than embedding its own impossible self-referential hash here. Recheck remote refs and CI at session start.

## Implemented functionality
- Milestone 1: modular FastAPI service, validated settings, JSON access/error logging and request IDs, CORS, PostgreSQL/Redis connectivity, Alembic baseline, responsive navigation shell and real readiness indicator, persistent Compose services, lockfiles, CI and MIT license.
- Milestone 2: fictional internal manufacturing ERP, tenant/run reference constraints, deterministic Faker/NumPy generator, meaningful procurement/sales events, alternative paths, Decimal finance, inventory validation, eight anomaly types and separate labels; transactional insertion and failed-run status; protected browsing/creation/export APIs; simulation form, phase progress, actual summaries, paginated tables and downloads.
- No production identity, real integrations, process-mining pipeline, model training/inference, workflow executor, autonomous agent, persisted human approval service or audit-log service.

## API surface (source: app/main.py and app/simulation/api.py)
| Method | Path | Behaviour |
|---|---|---|
| GET | /api/v1/health | Public liveness; currently reports version 0.1.0. |
| GET | /api/v1/readiness | Public SELECT 1 and Redis PING; 503 on dependency failure. |
| POST | /api/v1/simulation/runs | Protected validated creation; 202; at most one active run per process. |
| GET | /api/v1/simulation/runs/{run_id} | Protected tenant-scoped status/configuration/summary. |
| GET | /api/v1/simulation/runs/{run_id}/summary | Protected summary/status. |
| GET | /api/v1/simulation/runs/{run_id}/records/{resource} | Protected pagination/filtering. |
| GET | /api/v1/simulation/runs/{run_id}/events/export | Protected completed-run CSV/JSON stream. |

Resources: departments, suppliers, customers, products, purchase-orders, invoices, inventory, business-events. Limit 1–200 (default 50), offset 0–1,000,000; exact status where supported, case_id/activity on events. Unsupported values for declared filters fail validation; unknown query parameters are not explicitly rejected. FastAPI also exposes /docs, /redoc and /openapi.json. All simulation access is disabled by default and requires an environment-provided bearer key of at least 32 characters; the key maps to one configured organization. No label resource endpoint exists.

## Database and repository map
18 domain tables: Organization, SimulationRun, Department, Employee, Supplier, Customer, Product, Inventory, PurchaseRequest, PurchaseOrder, PurchaseOrderItem, GoodsReceipt, Invoice, InvoiceItem, Payment, SalesOrder, BusinessEvent and AnomalyLabel. Alembic head: 0002, following empty baseline 0001. See [ER diagram](../data-model.md).

- apps/backend/app: config.py, resources.py, main.py; simulation/{models,schemas,generator,validation,service,api,benchmark}.py.
- apps/backend/migrations: explicit schema revisions; tests/: foundation and simulation suites; pyproject.toml and uv.lock.
- apps/frontend/app: layout, global styles, navigation/readiness page and simulation component; package.json/package-lock.json, TypeScript/ESLint/PostCSS configuration.
- .github/workflows/ci.yml; Dockerfiles and .dockerignore in both apps; root docker-compose.yml, .env.example, .gitignore, AGENTS.md and LICENSE.
- docs/: architecture, roadmap, data-model, simulation-engine, event-schema, anomaly-generation, milestones/ and context/.
- benchmarks/: measured milestone-02-default.json; engines/, integrations/, agents/, ml/, infrastructure/ and root tests/ are reserved boundaries with placeholder READMEs. The implemented internal ERP lives under app/simulation, not a real connector in integrations/.

## Actual verification evidence
[Release CI 50637412858](https://github.com/anoushkawayangankar/Automata/actions/runs/50637412858), on exact commit 25db6b2: **22 backend tests passed**, one upstream warning; Ruff lint/format and strict mypy passed; PostgreSQL migration upgrade/downgrade-to-0001/re-upgrade passed; full-default PostgreSQL persistence and Redis connectivity passed; frontend lint/types/production build passed; Docker builds, Compose health checks and readiness smoke test passed. Milestone 2 local record: 20 passed, two live tests skipped. These are historical verified results, not a claim that this documentation session reran runtime checks. See [session log](SESSION_LOG.md) for this session's checks.

Committed [benchmark evidence](../../benchmarks/milestone-02-default.json): seed 42, 2025 observation window; 5,000 POs, 4,999 invoices, 80,992 events and 414 labels; 123,289 generated records / 10,092 cases validated without errors. Recorded 0.851 seconds measures in-memory generation only, not persistence or guaranteed performance.

## Known issues and limitations
- API/package metadata and health still report 0.1.0 although release/UI is v0.2.0; documentation records this mismatch without changing application code.
- Development key is not enterprise identity/RBAC or PostgreSQL RLS. Synthetic employees are not login users. Never expose this deployment as production-ready.
- Worker/concurrency limit is process-local and non-durable; a crash can strand pending/running runs. No recovery, retention/delete API, global quota or deployment-wide rate limiter.
- In-memory generation is capped at 10,000 POs; browser downloads buffer exports. Single-line USD purchases omit taxes, FX, BOMs and general ledger. Case starts reserve the last 110 days of the observation window for completion.
- Polymorphic event/label entity IDs are not SQL foreign keys; validation covers event entity references. Small profiles may contain only one repeated-transaction candidate. Labels are separate, but later ML still needs temporal/case leakage controls.
- Historical local environment lacked Docker/PostgreSQL/Redis binaries; infrastructure checks ran in CI. Native ARM64 container execution remains unverified.
- Nonfatal upstream Starlette/httpx and GitHub action-runtime deprecation warnings. No additional confirmed runtime regression is established by this documentation review.

## Milestone 3 additions
app/ingestion contains connector protocol/adapters, canonical schema, mapping/UTC normalization, validation, five database models, pipeline, APIs and benchmark script. Integrations is now functional. Migration head is 0003. API prefix /api/v1/ingestion provides types, connectors/test/upload/webhook/corrections/jobs, job status/retry, events/export, statistics and quarantine. See ingestion-engine.md for exact endpoints/limits and milestone-03-ingestion.json for measured results. Local verification: 32 passed/three live skips; strict backend quality and frontend lint/types/build passed. [Release CI 51103299533](https://github.com/anoushkawayangankar/Automata/actions/runs/51103299533) passed 35 backend tests, including live concurrency, all migration/Compose checks and frontend quality/build. The earlier v0.2.0 evidence remains historical. Release v0.3.0 was pushed and its peeled remote target verified against the application commit.

Initial ingestion [CI run 51102611365](https://github.com/anoushkawayangankar/Automata/actions/runs/51102611365) passed backend (including PostgreSQL concurrent idempotency), frontend and Compose jobs, with migration round trips. Additional incremental-source/timezone tests and structured quarantine error codes are included in the final verification commit.
