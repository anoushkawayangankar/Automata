# Milestone 3 ingestion audit

**VERIFIED WITH LIMITATIONS** for the development deployment. Release v0.3.0 peels to `4c20e6c895705dd4d38eb6c10ef98aeabab7059c`. GitHub reported success for the exact commit. The working baseline was the later v0.4.0 release. [Release CI](https://github.com/anoushkawayangankar/Automata/actions/runs/51103299533)

The [traceability matrix](requirements-traceability.md) classifies each feature and identifies implementation and test evidence. The [pipeline report](end-to-end-verification.md) covers HTTP, storage and browser verification.

## Reproduced defects and disposition

| Finding | Reproduction and root cause | Correction and evidence |
|---|---|---|
| CSV round trip lost records | A canonical JSON event with nested metadata exported to CSV, then re-uploaded, was rejected. CSV wrote Python dictionary text. Stored UTC dates from SQLite lacked an offset in both event exporters. | Encode metadata as JSON, restore UTC on known UTC storage values, and normalize blank optional CSV IDs to null. Two rows accepted across a second connector, then two duplicates on repeat. See `test_csv_roundtrip_reconciliation_and_limits`. |
| Simulation export could fail re-ingestion | In the local full pipeline all 323 JSON records were quarantined because the simulation exporter returned naïve timestamps from SQLite. | Serialize explicit UTC from naïve SQLite storage. The same controlled pipeline now inserts 323 and detects 323 repeat duplicates. See `test_full_pipeline`. PostgreSQL timezone-aware timestamps retain their original offset semantics. |
| A correction could corrupt or fail cursor handling | The worker read the final staged record’s `id` whenever the connector was simulated. An ordinary correction with a canonical external ID and no ERP `id` reached that branch. | Migration 0005 adds a nullable job source cursor populated only by pull retrieval. Completion locks and refreshes the connector before taking the maximum cursor. Corrections complete without advancing it. Legacy staged jobs have a null cursor and a later pull can re-read their records safely. See `test_simulated_corrections_do_not_move_pull_cursor`. |
| Driver exceptions reached server tracebacks | A stale test database produced an SQLAlchemy error. The HTTP handler sanitized the response but Starlette re-raised the error to the ASGI logger. | Handle SQLAlchemy errors in request middleware and hide SQLAlchemy bound parameters. The controlled driver-failure regression verifies the response remains generic. Background or infrastructure logs and free-text inputs still need deployment-level controls. |
| Buffer bound allocated before size check | Review showed a received chunk was appended before the 10 MiB limit was checked. | Check projected size before appending. The oversized body regression returns HTTP 413. The ASGI server can still receive the chunk before the application rejects it. |

## Reliability and data integrity

A controlled JSON job staged five records and reconciled two accepts, one duplicate and two quarantines. The CSV re-import into a different source retained those two distinct events even with the same external IDs. Repeating the CSV import accepted zero. Tenant totals were four events, two quarantines and three jobs. Existing regressions cover different content under the same ID, invalid types and timestamps, credential checks, replay and concurrent PostgreSQL writes. SQLite exercises transactional behavior. PostgreSQL supplies row-lock and concurrent uniqueness evidence in CI.

The injected interruption occurred before committing batch two. Batch one persisted exactly one event at checkpoint one. Retrying completed batch two with two total accepted and checkpoint two. This exercises transaction failure and manual retry. Process-kill recovery and automatic scheduling remain outside the claim.

## Benchmark reproduction

File-backed SQLite, macOS 26.5.2 ARM64, Python 3.12.14. Same 5,000-event seed-42 prefix, two batch sizes and one repeat per size. Timing excludes generation and staging and includes allocation tracing. See [raw measurements](../../benchmarks/audit/ingestion.json).

| Batch | First pass seconds | Records/s | Repeat seconds | Repeat records/s | First pass peak Python bytes |
|---:|---:|---:|---:|---:|---:|
| 100 | 26.390 | 189.47 | 23.287 | 214.71 | 11,018,514 |
| 500 | 17.895 | 279.40 | 14.006 | 356.98 | 10,925,177 |

Each first pass accepted 5,000 with zero rejects. Each repeat accepted zero and identified all 5,000 duplicates. Original first passes took 19.661 and 16.651 seconds. The audit ran on a shared workstation alongside other checks. No profiling isolated the slowdown. Memory tracks Python allocations, and this measures neither PostgreSQL throughput nor production capacity. Audit ingestion uses the original 5,000-event workload. The three requested scales are reproduced for mining.

The interrupted job also retained its old failure message after a successful retry. Completion now clears the stale error. The retry regression checks both committed counts and empty error state.
