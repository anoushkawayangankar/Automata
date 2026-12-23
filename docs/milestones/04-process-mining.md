# Milestone 4: Process Mining and Process Intelligence Engine

Authorized 2026-12-23 after prerequisite verification. Milestone 3 CI 51104116208 passed at c71cdb4; remote v0.3.0 target 4c20e6c was checked. Baseline regression: 32 passed, three live skips. Milestone 5 is not authorized.

## Implementation
Custom DFG, variants, contiguous patterns, elapsed bottlenecks and activity/workflow scoring; PM4Py Inductive Miner, process trees, Petri nets/markings, PNML, token replay/precision/generalization and optional bounded alignments; canonical event preparation with source/tenant/case namespaces, quality/partial-case reports and filters; immutable model versions; scoped background APIs; interactive React Flow dashboard. See the engine, algorithm, conformance and scoring documents for boundaries and formulas.

## Actual local verification
41 backend tests passed, four live-service tests skipped; strict mypy and Ruff lint/format passed. Frontend lint/TypeScript/optimized production build passed. A JSX syntax error introduced by variant-comparison editing was corrected and the full frontend checks rerun before acceptance. No prior functionality was removed. Infrastructure/migration acceptance requires CI (local Docker absent). Upstream Starlette/httpx deprecation remains nonfatal. PM4Py dependency license is documented.

## Measured benchmark
macOS ARM64, Python 3.12.14, PM4Py 2.7.23.18. Warm libraries; timings include Python allocation tracing. Earliest seed-42 event prefixes, not randomly sampled populations:

| Events | Cases | Partial cases | Activities | Transitions | Variants | Total seconds | Peak Python bytes |
|---|---|---|---|---|---|---|---|
| 1,000 | 178 | 169 | 18 | 19 | 26 | 0.230 | 1,766,272 |
| 10,000 | 1,296 | 199 | 23 | 31 | 46 | 1.365 | 13,807,227 |
| 50,000 | 6,266 | 166 | 23 | 31 | 43 | 6.178 | 66,618,257 |

Custom DFG transition counts match PM4Py at every size. At 50,000 events, held-out token fitness is 1.0 and precision 0.7841945289, generalization proxy 0.5960023131; evaluated 50 of 1,254 held-out cases, omitting 1,204 explicitly. At 1,000 events, 36 held-out cases yield fitness 0.9041095890 / precision 0.9292929293; at 10,000, 50 of 260 yield 0.9939393939 / 0.6581027668. No cases overlap discovery/evaluation. High fitness does not imply business correctness or population-wide conformance.

At 50,000 events, leading total-elapsed bottlenecks are Purchase order sent → Goods received (mean 197950.88 seconds), Purchase request reviewed → Purchase request approved (57851.22 seconds), and Purchase order created → Purchase order sent (45871.12 seconds). Evaluation-only label joins find supplier-delay goods-receipt intervals averaging 2,265,081.08 seconds vs unlabelled 172,800; approval-delay intervals 868,023.53 vs unlabelled 49,060.06. Splits include partial/multiple deliveries; this is evidence of injected delay visibility, not detector precision/recall or causality. The main procurement succession matches the documented simulation process; extra choices/loops are observed rather than forced into that reference.

Leading activity opportunities on the 50,000-event sample: Goods received score 73.38 (3,078 affected cases), Sales order fulfilled 67.53 (2,945), Inventory issued 67.49 (2,959). All have low heuristic confidence because the selected log includes partial cases. Scores and savings are transparent screening/scenario values, not trained predictions, labor savings or safety approvals. Workflow candidates are also scored but need not outrank these activities.

Machine-readable per-stage timings, diagnostics, delay groups and top findings: benchmarks/milestone-04-process-mining.json. Reproduce with app.mining.benchmark. Complete final CI/release evidence is appended only after observed verification.

## Final implementation CI and release procedure
[CI 51304336032](https://github.com/anoushkawayangankar/Automata/actions/runs/51304336032) passed all three jobs on 4a46435d0e22e849d7c43ce11790d29d8548f7fb: 45 backend tests, Ruff/format/mypy, frontend lint/types/build, PostgreSQL model/PNML persistence, existing regressions, Alembic upgrade/downgrade/re-upgrade and Compose readiness. Earlier failed frontend CI is superseded by passing correction/final runs. The final documentation/evidence commit is verified before creating annotated release v0.4.0; remote main/tag hashes and clean status are checked at publication. Resolve exact final context commit/tag targets through Git rather than embedding a self-referential hash here.

Final timezone regression coverage: SQL bounds normalize to UTC before binding; API tests verify +05:30 filters select 16 of 18 events within a max_events=16 cap and report both partial boundary cases.

## Independent Milestones 3 and 4 audit
Audit status is **VERIFIED WITH LIMITATIONS** for both development milestones. See [requirements traceability](../verification/requirements-traceability.md), [pipeline and browser verification](../verification/end-to-end-verification.md) and [security and licensing findings](../verification/security-audit.md). Milestone 5 awaits explicit approval and agreed scope.

The audited patch tag v0.4.1 resolves to `748397165212b38fa36cd4d738cb8362c43ba307`. Patch CI passed 54 backend tests without failures or skips, including the full PostgreSQL enterprise event pipeline, and all quality, migration and Compose checks. [Patch CI](https://github.com/anoushkawayangankar/Automata/actions/runs/51310245097) · [Milestone 4.5 preparation](../context/NEXT_STEPS.md)
