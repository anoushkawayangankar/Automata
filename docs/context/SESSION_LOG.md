# Session log

Chronological, concise, append-only development memory. Entries before context creation are reconstructed from commits, milestone documents, benchmark evidence and CI, not assumed conversation memory. All current entries are dated 2026-12-20; order follows Git ancestry rather than invented session timestamps.

## 2026-12-20 · Milestone 1 foundation
- Work: modular repository, FastAPI health/readiness/configuration/resources, Next.js shell, Compose/migrations/CI, license and development rules.
- Commits: 58c45ef (foundation); 8223697 (passing CI evidence). Release v0.1.0 targets 58c45ef.
- Problems/solutions recorded in milestone documentation: network sandbox made GitHub authentication appear invalid; authentication worked with network access. Default Python 3.9 replaced by explicitly selecting installed 3.12. Local Docker absent; live checks moved to CI. Next.js compiler IPC required sandbox escalation. Existing Git author details retained; email ownership could not be independently checked with token scopes.
- Verification: local 10 tests passed/one integration skipped; lint/types/build passed. [CI 50635121899](https://github.com/anoushkawayangankar/Automata/actions/runs/50635121899) passed live services, migrations and Compose. Historical M1 statement that M2 had not started was true at that point and is superseded by the next entry.

## 2026-12-20 · Milestone 2 enterprise simulation
- Work: 17 enterprise models plus labels, deterministic generator, alternate workflows/events, independent validation, scoped APIs, development authorization and real simulation dashboard. No process mining or trained models.
- Commits: 876a69a (domain/generator/API/tests); d97d5e7 (dashboard/config/CI); b5446be (methodology and benchmark); 7871592 (entity/transition validation and formatting); 25db6b2 (Bearer enforcement and evidence). Release v0.2.0 targets full commit 25db6b2da87eea995b11d2b94c4afa6d00ebb64a.
- Problems/solutions: SQLite floating-point line-total comparisons failed; compare at currency precision while retaining Decimal/NUMERIC. Corruption tests cover inventory/totals/entity references. Bearer scheme enforced, comparison uses encoded bytes and organization names use full IDs. Worker errors retain generic API-visible messages and log run IDs/error types. Local Docker still unavailable; CI provides infrastructure evidence.
- Verification: local 20 passed/two live skips. [Final CI 50637412858](https://github.com/anoushkawayangankar/Automata/actions/runs/50637412858) on release commit: 22 passed/one upstream warning, backend lint/format/mypy, frontend lint/types/build, migration round trip, default PostgreSQL persistence and Compose smoke all passed. Default benchmark: 5,000 POs, 4,999 invoices, 80,992 events, 414 labels; validation covered 123,289 records without errors. Timing/details remain in benchmarks/milestone-02-default.json.

## 2026-12-20 · Persistent context and development memory
- Work: inspected tracked repository files, domain/API/frontend source, tests, schema migrations, configuration/CI, existing docs and Git history. Created five context documents; extended AGENTS.md with mandatory session routines; linked memory from README/architecture and clarified roadmap/milestone status. No application code or new milestone implementation.
- Evidence handling: retained stable application commit/tag; reconciled stale M1 tenancy and M2 release wording; recorded API version metadata mismatch. Existing roadmap has six stages; fourteen-part expansion is explicitly proposed, not historical approved scope.
- Checks: documentation links and required sections, all 14 planning rows, Git references, whitespace and secret-pattern review are checked before commit. Runtime tests/builds are not rerun for this documentation-only change; application results above are explicitly historical. Release CI and remote refs are rechecked this session.
- Publication: this entry belongs to the commit titled `docs: establish persistent project context and development memory`; locate its hash with `git log --all --grep='^docs: establish persistent project context and development memory$'`. Push verification is performed after commit; do not infer later remote/CI state from this entry alone.
- Remaining work: await explicit Milestone 3 approval and agree scope/acceptance criteria. Production access, durable workers, real integrations and ML remain unimplemented.

## 2026-12-22 · Milestone 3 ingestion
- Restored context/source/schema/history; prior CI 50638437664 successful; original 20 tests passed/two live skips. User scope supersedes proposed Process Intelligence: ingestion only, no process mining.
- Added four adapters, canonical schema 1.0, normalization, quarantine, database-backed idempotent batches/checkpoints, manual recovery, scoped APIs and Integrations UI.
- Local suite 32 passed/three live skips; lint/format/mypy and frontend lint/types/build passed. Benchmark initially exposed non-JSON datetime values in staged simulation records; fixed adapter/benchmark serialization before measuring. PostgreSQL concurrency/migration/Compose verification runs in CI.
- Baseline commits: dbb341f (ingestion backend), 45f4486 (dashboard). Final evidence/release refs are verified after completing CI. No secrets stored; Milestone 4 not begun.

Initial ingestion [CI run 51102611365](https://github.com/anoushkawayangankar/Automata/actions/runs/51102611365) passed backend (including PostgreSQL concurrent idempotency), frontend and Compose jobs, with migration round trips. Additional incremental-source/timezone tests and structured quarantine error codes are included in the final verification commit.

Final application CI [51103299533](https://github.com/anoushkawayangankar/Automata/actions/runs/51103299533) passed 35 backend tests plus backend/frontend quality, migration round trip and Compose. Application commit 4c20e6c895705dd4d38eb6c10ef98aeabab7059c was verified remotely; annotated v0.3.0 was published and its peeled target matched that commit. Follow-up context-evidence commit changes documentation only; identify its hash in Git history.

## 2026-12-23 · Milestone 4 process intelligence
- Restored all context/source/schema/history and verified M3 remote tag + successful CI 51104116208; 32 regression tests passed/three live skips before implementation. User explicitly superseded previous proposed M4 scope.
- Implemented custom DFG, variants, patterns, elapsed bottlenecks and transparent activity/workflow scores; integrated PM4Py Inductive Miner, process trees/nets/PNML, held-out token metrics and optional bounded alignments. Added analysis/model-version tables and scoped background APIs, React Flow dashboard, exports, case/variant comparisons and quality reports.
- Local suite now 41 passed/four live skips, lint/format/mypy and frontend lint/types/build passed. A JSX syntax error introduced in comparison controls was pushed before a pending lint result returned, then fixed in 3ee3c96 and reverified; do not treat the earlier frontend commit as a passing release. Core engine commit 64478e3, dashboard 28e1e5f.
- Seed-42 1k/10k/50k benchmark completed; exact custom/PM4Py DFG agreement, held-out metric/sample disclosures and separate label-based delay evaluation recorded in benchmark JSON and M4 milestone. Source quality/partial cases are retained, not silently discarded.
- Final CI/release evidence is appended only after observed verification. No ML training, autonomous execution or M5 work. PM4Py license and worker/evaluation limits are documented.

Final implementation CI [51304336032](https://github.com/anoushkawayangankar/Automata/actions/runs/51304336032) passed all jobs at 4a46435: 45 backend tests including the new PostgreSQL analysis/PNML test; frontend quality/build, migration round trip and Compose smoke checks passed. Initial JSX failure is resolved. Release identifier v0.4.0 is published only after final context-commit verification; resolve containing commit and remote tag via Git. No M5 work.

Final review normalized SQL date-filter bounds to UTC before binding, including SQLite test semantics. An API regression verifies equivalent +05:30 filters, selection limits after filtering, and two explicitly partial boundary cases. This preserves PostgreSQL semantics and fixes test-backend offset handling.

## Independent Milestones 3 and 4 audit
Audit status is **VERIFIED WITH LIMITATIONS** for both development milestones. See [requirements traceability](../verification/requirements-traceability.md), [pipeline and browser verification](../verification/end-to-end-verification.md) and [security and licensing findings](../verification/security-audit.md). Milestone 5 awaits explicit approval and agreed scope.

Baseline fa441bf matched remote main and v0.4.0. v0.3.0 matched 4c20e6c. Both release CI runs succeeded. Audit reproduced and corrected export, cursor, logging and conformance defects in 30f3fae and follow-up work. Independent bench files are under benchmarks/audit. Browser screenshots and test procedure are linked above.

## 2026-12-23 · Context restoration and Milestone 4.5 planning

- Reviewed AGENTS.md, all context and verification reports, architecture, roadmap and recent history. Local working tree was clean. GitHub confirmed main and v0.4.1 both resolved to 748397165212b38fa36cd4d738cb8362c43ba307. Push-triggered CI runs 51310245097 and 51310691165 succeeded on that commit.
- Reconciled the current baseline with the patch release and reconfirmed that Milestones 3 and 4 are verified with limitations. The 54 passing tests are historical release CI evidence. No suites or benchmarks were rerun for context restoration.
- Recorded proposed Milestone 4.5 acceptance criteria. No architectural decisions were adopted and no milestone implementation started.
