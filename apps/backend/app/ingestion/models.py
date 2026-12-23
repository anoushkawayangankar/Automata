from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKeyConstraint,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.resources import Base
from app.simulation.models import Owned


class Connector(Owned, Base):
    __tablename__ = "ingestion_connectors"
    name: Mapped[str] = mapped_column(String(100))
    kind: Mapped[str] = mapped_column(String(20))
    configuration: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    checkpoint: Mapped[str] = mapped_column(String(200), default="")
    health: Mapped[str] = mapped_column(String(30), default="untested")


class Job(Owned, Base):
    __tablename__ = "ingestion_jobs"
    connector_id: Mapped[str] = mapped_column(String(36))
    payload: Mapped[list[Any]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    source_cursor: Mapped[str | None] = mapped_column(String(200))
    checkpoint: Mapped[int] = mapped_column(Integer, default=0)
    accepted: Mapped[int] = mapped_column(Integer, default=0)
    rejected: Mapped[int] = mapped_column(Integer, default=0)
    duplicates: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(String(100))
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "connector_id"],
            ["ingestion_connectors.organization_id", "ingestion_connectors.id"],
        ),
    )


class Event(Owned, Base):
    __tablename__ = "canonical_events"
    connector_id: Mapped[str] = mapped_column(String(36))
    external_event_id: Mapped[str] = mapped_column(String(200))
    content_hash: Mapped[str] = mapped_column(String(64))
    source_system: Mapped[str] = mapped_column(String(100))
    case_id: Mapped[str] = mapped_column(String(200), index=True)
    activity: Mapped[str] = mapped_column(String(200), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    actor_id: Mapped[str | None] = mapped_column(String(200))
    department_id: Mapped[str | None] = mapped_column(String(200))
    entity_type: Mapped[str] = mapped_column(String(200))
    entity_id: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(50))
    event_metadata: Mapped[dict[str, Any]] = mapped_column(JSON)
    schema_version: Mapped[str] = mapped_column(String(10))
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "connector_id"],
            ["ingestion_connectors.organization_id", "ingestion_connectors.id"],
        ),
        UniqueConstraint("organization_id", "connector_id", "external_event_id"),
    )


class Quarantine(Owned, Base):
    __tablename__ = "ingestion_quarantine"
    job_id: Mapped[str] = mapped_column(String(36))
    row_index: Mapped[int] = mapped_column(Integer)
    record: Mapped[Any] = mapped_column(JSON)
    reasons: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "job_id"],
            ["ingestion_jobs.organization_id", "ingestion_jobs.id"],
        ),
        UniqueConstraint("job_id", "row_index"),
    )


class Receipt(Owned, Base):
    __tablename__ = "webhook_receipts"
    connector_id: Mapped[str] = mapped_column(String(36))
    delivery_id: Mapped[str] = mapped_column(String(100))
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "connector_id"],
            ["ingestion_connectors.organization_id", "ingestion_connectors.id"],
        ),
        UniqueConstraint("organization_id", "connector_id", "delivery_id"),
    )
