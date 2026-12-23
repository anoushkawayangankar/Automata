# Next steps

## Milestone 4.5 · ML Readiness and Reliability

Preparation only. Start from audited v0.4.1, preserve Milestones 3 and 4, and obtain approval of the scope and acceptance criteria before implementation. [Current verified baseline](CURRENT_STATE.md)

| Proposed work | Candidate acceptance evidence |
|---|---|
| Job durability and recovery | Kill and restart a worker after a committed ingestion batch and during an active analysis on PostgreSQL. Verify checkpoints, idempotent recovery, bounded retries, consistent terminal states and release of admission slots. |
| Resource and operational bounds | Set explicit job deadlines, concurrency and payload/retention limits. Exercise overload and dependency failures and verify existing data and tenant isolation survive. |
| Reproducible, leakage-aware datasets | Specify a versioned canonical snapshot and provenance contract. Rebuild the same dataset and verify a stable manifest, chronological whole-case splits with zero overlap, prediction-time feature availability and separation of labels from features. |
| Evaluation coverage | Record case/sampling coverage and omissions. Evaluate a separate time window against the frozen reference and report results by cohort and partial-case policy. |
| Release and deployment evidence | Extend Chromium checks for job recovery, loading and error paths. Keep real-service CI green and document the boundary between development access and production exposure. |

Before implementation, agree the first dataset and evaluation target, recovery semantics, resource limits and deployment boundary. Production-facing work requires an explicit tenant identity, webhook trust and licensing decision. See the [security audit](../verification/security-audit.md) and [requirements matrix](../verification/requirements-traceability.md).

Milestone 5 remains gated on separate approval and agreed acceptance criteria. Model training, autonomous agents and recommendation execution are outside this preparation.
