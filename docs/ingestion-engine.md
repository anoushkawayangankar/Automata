# Enterprise data ingestion

## Pipeline and schema
Collect → parse → normalize → validate → deduplicate → persist → report. app/ingestion separates adapters, normalization/schema, database models, transactional pipeline and API. Synchronous workers run outside the async event loop; uploads read bounded bytes asynchronously and parse in a thread. No Kafka, new service or dependency is added.

Canonical schema 1.0 shares simulation case/activity/timestamp/actor/department/entity/status semantics. Its separate table is necessary because simulation BusinessEvent requires simulation-run/employee foreign keys, which arbitrary external events cannot satisfy. The original simulation event model and exports remain unchanged. Canonical records include internal id, organization_id, connector_id, source_system, external_event_id, case_id, activity, UTC timestamp, ingested_at, actor_id/department_id (optional source-local strings), entity_type/entity_id/status, event_metadata and schema_version. Created/updated timestamps are inherited. Standard case/activity/timestamp fields remain suitable for future PM4Py mapping; no process mining is implemented.

New tables in migration 0003: ingestion_connectors, ingestion_jobs, canonical_events, ingestion_quarantine and webhook_receipts. Composite tenant/connector and tenant/job references prevent cross-tenant links. Canonical unique identity is (organization, connector, external_event_id). Content hashes compare normalized payloads; the same ID/content is a duplicate, changed content under the same ID is quarantined. Identical content under different IDs remains distinct. Missing IDs are rejected (event_id/id aliases accepted) to avoid incorrectly merging legitimate repeated business events.

## Normalization and validation
Mapping is canonical field → source field. ISO timestamps with explicit offsets normalize to UTC; naive dates require a configured IANA timezone. Ambiguous/nonexistent local DST times require an explicit offset. Activity whitespace collapses and configured aliases apply. Numeric integer IDs explicitly convert to strings; booleans/invalid field types fail strict validation. Required case/activity/entity/status/source ID fields are never invented. Absent schema_version means the connector's canonical 1.0 default; an explicitly unsupported version fails. Optional actor/department fields stay absent. Metadata can be a dictionary or JSON object string; known currency codes normalize to uppercase without guessing dollar symbols or exchange rates. Unknown columns are not silently copied into metadata; map event_metadata explicitly or provide metadata. Source organization mismatches fail; organization is otherwise bound by the authenticated connector, not guessed from input. External entity references remain source-local; simulation references are enforced by existing ERP constraints. No cross-system entity resolver exists.

Errors quarantine the original record plus structured field/code reasons (without raw validation inputs in reasons). Valid rows continue within the batch. Corrected records submit as a new correction job; the original quarantine evidence remains. Existing accepted source IDs cannot be overwritten by corrections. Source payloads/quarantine are persisted only in the tenant database, never logged. Response redaction masks common credential-like keys recursively; arbitrary sensitive free text cannot be reliably detected. Send only synthetic/approved data to this development system.

## Transactions and recovery
Each job stores staged records, counters and a row checkpoint. A PostgreSQL row lock serializes execution of one job, while source-ID unique constraints and nested transactions protect concurrent jobs. Events/quarantine/counters/checkpoint commit together per batch. Failure rolls back the active batch, retains prior checkpoints and marks the job failed generically. Retry resumes the stored checkpoint; interrupted pending/running jobs can also be manually retried. Completed jobs reject retry. The simulated connector cursor is staged separately from record data and advances only after its pull page completes. Row locking and a maximum update prevent cursor regression. Correction jobs carry no pull cursor. At most ten pending/running jobs per organization are admitted under an organization lock. Worker submission is in-process: no automatic durable scheduler exists, so an operator must retry after process restart. Database job locks provide correctness in PostgreSQL; SQLite does not provide equivalent row locking and is only a local test/benchmark backend.

## API
All paths are under /api/v1/ingestion and require the existing development Authorization: Bearer key.

| Method/path | Result |
|---|---|
| GET /types | Available adapter types. |
| GET/POST /connectors | Paged configurations / create (201). |
| POST /connectors/{id}/test | Persist connector health. |
| POST /connectors/{id}/jobs | Pull simulated events, stage work (202). |
| POST /connectors/{id}/upload | Raw CSV or JSON body, stage work (202). |
| POST /connectors/{id}/webhook | Authenticated array + delivery headers (202). |
| POST /connectors/{id}/corrections | JSON object with records array (up to 1000 corrected records). |
| GET /jobs, GET /jobs/{id} | Paged history / counters, checkpoint and status (payload omitted). |
| POST /jobs/{id}/retry | Retry failed/interrupted job at checkpoint (202). |
| GET /events | Paged canonical events; optional exact activity filter. |
| GET /statistics | Tenant event/quarantine/job/connector counts. |
| GET /quarantine | Paged rejected records and structured reasons. |
| GET /events/export?format=json|csv | Bounded export, up to 10,000 events; otherwise use pagination. |

Pagination limit 1–200, default 50, nonnegative offset. Upload/webhook byte limit 10 MiB and array/CSV record limit 100,000. CSV values are never executed. CSV exports prefix formula-like strings for spreadsheet safety; raw API data remains canonical. Malformed documents return 422; oversized upload streams return 413; replay/completed retry conflicts return 409; job admission overflow returns 429. Authentication retains existing 401/503 behaviour.

## UI and operational limits
Integrations supports configuration/mapping, adapter tests, file prefix preview (first 2000 bytes), actual upload, simulated pull, job history with accepted/rejected/duplicate counts, checkpoint progress, quarantine inspection, corrected-record submission and retries. Data refresh is polled; files/keys remain in browser memory. Preview is source text, not a claim that it has passed validation.

Development-only controls lack enterprise user/RBAC/RLS, signed webhook secrets, retention, automatic crash scheduling and a connector lifecycle editor. Full staged payloads consume database space and each worker materializes a bounded job; payload size limits on upload/webhook streams do not constitute a global HTTP request limit for every JSON endpoint. Production deployment needs proxy limits, retention and access control. CSV JSON exports are bounded rather than streaming all historical data. Common-key redaction is not complete DLP. No real external integration, process mining or ML training exists.

## Reproduce checks and benchmark
From apps/backend run uv run pytest, uv run ruff check ., uv run ruff format --check ., uv run mypy app. Set RUN_INTEGRATION=1 with PostgreSQL/Redis after migrations for real concurrency and existing live-service tests. CI exercises upgrade/downgrade/re-upgrade and Compose readiness.

Run uv run python -m app.ingestion.benchmark. The benchmark takes the first 5000 timestamp-sorted events from the default seeded enterprise generator, stages them in a fresh file-backed SQLite database, compares batch sizes 100/500, repeats each source and asserts exact accepted/duplicate/rejected counts. Timing excludes generation and staging; tracemalloc reports peak Python allocations during processing, not total RSS or machine memory. Environment and actual results are in benchmarks/milestone-03-ingestion.json. This is local SQLite throughput, not a production PostgreSQL capacity claim.
