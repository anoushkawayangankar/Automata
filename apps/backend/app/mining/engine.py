import time
from typing import Any
from uuid import uuid4

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.mining.discovery import dfg, variants
from app.mining.library import conformance, discover
from app.mining.models import Analysis, ModelVersion
from app.mining.opportunities import score, workflow_scores
from app.mining.patterns import contiguous
from app.mining.performance import performance
from app.mining.preparation import dataframe, prepare, retrieve
from app.mining.schemas import AnalysisConfig


def analyze(
    records: list[dict[str, Any]],
    config: AnalysisConfig,
    reference: tuple[dict[str, Any], str] | None = None,
) -> tuple[dict[str, Any], dict[str, Any], str]:
    started = time.perf_counter()
    timings = {}
    cases, quality = prepare(records, config)
    timings["preparation_seconds"] = time.perf_counter() - started
    if len(cases) < 2:
        raise ValueError("At least two cases required for held-out evaluation")
    if len({r["activity"] for trace in cases.values() for r in trace}) > 100:
        raise ValueError("Limit source to at most 100 activities")
    at = time.perf_counter()
    full = dfg(cases)
    graph = dfg(cases, config.min_frequency, config.min_probability)
    timings["dfg_seconds"] = time.perf_counter() - at
    at = time.perf_counter()
    paths = variants(cases, config.terminal_activities)
    timings["variants_seconds"] = time.perf_counter() - at
    ordered = sorted(cases, key=lambda key: (cases[key][0]["timestamp"], key))
    split = max(1, min(len(cases) - 1, int(len(cases) * (1 - config.holdout_fraction))))
    training = {key: cases[key] for key in ordered[:split]}
    heldout = {key: cases[key] for key in ordered[split:]}
    # Bound discovery workload without splitting any case; retain complete quality disclosure.
    if any(len(trace) > 1000 for trace in training.values()):
        raise ValueError("Discovery trace limit is 1000 events")
    at = time.perf_counter()
    if reference is None:
        net, initial, final, model, pnml = discover(training, config.noise_threshold)
        model["training_case_ids"] = list(training)
    else:
        from app.mining.library import load

        model, pnml = reference
        net, initial, final = load(pnml)
        heldout = cases
    timings["inductive_miner_seconds"] = time.perf_counter() - at
    at = time.perf_counter()
    evaluation = conformance(
        heldout, net, initial, final, config.max_conformance_cases, config.alignments
    )
    timings["conformance_seconds"] = time.perf_counter() - at
    evaluation["evaluation_scope"] = (
        "held-out cases by first observed timestamp"
        if reference is None
        else "explicit saved-model comparison"
    )
    evaluation["overlapping_training_cases"] = len(
        set(heldout) & set(model.get("training_case_ids", []))
    )
    import pm4py
    from pm4py.algo.discovery.dfg import algorithm as library_dfg

    library_reference = library_dfg.apply(pm4py.convert_to_event_log(dataframe(cases)))
    custom = {(e["source"], e["target"]): e["frequency"] for e in full["edges"]}
    import networkx as nx

    directed = nx.DiGraph()
    directed.add_nodes_from(node["id"] for node in full["nodes"])
    directed.add_edges_from((edge["source"], edge["target"]) for edge in full["edges"])
    full["weak_components"] = nx.number_weakly_connected_components(directed)
    graph["weak_components"] = full["weak_components"]
    perf = performance(cases, full)
    result = {
        "quality": quality,
        "graph": graph,
        "variants": paths,
        "performance": perf,
        "patterns": contiguous(cases, config.min_support, config.max_pattern_length),
        "opportunities": sorted(
            score(cases, full, paths, config, quality)
            + workflow_scores(cases, paths, config, quality),
            key=lambda item: (-item["score"], item["activity"]),
        ),
        "conformance": evaluation,
        "dfg_matches_pm4py": custom == dict(library_reference),
        "training_cases": len(training),
        "heldout_cases": len(heldout),
        "case_events": {
            key: [dict(r, timestamp=r["timestamp"].isoformat()) for r in trace]
            for key, trace in cases.items()
        },
        "timings": timings,
        "runtime_versions": {"pm4py": pm4py.__version__},
        "total_seconds": time.perf_counter() - started,
    }
    return result, model, pnml


def execute(engine: Engine, identity: str, organization: str) -> None:
    try:
        with Session(engine) as session:
            run = session.scalar(
                select(Analysis).where(
                    Analysis.id == identity, Analysis.organization_id == organization
                )
            )
            if run is None:
                return
            config = AnalysisConfig.model_validate(run.configuration)
            run.status = "running"
            run.progress = 5
            session.commit()
            records = retrieve(session, organization, config)
            reference = None
            if config.reference_model_id:
                saved = session.scalar(
                    select(ModelVersion).where(
                        ModelVersion.id == config.reference_model_id,
                        ModelVersion.organization_id == organization,
                    )
                )
                if saved is None:
                    raise ValueError("Reference model not found")
                reference = (saved.representation, saved.pnml)
        result, model, pnml = analyze(records, config, reference)
        with Session(engine) as session:
            run = session.get(Analysis, identity)
            assert run is not None
            session.add(
                ModelVersion(
                    id=str(uuid4()),
                    organization_id=organization,
                    analysis_id=identity,
                    representation=model,
                    pnml=pnml,
                )
            )
            run.results = result
            run.status = "completed"
            run.progress = 100
            session.commit()
    except Exception as exc:  # noqa: BLE001 - isolate failed worker, no tenant data logged
        with Session(engine) as session:
            run = session.get(Analysis, identity)
            if run is not None:
                run.status = "failed"
                run.error = (
                    "Analysis failed ("
                    + type(exc).__name__
                    + "); check configuration and resource limits"
                )
                session.commit()
