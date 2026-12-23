from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from sqlalchemy.orm import Session
from test_simulation import HEADERS, ORG, api, engine  # noqa: F401

from app.mining.discovery import dfg, stats, variants
from app.mining.engine import analyze, execute
from app.mining.library import conformance, discover, load
from app.mining.models import Analysis
from app.mining.opportunities import score
from app.mining.patterns import contiguous
from app.mining.performance import performance
from app.mining.preparation import prepare
from app.mining.schemas import AnalysisConfig


def records(paths=None):
    paths = paths or [["A", "B", "C"], ["A", "B", "C"], ["A", "A", "C"], ["B", "C"]]
    return [
        dict(  # noqa: C408
            id=f"{case}-{i}",
            external_event_id=f"{case}-{i}",
            organization_id=ORG,
            connector_id="source",
            case_id=str(case),
            activity=activity,
            timestamp=datetime(2025, 1, 1, tzinfo=UTC)
            + timedelta(days=case, seconds=10 * i),
            entity_type="order",
            entity_id=f"order-{case}",
            status="completed",
            department_id="finance",
        )
        for case, path in enumerate(paths)
        for i, activity in enumerate(path)
    ]


def test_custom_dfg_exact_frequency_probability_loops_and_starts():
    cases, quality = prepare(list(reversed(records())), AnalysisConfig())
    graph = dfg(cases)
    edges = {(e["source"], e["target"]): e for e in graph["edges"]}
    assert {(a, b): e["frequency"] for (a, b), e in edges.items()} == {
        ("A", "B"): 2,
        ("B", "C"): 3,
        ("A", "A"): 1,
        ("A", "C"): 1,
    }
    assert edges[("A", "B")]["probability"] == 0.5
    assert edges[("A", "A")]["elapsed_seconds"]["mean"] == 10
    assert graph["start_activities"] == {"A": 3, "B": 1}
    assert graph["end_activities"] == {"C": 4}
    assert quality["completion_unknown_cases"] == 4
    assert len(dfg(cases, min_frequency=2)["edges"]) == 2


def test_variants_patterns_percentiles_rework_and_performance():
    cases, _ = prepare(records(), AnalysisConfig())
    paths = variants(cases, ["C"])
    assert paths[0]["sequence"] == ["A", "B", "C"] and paths[0]["frequency"] == 2
    assert paths[0]["percentage"] == 50 and paths[0]["completion_rate"] == 1
    loop = next(v for v in paths if v["sequence"] == ["A", "A", "C"])
    assert loop["repeated_activities"] == 1
    patterns = contiguous(cases, 0.5, 3)
    assert next(p for p in patterns if p["sequence"] == ["B", "C"])["support"] == 0.75
    assert stats([0, 10, 20, 30])["p90"] == 27
    perf = performance(cases, dfg(cases))
    assert perf["case_duration_seconds"]["median"] == 20
    assert perf["bottlenecks"][0]["source"] == "B"
    assert perf["bottlenecks"][0]["elapsed_seconds"]["total"] == 30


def test_quality_filters_incomplete_invalid_and_ties():
    rows = records()
    rows[1]["timestamp"] = rows[0]["timestamp"]
    rows.append(dict(rows[0], id="invalid", timestamp="bad"))
    config = AnalysisConfig(
        terminal_activities=["Z"],
        department_id="finance",
        start=datetime(2025, 1, 2, tzinfo=UTC),
    )
    _cases, quality = prepare(rows, config)
    assert quality["filtered_events"] == 3 and len(quality["invalid_events"]) == 1
    assert (
        len(quality["incomplete_cases"]) == 3 and quality["fully_filtered_cases"] == 1
    )
    _, ties = prepare(rows, AnalysisConfig())
    assert ties["timestamp_ties"] == 1
    first = next(iter(prepare(list(reversed(rows[:-1])), AnalysisConfig())[0].values()))
    assert first[0]["id"] == "0-0"


def test_induction_pnml_roundtrip_heldout_and_alignments():
    rows = records([["A", "B", "C"]] * 6)
    result, model, pnml = analyze(rows, AnalysisConfig(alignments=True))
    assert result["dfg_matches_pm4py"]
    assert result["conformance"]["overlapping_training_cases"] == 0
    assert result["conformance"]["fitness"]["log_fitness"] == 1
    assert result["conformance"]["precision"] == 1
    assert model["nodes"] and "<pnml" in pnml
    net, initial, final = load(pnml)
    deviating, _ = prepare(records([["A", "X", "C"], ["C", "A"]]), AnalysisConfig())
    checked = conformance(deviating, net, initial, final, alignments=True)
    assert checked["deviating_cases"]
    assert checked["alignments"]["cases"]
    assert checked["fitness"]["log_fitness"] < 1


def test_opportunities_are_measured_bounded_and_hypothetical():
    config = AnalysisConfig()
    cases, quality = prepare(records(), config)
    opportunities = score(cases, dfg(cases), variants(cases, []), config, quality)
    assert all(0 <= o["score"] <= 100 for o in opportunities)
    row = next(o for o in opportunities if o["activity"] == "A")
    assert row["affected_cases"] == 3 and row["evidence"]["frequency"] == 4
    assert "Hypothetical" in row["scenario_assumption"]
    assert (
        row["hypothetical_savings_seconds"]
        == row["evidence"]["incoming_elapsed_seconds"] * 0.25
    )


def test_schema_and_failure(engine):  # noqa: F811
    from app.simulation.models import Organization

    for value in [
        {"noise_threshold": 1},
        {"weights": {"frequency": 1}},
        {"start": "2025-01-01T00:00:00"},
        {"max_pattern_length": 100},
    ]:
        with pytest.raises(ValueError):
            AnalysisConfig.model_validate(value)
    with Session(engine) as session:
        session.add(Organization(id=ORG, name="Fictional mining"))
        session.flush()
        session.add(
            Analysis(
                id="failure",
                organization_id=ORG,
                configuration=AnalysisConfig().model_dump(mode="json"),
            )
        )
        session.commit()
    execute(engine, "failure", ORG)
    with Session(engine) as session:
        assert session.get(Analysis, "failure").status == "failed"


def test_process_api_tenant_scope_exports_and_variants(api):  # noqa: F811
    import json

    from app.ingestion.api import worker as ingestion_worker
    from app.mining.api import worker as mining_worker

    rows = records([["A", "B", "C"]] * 6)
    for row in rows:
        row["timestamp"] = row["timestamp"].isoformat()
    with (
        patch.object(
            ingestion_worker, "submit", side_effect=lambda fn, *args: fn(*args)
        ),
        patch.object(mining_worker, "submit", side_effect=lambda fn, *args: fn(*args)),
    ):
        connector = api.post(
            "/api/v1/ingestion/connectors",
            headers=HEADERS,
            json={"name": "mining-fixture", "kind": "json"},
        ).json()["data"]["id"]
        assert (
            api.post(
                f"/api/v1/ingestion/connectors/{connector}/upload",
                headers=HEADERS,
                content=json.dumps(rows),
            ).status_code
            == 202
        )
        assert api.post("/api/v1/mining/analyses", json={}).status_code == 401
        assert (
            api.post(
                "/api/v1/mining/analyses", headers=HEADERS, json={"noise_threshold": 9}
            ).status_code
            == 422
        )
        response = api.post("/api/v1/mining/analyses", headers=HEADERS, json={})
        assert response.status_code == 202
        identity = response.json()["data"]["id"]
        path = f"/api/v1/mining/analyses/{identity}"
        status = api.get(path, headers=HEADERS).json()["data"]
        assert status["status"] == "completed", status
        assert api.get(path + "/graph", headers=HEADERS).json()["data"]["edges"]
        assert not api.get(path + "/graph?min_frequency=9999", headers=HEADERS).json()[
            "data"
        ]["edges"]
        variant = api.get(path + "/variants", headers=HEADERS).json()["data"]["items"][
            0
        ]
        assert api.get(
            path + f"/variants/{variant['id']}/cases", headers=HEADERS
        ).json()["items"]
        assert api.get(path + "/export?format=pnml", headers=HEADERS).status_code == 200
        assert api.get(path + "/export?format=json", headers=HEADERS).status_code == 200
        assert (
            api.get("/api/v1/mining/analyses/foreign", headers=HEADERS).status_code
            == 404
        )
        assert (
            api.post(path + "/conformance", headers=HEADERS, json={}).status_code == 202
        )
        filtered = api.post(
            "/api/v1/mining/analyses",
            headers=HEADERS,
            json={
                "start": "2025-01-01T05:30:05+05:30",
                "end": "2025-01-06T05:30:20+05:30",
                "max_events": 16,
            },
        )
        assert filtered.status_code == 202
        filtered_status = api.get(
            "/api/v1/mining/analyses/" + filtered.json()["data"]["id"], headers=HEADERS
        ).json()["data"]
        assert filtered_status["status"] == "completed", filtered_status
        quality = filtered_status["summary"]["quality"]
        assert quality["selected_events"] == 16
        assert quality["filtered_events"] == 2
        assert len(quality["partial_cases"]) == 2


def test_multiple_ends_choices_optional_parallel_and_loops():
    paths = [
        ["Start", "A", "B", "End"],
        ["Start", "B", "A", "End"],
        ["Start", "End"],
        ["Start", "A", "A", "End"],
    ]
    cases, _ = prepare(records(paths), AnalysisConfig())
    net, initial, final, model, pnml = discover(cases, 0)
    result = conformance(cases, net, initial, final)
    assert result["fitness"]["log_fitness"] == 1
    assert model["process_tree"] and pnml
    branch, _ = prepare(records([["A", "B"], ["A", "C"], ["A", "A"]]), AnalysisConfig())
    assert dfg(branch)["end_activities"] == {"B": 1, "C": 1, "A": 1}


def test_real_foreign_tenant_is_hidden(api, engine):  # noqa: F811
    from app.simulation.models import Organization

    with Session(engine) as session:
        session.add(
            Organization(id="foreign-mining-org", name="Fictional foreign mining")
        )
        session.flush()
        session.add(
            Analysis(
                id="foreign-analysis",
                organization_id="foreign-mining-org",
                configuration={},
                status="completed",
                results={"secret": "not accessible"},
            )
        )
        session.commit()
    assert (
        api.get("/api/v1/mining/analyses/foreign-analysis", headers=HEADERS).status_code
        == 404
    )
    history = api.get("/api/v1/mining/analyses", headers=HEADERS).json()
    assert not any(row["id"] == "foreign-analysis" for row in history["items"])


@pytest.mark.integration
@pytest.mark.skipif(
    __import__("os").getenv("RUN_INTEGRATION") != "1", reason="Live PostgreSQL required"
)
def test_postgresql_analysis_and_model_roundtrip():
    from sqlalchemy import delete

    from app.config import Settings
    from app.ingestion.models import Connector, Event
    from app.mining.models import ModelVersion
    from app.resources import Resources
    from app.simulation.models import Organization

    resources = Resources(Settings())
    org = "mining-postgres-integration"
    try:
        with Session(resources.engine) as session:
            session.add(
                Organization(id=org, name="Fictional mining PostgreSQL integration")
            )
            session.flush()
            session.add(
                Connector(
                    id="mining-pg-source",
                    organization_id=org,
                    name="mining fixture",
                    kind="json",
                    configuration={},
                )
            )
            session.flush()
            for row in records([["A", "B", "C"]] * 6):
                values = dict(
                    row,
                    organization_id=org,
                    connector_id="mining-pg-source",
                    content_hash="0" * 64,
                    source_system="fixture",
                    schema_version="1.0",
                    ingested_at=datetime.now(UTC),
                    event_metadata={},
                    actor_id=None,
                )
                session.add(Event(**values))
            session.flush()
            session.add(
                Analysis(
                    id="mining-pg-analysis",
                    organization_id=org,
                    configuration=AnalysisConfig(
                        connector_id="mining-pg-source"
                    ).model_dump(mode="json"),
                )
            )
            session.commit()
        execute(resources.engine, "mining-pg-analysis", org)
        with Session(resources.engine) as session:
            run = session.get(Analysis, "mining-pg-analysis")
            assert run.status == "completed", run.error
            assert run.results["dfg_matches_pm4py"]
            assert run.results["conformance"]["fitness"]["log_fitness"] == 1
            from sqlalchemy import select

            saved = session.scalar(
                select(ModelVersion).where(ModelVersion.analysis_id == run.id)
            )
            assert "<pnml" in saved.pnml
            assert load(saved.pnml)
    finally:
        with Session(resources.engine) as session:
            for model in (ModelVersion, Analysis, Event, Connector, Organization):
                column = model.id if model is Organization else model.organization_id
                session.execute(delete(model).where(column == org))
            session.commit()
        resources.close()
