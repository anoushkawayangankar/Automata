# Conformance analysis

## Reference and evaluation scopes
Default discovery uses the earliest 80% of cases (configurable held-out fraction 0.1–0.5); evaluate only remaining whole cases. Model artifacts retain training case identifiers. An explicit comparison can load a saved model and analyze another connector/date-filtered selection. The response reports overlapping training cases instead of pretending an overlapping selection is independent. POST /analyses/{id}/conformance creates a new analysis bound to that model; reference_model_id in discovery provides the same capability. This supports historical/reference, held-out and separate-period comparisons, subject to available data and filters. Same-source same-case overlap across time windows remains visible; zero overlap is not proof of distributional independence.

## Token replay
PM4Py token replay attempts to execute traces through the net using visible and hidden transitions. It reports inserted/missing tokens m, consumed c, remaining r and produced p. Fitness combines token deficit and surplus, conventionally 0.5(1−m/c)+0.5(1−r/p), with library handling of denominators and aggregate variants. Results include log fitness, mean trace fitness and percentage of fitting traces. Deviating cases show missing/remaining tokens and unexpected labels. Token deficits can indicate missing activities or ordering deviations, but do not uniquely identify an omitted activity; the API explicitly states that limitation.

Token-based escaping-edge precision estimates how much enabled model behaviour was unobserved in the evaluated log. PM4Py TBR generalization is a visitation-based proxy, not predictive accuracy. Values depend on the chosen reference, sample, incomplete cases and library implementation. Fitness 1 does not mean precision 1 or business correctness.

## Alignments
Optional alignments compare log moves and model moves with synchronous matches. A log-only move suggests an unexpected event; a visible model-only move suggests a missing event. Paired mismatches may reflect ordering deviations rather than independently missing/unexpected work. Responses preserve alignment moves/cost and explicitly list visible missing/unexpected activities; silent transitions are not counted as missing business activity. Alignment computations have max_align_time=15 seconds and max_align_time_trace=2 seconds; timeout cases remain reported. PM4Py's timeout mechanisms are cooperative algorithm budgets, not an operating-system hard kill.

## Limits and selection
At most 200 evaluation cases (default 100; benchmark 50), each no more than 200 events, are processed. Selection is deterministic earliest-eligible-case sampling, not a random representative sample. Every omitted case is counted; long traces are skipped whole rather than truncated. No eligible cases yields an unavailable result. Default evaluation is never exclusively the discovery set. Results include evaluation scope, case counts and overlap. No confidence interval, causal conclusion or production conformance guarantee is claimed.

[PM4Py conformance documentation](https://processintelligence.solutions/pm4py/examples/conformance-checking/) is the upstream reference. Deterministic tests cover exact fitting traces, unexpected activities/order deviations, PNML round trips, held-out split and bounded alignments.
