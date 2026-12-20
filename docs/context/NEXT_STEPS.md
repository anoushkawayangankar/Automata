# Next steps

## Resume point
Milestone 2 is complete and released as v0.2.0. Persistent context maintenance is documentation work, not Milestone 3. Do not regenerate completed foundations or simulation features. Start each session using AGENTS.md and CURRENT_STATE.md, then verify working tree, recent commits and remote/CI state.

## Pending tasks and unresolved issues
1. Obtain explicit user approval and detailed acceptance criteria before implementing Milestone 3 (Process Intelligence, as named in the existing roadmap).
2. Review/approve or revise the proposed fourteen-milestone expansion in PROJECT_CONTEXT.md; it is not an approved delivery contract.
3. Decide event ingestion scope: consume stored events/exports, supported formats, PM4Py dependency/version, case identity (organization/run/case), timezone normalization, validation/error behaviour and dataset limits.
4. Agree process outputs and tests: discovered process representation, variants, durations/bottlenecks, deterministic reference cases and meaningful metrics. Do not fabricate process insights from placeholders.
5. Choose continued development-key-only access or production identity work before any enterprise/public deployment. Do not conflate synthetic employees with authenticated users.
6. Plan remediation when authorized: non-durable worker/recovery and cross-process limits, stored-data quotas/retention, missing production access controls, API/package version mismatch and upstream deprecation warnings. These are recorded limitations, not permission for unsolicited refactoring.
7. Native ARM64 container execution still needs an actual test environment; Docker/service availability must be rechecked rather than assuming a previous host limitation persists.

## Dependencies and prerequisites
- Preserve tenant/run composite constraints, stable activity/export schema and label separation. Source-of-truth inputs are app/simulation and verified generated events.
- Retain historical/current evidence distinction. Committed benchmark is one measured run, not a performance guarantee or replacement for evaluating new algorithms.
- Reproducible installation: uv sync --frozen --python 3.12 in apps/backend; npm ci in apps/frontend; configure backend environment without committing secrets. Root .env is not auto-loaded when running from apps/backend.
- For live validation, PostgreSQL/Redis plus migration head 0002; CI currently provisions PostgreSQL 17/Redis 7 and Compose. Existing CI is named Foundation quality even though it validates both completed milestones.
- No new PM4Py, model or worker dependency should be claimed as installed until implemented and locked in an approved milestone.

## Proposed Milestone 3 acceptance checklist (requires approval)
- Explicitly scoped ingestion and tenant/run/case isolation with malformed/timezone input tests.
- Actual process discovery outputs and clearly explained measured summaries from generated events; no model training or autonomous execution unless separately authorized.
- Backend endpoints and UI use real computed data, preserve existing simulation/readiness functionality and keep labels outside input features.
- Meaningful process correctness and regression tests; backend lint/format/mypy; frontend lint/types/build; live migration/Compose CI checks appropriate to changes.
- README, architecture, milestone evidence and all applicable context files updated with actual outcomes/limitations.
- Relevant conventional commits pushed without history rewriting; remote HEAD verified; release tag only after successful required verification.

No Milestone 3 work has begun. No new release tag is requested for the context-only commit.
