"""Case/source namespace, stable timestamp ties and explicit quality diagnostics."""

from collections import defaultdict
from datetime import UTC, datetime
from itertools import pairwise
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.ingestion.models import Event
from app.mining.schemas import AnalysisConfig


def retrieve(
    session: Session, organization: str, config: AnalysisConfig
) -> list[dict[str, Any]]:
    conditions = [Event.organization_id == organization]
    if config.connector_id:
        conditions.append(Event.connector_id == config.connector_id)
    if config.source_system:
        conditions.append(Event.source_system == config.source_system)
    case_column = getattr(Event, config.case_field)
    counts = (
        select(
            Event.connector_id.label("connector"),
            case_column.label("case_value"),
            func.count().label("case_count"),
        )
        .where(*conditions)
        .group_by(Event.connector_id, case_column)
        .subquery()
    )
    query = (
        select(Event, counts.c.case_count)
        .join(
            counts,
            and_(
                Event.connector_id == counts.c.connector,
                case_column == counts.c.case_value,
            ),
        )
        .where(*conditions)
    )
    if config.start:
        query = query.where(Event.timestamp >= config.start.astimezone(UTC))
    if config.end:
        query = query.where(Event.timestamp < config.end.astimezone(UTC))
    if config.department_id:
        query = query.where(Event.department_id == config.department_id)
    if config.activities:
        query = query.where(Event.activity.in_(config.activities))
    rows: Any = session.execute(
        query.order_by(Event.timestamp, Event.external_event_id, Event.id).limit(
            config.max_events + 1
        )
    ).all()
    if len(rows) > config.max_events:
        raise ValueError(
            "Filtered source exceeds configured event limit; narrow filters"
        )
    result = [
        {
            "id": r.id,
            "organization_id": r.organization_id,
            "connector_id": r.connector_id,
            "source_system": r.source_system,
            "external_event_id": r.external_event_id,
            "case_id": getattr(r, config.case_field),
            "activity": r.activity,
            "timestamp": r.timestamp,
            "department_id": r.department_id,
            "status": r.status,
            "original_case_count": int(count),
        }
        for r, count in rows
    ]
    if result:
        totals = session.execute(
            select(func.count(), func.sum(counts.c.case_count))
        ).one()
        result[0]["source_scope_cases"] = int(totals[0])
        result[0]["source_scope_events"] = int(totals[1] or 0)
    return result


def prepare(
    records: list[dict[str, Any]], config: AnalysisConfig
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    cases: dict[str, list[dict[str, Any]]] = defaultdict(list)
    quality: dict[str, Any] = {
        "input_events": len(records),
        "invalid_events": [],
        "filtered_events": 0,
        "partial_cases": [],
        "completion_unknown_cases": 0,
        "incomplete_cases": [],
        "timestamp_ties": 0,
        "timezone_assumption": "SQLite naive database timestamps represent UTC; external ingestion requires explicit timezone",
    }
    original: dict[str, int] = defaultdict(int)
    for row in records:
        key = str(
            (row.get("organization_id"), row.get("connector_id"), row.get("case_id"))
        )
        if "original_case_count" in row:
            original[key] = row["original_case_count"]
        else:
            original[key] += 1
        try:
            at = row["timestamp"]
            if isinstance(at, str):
                at = datetime.fromisoformat(at)
            if (
                not isinstance(at, datetime)
                or not isinstance(row.get("activity"), str)
                or not row["activity"].strip()
                or not row.get("case_id")
            ):
                raise ValueError
            at = at.replace(tzinfo=UTC) if at.tzinfo is None else at.astimezone(UTC)
            if (
                (config.start and at < config.start)
                or (config.end and at >= config.end)
                or (
                    config.department_id
                    and row.get("department_id") != config.department_id
                )
                or (config.activities and row["activity"] not in config.activities)
            ):
                quality["filtered_events"] += 1
                continue
            cases[key].append(dict(row, timestamp=at, case_key=key))
        except (ValueError, KeyError, TypeError):
            quality["invalid_events"].append(
                {
                    "event_id": row.get("id"),
                    "reason": "missing/invalid case, activity or timestamp",
                }
            )
    for key, trace in cases.items():
        trace.sort(
            key=lambda r: (
                r["timestamp"],
                str(r.get("external_event_id", r.get("id", ""))),
                str(r.get("id", "")),
            )
        )
        quality["timestamp_ties"] += sum(
            a["timestamp"] == b["timestamp"] for a, b in pairwise(trace)
        )
        if len(trace) != original[key]:
            quality["partial_cases"].append(key)
        if not config.terminal_activities:
            quality["completion_unknown_cases"] += 1
        elif trace[-1]["activity"] not in config.terminal_activities:
            quality["incomplete_cases"].append(key)
    quality["selected_events"] = sum(map(len, cases.values()))
    quality["selected_cases"] = len(cases)
    quality["source_scope_cases"] = (
        records[0].get("source_scope_cases", len(original)) if records else 0
    )
    quality["source_scope_events"] = (
        records[0].get("source_scope_events", len(records)) if records else 0
    )
    quality["filtered_events"] += quality["source_scope_events"] - len(records)
    quality["fully_filtered_cases"] = quality["source_scope_cases"] - len(cases)
    return dict(sorted(cases.items())), quality


def dataframe(cases: dict[str, list[dict[str, Any]]]) -> Any:
    import pandas as pd

    return pd.DataFrame(
        [
            {
                "case:concept:name": key,
                "concept:name": r["activity"],
                "time:timestamp": r["timestamp"],
                "event_id": r.get("id"),
            }
            for key, trace in cases.items()
            for r in trace
        ]
    )
