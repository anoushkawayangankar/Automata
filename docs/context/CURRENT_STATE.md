# Current state

Reviewed 2026-12-23. **Milestones 3 and 4 are verified with limitations.** The audited release is v0.4.1. Milestone 4.5 is in planning and implementation awaits approval.

## Stable verified baseline and history

The v0.4.1 tag, local HEAD and GitHub main matched `748397165212b38fa36cd4d738cb8362c43ba307` at context restoration. Use Git history to identify later context commits. Original tags remain pinned: v0.3.0 to `4c20e6c895705dd4d38eb6c10ef98aeabab7059c` and v0.4.0 to `fa441bf302eb6bdeae208fa00412f4ebcab2329e`. [Patch CI](https://github.com/anoushkawayangankar/Automata/actions/runs/51310245097)

## Implemented modules and API surfaces
- Foundation: FastAPI configuration, structured request/error logs, explicit CORS, PostgreSQL/Redis readiness, Next.js shell, Compose, migrations and CI.
- Simulation: 18 ERP/label tables, deterministic fictional manufacturing records, alternate workflows/events, isolated labels, validation, protected simulation APIs and dashboard.
- Ingestion: four functional connectors, canonical events, field mapping/UTC validation/quarantine, idempotent batches/checkpoints, scoped upload/webhook/retry/export APIs and Integrations UI. No real ERP connection.
- Mining: app/mining/{preparation,discovery,library,performance,patterns,opportunities,schemas,models,engine,api,benchmark}. Custom DFG/variants/contiguous patterns; PM4Py Inductive Miner/process tree/Petri net/PNML and bounded conformance; elapsed bottlenecks and activity/workflow screening. React Flow Process Intelligence dashboard, case inspection, model/report exports and analysis history.

Public GET /api/v1/health and /readiness remain unchanged. /api/v1/simulation and /api/v1/ingestion retain all prior routes. New /api/v1/mining provides POST/GET analyses; status, graph, model, variants, variant cases/comparison, performance, bottlenecks, conformance GET/POST, patterns, opportunities and JSON/PNML exports. Exact routes/configuration/limits are in [engine guide](../process-mining-engine.md). Every business-data route uses the opt-in development bearer key and configured organization; synthetic employees are not authenticated users.

## Schema and repository
Migration 0004 adds process_analyses and process_model_versions to the existing 18 simulation and five ingestion tables (25 domain tables total, plus Alembic version table). Model artifacts include tenant/run relationships, configuration/results, versioned inferred structure and PNML; derived opportunities are not duplicated into another independent table. apps/backend holds typed Python modules/tests/migrations/uv.lock; apps/frontend holds Next.js/React Flow/TypeScript/Tailwind and npm lockfile. docs contains domain guides, milestone evidence and these five context files; benchmarks contains measured JSON reports. Reserved engines/integrations/agents/ml/infrastructure/root tests directories remain placeholders, not hidden working implementations.

## Actual verification and findings

The v0.4.1 audit CI passed 54 backend tests with zero failures or skips, including PostgreSQL/Redis, migration round trips, the full enterprise event pipeline, static checks, frontend build and Compose smoke. The prior local audit passed 50 tests and skipped four live-service checks. The context-restoration session checked Git refs and CI records without rerunning the completed suites.

The controlled pipeline accepted 323 events and detected all 323 duplicates on repeat. The [post-fix benchmark](../../benchmarks/audit/mining-fixed.json) matched custom DFG counts to PM4Py at all three scales. At 50,000 events it found 6,266 cases (166 partial), 23 activities, 31 transitions and 43 variants. Held-out fitness was 1.0 and precision 0.7842 on 50 of 1,254 eligible cases. See the [independent verification](../verification/end-to-end-verification.md) for service and Chromium evidence.

## Known limitations
Development authorization is not enterprise identity/RBAC/RLS. Mining scheduling is process-local, lacks automatic crash recovery and hard OS resource enforcement; pending/running runs may need operator intervention. Filtering and benchmark prefixes can produce incomplete observations; terminal completion is unknown unless configured. Token metrics/alignment budgets and sampled cases do not establish universal correctness, causality or representative accuracy. All reported intervals are elapsed between events, not effort/execution time. Scores/savings are heuristics/scenarios and never execute. PM4Py is an AGPL-3.0 dependency with independent license terms. No trained ML, autonomous agent, workflow executor or production readiness is claimed. UI diagnostics include JSON panels. Independent Chromium verification now covers the main workflow. Native ARM64 container execution remains unverified. API/package metadata retains prior 0.1.0 values; do not use it as release-tag evidence.

## Independent Milestones 3 and 4 audit

Both milestones are **VERIFIED WITH LIMITATIONS**. Migration head 0005 adds a nullable source cursor to ingestion jobs. Audit fixes include CSV/UTC round trips, cursor isolation, retry state, database error containment and ordered conformance attribution with strict fit reporting. See the [requirements matrix](../verification/requirements-traceability.md) and [security findings](../verification/security-audit.md). [Milestone 4.5 planning](NEXT_STEPS.md) lists the proposed readiness gates.
