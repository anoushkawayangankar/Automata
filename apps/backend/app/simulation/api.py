import csv
import io
import json
import secrets
from collections.abc import Iterator
from datetime import UTC
from typing import Annotated, Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.simulation import models as m
from app.simulation import service
from app.simulation.schemas import Page, ResourceName, RunResponse, SimulationConfig

router = APIRouter(prefix="/api/v1/simulation", tags=["simulation"])


def authorized(authorization: Annotated[str | None, Header()] = None) -> str:
    settings = get_settings()
    if (
        not settings.simulation_enabled
        or len(settings.simulation_api_key.get_secret_value()) < 32
    ):
        raise HTTPException(
            503, "Development simulation is disabled or key is not configured"
        )
    supplied = (
        authorization[7:]
        if authorization and authorization.startswith("Bearer ")
        else ""
    )
    if not secrets.compare_digest(
        supplied.encode(), settings.simulation_api_key.get_secret_value().encode()
    ):
        raise HTTPException(
            401, "Invalid development API key", headers={"WWW-Authenticate": "Bearer"}
        )
    return settings.simulation_organization_id


Tenant = Annotated[str, Depends(authorized)]
RESOURCES = {
    "departments": m.Department,
    "suppliers": m.Supplier,
    "customers": m.Customer,
    "products": m.Product,
    "purchase-orders": m.PurchaseOrder,
    "invoices": m.Invoice,
    "inventory": m.Inventory,
    "business-events": m.BusinessEvent,
}


def find_run(session: Session, organization: str, run_id: str) -> m.SimulationRun:
    run = session.scalar(
        select(m.SimulationRun).where(
            m.SimulationRun.id == run_id,
            m.SimulationRun.organization_id == organization,
        )
    )
    if run is None:
        raise HTTPException(404, "Simulation run not found")
    return run


@router.post("/runs", response_model=RunResponse, status_code=202)
def create_run(
    config: SimulationConfig, request: Request, organization: Tenant
) -> m.SimulationRun:
    if not service.capacity.acquire(blocking=False):
        raise HTTPException(409, "A simulation is already active on this server")
    try:
        with Session(
            request.app.state.resources.engine, expire_on_commit=False
        ) as session:
            if session.get(m.Organization, organization) is None:
                session.add(
                    m.Organization(
                        id=organization,
                        name=f"Fictional Meridian Manufacturing {organization}",
                    )
                )
                session.flush()
            run = m.SimulationRun(
                id=str(uuid4()),
                organization_id=organization,
                configuration=config.model_dump(mode="json"),
                status=m.Status.pending,
                progress=0,
                summary={},
            )
            session.add(run)
            session.commit()
        service.executor.submit(
            service.execute, request.app.state.resources.engine, run.id, organization
        )
        return run
    except Exception:
        service.capacity.release()
        raise


@router.get("/runs/{run_id}", response_model=RunResponse)
def run_status(run_id: str, request: Request, organization: Tenant) -> m.SimulationRun:
    with Session(request.app.state.resources.engine) as session:
        return find_run(session, organization, run_id)


@router.get("/runs/{run_id}/summary", response_model=dict[str, Any])
def summary(run_id: str, request: Request, organization: Tenant) -> dict[str, Any]:
    with Session(request.app.state.resources.engine) as session:
        run = find_run(session, organization, run_id)
        return {"status": run.status, "summary": run.summary}


@router.get("/runs/{run_id}/records/{resource}", response_model=Page)
def records(
    run_id: str,
    resource: ResourceName,
    request: Request,
    organization: Tenant,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0, le=1000000),
    status: m.Status | None = None,
    case_id: str | None = Query(None, max_length=200),
    activity: str | None = Query(None, max_length=200),
) -> Page:
    model: Any = RESOURCES[resource]
    query = select(model).where(
        model.organization_id == organization, model.simulation_run_id == run_id
    )
    for key, value in (
        ("status", status),
        ("case_id", case_id),
        ("activity", activity),
    ):
        if value is not None:
            if not hasattr(model, key):
                raise HTTPException(
                    422, f"{key} filter is not supported for this resource"
                )
            query = query.where(getattr(model, key) == value)
    with Session(request.app.state.resources.engine) as session:
        find_run(session, organization, run_id)
        total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
        order = (
            (model.timestamp, model.id)
            if resource == "business-events"
            else (model.id,)
        )
        rows: Any = session.scalars(
            query.order_by(*order).offset(offset).limit(limit)
        ).all()
        return Page(
            items=[service.serialize(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )


def export_rows(
    engine: Any, organization: str, run_id: str, format: str
) -> Iterator[str]:
    with Session(engine) as session:
        rows = session.scalars(
            select(m.BusinessEvent)
            .where(
                m.BusinessEvent.organization_id == organization,
                m.BusinessEvent.simulation_run_id == run_id,
            )
            .order_by(m.BusinessEvent.timestamp, m.BusinessEvent.id)
            .execution_options(yield_per=500)
        )
        if format == "json":
            yield "["
        first = True
        for row in rows:
            record = service.serialize(row)
            if row.timestamp.tzinfo is None:
                record["timestamp"] = row.timestamp.replace(tzinfo=UTC)
            record["event_id"] = record.pop("id")
            record["metadata"] = record.pop("event_metadata")
            # PM4Py aliases preserve the canonical fields alongside familiar import names.
            record["case:concept:name"] = record["case_id"]
            record["concept:name"] = record["activity"]
            record["time:timestamp"] = record["timestamp"]
            if format == "json":
                yield ("" if first else ",") + json.dumps(jsonable_encoder(record))
            else:
                buffer = io.StringIO()
                writer = csv.DictWriter(buffer, fieldnames=list(record))
                if first:
                    writer.writeheader()
                writer.writerow(
                    {
                        key: json.dumps(value) if isinstance(value, dict) else value
                        for key, value in record.items()
                    }
                )
                yield buffer.getvalue()
            first = False
        if format == "json":
            yield "]"


@router.get("/runs/{run_id}/events/export")
def export(
    run_id: str,
    request: Request,
    organization: Tenant,
    format: Literal["csv", "json"] = "csv",
) -> StreamingResponse:
    with Session(request.app.state.resources.engine) as session:
        run = find_run(session, organization, run_id)
        if run.status != m.Status.completed:
            raise HTTPException(409, "Only completed runs can be exported")
    return StreamingResponse(
        export_rows(request.app.state.resources.engine, organization, run_id, format),
        media_type="text/csv" if format == "csv" else "application/json",
        headers={"Content-Disposition": f'attachment; filename="events.{format}"'},
    )
