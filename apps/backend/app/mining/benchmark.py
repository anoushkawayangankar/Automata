"""Observed simulation events are inputs; anomaly labels are evaluation-only."""

import json
import platform
import time
import tracemalloc
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np

from app.mining.engine import analyze
from app.mining.schemas import AnalysisConfig
from app.simulation.generator import generate
from app.simulation.schemas import SimulationConfig


def main() -> None:
    import pm4py

    data = generate(SimulationConfig(), "benchmark-org", "benchmark-mining-seed-42")
    source = data["business_events"]
    case_sizes = Counter(row["case_id"] for row in source)
    report: dict[str, Any] = {
        "environment": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "pm4py": pm4py.__version__,
            "memory": "tracemalloc peak Python allocations, not RSS",
        },
        "dataset": "default seed-42 simulation; earliest timestamp-sorted prefixes; boundary cases retained and flagged; labels excluded from input",
        "runs": [],
    }
    output = Path("../../benchmarks/milestone-04-process-mining.json")
    for size in (1000, 10000, 50000):
        records: list[dict[str, Any]] = [
            {
                key: row.get(key)
                for key in (
                    "id",
                    "organization_id",
                    "case_id",
                    "activity",
                    "timestamp",
                    "department_id",
                    "status",
                )
            }
            | {
                "connector_id": "seed42-simulation",
                "external_event_id": row["id"],
                "original_case_count": case_sizes[row["case_id"]],
            }
            for row in source[:size]
        ]
        tracemalloc.start()
        started = time.perf_counter()
        result, _model, _ = analyze(
            records,
            AnalysisConfig(
                max_events=size,
                terminal_activities=["Case closed", "Sales order fulfilled"],
                max_conformance_cases=50,
            ),
        )
        elapsed = time.perf_counter() - started
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        # Evaluate known injected supplier/approval delays only after analysis. No labels enter algorithms.
        labels = {r["case_id"]: r["anomaly_type"] for r in data["anomaly_labels"]}
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in records:
            grouped[row["case_id"]].append(row)
        observations: dict[str, list[float]] = defaultdict(list)
        for key, trace in grouped.items():
            for a, b in pairwise(trace):
                if b["activity"] in ("Goods received", "Purchase request approved"):
                    observations[
                        f"{labels.get(key, 'unlabelled')}/{b['activity']}"
                    ].append((b["timestamp"] - a["timestamp"]).total_seconds())
        entry = {
            "events": size,
            "cases": result["quality"]["selected_cases"],
            "partial_cases": len(result["quality"]["partial_cases"]),
            "activities": len(result["graph"]["nodes"]),
            "transitions": len(result["graph"]["edges"]),
            "variants": len(result["variants"]),
            "timings": result["timings"],
            "total_seconds": round(elapsed, 3),
            "peak_python_bytes": peak,
            "dfg_matches_pm4py": result["dfg_matches_pm4py"],
            "conformance": result["conformance"],
            "top_bottlenecks": result["performance"]["bottlenecks"][:5],
            "top_opportunities": result["opportunities"][:5],
            "evaluation_only_delay_groups": {
                key: {
                    "observations": len(values),
                    "mean_elapsed_seconds": float(np.mean(values)),
                }
                for key, values in observations.items()
                if key.startswith(
                    (
                        "supplier_delivery_delay/",
                        "excessive_approval_delay/",
                        "unlabelled/",
                    )
                )
            },
        }
        report["runs"].append(entry)
        assert entry["dfg_matches_pm4py"]
        output.write_text(json.dumps(report, indent=2))
        print(
            json.dumps(
                {
                    key: entry[key]
                    for key in (
                        "events",
                        "cases",
                        "activities",
                        "transitions",
                        "variants",
                        "total_seconds",
                        "peak_python_bytes",
                        "dfg_matches_pm4py",
                    )
                }
            )
        )


if __name__ == "__main__":
    main()
