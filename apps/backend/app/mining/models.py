from typing import Any

from sqlalchemy import JSON, ForeignKeyConstraint, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.resources import Base
from app.simulation.models import Owned


class Analysis(Owned, Base):
    __tablename__ = "process_analyses"
    status: Mapped[str] = mapped_column(String(20), default="pending")
    configuration: Mapped[dict[str, Any]] = mapped_column(JSON)
    results: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(String(200))
    progress: Mapped[int] = mapped_column(default=0)


class ModelVersion(Owned, Base):
    __tablename__ = "process_model_versions"
    analysis_id: Mapped[str] = mapped_column(String(36))
    version: Mapped[int] = mapped_column(default=1)
    representation: Mapped[dict[str, Any]] = mapped_column(JSON)
    pnml: Mapped[str] = mapped_column(Text)
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("analysis_id", "version"),
        ForeignKeyConstraint(
            ["organization_id", "analysis_id"],
            ["process_analyses.organization_id", "process_analyses.id"],
        ),
    )
