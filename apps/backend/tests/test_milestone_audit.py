"""Independent verification fixtures for milestones 3 and 4."""

import csv
import io
from datetime import UTC, datetime, timedelta

from test_ingestion import record
from test_simulation import HEADERS, api, engine  # noqa: F401

from app.mining.discovery import dfg, variants
from app.mining.engine import analyze
from app.mining.library import conformance, discover
from app.mining.patterns import contiguous
from app.mining.performance import performance
from app.mining.preparation import prepare
from app.mining.schemas import AnalysisConfig


def trace(sequence, day=1, seconds=10):
    return [
        {
            "activity": activity,
            "timestamp": datetime(2025, 1, day, tzinfo=UTC)
            + timedelta(seconds=i * seconds),
        }
        for i, activity in enumerate(sequence)
    ]


def test_requested_reference_traces():
    raw = [
        dict(
            event,
            id=f"{case}-{index}",
            case_id=str(case),
            organization_id="audit",
            connector_id="fixture",
        )
        for case, sequence in enumerate(["ABC", "ABC", "ADC", "ABBC"], 1)
        for index, event in enumerate(trace(sequence, case, case * 10))
    ]
    config = AnalysisConfig(terminal_activities=["C"])
    cases, _ = prepare(list(reversed(raw)), config)
    graph = dfg(cases)
    edges = {(row["source"], row["target"]): row for row in graph["edges"]}
    assert {key: row["frequency"] for key, row in edges.items()} == {
        ("A", "B"): 3,
        ("A", "D"): 1,
        ("B", "C"): 3,
        ("B", "B"): 1,
        ("D", "C"): 1,
    }
    assert {key: row["probability"] for key, row in edges.items()} == {
        ("A", "B"): 0.75,
        ("A", "D"): 0.25,
        ("B", "C"): 0.75,
        ("B", "B"): 0.25,
        ("D", "C"): 1.0,
    }
    assert graph["start_activities"] == {"A": 4}
    assert graph["end_activities"] == {"C": 4}
    assert {
        tuple(row["sequence"]): row["frequency"] for row in variants(cases, ["C"])
    } == {
        tuple("ABC"): 2,
        tuple("ADC"): 1,
        tuple("ABBC"): 1,
    }
    support = {
        tuple(row["sequence"]): row["support"] for row in contiguous(cases, 0.25, 3)
    }
    assert {key: support[tuple(key)] for key in ("AB", "BC", "BB", "ABC")} == {
        "AB": 0.75,
        "BC": 0.75,
        "BB": 0.25,
        "ABC": 0.5,
    }
    assert edges["A", "B"]["elapsed_seconds"] == {
        "mean": 70 / 3,
        "median": 20,
        "p90": 36,
        "p95": 38,
        "total": 70,
    }
    assert performance(cases, graph)["case_duration_seconds"]["median"] == 50
    assert analyze(raw, config)[0]["dfg_matches_pm4py"]
    assert dfg({})["edges"] == []
    assert dfg({"one": trace("A")})["end_activities"] == {"A": 1}


def test_conformance_case_attribution_and_strict_fit():
    net, initial, final, _, _ = discover({"train": trace("ABC")}, 0)
    results = conformance(
        {
            "z-missing": trace("AC", 1),
            "a-fitting": trace("ABC", 2),
            "m-unknown": trace("AXBC", 3),
        },
        net,
        initial,
        final,
        alignments=True,
    )
    deviations = {row["case_id"]: row for row in results["deviating_cases"]}
    assert set(deviations) == {"z-missing", "m-unknown"}
    assert deviations["z-missing"]["missing_tokens"] > 0
    assert deviations["m-unknown"]["unexpected_activities"] == ["X"]
    assert results["strict_fitting_cases"] == 1
    aligned = {row["case_id"]: row for row in results["alignments"]["cases"]}
    assert aligned["z-missing"]["missing_activities"] == ["B"]
    assert aligned["a-fitting"]["fitness"] == 1


def test_csv_roundtrip_reconciliation_and_limits(api):  # noqa: F811
    # Execute real batch transactions synchronously to isolate this fixture's shared SQLite connection.
    from unittest.mock import patch

    from app.ingestion.api import worker

    base = "/api/v1/ingestion"
    with patch.object(worker, "submit", side_effect=lambda fn, *args: fn(*args)):
        source = api.post(
            base + "/connectors",
            headers=HEADERS,
            json={"name": "audit-json", "kind": "json"},
        ).json()["data"]["id"]
        payload = [
            record("second"),
            record(),
            record(),
            record("bad") | {"timestamp": "bad"},
            {},
        ]
        payload[0]["metadata"] = {"currency": "usd", "quantity": 3}
        upload = api.post(
            f"{base}/connectors/{source}/upload", headers=HEADERS, json=payload
        )
        job = api.get(
            f"{base}/jobs/{upload.json()['data']['id']}", headers=HEADERS
        ).json()["data"]
        assert (job["accepted"], job["rejected"], job["duplicates"]) == (2, 2, 1)
        exported = api.get(base + "/events/export?format=csv", headers=HEADERS).text
        assert len(list(csv.DictReader(io.StringIO(exported)))) == 2
        dest = api.post(
            base + "/connectors",
            headers=HEADERS,
            json={"name": "audit-csv", "kind": "csv"},
        ).json()["data"]["id"]
        path = f"{base}/connectors/{dest}/upload"
        for accepted, duplicates in [(2, 0), (0, 2)]:
            attempt = api.post(path, headers=HEADERS, content=exported)
            job = api.get(
                f"{base}/jobs/{attempt.json()['data']['id']}", headers=HEADERS
            ).json()["data"]
            assert (job["accepted"], job["rejected"], job["duplicates"]) == (
                accepted,
                0,
                duplicates,
            )
        assert (
            api.post(
                path, headers=HEADERS, content=b"x" * (10 * 1024 * 1024 + 1)
            ).status_code
            == 413
        )
        assert api.post(path, headers=HEADERS, content="id,id\n1,2").status_code == 422
        assert api.get(base + "/statistics", headers=HEADERS).json() == {
            "events": 4,
            "quarantined": 2,
            "jobs": 3,
            "connectors": 2,
        }
        assert api.get(base + "/events", headers=HEADERS).status_code == 200


def test_full_pipeline(tmp_path, monkeypatch):
    """Use actual background workers and HTTP routes with a disposable database."""
    import os
    import time
    from uuid import uuid4

    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine, event, func, select

    from app.config import get_settings
    from app.ingestion.models import Event
    from app.main import app
    from app.resources import Base

    pg = os.getenv("RUN_INTEGRATION") == "1"
    database = create_engine(
        str(get_settings().database_url) if pg else f"sqlite:///{tmp_path / 'audit.db'}"
    )
    if not pg:

        @event.listens_for(database, "connect")
        def foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(database)
    org = str(uuid4())
    monkeypatch.setenv("SIMULATION_ENABLED", "true")
    monkeypatch.setenv(
        "SIMULATION_API_KEY", HEADERS["Authorization"].removeprefix("Bearer ")
    )
    monkeypatch.setenv("SIMULATION_ORGANIZATION_ID", org)
    get_settings.cache_clear()

    def wait(client, path, wrapped=False):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            response = client.get(path, headers=HEADERS)
            assert response.status_code == 200, response.text
            row = response.json()["data"] if wrapped else response.json()
            if row["status"] in ("completed", "failed"):
                assert row["status"] == "completed", row
                return row
            time.sleep(0.05)
        raise AssertionError("Background job did not reach terminal status")

    try:
        with TestClient(app) as client:
            original = app.state.resources.engine
            app.state.resources.engine = database
            original.dispose()
            sim = "/api/v1/simulation/runs"
            run = client.post(
                sim, headers=HEADERS, json={"purchase_orders": 20}
            ).json()["id"]
            run_path = f"{sim}/{run}"
            wait(client, run_path)
            exported = client.get(
                run_path + "/events/export?format=json", headers=HEADERS
            ).json()
            assert len(exported) > 100
            base = "/api/v1/ingestion"
            connector = client.post(
                base + "/connectors",
                headers=HEADERS,
                json={"name": "full-pipeline", "kind": "json", "batch_size": 37},
            ).json()["data"]["id"]
            for accepted, duplicates in [(len(exported), 0), (0, len(exported))]:
                response = client.post(
                    f"{base}/connectors/{connector}/upload",
                    headers=HEADERS,
                    json=exported,
                )
                assert response.status_code == 202, response.text
                job = wait(
                    client, f"{base}/jobs/{response.json()['data']['id']}", wrapped=True
                )
                assert (job["accepted"], job["duplicates"], job["rejected"]) == (
                    accepted,
                    duplicates,
                    0,
                )
            with database.connect() as connection:
                count = connection.scalar(
                    select(func.count())
                    .select_from(Event)
                    .where(Event.organization_id == org)
                )
            assert (
                count
                == client.get(base + "/statistics", headers=HEADERS).json()["events"]
                == len(exported)
            )
            mining = "/api/v1/mining/analyses"
            response = client.post(
                mining, headers=HEADERS, json={"connector_id": connector}
            )
            analysis = f"{mining}/{response.json()['data']['id']}"
            wait(client, analysis, wrapped=True)
            report = client.get(
                analysis + "/export?format=json", headers=HEADERS
            ).json()["results"]
            assert report["quality"]["selected_events"] == count
            assert report["dfg_matches_pm4py"]
            for section in (
                "graph",
                "variants",
                "patterns",
                "bottlenecks",
                "conformance",
                "opportunities",
            ):
                assert client.get(f"{analysis}/{section}", headers=HEADERS).json()[
                    "data"
                ]
            assert report["conformance"]["overlapping_training_cases"] == 0
            assert (
                "<pnml"
                in client.get(analysis + "/export?format=pnml", headers=HEADERS).text
            )
    finally:
        get_settings.cache_clear()
        if pg:
            with database.begin() as connection:
                for table in reversed(Base.metadata.sorted_tables):
                    column = (
                        table.c.id
                        if table.name == "organizations"
                        else table.c.organization_id
                    )
                    connection.execute(table.delete().where(column == org))
        database.dispose()


def test_simulated_corrections_do_not_move_pull_cursor(api):  # noqa: F811
    from unittest.mock import patch

    from app.ingestion.api import worker

    base = "/api/v1/ingestion"
    with patch.object(worker, "submit", side_effect=lambda fn, *args: fn(*args)):
        connector = api.post(
            base + "/connectors",
            headers=HEADERS,
            json={"name": "cursor-audit", "kind": "simulated", "run_id": "run"},
        ).json()["data"]["id"]
        corrected = api.post(
            f"{base}/connectors/{connector}/corrections",
            headers=HEADERS,
            json={"records": [record("corrected")]},
        )
        job = api.get(
            f"{base}/jobs/{corrected.json()['data']['id']}", headers=HEADERS
        ).json()["data"]
        assert (job["status"], job["accepted"]) == ("completed", 1)
        assert (
            api.get(base + "/connectors", headers=HEADERS).json()["items"][0][
                "checkpoint"
            ]
            == ""
        )
        pull = api.post(f"{base}/connectors/{connector}/jobs", headers=HEADERS).json()[
            "data"
        ]
        pulled = api.get(f"{base}/jobs/{pull['id']}", headers=HEADERS).json()["data"]
        assert pulled["accepted"] > 0
        assert api.get(base + "/connectors", headers=HEADERS).json()["items"][0][
            "checkpoint"
        ]


def test_database_driver_errors_are_contained(api):  # noqa: F811
    from unittest.mock import patch

    from sqlalchemy.exc import OperationalError

    error = OperationalError(
        "SELECT fixture", {"value": "sensitive-fixture"}, RuntimeError("driver failure")
    )
    with patch("app.ingestion.api.Session", side_effect=error):
        response = api.get("/api/v1/ingestion/statistics", headers=HEADERS)
    assert response.status_code == 500
    assert response.json()["error"] == "internal_server_error"
    assert "sensitive-fixture" not in response.text


def test_batch_interruption_rollback_and_retry(api, engine):  # noqa: F811
    from unittest.mock import patch

    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.ingestion.api import worker
    from app.ingestion.models import Event
    from app.ingestion.normalize import normalize

    base = "/api/v1/ingestion"
    with patch.object(worker, "submit", side_effect=lambda fn, *args: fn(*args)):
        connector = api.post(
            base + "/connectors",
            headers=HEADERS,
            json={"name": "interruption", "kind": "json", "batch_size": 1},
        ).json()["data"]["id"]

        def interrupted(row, *args):
            if row["external_event_id"] == "second":
                raise RuntimeError("simulated interruption before second commit")
            return normalize(row, *args)

        with patch("app.ingestion.pipeline.normalize", side_effect=interrupted):
            response = api.post(
                f"{base}/connectors/{connector}/upload",
                headers=HEADERS,
                json=[record("first"), record("second")],
            )
        job_path = f"{base}/jobs/{response.json()['data']['id']}"
        failed = api.get(job_path, headers=HEADERS).json()["data"]
        assert (failed["status"], failed["accepted"], failed["checkpoint"]) == (
            "failed",
            1,
            1,
        )
        with Session(engine) as session:
            assert session.scalars(select(Event.external_event_id)).all() == ["first"]
        assert api.post(job_path + "/retry", headers=HEADERS).status_code == 202
        completed = api.get(job_path, headers=HEADERS).json()["data"]
        assert completed["error"] is None
        assert (
            completed["status"],
            completed["accepted"],
            completed["checkpoint"],
        ) == ("completed", 2, 2)


def test_readiness_reports_each_dependency_failure(api):  # noqa: F811
    from unittest.mock import patch

    from app.main import app

    resources = app.state.resources
    for failed in ("database", "redis"):
        with (
            patch.object(resources, "database_ping", return_value=True) as database,
            patch.object(resources, "redis_ping", return_value=True) as redis,
        ):
            probe = database if failed == "database" else redis
            probe.side_effect = ConnectionError("isolated dependency fault")
            response = api.get("/api/v1/readiness")
            assert response.status_code == 503
            assert response.json()["checks"] == {
                "database": failed != "database",
                "redis": failed != "redis",
            }


def test_foreign_ingestion_connector_and_job_are_hidden(api, engine):  # noqa: F811
    from sqlalchemy.orm import Session

    from app.ingestion.models import Connector, Job
    from app.simulation.models import Organization

    foreign = "foreign-audit-org"
    with Session(engine) as session:
        session.add(Organization(id=foreign, name="Fictional foreign audit"))
        session.flush()
        session.add(
            Connector(
                id="foreign-audit-source",
                organization_id=foreign,
                name="foreign audit",
                kind="json",
            )
        )
        session.flush()
        session.add(
            Job(
                id="foreign-audit-job",
                organization_id=foreign,
                connector_id="foreign-audit-source",
                payload=[],
            )
        )
        session.commit()
    base = "/api/v1/ingestion"
    assert api.get(base + "/jobs/foreign-audit-job", headers=HEADERS).status_code == 404
    assert (
        api.post(base + "/jobs/foreign-audit-job/retry", headers=HEADERS).status_code
        == 404
    )
    assert (
        api.post(
            base + "/connectors/foreign-audit-source/upload",
            headers=HEADERS,
            json=[record()],
        ).status_code
        == 404
    )
    assert api.get(base + "/statistics", headers=HEADERS).json()["connectors"] == 0
