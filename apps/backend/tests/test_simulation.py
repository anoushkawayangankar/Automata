import csv
import io
import json
from collections import defaultdict
from datetime import UTC
from decimal import Decimal
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.main import app
from app.resources import Base
from app.simulation import models as m
from app.simulation import service
from app.simulation.generator import MODELS, generate, summarize
from app.simulation.schemas import SimulationConfig

ORG = "00000000-0000-0000-0000-000000000001"
KEY = "test-only-key-" + "x" * 32
HEADERS = {"Authorization": f"Bearer {KEY}"}


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def persist(engine, config=None, run_id="run", org=ORG):
    config = config or SimulationConfig.small()
    data = generate(config, org, run_id)
    with Session(engine) as session:
        session.add(m.Organization(id=org, name=f"Fictional {org}"))
        session.flush()
        session.add(
            m.SimulationRun(
                id=run_id,
                organization_id=org,
                configuration=config.model_dump(mode="json"),
                summary=summarize(data),
                status=m.Status.completed,
            )
        )
        session.flush()
        for model in MODELS:
            if data[model.__tablename__]:
                session.execute(insert(model), data[model.__tablename__])
        session.commit()
    return data


def test_determinism_and_seed_variation():
    config = SimulationConfig.small()
    first = generate(config, ORG, "run")
    assert first == generate(config, ORG, "run")
    assert first != generate(SimulationConfig.small(seed=43), ORG, "run")


def test_integrity_finance_inventory_and_event_order(engine):
    data = persist(
        engine, SimulationConfig.small(purchase_orders=150, anomaly_frequency=0.5)
    )
    orders = {row["id"]: row for row in data["purchase_orders"]}
    invoices = {row["id"]: row for row in data["invoices"]}
    for row in data["purchase_order_items"]:
        assert (
            row["total"]
            == row["quantity"] * row["unit_price"]
            == orders[row["purchase_order_id"]]["total"]
        )
    for row in data["invoice_items"]:
        assert (
            row["total"]
            == row["quantity"] * row["unit_price"]
            == invoices[row["invoice_id"]]["total"]
        )
    for row in data["payments"]:
        assert row["amount"] == invoices[row["invoice_id"]]["total"]
        assert isinstance(row["amount"], Decimal)
    for row in data["inventory"]:
        assert (
            row["quantity"]
            == row["opening_quantity"] + row["received_quantity"] - row["sold_quantity"]
            >= 0
        )
        sold = sum(
            s["quantity"]
            for s in data["sales_orders"]
            if s["product_id"] == row["product_id"]
            and s["status"] == m.Status.completed
        )
        assert sold == row["sold_quantity"]
    cases = defaultdict(list)
    for row in data["business_events"]:
        cases[row["case_id"]].append(row)
        assert row["timestamp"].tzinfo == UTC
        assert row["timestamp"].date() <= SimulationConfig.small().end_date
        assert row["duration_seconds"] >= 0
    for events in cases.values():
        assert [e["timestamp"] for e in events] == sorted(
            e["timestamp"] for e in events
        )
    assert {r["anomaly_type"] for r in data["anomaly_labels"]} == set(
        __import__("app.simulation.generator", fromlist=["ANOMALIES"]).ANOMALIES
    )
    assert all(
        "anomaly" not in str(r["event_metadata"]).lower()
        for r in data["business_events"]
    )


def test_cross_tenant_reference_rejected(engine):
    data = persist(engine)
    other = "00000000-0000-0000-0000-000000000002"
    persist(engine, run_id="other-run", org=other)
    with Session(engine) as session, pytest.raises(IntegrityError):
        session.execute(
            insert(m.Employee),
            [
                {
                    **data["employees"][0],
                    "id": "cross-tenant",
                    "department_id": data["departments"][0]["id"],
                    "organization_id": other,
                    "simulation_run_id": "other-run",
                }
            ],
        )
        session.commit()


@pytest.fixture
def api(engine, monkeypatch):
    monkeypatch.setenv("SIMULATION_ENABLED", "true")
    monkeypatch.setenv("SIMULATION_API_KEY", KEY)
    get_settings.cache_clear()
    persist(engine)
    with TestClient(app, raise_server_exceptions=False) as client:
        original = app.state.resources.engine
        app.state.resources.engine = engine
        yield client
        app.state.resources.engine = original
    get_settings.cache_clear()


def test_protection_scope_pagination_filtering(api):
    path = "/api/v1/simulation/runs/run"
    assert api.get(path).status_code == 401
    assert api.get(path, headers={"Authorization": KEY}).status_code == 401
    assert api.get(path, headers=HEADERS).status_code == 200
    assert (
        api.get(path.replace("/run", "/missing", 1), headers=HEADERS).status_code == 404
    )
    page = api.get(
        path + "/records/business-events?limit=2&activity=Invoice+received",
        headers=HEADERS,
    ).json()
    assert len(page["items"]) == 2
    assert page["total"] >= 2
    assert {r["activity"] for r in page["items"]} == {"Invoice received"}
    assert (
        api.get(path + "/records/products?limit=201", headers=HEADERS).status_code
        == 422
    )
    assert (
        api.post(
            "/api/v1/simulation/runs", headers=HEADERS, json={"purchase_orders": 10001}
        ).status_code
        == 422
    )
    assert api.get(path + "/records/anomaly-labels", headers=HEADERS).status_code == 422


def test_exports(api):
    path = "/api/v1/simulation/runs/run/events/export"
    rows = api.get(path + "?format=json", headers=HEADERS).json()
    assert rows and "event_id" in rows[0] and "case:concept:name" in rows[0]
    assert "anomaly_type" not in json.dumps(rows)
    csv_rows = list(
        csv.DictReader(io.StringIO(api.get(path + "?format=csv", headers=HEADERS).text))
    )
    assert len(csv_rows) == len(rows)


def test_failure_is_atomic(engine):
    persist(engine)
    with Session(engine) as session:
        session.add(
            m.SimulationRun(
                id="failure",
                organization_id=ORG,
                configuration=SimulationConfig.small().model_dump(mode="json"),
                summary={},
            )
        )
        session.commit()
    service.capacity.acquire()
    with patch(
        "app.simulation.service.generate", side_effect=RuntimeError("sensitive")
    ):
        service.execute(engine, "failure", ORG)
    with Session(engine) as session:
        run = session.get(m.SimulationRun, "failure")
        assert run.status == m.Status.failed
        assert "sensitive" not in run.error
        assert not session.scalars(
            select(m.PurchaseOrder).where(
                m.PurchaseOrder.simulation_run_id == "failure"
            )
        ).all()


def test_creation_and_status(api):
    with patch.object(
        service.executor, "submit", side_effect=lambda fn, *args: fn(*args)
    ):
        response = api.post(
            "/api/v1/simulation/runs",
            headers=HEADERS,
            json=SimulationConfig.small().model_dump(mode="json"),
        )
    assert response.status_code == 202
    run = api.get(
        f"/api/v1/simulation/runs/{response.json()['id']}", headers=HEADERS
    ).json()
    assert run["status"] == "completed"
    assert run["summary"]["counts"]["purchase_orders"] == 40
    assert run["summary"]["validation"]["valid"]


def test_foreign_tenant_and_disabled_access(api, engine, monkeypatch):
    persist(engine, run_id="foreign", org="different-organization")
    assert (
        api.get("/api/v1/simulation/runs/foreign", headers=HEADERS).status_code == 404
    )
    monkeypatch.setenv("SIMULATION_ENABLED", "false")
    get_settings.cache_clear()
    assert api.get("/api/v1/simulation/runs/run", headers=HEADERS).status_code == 503


def test_invalid_history_and_capacity(api):
    assert (
        api.post(
            "/api/v1/simulation/runs", headers=HEADERS, json={"end_date": "2024-01-01"}
        ).status_code
        == 422
    )
    assert service.capacity.acquire(blocking=False)
    try:
        assert (
            api.post("/api/v1/simulation/runs", headers=HEADERS, json={}).status_code
            == 409
        )
    finally:
        service.capacity.release()


@pytest.mark.integration
@pytest.mark.skipif(
    __import__("os").getenv("RUN_INTEGRATION") != "1", reason="Live PostgreSQL required"
)
def test_default_dataset_persisted_on_postgresql():
    from app.config import Settings
    from app.resources import Resources

    resources = Resources(Settings())
    org = "integration-default-organization"
    run_id = "integration-default-run"
    try:
        with Session(resources.engine) as session:
            session.add(
                m.Organization(id=org, name="Fictional integration organization")
            )
            session.flush()
            session.add(
                m.SimulationRun(
                    id=run_id,
                    organization_id=org,
                    configuration=SimulationConfig().model_dump(mode="json"),
                    summary={},
                )
            )
            session.commit()
        service.capacity.acquire()
        service.execute(resources.engine, run_id, org)
        with Session(resources.engine) as session:
            run = session.get(m.SimulationRun, run_id)
            assert run.status == m.Status.completed, run.error
            assert run.summary["counts"]["purchase_orders"] == 5000
            assert run.summary["counts"]["business_events"] >= 50000
            assert run.summary["validation"]["valid"]
    finally:
        from sqlalchemy import delete

        with Session(resources.engine) as session:
            for model in reversed(MODELS):
                session.execute(delete(model).where(model.organization_id == org))
            session.execute(
                delete(m.SimulationRun).where(m.SimulationRun.organization_id == org)
            )
            session.execute(delete(m.Organization).where(m.Organization.id == org))
            session.commit()
        resources.close()


def test_validator_rejects_corrupted_data():
    from datetime import datetime

    from app.simulation.validation import validate

    config = SimulationConfig.small()
    data = generate(config, ORG, "validation")
    data["inventory"][0]["quantity"] += 1
    data["purchase_order_items"][0]["total"] += Decimal(1)
    data["business_events"][0]["entity_id"] = "nonexistent"
    result = validate(data, datetime.combine(config.end_date, datetime.max.time(), UTC))
    assert not result["valid"]
    assert "Inventory reconciliation failed" in result["errors"]
    assert "Purchase order totals disagree" in result["errors"]
    assert "Invalid event entity reference" in result["errors"]
