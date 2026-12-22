import json
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_simulation import HEADERS, ORG, api, engine  # noqa: F401

from app.ingestion.connectors import SOURCES, parse
from app.ingestion.models import Connector, Event, Job, Quarantine
from app.ingestion.normalize import normalize
from app.ingestion.pipeline import process


def record(identity="one"):
    return {
        "external_event_id": identity,
        "case_id": "case-1",
        "activity": " Order   approved ",
        "timestamp": "2025-01-02T13:30:00+05:30",
        "entity_type": "order",
        "entity_id": "order-1",
        "status": "approved",
    }


def test_parsers_and_interface():
    assert set(SOURCES) == {"csv", "json", "webhook", "simulated"}
    assert parse(b"a,b\n1,2\n", "csv") == [{"a": "1", "b": "2"}]
    assert parse(b'[1,{"a":2}]', "json") == [1, {"a": 2}]
    for body, kind in [
        (b"a,a\n1,2", "csv"),
        (b"{}", "json"),
        (b"[NaN]", "json"),
        (b"a,b\n1,2,3", "csv"),
    ]:
        with pytest.raises(ValueError):
            parse(body, kind)


def test_normalization():
    row = record()
    row["case"] = row.pop("case_id")
    normalized, digest = normalize(row, {"case_id": "case"}, ORG)
    assert normalized.timestamp.hour == 8
    assert normalized.activity == "Order approved"
    assert digest == normalize(row, {"case_id": "case"}, ORG)[1]
    assert normalized.schema_version == "1.0"


@pytest.mark.parametrize(
    "changes",
    [
        {"timestamp": "invalid"},
        {"timestamp": "2025-01-01T00:00:00"},
        {"activity": ""},
        {"schema_version": "2.0"},
        {"organization_id": "foreign"},
        {"case_id": True},
    ],
)
def test_validation(changes):
    with pytest.raises((ValueError, TypeError)):
        normalize(record() | changes, {}, ORG)


def test_batches_duplicates_conflicts_recovery(engine):  # noqa: F811
    from app.simulation.models import Organization

    with Session(engine) as session:
        session.add(Organization(id=ORG, name="Ingestion test"))
        session.flush()
        session.add(
            Connector(
                id="connector",
                organization_id=ORG,
                name="source",
                kind="json",
                configuration={"batch_size": 1},
            )
        )
        session.flush()
        session.add(
            Job(
                id="job",
                organization_id=ORG,
                connector_id="connector",
                payload=[
                    record(),
                    record(),
                    record() | {"activity": "Changed"},
                    {"bad": 1},
                ],
            )
        )
        session.commit()
    process(engine, "job", ORG)
    process(engine, "job", ORG)
    with Session(engine) as session:
        job = session.get(Job, "job")
        assert (
            job.accepted,
            job.duplicates,
            job.rejected,
            job.checkpoint,
            job.status,
        ) == (1, 1, 2, 4, "completed")
        assert session.scalar(select(func.count()).select_from(Event)) == 1
        assert session.scalar(select(func.count()).select_from(Quarantine)) == 2
        session.add(
            Job(
                id="retry",
                organization_id=ORG,
                connector_id="connector",
                payload=[record(), record("two")],
                checkpoint=1,
                duplicates=1,
                status="failed",
            )
        )
        session.commit()
    process(engine, "retry", ORG)
    with Session(engine) as session:
        assert session.get(Job, "retry").accepted == 1


def test_api_upload_webhook_tenant_and_exports(api):  # noqa: F811
    from app.ingestion.api import worker

    assert api.get("/api/v1/ingestion/types").status_code == 401
    assert len(api.get("/api/v1/ingestion/types", headers=HEADERS).json()) == 4
    with patch.object(worker, "submit", side_effect=lambda fn, *args: fn(*args)):
        response = api.post(
            "/api/v1/ingestion/connectors",
            headers=HEADERS,
            json={"name": "test", "kind": "json"},
        )
        assert response.status_code == 201
        identity = response.json()["data"]["id"]
        path = f"/api/v1/ingestion/connectors/{identity}"
        assert (
            api.post(path + "/test", headers=HEADERS).json()["data"]["health"]
            == "healthy"
        )
        assert (
            api.post(
                path + "/upload",
                headers=HEADERS,
                content=json.dumps([record(), {"bad": 1}]),
            ).status_code
            == 202
        )
        assert api.get("/api/v1/ingestion/events", headers=HEADERS).json()["total"] == 1
        assert (
            api.get("/api/v1/ingestion/quarantine", headers=HEADERS).json()["total"]
            == 1
        )
        assert (
            api.get("/api/v1/ingestion/events/export", headers=HEADERS).status_code
            == 200
        )
        webhook = api.post(
            "/api/v1/ingestion/connectors",
            headers=HEADERS,
            json={"name": "hook", "kind": "webhook"},
        ).json()["data"]["id"]
        hook = f"/api/v1/ingestion/connectors/{webhook}/webhook"
        headers = HEADERS | {
            "X-Delivery-ID": "delivery",
            "X-Delivery-Timestamp": datetime.now(UTC).isoformat(),
        }
        assert api.post(hook, headers=headers, json=[record()]).status_code == 202
        assert api.post(hook, headers=headers, json=[record()]).status_code == 409
        assert api.post(hook, headers=HEADERS, json=[record()]).status_code == 401
        assert api.post(hook, json=[record()]).status_code == 401
    assert api.get("/api/v1/ingestion/jobs/missing", headers=HEADERS).status_code == 404


@pytest.mark.integration
@pytest.mark.skipif(
    __import__("os").getenv("RUN_INTEGRATION") != "1", reason="Live PostgreSQL required"
)
def test_postgres_concurrent_idempotency():
    from concurrent.futures import ThreadPoolExecutor

    from sqlalchemy import delete

    from app.config import Settings
    from app.resources import Resources
    from app.simulation.models import Organization

    resources = Resources(Settings())
    org = "ingestion-concurrency-test"
    try:
        with Session(resources.engine) as session:
            session.add(Organization(id=org, name="Fictional ingestion concurrency"))
            session.flush()
            session.add(
                Connector(
                    id="concurrent-source",
                    organization_id=org,
                    name="concurrent",
                    kind="json",
                    configuration={"batch_size": 10},
                )
            )
            session.flush()
            for identity in ("concurrent-a", "concurrent-b"):
                session.add(
                    Job(
                        id=identity,
                        organization_id=org,
                        connector_id="concurrent-source",
                        payload=[record(str(n)) for n in range(50)],
                    )
                )
            session.commit()
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(
                pool.map(
                    lambda identity: process(resources.engine, identity, org),
                    ["concurrent-a", "concurrent-b"],
                )
            )
        with Session(resources.engine) as session:
            jobs = session.scalars(select(Job).where(Job.organization_id == org)).all()
            assert all(j.status == "completed" for j in jobs)
            assert sum(j.accepted for j in jobs) == 50
            assert sum(j.duplicates for j in jobs) == 50
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(Event)
                    .where(Event.organization_id == org)
                )
                == 50
            )
    finally:
        with Session(resources.engine) as session:
            for model in (Quarantine, Event, Job, Connector, Organization):
                column = model.id if model is Organization else model.organization_id
                session.execute(delete(model).where(column == org))
            session.commit()
        resources.close()


def test_simulated_incremental_connector(api):  # noqa: F811
    from app.ingestion.api import worker

    with patch.object(worker, "submit", side_effect=lambda fn, *args: fn(*args)):
        identity = api.post(
            "/api/v1/ingestion/connectors",
            headers=HEADERS,
            json={"name": "internal", "kind": "simulated", "run_id": "run"},
        ).json()["data"]["id"]
        path = f"/api/v1/ingestion/connectors/{identity}"
        assert (
            api.post(path + "/test", headers=HEADERS).json()["data"]["health"]
            == "healthy"
        )
        first = api.post(path + "/jobs", headers=HEADERS)
        assert first.status_code == 202
        job = api.get(
            "/api/v1/ingestion/jobs/" + first.json()["data"]["id"], headers=HEADERS
        ).json()["data"]
        assert job["status"] == "completed"
        assert job["accepted"] > 0 and job["rejected"] == 0
        second = api.post(path + "/jobs", headers=HEADERS)
        job = api.get(
            "/api/v1/ingestion/jobs/" + second.json()["data"]["id"], headers=HEADERS
        ).json()["data"]
        assert job["total"] == 0


def test_timezone_aliases_and_redaction():
    from app.ingestion.api import redact

    naive = record() | {"timestamp": "2025-01-02T08:00:00"}
    normalized, _ = normalize(naive, {}, ORG, "UTC")
    assert normalized.timestamp.tzinfo == UTC
    assert redact({"metadata": {"api_key": "never-return"}}) == {
        "metadata": {"api_key": "[REDACTED]"}
    }
