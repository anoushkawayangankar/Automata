from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AnalysisConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reference_model_id: str | None = Field(default=None, max_length=36)
    connector_id: str | None = Field(default=None, max_length=36)
    source_system: str | None = Field(default=None, max_length=100)
    department_id: str | None = Field(default=None, max_length=200)
    activities: list[str] = Field(default_factory=list, max_length=100)
    start: datetime | None = None
    end: datetime | None = None
    case_field: Literal["case_id", "entity_id"] = "case_id"
    activity_field: Literal["activity"] = "activity"
    timestamp_field: Literal["timestamp"] = "timestamp"
    terminal_activities: list[str] = Field(default_factory=list, max_length=100)
    min_frequency: int = Field(default=1, ge=1, le=50000)
    min_probability: float = Field(default=0, ge=0, le=1)
    noise_threshold: float = Field(default=0, ge=0, le=0.5)
    holdout_fraction: float = Field(default=0.2, ge=0.1, le=0.5)
    min_support: float = Field(default=0.1, gt=0, le=1)
    max_pattern_length: int = Field(default=4, ge=2, le=8)
    max_events: int = Field(default=50000, ge=2, le=50000)
    max_conformance_cases: int = Field(default=100, ge=1, le=200)
    alignments: bool = False
    weights: dict[str, float] = Field(
        default_factory=lambda: {
            "frequency": 1.0,
            "repetition": 1.0,
            "standardization": 1.0,
            "waiting": 1.0,
            "exceptions": 1.0,
            "rework": 1.0,
        }
    )
    hypothetical_wait_reduction: float = Field(default=0.25, ge=0, le=1)

    @model_validator(mode="after")
    def valid(self) -> "AnalysisConfig":
        for stamp in (self.start, self.end):
            if stamp and stamp.tzinfo is None:
                raise ValueError("Date filters require timezone offsets")
        if self.start and self.end and self.start >= self.end:
            raise ValueError("start must be before end")
        if (
            set(self.weights)
            != {
                "frequency",
                "repetition",
                "standardization",
                "waiting",
                "exceptions",
                "rework",
            }
            or any(not 0 <= v <= 10 for v in self.weights.values())
            or sum(self.weights.values()) == 0
        ):
            raise ValueError(
                "Supply all six nonnegative weights (0–10), with positive total"
            )
        return self


class RunView(BaseModel):
    data: dict[str, Any]


class Page(BaseModel):
    items: list[dict[str, Any]]
    total: int
    limit: int
    offset: int
