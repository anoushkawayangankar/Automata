import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ingestion.connectors import MAX_BYTES, MAX_RECORDS, SOURCES, parse
from app.ingestion.models import Connector, Event, Job, Quarantine, Receipt
from app.ingestion.pipeline import process
from app.simulation.api import Tenant
from app.simulation.models import Organization
from app.simulation.service import serialize

router = APIRouter(prefix="/api/v1/ingestion", tags=["ingestion"])
worker = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ingestion")


class Configuration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100, pattern=r"^[\w .-]+$")
    kind: Literal["simulated", "csv", "json", "webhook"]
    run_id: str | None = Field(None, max_length=36)
    mapping: dict[str, str] = Field(default_factory=dict, max_length=30)
    activities: dict[str, str] = Field(default_factory=dict, max_length=100)
    timezone: str | None = Field(None, max_length=100)
    batch_size: int = Field(200, ge=1, le=1000)


class Page(BaseModel):
    items: list[dict[str, Any]]
    total: int


class View(BaseModel):
    data: dict[str, Any]


class Correction(BaseModel):
    records: list[dict[str, Any]] = Field(max_length=1000)


def scoped(session: Session, model: Any, identity: str, organization: str) -> Any:
    row = session.scalar(
        select(model).where(model.id == identity, model.organization_id == organization)
    )
    if row is None:
        raise HTTPException(404, "Resource not found")
    return row


def job_view(job: Job) -> dict[str, Any]:
    return {key: value for key, value in serialize(job).items() if key != "payload"} | {
        "total": len(job.payload)
    }


def stage(
    request: Request,
    connector: Connector,
    rows: list[Any],
    session: Session,
    source_cursor: str | None = None,
) -> Job:
    session.scalar(
        select(Organization)
        .where(Organization.id == connector.organization_id)
        .with_for_update()
    )
    active = (
        session.scalar(
            select(func.count())
            .select_from(Job)
            .where(
                Job.organization_id == connector.organization_id,
                Job.status.in_(["pending", "running"]),
            )
        )
        or 0
    )
    if active >= 10:
        raise HTTPException(429, "At most ten active ingestion jobs per organization")
    if len(rows) > MAX_RECORDS:
        raise HTTPException(413, "Record limit exceeded")
    job = Job(
        id=str(uuid4()),
        organization_id=connector.organization_id,
        connector_id=connector.id,
        payload=rows,
        source_cursor=source_cursor,
    )
    session.add(job)
    session.commit()
    worker.submit(
        process, request.app.state.resources.engine, job.id, connector.organization_id
    )
    return job


@router.get("/types", response_model=list[str])
def types(organization: Tenant) -> list[str]:
    return list(SOURCES)


@router.post("/connectors", response_model=View, status_code=201)
def create(config: Configuration, request: Request, organization: Tenant) -> View:
    if config.timezone:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

        try:
            ZoneInfo(config.timezone)
        except ZoneInfoNotFoundError:
            raise HTTPException(422, "Unknown timezone") from None
    with Session(request.app.state.resources.engine, expire_on_commit=False) as session:
        if session.get(Organization, organization) is None:
            session.add(
                Organization(
                    id=organization, name=f"Development organization {organization}"
                )
            )
            session.flush()
        connector = Connector(
            id=str(uuid4()),
            organization_id=organization,
            name=config.name,
            kind=config.kind,
            configuration=config.model_dump(exclude={"name", "kind"}),
        )
        session.add(connector)
        session.commit()
        return View(data=serialize(connector))


@router.get("/connectors", response_model=Page)
def connectors(
    request: Request,
    organization: Tenant,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> Page:
    return page(request, organization, Connector, limit, offset)


@router.post("/connectors/{connector_id}/test", response_model=View)
def test(connector_id: str, request: Request, organization: Tenant) -> View:
    with Session(request.app.state.resources.engine) as session:
        connector = scoped(session, Connector, connector_id, organization)
        try:
            SOURCES[connector.kind].validate(
                session, organization, connector.configuration
            )
            connector.health = "healthy"
        except ValueError:
            connector.health = "unhealthy"
        session.commit()
        return View(data={"health": connector.health})


@router.post("/connectors/{connector_id}/jobs", response_model=View, status_code=202)
def start(connector_id: str, request: Request, organization: Tenant) -> View:
    with Session(request.app.state.resources.engine, expire_on_commit=False) as session:
        connector = scoped(session, Connector, connector_id, organization)
        try:
            rows, cursor = SOURCES[connector.kind].retrieve(
                session,
                organization,
                connector.configuration,
                connector.checkpoint,
                MAX_RECORDS,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        return View(data=job_view(stage(request, connector, rows, session, cursor)))


async def body(request: Request) -> bytes:
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Payload exceeds 10 MiB")
        chunks.extend(chunk)
    return bytes(chunks)


@router.post("/connectors/{connector_id}/upload", response_model=View, status_code=202)
async def upload(connector_id: str, request: Request, organization: Tenant) -> View:
    content = await body(request)
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(
        ingest_body, connector_id, request, organization, content, False
    )


@router.post("/connectors/{connector_id}/webhook", response_model=View, status_code=202)
async def webhook(connector_id: str, request: Request, organization: Tenant) -> View:
    content = await body(request)
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(
        ingest_body, connector_id, request, organization, content, True
    )


def ingest_body(
    connector_id: str,
    request: Request,
    organization: str,
    content: bytes,
    webhook: bool,
) -> View:
    with Session(request.app.state.resources.engine, expire_on_commit=False) as session:
        connector = scoped(session, Connector, connector_id, organization)
        if connector.kind not in ({"webhook"} if webhook else {"csv", "json"}):
            raise HTTPException(422, "Connector does not accept this input")
        try:
            rows = parse(content, connector.kind)
        except (ValueError, UnicodeError, RecursionError, __import__("csv").Error):
            raise HTTPException(422, "Malformed or oversized source document") from None
        if webhook:
            delivery = request.headers.get("X-Delivery-ID", "")
            timestamp = request.headers.get("X-Delivery-Timestamp", "")
            try:
                stamp = datetime.fromisoformat(timestamp)
                if (
                    not delivery
                    or len(delivery) > 100
                    or stamp.tzinfo is None
                    or abs((datetime.now(UTC) - stamp).total_seconds()) > 300
                ):
                    raise ValueError
            except ValueError:
                raise HTTPException(
                    401, "Fresh timestamp and delivery ID required"
                ) from None
            session.add(
                Receipt(
                    organization_id=organization,
                    connector_id=connector.id,
                    delivery_id=delivery,
                )
            )
            try:
                session.flush()
            except IntegrityError:
                raise HTTPException(409, "Delivery already received") from None
        return View(data=job_view(stage(request, connector, rows, session)))


@router.get("/jobs", response_model=Page)
def jobs(
    request: Request,
    organization: Tenant,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> Page:
    return page(request, organization, Job, limit, offset)


@router.get("/jobs/{job_id}", response_model=View)
def job_status(job_id: str, request: Request, organization: Tenant) -> View:
    with Session(request.app.state.resources.engine) as session:
        return View(data=job_view(scoped(session, Job, job_id, organization)))


@router.post("/jobs/{job_id}/retry", response_model=View, status_code=202)
def retry(job_id: str, request: Request, organization: Tenant) -> View:
    with Session(request.app.state.resources.engine) as session:
        job = scoped(session, Job, job_id, organization)
        if job.status == "completed":
            raise HTTPException(
                409, "Completed jobs cannot be retried; submit corrections separately"
            )
        worker.submit(process, request.app.state.resources.engine, job.id, organization)
        return View(data=job_view(job))


@router.post(
    "/connectors/{connector_id}/corrections", response_model=View, status_code=202
)
def corrections(
    connector_id: str, records: Correction, request: Request, organization: Tenant
) -> View:
    with Session(request.app.state.resources.engine, expire_on_commit=False) as session:
        connector = scoped(session, Connector, connector_id, organization)
        return View(data=job_view(stage(request, connector, records.records, session)))


def page(
    request: Request,
    organization: str,
    model: Any,
    limit: int,
    offset: int,
    activity: str | None = None,
) -> Page:
    query = select(model).where(model.organization_id == organization)
    if activity is not None:
        query = query.where(model.activity == activity)
    with Session(request.app.state.resources.engine) as session:
        total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows: Any = session.scalars(
            query.order_by(model.created_at, model.id).limit(limit).offset(offset)
        ).all()
        return Page(
            total=total,
            items=[
                redact(job_view(row) if model is Job else serialize(row))
                for row in rows
            ],
        )


@router.get("/events", response_model=Page)
def events(
    request: Request,
    organization: Tenant,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    activity: str | None = Query(None, max_length=200),
) -> Page:
    return page(request, organization, Event, limit, offset, activity)


@router.get("/quarantine", response_model=Page)
def quarantine(
    request: Request,
    organization: Tenant,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> Page:
    return page(request, organization, Quarantine, limit, offset)


@router.get("/statistics", response_model=dict[str, int])
def statistics(request: Request, organization: Tenant) -> dict[str, int]:
    with Session(request.app.state.resources.engine) as session:
        models: list[tuple[str, Any]] = [
            ("events", Event),
            ("quarantined", Quarantine),
            ("jobs", Job),
            ("connectors", Connector),
        ]
        return {
            name: session.scalar(
                select(func.count())
                .select_from(model)
                .where(model.organization_id == organization)
            )
            or 0
            for name, model in models
        }


@router.get("/events/export")
def export(
    request: Request, organization: Tenant, format: Literal["json", "csv"] = "json"
) -> Response:
    # Export is bounded; use pagination for larger result sets.
    rows = page(request, organization, Event, 10000, 0)
    if rows.total > 10000:
        raise HTTPException(413, "Use paginated events for exports over 10000 records")
    for row in rows.items:
        stamp = row["timestamp"]
        if isinstance(stamp, datetime) and stamp.tzinfo is None:
            row["timestamp"] = stamp.replace(tzinfo=UTC)
    if format == "json":
        return Response(
            json.dumps(jsonable_encoder(rows.items)), media_type="application/json"
        )
    import csv
    import io

    buffer = io.StringIO()
    if rows.items:
        writer = csv.DictWriter(buffer, fieldnames=list(rows.items[0]))
        writer.writeheader()
        for row in rows.items:
            writer.writerow(
                {
                    key: (
                        "'" + value
                        if isinstance(value, str)
                        and value.startswith(("=", "+", "-", "@"))
                        else json.dumps(value)
                        if isinstance(value, dict)
                        else value
                    )
                    for key, value in row.items()
                }
            )
    return Response(buffer.getvalue(), media_type="text/csv")


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: (
                "[REDACTED]"
                if any(
                    word in str(key).lower()
                    for word in (
                        "password",
                        "secret",
                        "token",
                        "authorization",
                        "api_key",
                    )
                )
                else redact(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value
