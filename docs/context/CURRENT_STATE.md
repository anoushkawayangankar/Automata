# Current state

Reviewed 2026-12-23. **Milestone 4 process intelligence is complete and CI verified; release identifier v0.4.0. Milestone 5 is not authorized.**

## Stable verified baseline and history
Milestone 3 release v0.3.0 targets 4c20e6c895705dd4d38eb6c10ef98aeabab7059c; its final documentation HEAD c71cdb49c341d16356101264175089664e3a2446 passed CI 51104116208. This session reconfirmed that result and ran the prior local suite: 32 passed/three live skips. v0.2.0 targets 25db6b2; v0.1.0 targets 58c45ef. Resolve the latest context-maintenance commit with git log; do not embed a document's own resulting hash. Latest verified implementation is 4a46435d0e22e849d7c43ce11790d29d8548f7fb, with successful CI 51304336032. The release identifier is v0.4.0; publication follows final context-commit verification. Git refs are the source of truth for publication status and the containing context commit.

## Implemented modules and API surfaces
- Foundation: FastAPI configuration, structured request/error logs, explicit CORS, PostgreSQL/Redis readiness, Next.js shell, Compose, migrations and CI.
- Simulation: 18 ERP/label tables, deterministic fictional manufacturing records, alternate workflows/events, isolated labels, validation, protected simulation APIs and dashboard.
- Ingestion: four functional connectors, canonical events, field mapping/UTC validation/quarantine, idempotent batches/checkpoints, scoped upload/webhook/retry/export APIs and Integrations UI. No real ERP connection.
- Mining: app/mining/{preparation,discovery,library,performance,patterns,opportunities,schemas,models,engine,api,benchmark}. Custom DFG/variants/contiguous patterns; PM4Py Inductive Miner/process tree/Petri net/PNML and bounded conformance; elapsed bottlenecks and activity/workflow screening. React Flow Process Intelligence dashboard, case inspection, model/report exports and analysis history.

Public GET /api/v1/health and /readiness remain unchanged. /api/v1/simulation and /api/v1/ingestion retain all prior routes. New /api/v1/mining provides POST/GET analyses; status, graph, model, variants, variant cases/comparison, performance, bottlenecks, conformance GET/POST, patterns, opportunities and JSON/PNML exports. Exact routes/configuration/limits are in [engine guide](../process-mining-engine.md). Every business-data route uses the opt-in development bearer key and configured organization; synthetic employees are not authenticated users.

## Schema and repository
Migration 0004 adds process_analyses and process_model_versions to the existing 18 simulation and five ingestion tables (25 domain tables total, plus Alembic version table). Model artifacts include tenant/run relationships, configuration/results, versioned inferred structure and PNML; derived opportunities are not duplicated into another independent table. apps/backend holds typed Python modules/tests/migrations/uv.lock; apps/frontend holds Next.js/React Flow/TypeScript/Tailwind and npm lockfile. docs contains domain guides, milestone evidence and these five context files; benchmarks contains measured JSON reports. Reserved engines/integrations/agents/ml/infrastructure/root tests directories remain placeholders, not hidden working implementations.

## Actual verification and findings
Local current suite: **41 passed, four live-service checks skipped**, one upstream warning. Backend Ruff lint/format and strict mypy passed; external untyped-library overrides are limited to PM4Py/Pandas/NetworkX. Frontend ESLint, TypeScript and optimized production build passed after fixing a variant-comparison JSX edit. Database migration round trips, PostgreSQL/Redis integration and Compose require CI because Docker is absent locally. CI 51304336032 passed all jobs, including live PostgreSQL model persistence, migration round trips, frontend production build and Compose smoke checks.

Benchmark [JSON](../../benchmarks/milestone-04-process-mining.json): seed-42 event prefixes 1,000/10,000/50,000 analyzed in 0.230/1.365/6.178 seconds with allocation tracing; custom DFG matches PM4Py at all sizes. At 50,000: 6,266 cases (166 partial), 23 activities, 31 transitions, 43 variants; held-out fitness 1.0 and precision 0.7841945289 on 50 of 1,254 eligible held-out cases, not the whole population. Peak traced Python memory 66,618,257 bytes (not RSS). See [milestone evidence](../milestones/04-process-mining.md) for timings, known injected delay comparisons and opportunity findings. Ground-truth labels are evaluation-only.

## Known limitations
Development authorization is not enterprise identity/RBAC/RLS. Mining scheduling is process-local, lacks automatic crash recovery and hard OS resource enforcement; pending/running runs may need operator intervention. Filtering and benchmark prefixes can produce incomplete observations; terminal completion is unknown unless configured. Token metrics/alignment budgets and sampled cases do not establish universal correctness, causality or representative accuracy. All reported intervals are elapsed between events, not effort/execution time. Scores/savings are heuristics/scenarios and never execute. PM4Py is an AGPL-3.0 dependency with independent license terms. No trained ML, autonomous agent, workflow executor or production readiness is claimed. UI diagnostics include JSON panels. Independent Chromium verification now covers the main workflow. Native ARM64 container execution remains unverified. API/package metadata retains prior 0.1.0 values; do not use it as release-tag evidence.

Final implementation verification: [CI 51304336032](https://github.com/anoushkawayangankar/Automata/actions/runs/51304336032) passed 45 backend tests (one nonfatal upstream warning) at 4a46435. Final v0.4.0 CI 51305525826 succeeded on fa441bf and the annotated tag resolves to that commit.

## Independent Milestones 3 and 4 audit
Audit status is **VERIFIED WITH LIMITATIONS** for both development milestones. See [requirements traceability](../verification/requirements-traceability.md), [pipeline and browser verification](../verification/end-to-end-verification.md) and [security and licensing findings](../verification/security-audit.md). Milestone 5 awaits explicit approval and agreed scope.

Migration head 0005 adds a nullable source cursor to ingestion jobs. Audit fixes include CSV/UTC round trips, cursor isolation, retry state, database error containment and ordered conformance attribution with strict fit reporting. Original release tags remain historical.

Independent audit local results were 50 passed and four service-backed tests skipped. CI 51309207829 passed its full matrix at 30f3fae. Final verification continues on the audit evidence commit. For v0.4.0 use the verified peeled target fa441bf302eb6bdeae208fa00412f4ebcab2329e and CI 51305525826.
