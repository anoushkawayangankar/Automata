from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SimulationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: int = Field(default=42, ge=0, le=2**32 - 1)
    start_date: date = date(2025, 1, 1)
    end_date: date = date(2025, 12, 31)
    departments: int = Field(default=6, ge=1, le=20)
    employees: int = Field(default=100, ge=1, le=500)
    suppliers: int = Field(default=50, ge=1, le=200)
    customers: int = Field(default=200, ge=1, le=1000)
    products: int = Field(default=500, ge=1, le=2000)
    purchase_orders: int = Field(default=5000, ge=1, le=10000)
    anomaly_frequency: float = Field(default=0.08, ge=0, le=0.5)
    workflow_delay_hours: int = Field(default=24, ge=1, le=48)

    @model_validator(mode="after")
    def valid_period(self) -> "SimulationConfig":
        days = (self.end_date - self.start_date).days
        if days < 120 or days > 730:
            raise ValueError("Historical range must span 120 to 730 days")
        if self.employees < self.departments:
            raise ValueError("Each department needs at least one employee")
        return self

    @classmethod
    def small(cls, **overrides: Any) -> "SimulationConfig":
        return cls(
            **(
                {
                    "departments": 3,
                    "employees": 9,
                    "suppliers": 4,
                    "customers": 8,
                    "products": 10,
                    "purchase_orders": 40,
                }
                | overrides
            )
        )


class RunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    status: str
    progress: int
    configuration: dict[str, Any]
    summary: dict[str, Any]
    error: str | None


ResourceName = Literal[
    "departments",
    "suppliers",
    "customers",
    "products",
    "purchase-orders",
    "invoices",
    "inventory",
    "business-events",
]


class Page(BaseModel):
    items: list[dict[str, Any]]
    total: int
    limit: int
    offset: int
