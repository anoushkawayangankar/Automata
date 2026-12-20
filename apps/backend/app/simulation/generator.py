"""Deterministic in-memory ERP generation, independent of persistence and wall-clock time."""

from collections import Counter
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import NAMESPACE_URL, uuid5

import numpy as np
from faker import Faker

from app.simulation import models as m
from app.simulation.schemas import SimulationConfig

ANOMALIES = (
    "duplicate_invoice",
    "invoice_amount_mismatch",
    "unusual_transaction_amount",
    "excessive_approval_delay",
    "supplier_delivery_delay",
    "inventory_shortage",
    "suspicious_repeated_transactions",
    "unusual_purchasing_pattern",
)
MODELS = [
    m.Department,
    m.Employee,
    m.Supplier,
    m.Customer,
    m.Product,
    m.Inventory,
    m.PurchaseRequest,
    m.PurchaseOrder,
    m.PurchaseOrderItem,
    m.GoodsReceipt,
    m.Invoice,
    m.InvoiceItem,
    m.Payment,
    m.SalesOrder,
    m.BusinessEvent,
    m.AnomalyLabel,
]


def generate(
    config: SimulationConfig, organization_id: str, run_id: str
) -> dict[str, list[dict[str, Any]]]:
    rng = np.random.default_rng(config.seed)
    fake = Faker("en_US")
    fake.seed_instance(config.seed)
    data: dict[str, list[dict[str, Any]]] = {
        model.__tablename__: [] for model in MODELS
    }
    start = datetime.combine(config.start_date, datetime.min.time(), UTC)
    end = datetime.combine(config.end_date, datetime.max.time(), UTC)

    def add(table: str, at: datetime = start, **values: Any) -> dict[str, Any]:
        row = {
            "id": str(uuid5(NAMESPACE_URL, f"{run_id}/{table}/{len(data[table])}")),
            "organization_id": organization_id,
            "simulation_run_id": run_id,
            "created_at": at,
            "updated_at": at,
            **values,
        }
        data[table].append(row)
        return row

    departments = [
        add(
            "departments",
            name=[
                "Procurement",
                "Finance",
                "Warehouse",
                "Production",
                "Sales",
                "Quality",
            ][i % 6]
            + f" {i + 1}",
            role=["buyer", "accountant", "receiver", "planner", "sales", "reviewer"][
                i % 6
            ],
        )
        for i in range(config.departments)
    ]
    employees = [
        add(
            "employees",
            name=fake.name(),
            role=departments[i % len(departments)]["role"],
            department_id=departments[i % len(departments)]["id"],
        )
        for i in range(config.employees)
    ]
    suppliers = [
        add("suppliers", name=f"Synthetic {fake.company()}")
        for _ in range(config.suppliers)
    ]
    customers = [
        add("customers", name=f"Synthetic {fake.company()}")
        for _ in range(config.customers)
    ]
    products = [
        add(
            "products",
            sku=f"PART-{i:05}",
            name=f"Manufacturing component {i + 1}",
            unit_price=Decimal(int(rng.integers(100, 50000))) / 100,
            currency="USD",
        )
        for i in range(config.products)
    ]
    inventory = {
        p["id"]: add(
            "inventory",
            product_id=p["id"],
            opening_quantity=1000,
            received_quantity=0,
            sold_quantity=0,
            quantity=1000,
        )
        for p in products
    }
    # Leave 110 days for the longest supported causal path; no event exceeds end_date.
    window = max(1, int((end - start - timedelta(days=110)).total_seconds()))
    for i in range(config.purchase_orders):
        at = start + timedelta(seconds=int(rng.integers(0, window)))
        product = products[int(rng.integers(len(products)))]
        supplier = suppliers[int(rng.integers(len(suppliers)))]
        actor = employees[int(rng.integers(len(employees)))]
        case_id = f"PROC-{i + 1:06}"
        anomaly = (
            ANOMALIES[int(rng.integers(len(ANOMALIES)))]
            if rng.random() < config.anomaly_frequency
            else None
        )
        quantity = int(rng.integers(5, 100))
        if anomaly == "unusual_transaction_amount":
            quantity *= 20
        if anomaly == "unusual_purchasing_pattern":
            product = products[-1]
            quantity = 1
        if anomaly == "suspicious_repeated_transactions":
            product, supplier, quantity = products[0], suppliers[0], 25
        amount = product["unit_price"] * quantity
        request = add(
            "purchase_requests",
            at,
            employee_id=actor["id"],
            product_id=product["id"],
            quantity=quantity,
            status=m.Status.approved,
        )
        entity_type, entity_id = "purchase_request", request["id"]
        previous = at

        # Events are invoked immediately within this case; no callback escapes the loop.
        def event(
            activity: str,
            hours: int | None = None,
            status: m.Status = m.Status.completed,
            **metadata: Any,
        ) -> None:
            nonlocal at, previous
            at += timedelta(
                hours=hours
                if hours is not None
                else int(rng.integers(1, config.workflow_delay_hours + 1))
            )
            department = (
                1
                if "Invoice" in activity or "Payment" in activity
                else 2
                if "Goods" in activity
                else 0
            )
            event_actor = employees[department % len(employees)]
            add(
                "business_events",
                at,
                case_id=case_id,  # noqa: B023
                activity=activity,
                timestamp=at,
                actor_id=event_actor["id"],
                department_id=event_actor["department_id"],
                entity_type=entity_type,  # noqa: B023
                entity_id=entity_id,  # noqa: B023
                status=status,
                duration_seconds=int((at - previous).total_seconds()),
                event_metadata=metadata,
            )
            previous = at

        event("Purchase request created", hours=0)
        event("Purchase request reviewed")
        # Rejected requests are additional cases; the configured PO count remains exact.
        if rng.random() < 0.03:
            rejected = add(
                "purchase_requests",
                at,
                employee_id=actor["id"],
                product_id=product["id"],
                quantity=quantity,
                status=m.Status.rejected,
            )
            saved_case, saved_entity = case_id, entity_id
            case_id, entity_id = f"REJECT-{i + 1:06}", rejected["id"]
            event("Purchase request created", hours=0)
            event("Purchase request reviewed")
            event("Purchase request rejected", status=m.Status.rejected)
            event("Case closed")
            case_id, entity_id = saved_case, saved_entity
        event(
            "Purchase request approved",
            hours=240 if anomaly == "excessive_approval_delay" else None,
        )
        order = add(
            "purchase_orders",
            at,
            number=f"PO-{i + 1:06}",
            purchase_request_id=request["id"],
            supplier_id=supplier["id"],
            total=amount,
            currency="USD",
            status=m.Status.completed,
        )
        entity_type, entity_id = "purchase_order", order["id"]
        item = add(
            "purchase_order_items",
            at,
            purchase_order_id=order["id"],
            product_id=product["id"],
            quantity=quantity,
            unit_price=product["unit_price"],
            total=amount,
            currency="USD",
        )
        event("Purchase order created")
        event("Purchase order sent")
        if rng.random() < 0.01 and anomaly is None:
            order["status"] = m.Status.cancelled
            event("Purchase order cancelled", status=m.Status.cancelled)
            event("Case closed")
            continue
        partial = rng.random() < 0.12
        first = max(1, quantity // 2) if partial else quantity
        receipt = add(
            "goods_receipts",
            at + timedelta(hours=720 if anomaly == "supplier_delivery_delay" else 48),
            purchase_order_item_id=item["id"],
            quantity=first,
        )
        event(
            "Goods received",
            hours=720 if anomaly == "supplier_delivery_delay" else 48,
            quantity=first,
            receipt_id=receipt["id"],
        )
        if first < quantity:
            receipt = add(
                "goods_receipts",
                at + timedelta(hours=48),
                purchase_order_item_id=item["id"],
                quantity=quantity - first,
            )
            event(
                "Goods received",
                hours=48,
                quantity=quantity - first,
                receipt_id=receipt["id"],
            )
        inv = inventory[product["id"]]
        inv["received_quantity"] += quantity
        inv["quantity"] += quantity
        invoice_price = product["unit_price"] + (
            Decimal("1.00") if anomaly == "invoice_amount_mismatch" else Decimal(0)
        )
        invoice = add(
            "invoices",
            at,
            number=f"INV-{i + 1:06}",
            purchase_order_id=order["id"],
            supplier_id=supplier["id"],
            total=invoice_price * quantity,
            currency="USD",
            status=m.Status.rejected
            if anomaly == "invoice_amount_mismatch"
            else m.Status.completed,
        )
        add(
            "invoice_items",
            at,
            invoice_id=invoice["id"],
            product_id=product["id"],
            quantity=quantity,
            unit_price=invoice_price,
            total=invoice_price * quantity,
            currency="USD",
        )
        entity_type, entity_id = "invoice", invoice["id"]
        event("Invoice received")
        event("Invoice validated")
        if anomaly == "duplicate_invoice":
            duplicate = add(
                "invoices",
                at,
                number=f"INV-{i + 1:06}-COPY",
                purchase_order_id=order["id"],
                supplier_id=supplier["id"],
                total=amount,
                currency="USD",
                status=m.Status.rejected,
            )
            add(
                "invoice_items",
                at,
                invoice_id=duplicate["id"],
                product_id=product["id"],
                quantity=quantity,
                unit_price=product["unit_price"],
                total=amount,
                currency="USD",
            )
            entity_id = duplicate["id"]
            event("Invoice received")
            event("Invoice flagged", status=m.Status.flagged)
            event("Invoice rejected", status=m.Status.rejected)
            entity_id = invoice["id"]
        if anomaly == "invoice_amount_mismatch":
            event("Invoice flagged", status=m.Status.flagged)
            event("Invoice rejected", status=m.Status.rejected)
        else:
            if amount > 10000:
                event("Additional approval requested")
                event("Additional approval completed")
            event("Invoice approved", status=m.Status.approved)
            event("Payment scheduled")
            if rng.random() < 0.08:
                event("Payment delayed", hours=120, status=m.Status.pending)
            payment = add(
                "payments",
                at,
                invoice_id=invoice["id"],
                amount=invoice["total"],
                currency="USD",
                status=m.Status.completed,
            )
            entity_type, entity_id = "payment", payment["id"]
            event("Payment completed")
        if anomaly is not None:
            add(
                "anomaly_labels",
                at,
                case_id=case_id,
                anomaly_type=anomaly,
                entity_type="purchase_order",
                entity_id=order["id"],
            )
        event("Case closed")
        # Sales occur after procurement within each case, consuming only available inventory.
        wanted = (
            inv["quantity"] + 1
            if anomaly == "inventory_shortage"
            else int(rng.integers(1, 20))
        )
        fulfilled = wanted <= inv["quantity"]
        sale = add(
            "sales_orders",
            at,
            customer_id=customers[int(rng.integers(len(customers)))]["id"],
            product_id=product["id"],
            quantity=wanted,
            total=product["unit_price"] * wanted,
            currency="USD",
            status=m.Status.completed if fulfilled else m.Status.pending,
        )
        case_id, entity_type, entity_id = f"SALE-{i + 1:06}", "sales_order", sale["id"]
        event("Sales order created")
        if fulfilled:
            inv["sold_quantity"] += wanted
            inv["quantity"] -= wanted
            event("Inventory issued", quantity=wanted)
            event("Sales order fulfilled")
        else:
            event(
                "Inventory shortage", status=m.Status.pending, requested_quantity=wanted
            )
    data["business_events"].sort(key=lambda row: (row["timestamp"], row["id"]))
    return data


def summarize(data: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    return {
        "counts": {k: len(v) for k, v in data.items()},
        "anomalies": dict(Counter(r["anomaly_type"] for r in data["anomaly_labels"])),
    }
