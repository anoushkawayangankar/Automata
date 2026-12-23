"""PM4Py integration: inferred models and bounded held-out diagnostics."""

import tempfile
from pathlib import Path
from typing import Any

from app.mining.preparation import dataframe


def discover(
    cases: dict[str, list[dict[str, Any]]], noise: float
) -> tuple[Any, Any, Any, dict[str, Any], str]:
    import pm4py

    tree = pm4py.discover_process_tree_inductive(
        dataframe(cases), noise_threshold=noise
    )
    net, initial, final = pm4py.convert_to_petri_net(tree)
    places = sorted(net.places, key=lambda p: p.name)
    transitions = sorted(net.transitions, key=lambda t: t.name)

    def tree_json(node: Any) -> dict[str, Any]:
        return {
            "operator": str(node.operator) if node.operator else None,
            "label": node.label,
            "children": [tree_json(child) for child in node.children],
        }

    model = {
        "process_tree": tree_json(tree),
        "nodes": [
            {
                "id": p.name,
                "kind": "place",
                "label": p.name,
                "initial_tokens": initial[p],
                "final_tokens": final[p],
            }
            for p in places
        ]
        + [
            {
                "id": t.name,
                "kind": "transition",
                "label": t.label or "τ",
                "invisible": t.label is None,
            }
            for t in transitions
        ],
        "edges": [
            {"source": arc.source.name, "target": arc.target.name, "weight": arc.weight}
            for arc in sorted(net.arcs, key=lambda a: (a.source.name, a.target.name))
        ],
        "structure_semantics": "inferred block-structured process, not causality or direct observation",
    }
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "model.pnml"
        pm4py.write_pnml(net, initial, final, str(path))
        pnml = path.read_text()
    return net, initial, final, model, pnml


def load(pnml: str) -> tuple[Any, Any, Any]:
    import pm4py

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "model.pnml"
        path.write_text(pnml)
        net, initial, final = pm4py.read_pnml(str(path))
    return net, initial, final


def conformance(
    cases: dict[str, list[dict[str, Any]]],
    net: Any,
    initial: Any,
    final: Any,
    max_cases: int = 100,
    alignments: bool = False,
) -> dict[str, Any]:
    import pm4py

    ordered = sorted(cases, key=lambda key: (cases[key][0]["timestamp"], key))
    # Bound both case and trace size; do not silently truncate long traces.
    selected = {key: cases[key] for key in ordered if len(cases[key]) <= 200}
    selected = dict(list(selected.items())[:max_cases])
    if not selected:
        return {
            "status": "unavailable",
            "reason": "No eligible evaluation cases",
            "total_cases": len(cases),
        }
    from pm4py.objects.log.obj import Event, EventLog, Trace

    log = EventLog(
        [
            Trace(
                [
                    Event(
                        {
                            "concept:name": row["activity"],
                            "time:timestamp": row["timestamp"],
                        }
                    )
                    for row in trace
                ],
                attributes={"concept:name": key},
            )
            for key, trace in selected.items()
        ]
    )
    diagnostics = pm4py.conformance_diagnostics_token_based_replay(
        log, net, initial, final
    )
    labels = {t.label for t in net.transitions if t.label is not None}
    deviations = []
    for key, diagnostic in zip(selected, diagnostics, strict=True):
        unexpected = sorted({r["activity"] for r in selected[key]} - labels)
        if not diagnostic["trace_is_fit"] or unexpected:
            deviations.append(
                {
                    "case_id": key,
                    "fitness": float(diagnostic["trace_fitness"]),
                    "missing_tokens": int(diagnostic["missing_tokens"]),
                    "remaining_tokens": int(diagnostic["remaining_tokens"]),
                    "unexpected_activities": unexpected,
                    "interpretation": "Token deficits/remaining tokens can indicate missing activities or ordering deviations; exact missing activities require alignments",
                }
            )
    result: dict[str, Any] = {
        "status": "completed",
        "evaluated_cases": len(selected),
        "total_cases": len(cases),
        "omitted_cases": len(cases) - len(selected),
        "sampling": "earliest eligible cases, max 200 events per case; deterministic and bounded",
        "fitness": pm4py.fitness_token_based_replay(log, net, initial, final),
        "precision": float(
            pm4py.precision_token_based_replay(log, net, initial, final)
        ),
        "generalization": float(pm4py.generalization_tbr(log, net, initial, final)),
        "deviating_cases": deviations,
        "strict_fitting_cases": len(selected) - len(deviations),
        "strict_fitting_case_fraction": 1 - len(deviations) / len(selected),
        "alignments": {"status": "not_requested"},
    }
    if alignments:
        from pm4py.algo.conformance.alignments.petri_net import algorithm

        align = algorithm.apply_log(
            log,
            net,
            initial,
            final,
            parameters={
                "max_align_time": 15,
                "max_align_time_trace": 2,
                "show_progress_bar": False,
            },
        )
        rows: list[dict[str, Any]] = []
        for key, entry in zip(selected, align, strict=True):
            if entry is None:
                rows.append({"case_id": key, "status": "timeout"})
                continue
            rows.append(
                {
                    "case_id": key,
                    "status": "completed",
                    "fitness": entry.get("fitness"),
                    "cost": entry.get("cost"),
                    "moves": [list(pair) for pair in entry["alignment"]],
                    "missing_activities": [
                        right
                        for left, right in entry["alignment"]
                        if left == ">>" and right not in (None, ">>")
                    ],
                    "unexpected_activities": [
                        left
                        for left, right in entry["alignment"]
                        if right == ">>" and left not in (None, ">>")
                    ],
                }
            )
        result["alignments"] = {
            "status": "completed_or_resource_limited",
            "cases": rows,
        }
    return result
