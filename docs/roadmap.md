# Roadmap

1. Foundation: modular repository, API readiness, application shell, reproducible infrastructure and quality gates. Completed and verified in GitHub Actions, including live services, migrations, and Compose smoke checks.
2. Enterprise Simulation Engine: tenant-aware fictional internal ERP, deterministic records/events, separate anomaly labels, protected development APIs and functional dashboard.
3. Enterprise Data Ingestion Engine: authorized source connectors, normalization, validation, deduplication, quarantine and canonical event storage. Process mining is explicitly deferred.
4. Process Mining and Process Intelligence Engine: authorized 2026-12-23 after Milestone 3 verification; observed discovery, variants, conformance, bottlenecks and interpretable opportunity screening.
5. Agents and ML: governed training, evaluations, versioned models and supervised tools.
6. Enterprise hardening: audit retention, reliability, performance, deployment and operational readiness.

Milestones 1–4 are authorized. Milestone 4 supersedes its earlier proposed scope; no Milestone 5 implementation is authorized. Later milestone scope and acceptance criteria require user approval.

## Planning granularity
The six stages above are the established historical roadmap. [PROJECT_CONTEXT.md](context/PROJECT_CONTEXT.md#fourteen-milestone-planning-map) expands them into a proposed fourteen-milestone planning map at the user’s request. Milestones 1–4 have approved implementations; the expansion does not authorize later work or imply that fourteen milestones were previously agreed. Persistent context maintenance is not a new product milestone.

## Independent Milestones 3 and 4 audit
Audit status is **VERIFIED WITH LIMITATIONS** for both development milestones. See [requirements traceability](verification/requirements-traceability.md), [pipeline and browser verification](verification/end-to-end-verification.md) and [security and licensing findings](verification/security-audit.md). Milestone 5 awaits explicit approval and agreed scope.
