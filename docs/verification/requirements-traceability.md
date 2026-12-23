# Milestones 3 and 4 requirements traceability

IDs group closely related acceptance points. PASS means exercised independently in the stated scope. PARTIAL means implemented or verified only within named bounds. NOT IMPLEMENTED means source review found no feature. NOT TESTABLE means the required environment or evidence was unavailable. Prior release CI is independent evidence of its own checks, and audit CI exercises the new regressions.

Paths below are relative to `apps/backend` unless identified as frontend. Audit tests live in [test_milestone_audit.py](../../apps/backend/tests/test_milestone_audit.py). Existing suites were also rerun.

| ID | Requirement | Implementation | Test or evidence and observed result | Status | Limitation |
|---|---|---|---|---|---|
| M3-02a | Connector contract, config, connectivity and health | ingestion/connectors.py, api.py | Parser/interface, API connector tests and browser health transition succeeded | PASS | Push connectivity means adapter validation |
| M3-02b | Simulated enterprise pull | ingestion/connectors.py, pipeline.py | Incremental connector test and cursor isolation regression succeeded | PASS | Completed simulation only |
| M3-02c | CSV ingestion | ingestion/connectors.py, normalize.py | Parser plus CSV export/re-ingest accepted two records | PASS | Malformed framing rejects whole upload |
| M3-02d | JSON ingestion | ingestion/connectors.py | Controlled JSON and 323-event simulation export persisted | PASS | Array format |
| M3-02e | Authenticated inbound webhook | ingestion/api.py, models.py | Existing request tests returned 202, unauthorized 401 and replay 409 | PASS | Development key and freshness |
| M3-02f | Retrieval pagination and incremental cursor | ingestion/connectors.py, api.py | Second simulated pull staged no records. Source cursor no longer derives from corrections | PASS | No general mutable-source cursor policy |
| M3-02g | Future ERPNext, CRM and REST extensibility | ingestion/connectors.py | Source protocol inspected and exercised by local adapter | PARTIAL | No live connector implementation or verification |
| M3-03 | Versioned canonical schema, provenance, PM4Py compatibility | ingestion/models.py, normalize.py | End-to-end report reconciled selected canonical events | PASS | Separate canonical table because ERP entries require run foreign keys |
| M3-04a | Configurable mapping and metadata | ingestion/normalize.py | Controlled mapping and browser upload used an alternate activity field | PASS | Top-level mapping |
| M3-04b | Dates, offsets, aliases, types and currencies | ingestion/normalize.py | Existing offset/schema tests and CSV round trip pass with USD metadata | PASS | ISO dates and recognized currency subset |
| M3-05a | Required fields, type, activity, organization, timestamps and version | ingestion/normalize.py, pipeline.py | Invalid inputs rejected or quarantined with codes | PASS | External IDs must be provided or mapped |
| M3-05b | Entity reference validation | ingestion/normalize.py, simulation/models.py | Simulation foreign key tests passed and external IDs retained | PARTIAL | No external entity resolver |
| M3-05c | Quarantine and corrected records | ingestion/pipeline.py, api.py | Two bad rows quarantined and simulated correction persisted | PASS | Cannot overwrite accepted events with changed content |
| M3-06 | Idempotency, hash conflict and distinct-source identity | ingestion/models.py, pipeline.py | Same source repeat inserts zero. Cross-source identical IDs survive. Concurrent PostgreSQL test runs in CI | PASS | Identity is per connector |
| M3-07a | Collect, parse, normalize, validate, persist and report | ingestion/api.py, pipeline.py | No-mock full pipeline reconciled all counts | PASS | Payload staged in database |
| M3-07b | Configurable batch, partial failure and checkpoints | ingestion/pipeline.py | Batch 37 integration and injected batch two failure persisted first commit | PASS | Automatic process-restart schedule absent |
| M3-07c | Retry, progress and interrupted recovery | ingestion/api.py, pipeline.py | Manual retry preserves counts and clears stale failure | PARTIAL | Fault injection and manual restart path, no real process kill |
| M3-08a | Tenant-scoped configuration/jobs and authentication | ingestion/api.py, models.py | Foreign job and upload return 404. Unauthorized webhook returns 401 | PASS | Single development organization per key |
| M3-08b | Size, parsing and resource limits | ingestion/api.py, connectors.py | 10 MiB excess returned 413 and malformed CSV rejected | PARTIAL | Correction body size, rate and total storage limits absent |
| M3-08c | Replay, secret configuration, sanitization and log redaction | ingestion/api.py, resources.py, main.py | Duplicate receipt rejected and driver failure returned generic response | PARTIAL | No per-connector signature or comprehensive DLP |
| M3-09a | Versioned config/connectivity, upload/webhook and job APIs | ingestion/api.py | HTTP and browser paths succeeded | PASS | Flexible result dictionaries |
| M3-09b | Events/stats/quarantine/retry/export and pagination/filtering | ingestion/api.py | Counts reconcile and CSV/JSON tested | PASS | Export limit 10,000 |
| M3-10 | Integration UI selection, mapping/config/health, file preview/upload, counts, errors and retry | frontend app/integrations.tsx | Chromium observed 13 accepts, one quarantine and actual job history | PARTIAL | Retry control and full state coverage were not browser tested |
| M3-11 | Regression, integration, lint/type/build, migrations and Compose | .github/workflows/ci.yml | Local regression and CI services verified | PASS | Local native container tests unavailable |
| M3-12 | Repeat and batch benchmark, throughput/time/memory/outcomes | ingestion/benchmark.py | 5,000-event workload reproduced twice per batch size | PASS | SQLite and tracemalloc scope |
| M3-13–15 | Docs/context, Git verification and reporting | docs, Git, CI | Five context files and audit evidence reviewed, existing release verified | PASS | Production prerequisites remain |

| ID | Requirement | Implementation | Test or evidence and observed result | Status | Limitation |
|---|---|---|---|---|---|
| M4-02 | Modular mining, PM4Py/Pandas/NumPy/NetworkX, existing services | mining/*.py | Local test and real persistence suite | PASS | No external analysis service |
| M4-03a | Tenant scope, case/activity/time fields and provenance | mining/preparation.py, schemas.py | Canonical SQLite and PostgreSQL pipeline and foreign protection | PASS | Activity and time use canonical fields |
| M4-03b | UTC/date/department/source/activity filtering and ordering | mining/preparation.py | Offset boundaries, ties, date and department fixtures | PASS | A tie break does not establish real event order |
| M4-03c | Incomplete/invalid cases and quality reporting | mining/preparation.py | Incomplete and invalid events flagged | PARTIAL | Terminal policy required, all-filtered run fails without a completed quality report |
| M4-03d | Simulated and external canonical inputs and PM4Py log | mining/preparation.py, library.py | Simulation export and controlled external-shaped browser uploads | PASS | No live third-party data |
| M4-04 | Custom DFG frequencies, probabilities, starts/ends, waits and rare edges | mining/discovery.py, api.py | All requested exact values and PM4Py comparisons passed | PASS | Probability conditional on observed outgoing edges |
| M4-05 | Variants, frequency, percentage, durations, completion, repeats, filtering and comparison | mining/discovery.py, api.py | Reference grouping and browser comparison/inspection succeeded | PASS | Completion only when terminals configured |
| M4-06 | IM noise, process tree, Petri net, markings, structured graph and PNML | mining/library.py | Round trip and parallel-order/choice/loop/optional fixture passed | PASS | Inferred structure and no causal interpretation |
| M4-07a | Token replay, fitness, precision and generalization | mining/library.py | Real replay fixture and benchmark. Case attribution fixed, strict fit added | PASS | Token fitness can ignore unknown labels |
| M4-07b | Alignments, missing/unexpected activities and ordering | mining/library.py | Exact fit and missing B/unexpected X asserted | PASS | Cooperative budgets and capped sampling |
| M4-07c | Held-out and cross-period reference comparisons | mining/engine.py, api.py | Zero overlap on default split. Saved-model request exercised | PARTIAL | Named cross-period distribution not independently benchmarked |
| M4-08 | Bottlenecks, elapsed percentile/case/variant/department metrics, rework | mining/discovery.py, performance.py | Hand-verifiable P90/P95 and durations passed. Delay groups reproduced | PASS | No lifecycle start/end execution metric |
| M4-09 | Frequent contiguous patterns, case support, length and ranking | mining/patterns.py | All requested supports passed and browser rendered results | PASS | Optional non-contiguous PrefixSpan is NOT IMPLEMENTED |
| M4-10 | Weighted activity/workflow scores, evidence, confidence and savings scenarios | mining/opportunities.py | Local bounds/evidence assertion and real benchmark findings | PASS | Heuristic, hypothetical and no execution |
| M4-11a | Runs, configuration, results, versioned models and opportunities | mining/models.py, engine.py | PostgreSQL committed report and valid PNML | PASS | Opportunity results stored in report JSON |
| M4-11b | Tenant-scoped start/status/history/graph/model, variants/cases, timing, conformance, patterns, rankings and exports | mining/api.py | HTTP and browser success plus true foreign case | PASS | Pagination varies by endpoint |
| M4-11c | Worker isolation, failure/reproducibility and resource limits | mining/engine.py, api.py | Empty-source failure and invalid config tested | PARTIAL | Interrupted job can strand admission, no hard budget |
| M4-12a | React Flow, activity graph, Petri/tree, labels, widths, waits, highlighting, pan/zoom and inspection | frontend app/mining.tsx | Chromium graph rendered, clicked node and captured screenshot | PARTIAL | Pan/zoom, every visual encoding and all network states were not independently asserted |
| M4-12b | History, filters, variants, bottlenecks, conformance, patterns, scores, case detail and export | frontend app/mining.tsx | Clicked case and comparison, loaded measured sections and downloaded both artifacts | PARTIAL | JSON panels and incomplete browser state coverage |
| M4-13 | Deterministic tests and release regression/service checks | tests and .github/workflows/ci.yml | Math fixtures, full pipeline and CI checks | PASS | Native ARM64 container verification NOT TESTABLE locally |
| M4-14 | 1k/10k/50k timing/memory, metrics, DFG agreement and delay evaluation | mining/benchmark.py | All three sizes reproduced, stage timings and distinct labelled delay groups recorded | PASS | Prefix sample, no representative real-world claim |
| M4-15–17 | Documentation and context, Git/CI/tag verification, report and scope restrictions | docs, Git, CI | Original tags verified and evidence committed | PASS | Milestone 5 authorization still required |
