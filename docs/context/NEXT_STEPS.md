# Next steps

Milestone 4 Process Mining and Process Intelligence Engine is authorized after successful Milestone 3 verification; implementation and all required CI checks are complete (45 backend tests, all jobs green in CI 51304336032). Release identifier is v0.4.0; verify its remote ref and current HEAD before future work. Do not repeat foundation, simulation, ingestion or completed mining work.

Before Milestone 5: obtain explicit approval and agree actual scope/acceptance criteria rather than inferring it from the proposed fourteen-stage map. No ML training, autonomous agents or recommendation execution is authorized. Plan production identity/tenant membership, durable analysis scheduling/recovery, retention/quotas, deployment-wide resource budgets, representative conformance evaluation and real-source contracts as appropriate to that approved scope. Native ARM64 containers and browser end-to-end interaction remain unverified; local ARM64 numerical benchmarks are not container execution evidence.

Recheck remote HEAD/tags/CI and source before changes. Preserve tenant/run/connector constraints, canonical provenance, label separation, default held-out evaluation and honest scenario semantics. See docs/milestones/04-process-mining.md and benchmarks/milestone-04-process-mining.json for evidence. Existing upstream Starlette/httpx and GitHub action-runtime warnings are nonfatal. The in-process mining worker is not a durable scheduler and may strand an active run after a crash.

## Independent Milestones 3 and 4 audit
Audit status is **VERIFIED WITH LIMITATIONS** for both development milestones. See [requirements traceability](../verification/requirements-traceability.md), [pipeline and browser verification](../verification/end-to-end-verification.md) and [security and licensing findings](../verification/security-audit.md). Milestone 5 awaits explicit approval and agreed scope.

Before any production-facing work, agree tenant identity, retention, webhook trust, hard resource bounds and analysis crash recovery. Browser verification now covers the main Chromium path. Full state and cross-browser coverage remain open.
