"""Bounded source adapters; new ERP/REST adapters implement the same contract."""

import csv
import io
import json
from typing import Any, Protocol

from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.simulation.models import BusinessEvent, SimulationRun, Status
from app.simulation.service import serialize

MAX_BYTES = 10 * 1024 * 1024
MAX_RECORDS = 100000


class Source(Protocol):
    def validate(
        self, session: Session, organization: str, configuration: dict[str, Any]
    ) -> None: ...
    def retrieve(
        self,
        session: Session,
        organization: str,
        configuration: dict[str, Any],
        checkpoint: str,
        limit: int,
    ) -> tuple[list[Any], str]: ...


class Simulated:
    def validate(
        self, session: Session, organization: str, configuration: dict[str, Any]
    ) -> None:
        run = session.scalar(
            select(SimulationRun).where(
                SimulationRun.id == configuration.get("run_id"),
                SimulationRun.organization_id == organization,
                SimulationRun.status == Status.completed,
            )
        )
        if run is None:
            raise ValueError("Completed simulation run not found")

    def retrieve(
        self,
        session: Session,
        organization: str,
        configuration: dict[str, Any],
        checkpoint: str,
        limit: int,
    ) -> tuple[list[Any], str]:
        self.validate(session, organization, configuration)
        rows = session.scalars(
            select(BusinessEvent)
            .where(
                BusinessEvent.organization_id == organization,
                BusinessEvent.simulation_run_id == configuration["run_id"],
                BusinessEvent.id > checkpoint,
            )
            .order_by(BusinessEvent.id)
            .limit(limit)
        ).all()
        result = []
        for row in rows:
            record = jsonable_encoder(serialize(row))
            record["timestamp"] = (
                row.timestamp
                if row.timestamp.tzinfo
                else row.timestamp.replace(tzinfo=__import__("datetime").UTC)
            ).isoformat()
            record["external_event_id"] = row.id
            result.append(record)
        return result, rows[-1].id if rows else checkpoint


class FileSource:
    def validate(
        self, session: Session, organization: str, configuration: dict[str, Any]
    ) -> None:
        return None

    def retrieve(
        self,
        session: Session,
        organization: str,
        configuration: dict[str, Any],
        checkpoint: str,
        limit: int,
    ) -> tuple[list[Any], str]:
        raise ValueError("Upload a file or submit webhook records")


SOURCES: dict[str, Source] = {
    "simulated": Simulated(),
    "csv": FileSource(),
    "json": FileSource(),
    "webhook": FileSource(),
}


def parse(content: bytes, kind: str) -> list[Any]:
    if len(content) > MAX_BYTES:
        raise ValueError("File exceeds 10 MiB")
    text = content.decode("utf-8-sig", errors="strict")
    if kind == "csv":
        reader = csv.DictReader(io.StringIO(text), strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(
            reader.fieldnames
        ):
            raise ValueError("Missing or duplicate CSV headers")
        rows: list[Any] = []
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("CSV column count mismatch")
            rows.append(row)
            if len(rows) > MAX_RECORDS:
                raise ValueError("Record limit exceeded")
    elif kind in ("json", "webhook"):
        rows = json.loads(
            text,
            parse_constant=lambda value: (_ for _ in ()).throw(
                ValueError("Nonfinite JSON")
            ),
        )
        if not isinstance(rows, list):
            raise ValueError("Expected a JSON array")
    else:
        raise ValueError("Unsupported upload type")
    if len(rows) > MAX_RECORDS:
        raise ValueError("Record limit exceeded")
    return rows
