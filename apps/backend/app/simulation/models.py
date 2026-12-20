"""Tenant-owned internal ERP records. Composite references prevent cross-tenant links."""

from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from app.resources import Base


class Status(StrEnum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"
    completed = "completed"
    flagged = "flagged"
    running = "running"
    failed = "failed"


class Record:
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class Organization(Record, Base):
    __tablename__ = "organizations"
    name: Mapped[str] = mapped_column(String(200), unique=True)


class Owned(Record):
    organization_id: Mapped[str] = mapped_column(String(36), index=True)

    @declared_attr.directive
    def __table_args__(cls) -> tuple[Any, ...]:
        return (
            ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
            UniqueConstraint("organization_id", "id"),
        )


class SimulationRun(Owned, Base):
    __tablename__ = "simulation_runs"
    status: Mapped[Status] = mapped_column(
        Enum(Status, native_enum=False, create_constraint=True), default=Status.pending
    )
    configuration: Mapped[dict[str, Any]] = mapped_column(JSON)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(String(200))
    progress: Mapped[int] = mapped_column(Integer, default=0)


class RunOwned(Owned):
    simulation_run_id: Mapped[str] = mapped_column(String(36), index=True)


class Department(RunOwned, Base):
    __tablename__ = "departments"
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(200))
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
    )


class Employee(RunOwned, Base):
    __tablename__ = "employees"
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(200))
    department_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "department_id"],
            [
                "departments.organization_id",
                "departments.simulation_run_id",
                "departments.id",
            ],
        ),
    )


class Supplier(RunOwned, Base):
    __tablename__ = "suppliers"
    name: Mapped[str] = mapped_column(String(200))
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
    )


class Customer(RunOwned, Base):
    __tablename__ = "customers"
    name: Mapped[str] = mapped_column(String(200))
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
    )


class Product(RunOwned, Base):
    __tablename__ = "products"
    sku: Mapped[str] = mapped_column(String(200))
    name: Mapped[str] = mapped_column(String(200))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        CheckConstraint("unit_price >= 0", name="ck_products_unit_price_nonnegative"),
        UniqueConstraint("organization_id", "simulation_run_id", "sku"),
    )


class Inventory(RunOwned, Base):
    __tablename__ = "inventory"
    opening_quantity: Mapped[int] = mapped_column(Integer)
    received_quantity: Mapped[int] = mapped_column(Integer)
    sold_quantity: Mapped[int] = mapped_column(Integer)
    quantity: Mapped[int] = mapped_column(Integer)
    product_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "product_id"],
            ["products.organization_id", "products.simulation_run_id", "products.id"],
        ),
        CheckConstraint(
            "opening_quantity >= 0", name="ck_inventory_opening_quantity_nonnegative"
        ),
        CheckConstraint(
            "received_quantity >= 0", name="ck_inventory_received_quantity_nonnegative"
        ),
        CheckConstraint(
            "sold_quantity >= 0", name="ck_inventory_sold_quantity_nonnegative"
        ),
        CheckConstraint("quantity >= 0", name="ck_inventory_quantity_nonnegative"),
        UniqueConstraint("organization_id", "simulation_run_id", "product_id"),
        CheckConstraint(
            "quantity = opening_quantity + received_quantity - sold_quantity",
            name="ck_inventory_balance",
        ),
    )


class PurchaseRequest(RunOwned, Base):
    __tablename__ = "purchase_requests"
    status: Mapped[Status] = mapped_column(
        Enum(Status, native_enum=False, create_constraint=True)
    )
    quantity: Mapped[int] = mapped_column(Integer)
    employee_id: Mapped[str] = mapped_column(String(36), index=True)
    product_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "employee_id"],
            [
                "employees.organization_id",
                "employees.simulation_run_id",
                "employees.id",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "product_id"],
            ["products.organization_id", "products.simulation_run_id", "products.id"],
        ),
        CheckConstraint(
            "quantity >= 0", name="ck_purchase_requests_quantity_nonnegative"
        ),
    )


class PurchaseOrder(RunOwned, Base):
    __tablename__ = "purchase_orders"
    number: Mapped[str] = mapped_column(String(200))
    status: Mapped[Status] = mapped_column(
        Enum(Status, native_enum=False, create_constraint=True)
    )
    total: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    purchase_request_id: Mapped[str] = mapped_column(String(36), index=True)
    supplier_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "purchase_request_id"],
            [
                "purchase_requests.organization_id",
                "purchase_requests.simulation_run_id",
                "purchase_requests.id",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "supplier_id"],
            [
                "suppliers.organization_id",
                "suppliers.simulation_run_id",
                "suppliers.id",
            ],
        ),
        CheckConstraint("total >= 0", name="ck_purchase_orders_total_nonnegative"),
        UniqueConstraint("organization_id", "simulation_run_id", "number"),
    )


class PurchaseOrderItem(RunOwned, Base):
    __tablename__ = "purchase_order_items"
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    total: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    purchase_order_id: Mapped[str] = mapped_column(String(36), index=True)
    product_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "purchase_order_id"],
            [
                "purchase_orders.organization_id",
                "purchase_orders.simulation_run_id",
                "purchase_orders.id",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "product_id"],
            ["products.organization_id", "products.simulation_run_id", "products.id"],
        ),
        CheckConstraint(
            "quantity >= 0", name="ck_purchase_order_items_quantity_nonnegative"
        ),
        CheckConstraint(
            "unit_price >= 0", name="ck_purchase_order_items_unit_price_nonnegative"
        ),
        CheckConstraint("total >= 0", name="ck_purchase_order_items_total_nonnegative"),
        CheckConstraint(
            "total = round(quantity * unit_price, 2)",
            name="ck_purchase_order_items_total",
        ),
    )


class GoodsReceipt(RunOwned, Base):
    __tablename__ = "goods_receipts"
    quantity: Mapped[int] = mapped_column(Integer)
    purchase_order_item_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "purchase_order_item_id"],
            [
                "purchase_order_items.organization_id",
                "purchase_order_items.simulation_run_id",
                "purchase_order_items.id",
            ],
        ),
        CheckConstraint("quantity >= 0", name="ck_goods_receipts_quantity_nonnegative"),
    )


class Invoice(RunOwned, Base):
    __tablename__ = "invoices"
    number: Mapped[str] = mapped_column(String(200))
    status: Mapped[Status] = mapped_column(
        Enum(Status, native_enum=False, create_constraint=True)
    )
    total: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    purchase_order_id: Mapped[str] = mapped_column(String(36), index=True)
    supplier_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "purchase_order_id"],
            [
                "purchase_orders.organization_id",
                "purchase_orders.simulation_run_id",
                "purchase_orders.id",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "supplier_id"],
            [
                "suppliers.organization_id",
                "suppliers.simulation_run_id",
                "suppliers.id",
            ],
        ),
        CheckConstraint("total >= 0", name="ck_invoices_total_nonnegative"),
        UniqueConstraint("organization_id", "simulation_run_id", "number"),
    )


class InvoiceItem(RunOwned, Base):
    __tablename__ = "invoice_items"
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    total: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    invoice_id: Mapped[str] = mapped_column(String(36), index=True)
    product_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "invoice_id"],
            ["invoices.organization_id", "invoices.simulation_run_id", "invoices.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "product_id"],
            ["products.organization_id", "products.simulation_run_id", "products.id"],
        ),
        CheckConstraint("quantity >= 0", name="ck_invoice_items_quantity_nonnegative"),
        CheckConstraint(
            "unit_price >= 0", name="ck_invoice_items_unit_price_nonnegative"
        ),
        CheckConstraint("total >= 0", name="ck_invoice_items_total_nonnegative"),
        CheckConstraint(
            "total = round(quantity * unit_price, 2)", name="ck_invoice_items_total"
        ),
    )


class Payment(RunOwned, Base):
    __tablename__ = "payments"
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    status: Mapped[Status] = mapped_column(
        Enum(Status, native_enum=False, create_constraint=True)
    )
    invoice_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "invoice_id"],
            ["invoices.organization_id", "invoices.simulation_run_id", "invoices.id"],
        ),
        CheckConstraint("amount >= 0", name="ck_payments_amount_nonnegative"),
    )


class SalesOrder(RunOwned, Base):
    __tablename__ = "sales_orders"
    quantity: Mapped[int] = mapped_column(Integer)
    total: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    status: Mapped[Status] = mapped_column(
        Enum(Status, native_enum=False, create_constraint=True)
    )
    customer_id: Mapped[str] = mapped_column(String(36), index=True)
    product_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "customer_id"],
            [
                "customers.organization_id",
                "customers.simulation_run_id",
                "customers.id",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "product_id"],
            ["products.organization_id", "products.simulation_run_id", "products.id"],
        ),
        CheckConstraint("quantity >= 0", name="ck_sales_orders_quantity_nonnegative"),
        CheckConstraint("total >= 0", name="ck_sales_orders_total_nonnegative"),
    )


class BusinessEvent(RunOwned, Base):
    __tablename__ = "business_events"
    case_id: Mapped[str] = mapped_column(String(200))
    activity: Mapped[str] = mapped_column(String(200))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    entity_type: Mapped[str] = mapped_column(String(200))
    entity_id: Mapped[str] = mapped_column(String(200))
    status: Mapped[Status] = mapped_column(
        Enum(Status, native_enum=False, create_constraint=True)
    )
    duration_seconds: Mapped[int] = mapped_column(Integer)
    event_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    actor_id: Mapped[str] = mapped_column(String(36), index=True)
    department_id: Mapped[str] = mapped_column(String(36), index=True)
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "actor_id"],
            [
                "employees.organization_id",
                "employees.simulation_run_id",
                "employees.id",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id", "department_id"],
            [
                "departments.organization_id",
                "departments.simulation_run_id",
                "departments.id",
            ],
        ),
        CheckConstraint(
            "duration_seconds >= 0",
            name="ck_business_events_duration_seconds_nonnegative",
        ),
        Index(
            "ix_events_case_time",
            "organization_id",
            "simulation_run_id",
            "case_id",
            "timestamp",
        ),
    )


class AnomalyLabel(RunOwned, Base):
    __tablename__ = "anomaly_labels"
    case_id: Mapped[str] = mapped_column(String(200))
    anomaly_type: Mapped[str] = mapped_column(String(200))
    entity_type: Mapped[str] = mapped_column(String(200))
    entity_id: Mapped[str] = mapped_column(String(200))
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "simulation_run_id", "id"),
        ForeignKeyConstraint(
            ["organization_id", "simulation_run_id"],
            ["simulation_runs.organization_id", "simulation_runs.id"],
        ),
    )
