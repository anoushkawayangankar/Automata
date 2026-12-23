# Project context

## Purpose and evidence
Automata is an MIT-licensed, open-source enterprise automation platform owned by anoushkawayangankar at https://github.com/anoushkawayangankar/Automata. Its vision is to discover business processes, train machine learning models, generate intelligent workflows and execute them safely with human oversight. This document records requirements and future intent, not claims of implemented functionality. Use [CURRENT_STATE](CURRENT_STATE.md) for implementation evidence and [DECISIONS](DECISIONS.md) for constraints.

## Problem and target users
Business processes are fragmented across manual approvals, disconnected integration tools and opaque execution systems. Automata aims to connect discovery, intelligence, workflow design, execution and auditability in one governed platform. Intended users, inferred from that vision and the existing navigation, are operations/process analysts, procurement and finance teams, automation developers, ML engineers, enterprise administrators and approval/audit stakeholders. Formal user research and personas are not yet established.

## Functional requirements
- Maintain modular, typed components with explicit domain boundaries and tenant-aware business data.
- Start with an internal simulated manufacturing ERP, reproducible interconnected records and causally ordered historical event logs; no real or confidential enterprise data.
- Provide configurable simulation runs, alternate procurement paths, inventory/sales reconciliation, separate anomaly labels, progress/status, scoped browsing and CSV/JSON event exports.
- Subsequently ingest events and discover processes, identify bottlenecks and anomalies, forecast demand and predict workflow outcomes.
- Subsequently design and validate workflows, require approvals where appropriate, execute safely, support agents and integrations, and retain accountable execution/audit evidence.
- Provide an enterprise dashboard with honest current-state indicators; planned features must remain labelled as planned.
- Preserve prior functionality, enforce reproducible dependency installation and quality gates, and publish verified milestone commits without secrets or history rewriting.

Simulation, canonical ingestion and process discovery have implementations. Forecasting, workflow execution and governed agents remain future scope. Production identity, access control and deployment hardening remain required before external enterprise use.

## AI/ML objectives
Current process mining uses observed canonical events. Future objectives include anomaly detection, demand forecasting, workflow prediction and eventually supervised autonomous enterprise automation. Build evaluation pipelines, leakage-aware data preparation, repeatable benchmarks and versioned models before claiming model quality. Ground truth is separate from input features; split by time/case/run as appropriate and consider whether observed activities are available at prediction time. The process mining pipeline uses PM4Py and custom algorithms. Trained models, inference services and autonomous agents remain future scope.

## System architecture and stack
Modular monolith: Next.js/TypeScript/Tailwind dashboard → FastAPI versioned REST API → PostgreSQL via SQLAlchemy/psycopg; Redis connectivity is available. The simulation module separates models, schemas, generator, validation, transactional service, API and benchmark. One bounded in-process background thread performs generation; no durable worker queue exists. Tenant/run composite foreign keys enforce reference boundaries; queries scope reads to the organization configured for a development bearer key.

Python 3.12 target; FastAPI, Pydantic Settings, SQLAlchemy, Alembic, psycopg, Redis, Faker and NumPy; Next.js, React, TypeScript and Tailwind; uv/npm lockfiles; Pytest, Ruff, strict mypy, ESLint and TypeScript checks; Docker/Compose and GitHub Actions. Node 24 is configured for the frontend. PostgreSQL 17 and Redis 7 are used by Compose/CI. See [architecture](../architecture.md) and [simulation guide](../simulation-engine.md) for mechanics and operating limits.

## Fourteen-milestone planning map
The first four milestone definitions are now established; Milestone 4 is complete with passing implementation CI; release identifier v0.4.0 and verification are tracked in CURRENT_STATE.md. Before this context work, [the roadmap](../roadmap.md) contained six broad stages, not fourteen approved milestones. Rows 5–14 below remain a proposed expansion of its process-intelligence, workflow, agents/ML and hardening stages, provided to make the requested fourteen-part plan explicit. Their names, order and acceptance criteria require user approval; this document authorizes no implementation.

| # | Milestone | Status / intended outcome |
|---|---|---|
| 1 | Project Foundation | Completed: monorepo, API readiness, application shell, infrastructure and CI. |
| 2 | Enterprise Simulation Engine | Completed: fictional tenant-aware ERP, deterministic records/events, anomaly ground truth and dashboard. |
| 3 | Enterprise Data Ingestion Engine | Completed and released as v0.3.0 after authorization on 2026-12-22: simulated/CSV/JSON/webhook ingestion, canonical events, validation, quarantine, deduplication and recovery. No process mining. |
| 4 | Process Mining and Process Intelligence Engine | Authorized 2026-12-23 after Milestone 3 verification: process discovery, variants, conformance, bottlenecks, patterns and transparent screening; no trained ML or execution. |
| 5 | Integration Framework | Proposed connector contracts, controlled credentials, ingestion reliability and first approved external integration. |
| 6 | Automation Studio | Proposed workflow representation, editor, validation and versioning. |
| 7 | Safe Workflow Execution | Proposed durable execution, retries, idempotency, cancellation and recovery. |
| 8 | Human Approvals and Audit | Proposed approval policies, authorization checks and persisted audit evidence. |
| 9 | ML Data and Evaluation Foundation | Proposed reproducible feature/data contracts, leakage-aware splits and measured baselines. |
| 10 | Anomaly Detection | Proposed evaluated detection against held-out data and isolated labels. |
| 11 | Demand Forecasting | Proposed time-aware forecasting, baseline comparisons and uncertainty evaluation. |
| 12 | Workflow Prediction | Proposed next-activity/outcome/delay prediction with prediction-time-safe features. |
| 13 | Governed AI Agents | Proposed scoped tools, policy enforcement, human oversight and agent evaluations. |
| 14 | Enterprise Hardening and Release | Proposed reliability, performance, observability, retention, backup/restore, deployment and release readiness. |

Security controls must precede exposure even if their proposed milestone is listed after process intelligence. Dependencies may require revising this proposed order with the user.

## Long-term goals
A production-oriented platform that can progress from evidence-based process understanding to controlled intelligent execution; reproducible evaluations rather than fabricated metrics; integration and tenant boundaries suitable for later service extraction when justified; transparent approvals/auditability; maintainable open-source operation and documented recovery. These are targets, not production-readiness claims.

## Requirement update · 2026-12-22
The user explicitly authorizes Milestone 3 as Enterprise Data Ingestion Engine. This supersedes the earlier proposed Process Intelligence label; later milestone scopes/order still require approval. Milestone 4 is not authorized.

## Requirement update · 2026-12-23
The user authorizes Milestone 4 Process Mining and Process Intelligence Engine, conditional on verified Milestone 3. The prerequisite passed (CI 51104116208; local 32 regressions passed/three live skips). This supersedes the proposed identity/Automation Studio position for milestone 4; production identity remains a prerequisite before enterprise exposure regardless of future milestone numbering. Process mining now exists; earlier descriptions of it as future scope are historical. Milestone 5 remains unapproved.

## Independent Milestones 3 and 4 audit
Audit status is **VERIFIED WITH LIMITATIONS** for both development milestones. See [requirements traceability](../verification/requirements-traceability.md), [pipeline and browser verification](../verification/end-to-end-verification.md) and [security and licensing findings](../verification/security-audit.md). Milestone 5 awaits explicit approval and agreed scope.
