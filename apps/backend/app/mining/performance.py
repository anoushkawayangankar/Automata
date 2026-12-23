from collections import defaultdict
from itertools import pairwise
from typing import Any

from app.mining.discovery import stats


def performance(
    cases: dict[str, list[dict[str, Any]]], graph: dict[str, Any]
) -> dict[str, Any]:
    durations = [
        {
            "case_id": key,
            "elapsed_seconds": (t[-1]["timestamp"] - t[0]["timestamp"]).total_seconds(),
        }
        for key, t in cases.items()
        if t
    ]
    departments: dict[str, list[float]] = defaultdict(list)
    for trace in cases.values():
        for a, b in pairwise(trace):
            departments[str(b.get("department_id") or "unknown")].append(
                (b["timestamp"] - a["timestamp"]).total_seconds()
            )
    total = sum(r["elapsed_seconds"] for r in durations)
    bottlenecks = sorted(
        [
            dict(
                edge,
                share_of_case_elapsed=edge["elapsed_seconds"]["total"] / total
                if total
                else 0,
            )
            for edge in graph["edges"]
        ],
        key=lambda e: (-e["elapsed_seconds"]["total"], e["source"], e["target"]),
    )
    return {
        "case_duration_seconds": stats([r["elapsed_seconds"] for r in durations]),
        "long_running_cases": sorted(durations, key=lambda r: -r["elapsed_seconds"])[
            :100
        ],
        "departments": [
            {"department_id": key, "incoming_elapsed_seconds": stats(values)}
            for key, values in sorted(departments.items())
        ],
        "bottlenecks": bottlenecks,
        "timing_semantics": "elapsed between recorded events; department attribution is to the receiving event, not responsibility or causality",
    }
