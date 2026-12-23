# Milestone 3: Enterprise Data Ingestion Engine

Authorized 2026-12-22; this supersedes the previous proposed Process Intelligence scope for milestone 3. No process mining or Milestone 4 is implemented.

Implemented simulated/CSV/JSON/inbound-webhook adapters, canonical schema 1.0, mapping/UTC/type/activity/currency normalization, record quarantine, source-ID/content conflict handling, transactional batch checkpoints, manual retry/recovery, tenant-scoped protected APIs and functional Integrations UI. Migration 0003 adds five ingestion tables without changing simulation business data. See ingestion-engine.md and connector-interface.md for behaviour and limits.

Baseline restored: 20 existing tests passed, two live tests skipped locally; latest existing CI 50638437664 was successful. Current local suite: 32 passed, three live-service checks skipped; frontend lint/types/production build and backend lint/format/strict mypy passed. PostgreSQL concurrency and complete migration/container checks are delegated to CI because local Docker remains unavailable. Final CI 51103299533 passed all jobs and 35 backend tests; do not infer production readiness from local SQLite measurements.

Development limitations: same opt-in development bearer key as simulation; no real ERP integration; in-process scheduling with manual interrupted-job recovery; source-local external entity references; bounded exports and staged payload storage; no global tenant retention policy or production identity. Context files record the new milestone scope. v0.3.0 was published after required CI succeeded, targeting 4c20e6c895705dd4d38eb6c10ef98aeabab7059c.

## Measured benchmark
macOS 26.5.2 ARM64, Python 3.12.14, file-backed SQLite; 5000 existing seed-42 simulated events. Batch 100: first pass 19.661 s / 254.30 records/s; repeat 15.112 s / 330.87 records/s. Batch 500: first pass 16.651 s / 300.28 records/s; repeat 12.204 s / 409.71 records/s. Each first pass accepted 5000, rejected 0, duplicates 0; each repeat accepted 0, rejected 0, duplicates 5000. Peak traced Python allocations ranged 10,786,019–11,019,435 bytes (not RSS). Exact-count assertions passed. Timing includes tracemalloc overhead and processing only, excluding generation/staging. See benchmarks/milestone-03-ingestion.json and the reproducible app.ingestion.benchmark module.

Initial ingestion [CI run 51102611365](https://github.com/anoushkawayangankar/Automata/actions/runs/51102611365) passed backend (including PostgreSQL concurrent idempotency), frontend and Compose jobs, with migration round trips. Additional incremental-source/timezone tests and structured quarantine error codes are included in the final verification commit.

## Independent Milestones 3 and 4 audit
Audit status is **VERIFIED WITH LIMITATIONS** for both development milestones. See [requirements traceability](../verification/requirements-traceability.md), [pipeline and browser verification](../verification/end-to-end-verification.md) and [security and licensing findings](../verification/security-audit.md). Milestone 5 awaits explicit approval and agreed scope.
