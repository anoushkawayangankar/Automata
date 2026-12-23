import hashlib
import json
import re
from datetime import UTC, datetime
from typing import Any, Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Canonical(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal["1.0"] = "1.0"
    external_event_id: str = Field(min_length=1, max_length=200)
    case_id: str = Field(min_length=1, max_length=200)
    activity: str = Field(min_length=1, max_length=200)
    timestamp: datetime
    actor_id: str | None = Field(default=None, max_length=200)
    department_id: str | None = Field(default=None, max_length=200)
    entity_type: str = Field(min_length=1, max_length=200)
    entity_id: str = Field(min_length=1, max_length=200)
    status: str = Field(min_length=1, max_length=50)
    event_metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator(
        "activity", "case_id", "entity_type", "entity_id", "status", "external_event_id"
    )
    @classmethod
    def safe_text(cls, value: str) -> str:
        if not value.strip() or any(ord(c) < 32 for c in value):
            raise ValueError("Blank or control characters are not allowed")
        return value


def normalize(
    raw: Any,
    mapping: dict[str, str],
    organization: str,
    timezone: str | None = None,
    activities: dict[str, str] | None = None,
) -> tuple[Canonical, str]:
    if not isinstance(raw, dict):
        raise TypeError("Record must be an object")
    values: dict[str, Any] = {
        key: raw.get(mapping.get(key, key))
        for key in Canonical.model_fields
        if mapping.get(key, key) in raw
    }
    supplied_org = raw.get(mapping.get("organization_id", "organization_id"))
    if supplied_org is not None and supplied_org != organization:
        raise ValueError("Organization mismatch")
    if "event_metadata" not in values:
        values["event_metadata"] = raw.get("metadata", {})
    if isinstance(values.get("event_metadata"), str):
        values["event_metadata"] = json.loads(str(values["event_metadata"]))
    stamp = values.get("timestamp")
    if not isinstance(stamp, str):
        raise TypeError("Timestamp must be an ISO string")
    parsed = datetime.fromisoformat(stamp)
    if parsed.tzinfo is None:
        if not timezone:
            raise ValueError("Naive timestamp requires explicit source timezone")
        zone = ZoneInfo(timezone)
        parsed = parsed.replace(tzinfo=zone)
        if (
            parsed.fold != 0
            or parsed.replace(fold=1).utcoffset() != parsed.utcoffset()
            or parsed.astimezone(UTC).astimezone(zone).replace(tzinfo=None)
            != parsed.replace(tzinfo=None)
        ):
            raise ValueError("Ambiguous or nonexistent local time; supply an offset")
    values["timestamp"] = parsed.astimezone(UTC)
    if isinstance(values.get("activity"), str):
        name = re.sub(r"\s+", " ", str(values["activity"]).strip())
        values["activity"] = (activities or {}).get(name, name)
    metadata = values.get("event_metadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("currency"), str):
        metadata = dict(metadata)
        currency = metadata["currency"].upper()
        if currency in {"USD", "EUR", "GBP", "INR", "JPY"}:
            metadata["currency"] = currency
        values["event_metadata"] = metadata
    for identifier in (
        "external_event_id",
        "case_id",
        "entity_id",
        "actor_id",
        "department_id",
    ):
        if type(values.get(identifier)) is int:
            values[identifier] = str(values[identifier])
    if "external_event_id" not in values:
        for alias in ("event_id", "id"):
            if isinstance(raw.get(alias), str):
                values["external_event_id"] = raw[alias]
                break
    for optional in ("actor_id", "department_id"):
        if values.get(optional) == "":
            values[optional] = None
    # IDs are required: identical no-ID records can be distinct genuine events.
    event = Canonical.model_validate(values)
    digest = hashlib.sha256(
        json.dumps(
            event.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
    ).hexdigest()
    return event, digest
