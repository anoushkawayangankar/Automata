# Interpretable automation opportunities

This is a configurable heuristic, not a trained recommendation model, safety classifier or execution system. No automation is executed.

## Activity features
All features lie in [0,1]:
- frequency: activity occurrences divided by the maximum activity count.
- repetition: repeated occurrences beyond the first per affected case, divided by occurrences.
- standardization: largest matching-variant case count divided by affected cases.
- waiting: summed incoming elapsed intervals divided by the maximum such activity total.
- exceptions: one minus the observed flagged/rejected/failed/cancelled fraction for that activity.
- rework: one minus the repetition fraction.

The repetition and rework complement intentionally express different policy preferences (potential repetitive work vs predictability). Equal weights can cancel their contributions; users should inspect/configure weights rather than treating the default as optimized.

## Recurring workflow features
Only variants observed in at least two cases become workflow candidates. Frequency divides variant count by the maximum variant count, standardization is its share of selected cases, repetition/rework use repeated-name fraction/complement, waiting normalizes mean whole-case duration by the longest variant mean, and exceptions is the complement of exception-status event share. This measures recurrence and observed behaviour; it does not establish that every step can be automated.

## Formula and interpretation
score = 100 × Σk wk fk / Σk wk. All six named weights are required, each in [0,10], with positive total. Persist the configuration, normalized features, affected-case count, observed counts/durations and explanation. Activities and workflows have distinct evidence/normalization scopes, so mixed ranking is only a screening aid, not a calibrated cross-type business-value comparison. Process variability is exposed through variant counts/shares; no hidden learned weighting is applied.

Hypothetical savings = observed accumulated incoming elapsed time (activity) or case elapsed time (workflow) × configured assumed reduction fraction (default 0.25). These are scenarios, not measured labor savings, achievable promises or causal effects. Candidates overlap: never sum their scenarios into a company savings total. Event logs lack paired lifecycle start/completion timestamps, so actual execution/effort duration is not calculated.

Confidence is a rule-based indicator, not a statistical probability: low for fewer than ten affected cases or any invalid/partial selected cases, otherwise moderate. Quality and incomplete/unknown completion reports remain part of interpretation; no high-confidence autonomous-execution classification is produced. Separate anomaly labels never enter scoring. Status values are observed outcomes, so a later ML task must still check prediction-time availability.
