"""Database job locks and atomic batch checkpoints permit safe interrupted retries."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy import Engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ingestion.models import Connector, Event, Job, Quarantine
from app.ingestion.normalize import normalize


def process(engine: Engine, job_id: str, organization: str) -> None:
    try:
        while True:
            with Session(engine) as session, session.begin():
                job = session.scalar(
                    select(Job)
                    .where(Job.id == job_id, Job.organization_id == organization)
                    .with_for_update()
                )
                if job is None or job.status == "completed":
                    return
                connector = session.get(Connector, job.connector_id)
                assert connector is not None
                job.status = "running"
                batch_size = int(connector.configuration.get("batch_size", 200))
                end = min(job.checkpoint + batch_size, len(job.payload))
                for index in range(job.checkpoint, end):
                    raw = job.payload[index]
                    try:
                        event, digest = normalize(
                            raw,
                            connector.configuration.get("mapping", {}),
                            organization,
                            connector.configuration.get("timezone"),
                            connector.configuration.get("activities", {}),
                        )
                        values = event.model_dump()
                        existing = session.scalar(
                            select(Event).where(
                                Event.organization_id == organization,
                                Event.connector_id == connector.id,
                                Event.external_event_id == event.external_event_id,
                            )
                        )
                        if existing:
                            if existing.content_hash != digest:
                                raise ValueError("Source ID conflict: content changed")
                            job.duplicates += 1
                            continue
                        try:
                            with session.begin_nested():
                                session.add(
                                    Event(
                                        id=str(uuid4()),
                                        organization_id=organization,
                                        connector_id=connector.id,
                                        source_system=connector.name,
                                        content_hash=digest,
                                        ingested_at=datetime.now(UTC),
                                        **values,
                                    )
                                )
                                session.flush()
                            job.accepted += 1
                        except IntegrityError:
                            existing = session.scalar(
                                select(Event).where(
                                    Event.organization_id == organization,
                                    Event.connector_id == connector.id,
                                    Event.external_event_id == event.external_event_id,
                                )
                            )
                            if existing is None or existing.content_hash != digest:
                                raise ValueError("Source ID conflict") from None
                            job.duplicates += 1
                    except (
                        ValueError,
                        TypeError,
                        OverflowError,
                        RecursionError,
                    ) as exc:
                        codes = {
                            "Organization mismatch": "organization_mismatch",
                            "Source ID conflict": "source_id_conflict",
                            "Naive timestamp": "timezone_required",
                            "Timestamp must": "invalid_timestamp",
                            "Record must": "malformed_record",
                            "Ambiguous or nonexistent": "invalid_local_time",
                        }
                        code = next(
                            (
                                code
                                for prefix, code in codes.items()
                                if str(exc).startswith(prefix)
                            ),
                            "invalid_record",
                        )
                        reasons: list[dict[str, Any]] = [
                            {"field": "record", "code": code}
                        ]
                        if isinstance(exc, ValidationError):
                            reasons = [
                                {
                                    "field": ".".join(map(str, e["loc"])),
                                    "code": e["type"],
                                }
                                for e in exc.errors(include_input=False)
                            ]
                        session.add(
                            Quarantine(
                                organization_id=organization,
                                job_id=job.id,
                                row_index=index,
                                record=raw,
                                reasons=reasons,
                            )
                        )
                        job.rejected += 1
                job.checkpoint = end
                if end == len(job.payload):
                    job.status = "completed"
                    job.error = None
                    connector.health = "healthy"
                    # Simulated source cursor advances only when the entire staged page is committed.
                    if job.source_cursor:
                        # Lock and refresh before taking max against another completed pull.
                        session.refresh(
                            connector,
                            attribute_names=["checkpoint"],
                            with_for_update=True,
                        )
                        connector.checkpoint = max(
                            connector.checkpoint, job.source_cursor
                        )
                    return
    except Exception:  # noqa: BLE001 - worker persists a generic failure without source content
        with Session(engine) as session, session.begin():
            job = session.scalar(
                select(Job)
                .where(Job.id == job_id, Job.organization_id == organization)
                .with_for_update()
            )
            if job and job.status != "completed":
                job.status, job.error = (
                    "failed",
                    "Batch failed; retry from committed checkpoint",
                )
