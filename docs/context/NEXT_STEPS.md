# Next steps

Milestone 3 is the authorized Enterprise Data Ingestion Engine, superseding its earlier proposed Process Intelligence scope. Do not repeat completed foundation/simulation work. Do not implement process mining or Milestone 4 without explicit approval.

Finish and verify Milestone 3 CI, benchmark evidence, remote main and v0.3.0 tag. PostgreSQL concurrency, migrations and Compose must pass; local checks alone are insufficient. See docs/milestones/03-data-ingestion.md.

Before Milestone 4: agree its actual scope and acceptance criteria, revisit proposed fourteen-step plan, decide production identity/tenant membership requirements, durable scheduling/crash recovery, retention/quotas and real-source contracts. Process mining remains future work. Native ARM64 container execution remains unverified. Existing development key is not enterprise RBAC; no signed webhook or real ERP connectivity is claimed.
