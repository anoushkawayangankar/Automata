# Enterprise data model

All tenant-owned tables contain organization_id, id, created_at and updated_at. All simulation records also contain simulation_run_id. Composite foreign keys require references to stay within both organization and run. Uniqueness covers tenant/run business numbers and product SKUs; inventory has one record per product per run. Indexes cover organization, run, reference columns, and case/time lookup. Money uses Decimal and NUMERIC(18,2), with explicit USD currency; quantities and financial values are nonnegative. Items enforce rounded quantity × unit price totals. Final inventory enforces opening + received − sold. Status is a database-constrained enumeration.

```mermaid
erDiagram
  ORGANIZATION ||--o{ SIMULATION_RUN : owns
  SIMULATION_RUN ||--o{ DEPARTMENT : contains
  DEPARTMENT ||--o{ EMPLOYEE : assigns
  EMPLOYEE ||--o{ PURCHASE_REQUEST : requests
  PRODUCT ||--o{ PURCHASE_REQUEST : requested
  PURCHASE_REQUEST ||--o| PURCHASE_ORDER : approved
  SUPPLIER ||--o{ PURCHASE_ORDER : fulfills
  PURCHASE_ORDER ||--|{ PURCHASE_ORDER_ITEM : contains
  PRODUCT ||--o{ PURCHASE_ORDER_ITEM : purchased
  PURCHASE_ORDER_ITEM ||--o{ GOODS_RECEIPT : delivered
  PURCHASE_ORDER ||--o{ INVOICE : billed
  SUPPLIER ||--o{ INVOICE : issues
  INVOICE ||--|{ INVOICE_ITEM : contains
  PRODUCT ||--o{ INVOICE_ITEM : billed
  INVOICE ||--o{ PAYMENT : settled
  PRODUCT ||--o{ INVENTORY : stocks
  CUSTOMER ||--o{ SALES_ORDER : orders
  PRODUCT ||--o{ SALES_ORDER : sold
  SIMULATION_RUN ||--o{ BUSINESS_EVENT : records
  EMPLOYEE ||--o{ BUSINESS_EVENT : performs
  DEPARTMENT ||--o{ BUSINESS_EVENT : responsible
  SIMULATION_RUN ||--o{ ANOMALY_LABEL : evaluates
```

There are 17 requested domain models plus a separate AnomalyLabel table. Organizations are shared across runs; all other business records are isolated snapshots. Event entity references are polymorphic, so the generator validator checks business references and tests enforce database references; polymorphic entity IDs are not SQL foreign keys. Invoice business numbers remain unique even for economic duplicates; duplicate invoices use a COPY suffix and identical order/supplier/lines. Simulated employees never authenticate. Models are internal ERP records, not integrations with any real company.

Migration 0002 explicitly creates the schema. It is independent of future model mutations. CI upgrades from the foundation, downgrades back to 0001, and re-upgrades before testing.
