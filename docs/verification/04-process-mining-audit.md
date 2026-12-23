# Milestone 4 process mining audit

**VERIFIED WITH LIMITATIONS**. Local HEAD at audit start, remote main and peeled v0.4.0 all matched `fa441bf302eb6bdeae208fa00412f4ebcab2329e`. GitHub reported success for the exact commit. [Release CI](https://github.com/anoushkawayangankar/Automata/actions/runs/51305525826)

## Independent mathematical checks

The four requested unsorted traces produced exactly A→B 3, A→D 1, B→C 3, B→B 1 and D→C 1. Starts were A 4 and ends C 4. Three variants had frequencies 2, 1 and 1. Probabilities matched 0.75, 0.25, 0.75, 0.25 and 1.0 respectively. Case support matched AB 0.75, BC 0.75, BB 0.25 and ABC 0.50. PM4Py agreed with the custom transition counts. Using 10, 20, 30 and 40 second within-case spacing respectively, A→B had mean 23⅓, median 20, P90 36, P95 38 and total 70 seconds. Median whole-case duration was 50 seconds. Empty custom DFG and singleton end counts behaved as expected. Existing fixtures cover timestamp ties, incomplete cases, parallel-order examples, optional steps, branching, repeats and offset date filters.

The DFG uses consecutive events per ordered case, counts repetitions, and computes probability conditional on a recorded outgoing transition. Sorting is bounded by O(E log E). Counting is O(E), edge sorting O(T log T), and exact interval samples require O(E) auxiliary space. Contiguous patterns count once per case and tuple copying is O(E K²) worst case with K ≤ 8. Synthetic tie ordering establishes reproducibility, not physical execution order. Filtered intermediate events may make separated observed events adjacent. Elapsed intervals are not step execution or labor time. See the [algorithm guide](../process-discovery-algorithms.md).

## Conformance defect and correction

The reference net used A→B→C. In chronological order, case z omitted B before an exact-fit case a. The old implementation attached z’s token deficit to a because PM4Py’s DataFrame conversion reordered cases before diagnostics. Alignment ordering happened to differ from token replay. The fix uses one explicitly ordered PM4Py EventLog across replay, aggregate measures and alignment, validates output cardinality, and tests that case z receives the deficit and missing B while a fits. An extra X in an otherwise fitting trace can leave the upstream token fitness at 1.0. The API now reports a separate strict fitting count and fraction that also require no unknown activities. The controlled fixture yields one strictly fitting case of three. PM4Py still supplies raw fitness, precision, generalization and alignment metrics. See `test_conformance_case_attribution_and_strict_fit`.

The benchmark uses at most 50 eligible held-out cases. API limits are 200 cases and 200 events per evaluated case. Case selection is deterministic, and the API reports omissions. Optional alignments use cooperative 15-second total and 2-second per-trace limits. Production isolation and enforced process termination remain absent.

## Benchmark reproduction

Warm PM4Py 2.7.23.18 on macOS ARM64, Python 3.12.14. Same earliest seed-42 timestamp prefixes, no labels supplied to analysis. Partial traces retained. Timing includes tracemalloc. See [release reproduction](../../benchmarks/audit/mining-baseline.json) and [post-fix reproduction](../../benchmarks/audit/mining-fixed.json).

| Events | Cases | Activities / transitions / variants | Release reproduction seconds | Original seconds | Peak Python bytes |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 178 | 18 / 19 / 26 | 0.223 | 0.230 | 1,765,195 |
| 10,000 | 1,296 | 23 / 31 / 46 | 1.731 | 1.365 | 13,805,405 |
| 50,000 | 6,266 | 23 / 31 / 43 | 7.897 | 6.178 | 66,618,118 |

All transition counts matched PM4Py. Memory closely reproduced. Runtime varied on a workstation running concurrent checks, without an isolated causal measurement. Per-stage preparation, DFG, variant, induction and conformance timings are in both JSON files. The 50,000-event sample retains 166 partial cases and the dominant elapsed bottleneck is order sent → goods received. Label-based delay comparisons are evaluation-only. Opportunity rankings are heuristic with hypothetical savings. No claims about causal or production performance follow from these fixtures.

## Reliability and UI

An analysis job can stay pending or running after a process kill and block another job in that organization. This high operational limitation remains open. API failures are covered by invalid-configuration and empty-source tests. PostgreSQL persistence and PNML re-import use the real database in CI. Browser verification includes graph rendering, click inspection, variant comparison and downloads. The [pipeline report](end-to-end-verification.md) lists UI interactions and limitations.

| Events | Preparation s | DFG s | Variants s | Inductive Miner s | Conformance s | Post-fix total s | Fitness / precision | Strictly fitting / evaluated |
|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1,000 | 0.010 | 0.020 | 0.009 | 0.066 | 0.028 | 0.218 | 0.9041 / 0.9293 | 22 / 36 |
| 10,000 | 0.089 | 0.145 | 0.037 | 0.306 | 0.180 | 1.769 | 0.9939 / 0.6581 | 47 / 50 |
| 50,000 | 0.506 | 0.766 | 0.144 | 0.268 | 0.205 | 6.473 | 1.0000 / 0.7842 | 50 / 50 |
