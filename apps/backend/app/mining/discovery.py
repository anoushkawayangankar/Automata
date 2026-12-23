"""Custom DFG and ordered-sequence variants, independent of PM4Py discovery."""

from collections import Counter, defaultdict
from itertools import pairwise
from typing import Any

import numpy as np


def stats(values: list[float]) -> dict[str, float]:
    return (
        {
            "mean": float(np.mean(values)),
            "median": float(np.median(values)),
            "p90": float(np.percentile(values, 90)),
            "p95": float(np.percentile(values, 95)),
            "total": float(sum(values)),
        }
        if values
        else {key: 0.0 for key in ("mean", "median", "p90", "p95", "total")}
    )


def dfg(
    cases: dict[str, list[dict[str, Any]]],
    min_frequency: int = 1,
    min_probability: float = 0,
) -> dict[str, Any]:
    activities: Counter[str] = Counter()
    starts: Counter[str] = Counter()
    ends: Counter[str] = Counter()
    counts: Counter[tuple[str, str]] = Counter()
    waits: dict[tuple[str, str], list[float]] = defaultdict(list)
    for trace in cases.values():
        if not trace:
            continue
        starts[trace[0]["activity"]] += 1
        ends[trace[-1]["activity"]] += 1
        activities.update(r["activity"] for r in trace)
        for a, b in pairwise(trace):
            pair = a["activity"], b["activity"]
            counts[pair] += 1
            waits[pair].append((b["timestamp"] - a["timestamp"]).total_seconds())
    outgoing: Counter[str] = Counter()
    for (source, _), count in counts.items():
        outgoing[source] += count
    edges = [
        {
            "source": a,
            "target": b,
            "frequency": n,
            "probability": n / outgoing[a],
            "elapsed_seconds": stats(waits[(a, b)]),
        }
        for (a, b), n in sorted(counts.items())
        if n >= min_frequency and n / outgoing[a] >= min_probability
    ]
    return {
        "nodes": [
            {"id": a, "frequency": n, "start_cases": starts[a], "end_cases": ends[a]}
            for a, n in sorted(activities.items())
        ],
        "edges": edges,
        "start_activities": dict(starts),
        "end_activities": dict(ends),
        "unfiltered_transition_count": len(counts),
        "timing_semantics": "elapsed between recorded events, not execution time",
    }


def variants(
    cases: dict[str, list[dict[str, Any]]], terminals: list[str]
) -> list[dict[str, Any]]:
    groups: dict[tuple[str, ...], list[tuple[str, float, bool]]] = defaultdict(list)
    for key, trace in cases.items():
        sequence = tuple(r["activity"] for r in trace)
        if sequence:
            groups[sequence].append(
                (
                    key,
                    (trace[-1]["timestamp"] - trace[0]["timestamp"]).total_seconds(),
                    sequence[-1] in terminals,
                )
            )
    rows: list[dict[str, Any]] = []
    for sequence, group in groups.items():
        repeats = len(sequence) - len(set(sequence))
        rows.append(
            {
                "id": "v" + str(len(rows) + 1),
                "sequence": list(sequence),
                "frequency": len(group),
                "percentage": 100 * len(group) / max(1, len(cases)),
                "duration_seconds": stats([r[1] for r in group]),
                "completion_rate": sum(r[2] for r in group) / len(group)
                if terminals
                else None,
                "repeated_activities": repeats,
                "rework_rate": repeats / max(1, len(sequence)),
                "cases": [r[0] for r in group],
            }
        )
    return sorted(rows, key=lambda r: (-r["frequency"], r["sequence"]))
