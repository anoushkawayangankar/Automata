"""Independent consistency checks for synthetic ERP outputs, including label separation."""

from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from app.simulation.generator import MODELS
from app.simulation.models import Status


def validate(
    data: dict[str, list[dict[str, Any]]], end_date: datetime
) -> dict[str, Any]:
    by_table = {table: {r["id"]: r for r in rows} for table, rows in data.items()}
    errors: list[str] = []
    for model in MODELS:
        table: Any = model.__table__
        for row in data[model.__tablename__]:
            for constraint in table.foreign_key_constraints:
                elements = list(constraint.elements)
                target = elements[0].column.table.name
                if target not in by_table:
                    continue
                values = {e.column.name: row[e.parent.name] for e in elements}
                if not any(
                    all(candidate.get(key) == value for key, value in values.items())
                    for candidate in [by_table[target].get(values.get("id", ""), {})]
                ):
                    errors.append(f"Foreign key violation in {table.name}")
    receipts: dict[str, int] = defaultdict(int)
    sales: dict[str, int] = defaultdict(int)
    received_products: dict[str, int] = defaultdict(int)
    for row in data["goods_receipts"]:
        receipts[row["purchase_order_item_id"]] += row["quantity"]
    for row in data["purchase_order_items"]:
        order = by_table["purchase_orders"][row["purchase_order_id"]]
        if (
            row["total"] != row["quantity"] * row["unit_price"]
            or order["total"] != row["total"]
        ):
            errors.append("Purchase order totals disagree")
        expected = 0 if order["status"] == Status.cancelled else row["quantity"]
        if receipts[row["id"]] != expected:
            errors.append("Receipt quantities disagree")
        received_products[row["product_id"]] += receipts[row["id"]]
    for row in data["invoice_items"]:
        if (
            row["total"] != row["quantity"] * row["unit_price"]
            or by_table["invoices"][row["invoice_id"]]["total"] != row["total"]
        ):
            errors.append("Invoice totals disagree")
    for row in data["payments"]:
        invoice = by_table["invoices"][row["invoice_id"]]
        if row["amount"] != invoice["total"] or invoice["status"] == Status.rejected:
            errors.append("Invalid payment")
    for row in data["sales_orders"]:
        if row["status"] == Status.completed:
            sales[row["product_id"]] += row["quantity"]
    for row in data["inventory"]:
        if (
            row["quantity"]
            != row["opening_quantity"] + row["received_quantity"] - row["sold_quantity"]
            or row["quantity"] < 0
            or sales[row["product_id"]] != row["sold_quantity"]
            or received_products[row["product_id"]] != row["received_quantity"]
        ):
            errors.append("Inventory reconciliation failed")
    cases: dict[str, list[dict[str, Any]]] = defaultdict(list)
    ledger: list[tuple[datetime, str, int]] = []
    receipt_map = by_table["goods_receipts"]
    for row in data["business_events"]:
        if (
            row["timestamp"].tzinfo is None
            or row["timestamp"] > end_date
            or row["duration_seconds"] < 0
        ):
            errors.append("Invalid event time")
        entity_tables = {
            "purchase_request": "purchase_requests",
            "purchase_order": "purchase_orders",
            "invoice": "invoices",
            "payment": "payments",
            "sales_order": "sales_orders",
        }
        target = by_table.get(entity_tables.get(row["entity_type"], ""), {}).get(
            row["entity_id"]
        )
        if (
            target is None
            or target["organization_id"] != row["organization_id"]
            or target["simulation_run_id"] != row["simulation_run_id"]
        ):
            errors.append("Invalid event entity reference")
        actor = by_table["employees"].get(row["actor_id"])
        if actor is None or actor["department_id"] != row["department_id"]:
            errors.append("Invalid event actor department")
        cases[row["case_id"]].append(row)
        if "anomaly" in str(row["event_metadata"]).lower():
            errors.append("Ground truth leaked into event features")
        if row["activity"] == "Goods received":
            receipt = receipt_map[row["event_metadata"]["receipt_id"]]
            product = by_table["purchase_order_items"][
                receipt["purchase_order_item_id"]
            ]["product_id"]
            ledger.append((row["timestamp"], product, receipt["quantity"]))
        if row["activity"] == "Inventory issued":
            sale = by_table["sales_orders"][row["entity_id"]]
            ledger.append((row["timestamp"], sale["product_id"], -sale["quantity"]))
    balances = {r["product_id"]: r["opening_quantity"] for r in data["inventory"]}
    for _, product, change in sorted(ledger):
        balances[product] += change
        if balances[product] < 0:
            errors.append("Negative historical inventory")
    for rows in cases.values():
        positions: dict[str, int] = {}
        for index, row in enumerate(rows):
            positions.setdefault(row["activity"], index)
        for before, after in [
            ("Purchase request created", "Purchase request reviewed"),
            ("Purchase request reviewed", "Purchase request approved"),
            ("Purchase request approved", "Purchase order created"),
            ("Purchase order sent", "Goods received"),
            ("Goods received", "Invoice received"),
            ("Invoice received", "Invoice validated"),
            ("Invoice approved", "Payment scheduled"),
            ("Payment scheduled", "Payment completed"),
            ("Sales order created", "Inventory issued"),
        ]:
            if (
                before in positions
                and after in positions
                and positions[before] > positions[after]
            ):
                errors.append("Invalid business transition order")
        if [r["timestamp"] for r in rows] != sorted(r["timestamp"] for r in rows):
            errors.append("Causal event order failed")
    return {
        "valid": not errors,
        "errors": sorted(set(errors)),
        "cases_checked": len(cases),
        "records_checked": sum(len(rows) for rows in data.values()),
        "validated_at": datetime.now(UTC).isoformat(),
    }
