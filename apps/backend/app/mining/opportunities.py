from collections import Counter
from typing import Any

from app.mining.schemas import AnalysisConfig


def score(
    cases: dict[str, list[dict[str, Any]]],
    graph: dict[str, Any],
    variants: list[dict[str, Any]],
    config: AnalysisConfig,
    quality: dict[str, Any],
) -> list[dict[str, Any]]:
    counts = Counter(r["activity"] for t in cases.values() for r in t)
    waits = {
        activity: sum(
            e["elapsed_seconds"]["total"]
            for e in graph["edges"]
            if e["target"] == activity
        )
        for activity in counts
    }
    result = []
    for activity, frequency in counts.items():
        affected = [
            t for t in cases.values() if any(r["activity"] == activity for r in t)
        ]
        repeated = sum(
            max(0, sum(r["activity"] == activity for r in t) - 1) for t in affected
        )
        exceptions = sum(
            r.get("status") in ("flagged", "rejected", "failed", "cancelled")
            for t in affected
            for r in t
            if r["activity"] == activity
        )
        paths = {tuple(r["activity"] for r in t) for t in affected}
        standardization = max(
            (v["frequency"] for v in variants if activity in v["sequence"]), default=0
        ) / max(1, len(affected))
        features = {
            "frequency": frequency / max(counts.values()),
            "repetition": repeated / max(1, frequency),
            "standardization": standardization,
            "waiting": waits[activity] / max(1, max(waits.values())),
            "exceptions": 1 - exceptions / max(1, frequency),
            "rework": 1 - repeated / max(1, frequency),
        }
        value = (
            100
            * sum(config.weights[k] * v for k, v in features.items())
            / sum(config.weights.values())
        )
        result.append(
            {
                "candidate_type": "activity",
                "activity": activity,
                "score": value,
                "affected_cases": len(affected),
                "features": features,
                "evidence": {
                    "frequency": frequency,
                    "repeated_occurrences": repeated,
                    "exceptions": exceptions,
                    "distinct_variants": len(paths),
                    "incoming_elapsed_seconds": waits[activity],
                },
                "hypothetical_savings_seconds": waits[activity]
                * config.hypothetical_wait_reduction,
                "scenario_assumption": f"Hypothetical {config.hypothetical_wait_reduction:.0%} reduction of recorded incoming elapsed time; not measured labor savings",
                "confidence": "low"
                if quality["invalid_events"]
                or quality["partial_cases"]
                or len(affected) < 10
                else "moderate",
                "explanation": "Weighted normalized recurrence, standardization, elapsed time and exception/rework complements; heuristic only, not authorization for autonomous execution",
            }
        )
    return sorted(result, key=lambda r: (-r["score"], r["activity"]))


def workflow_scores(
    cases: dict[str, list[dict[str, Any]]],
    paths: list[dict[str, Any]],
    config: AnalysisConfig,
    quality: dict[str, Any],
) -> list[dict[str, Any]]:
    maximum_frequency = max((v["frequency"] for v in paths), default=1)
    maximum_duration = (
        max((v["duration_seconds"]["mean"] for v in paths), default=1) or 1
    )
    result = []
    for variant in paths:
        frequency = variant["frequency"]
        # Recurring workflow candidates need at least two observed cases.
        if frequency < 2:
            continue
        traces = [cases[key] for key in variant["cases"]]
        total_events = sum(map(len, traces))
        exceptions = sum(
            r.get("status") in ("flagged", "failed", "rejected", "cancelled")
            for trace in traces
            for r in trace
        )
        rework = variant["rework_rate"]
        features = {
            "frequency": frequency / maximum_frequency,
            "repetition": rework,
            "standardization": frequency / max(1, len(cases)),
            "waiting": variant["duration_seconds"]["mean"] / maximum_duration,
            "exceptions": 1 - exceptions / max(1, total_events),
            "rework": 1 - rework,
        }
        value = (
            100
            * sum(config.weights[k] * v for k, v in features.items())
            / sum(config.weights.values())
        )
        result.append(
            {
                "candidate_type": "recurring_workflow",
                "activity": "Workflow " + variant["id"],
                "variant_id": variant["id"],
                "sequence": variant["sequence"],
                "score": value,
                "affected_cases": frequency,
                "features": features,
                "evidence": {
                    "frequency": frequency,
                    "case_elapsed_seconds": variant["duration_seconds"],
                    "repeated_activities": variant["repeated_activities"],
                    "exceptions": exceptions,
                },
                "hypothetical_savings_seconds": variant["duration_seconds"]["total"]
                * config.hypothetical_wait_reduction,
                "scenario_assumption": "Hypothetical reduction of observed whole-case elapsed time, not measured labor savings; overlapping candidates must not be summed",
                "confidence": "low"
                if frequency < 10
                or quality["partial_cases"]
                or quality["invalid_events"]
                else "moderate",
                "explanation": "Weighted observed variant recurrence, case share, elapsed duration and exception/rework complements; no execution or autonomy approval",
            }
        )
    return result
