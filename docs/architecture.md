# Architecture

## Foundation
The frontend is a responsive client-rendered navigation shell. Navigation changes the selected panel; future feature panels state that they are planned. The live indicator polls backend readiness every 15 seconds with a five-second client timeout. It displays unavailable states rather than invented analytics.

FastAPI provides a versioned API router. Configuration uses Pydantic Settings with validated PostgreSQL and Redis DSNs and explicit CORS origins. Synchronous SQLAlchemy and Redis clients run in FastAPI worker threads. SQLAlchemy uses pool pre-ping; PostgreSQL connects with a three-second timeout and Redis uses three-second connect/read timeouts. Application lifespan owns connection cleanup. Readiness checks are sequential and fail closed. Each request receives a generated correlation ID and structured JSON access event. Unexpected errors return a generic response and correlated error type without exception text or credentials.

Alembic establishes an empty schema baseline and version table. There are no fabricated business tables. Compose starts PostgreSQL and Redis, then runs the migration job before starting the backend and frontend. Database and Redis use persistent named volumes. Ports bind to loopback. Runtime containers use non-root users. These are development foundations; deployment still needs TLS, authentication, authorization, secret injection, backup/restore exercises, observability retention, and capacity planning.

## Boundaries
`apps/backend/app` separates configuration, resources, and HTTP concerns. `apps/frontend` owns presentation. `engines`, `integrations`, `agents`, `ml`, and `benchmarks` reserve future domains. Avoid cross-domain database ownership as those modules arrive; expose typed interfaces before extracting services. No service extraction is justified in this milestone.

## Limitations
At the end of Milestone 1 there was no tenancy. Milestone 2 adds tenant/run-aware simulation records and development-key authorization. Production user accounts, workflow execution, persisted approval/audit services and ML remain unimplemented. HTTP 404 and validation errors retain FastAPI standard responses; unexpected exceptions share the centralized internal-error response. Readiness is availability evidence, not a workload benchmark. Database query statement timeouts and resilient execution policies must be designed before adding business operations. Multi-architecture Docker builds are configured using upstream images but have not been exercised locally.

## Milestone 2: internal simulated ERP
Tenant/run composite database references enforce isolated synthetic snapshots. The simulation module separates models, schemas, pure generator, independent validation, transactional service and authenticated API. A bounded background thread generates business records and meaningful event histories. The dashboard displays actual persisted runs and exports; labels stay outside event features. This extends the modular monolith without real integrations. Foundation descriptions above describe Milestone 1; Milestone 2 now adds tenancy-aware business records, while production user identity and execution remain future work. See [simulation architecture](simulation-engine.md) and [ER diagram](data-model.md).

## Persistent development context
Version-controlled Markdown in [context/](context/PROJECT_CONTEXT.md) captures requirements, [current state](context/CURRENT_STATE.md), decisions, session history and pending work. Root AGENTS.md makes reading/updating these files mandatory at session boundaries. This is repository-based development memory; no application memory service or next-milestone functionality is added. Source and verified tests take precedence over prose.

## Milestone 3: data ingestion
The ingestion module implements source adapters, canonical schema normalization, quarantine and transactional batches. Canonical events are distinct from simulation ERP events because external sources cannot satisfy simulation-run/employee references. PostgreSQL job locks plus source-identity uniqueness support retries and concurrent ingestion without Kafka. The Integrations panel uses actual job/event results. See [ingestion architecture](ingestion-engine.md) and [connector interface](connector-interface.md).

## Milestone 4: process mining and intelligence
app/mining separates canonical log preparation, custom DFG/variants/patterns, PM4Py discovery/conformance, elapsed performance, heuristic opportunities, model serialization and evaluation. Analysis/model-version tables snapshot configuration/results and PNML; derived opportunities remain inside the atomic report. A whole-case discovery/holdout split is the default; explicit saved-model comparisons disclose training-case overlap. See [engine diagram](process-mining-engine.md). Background scheduling remains process-local and development authorization remains unchanged; no new infrastructure or autonomous execution is introduced.

## Independent Milestones 3 and 4 audit
Audit status is **VERIFIED WITH LIMITATIONS** for both development milestones. See [requirements traceability](verification/requirements-traceability.md), [pipeline and browser verification](verification/end-to-end-verification.md) and [security and licensing findings](verification/security-audit.md). Milestone 5 awaits explicit approval and agreed scope.
