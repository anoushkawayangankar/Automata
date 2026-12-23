# Automata

Open-source enterprise automation that will discover business processes, train models, generate workflows, and execute them with human oversight.

## Problem and current status
Business automation is fragmented across integration tools, manual approvals, and opaque execution systems. Automata aims to bring discovery, intelligence, workflow design, execution, and auditability into one modular platform.

Milestones 1 and 2 implement the application foundation and a tenant-aware internal simulated manufacturing ERP. It does not implement discovery, analytics, agents, training, workflow execution or production user authentication/authorization. Simulation access uses a development-only bearer key. Do not expose this foundation directly to enterprise traffic.

## Architecture and stack
A modular monolith: Next.js + TypeScript + Tailwind frontend → versioned FastAPI API → PostgreSQL via SQLAlchemy/psycopg and Redis. Python 3.12, Alembic, uv, Pytest, Ruff, mypy, Docker Compose, GitHub Actions. Domain directories reserve future boundaries without pretending to implement them. See [architecture](docs/architecture.md).

## Installation
Install Python 3.12, uv, Node.js 24, and Docker with Compose. Images support ARM64 and AMD64; no architecture is forced.

```sh
cp .env.example .env
# Replace the example database password; URL-encode it in DATABASE_URL.
docker compose up --build --wait
```

Open http://localhost:3000 and API docs at http://localhost:8000/docs. The migration job must succeed before the backend starts. Database and Redis data persist in named volumes. `docker compose down` preserves them; `docker compose down -v` deletes them.

## Local development
```sh
docker compose up -d postgres redis
cd apps/backend
uv sync --frozen --python 3.12
# Root .env is not automatically loaded from this directory:
# export DATABASE_URL and REDIS_URL for nondefault credentials.
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

In another terminal:
```sh
cd apps/frontend
npm ci
npm run dev
```

`NEXT_PUBLIC_API_URL` defaults to http://localhost:8000 and is set at frontend build time. `CORS_ORIGINS` is a JSON list of explicit browser origins. GET `/api/v1/health` is liveness; GET `/api/v1/readiness` executes `SELECT 1` and Redis `PING`, returning 503 if either fails. No dependency credentials or error details are returned. Interactive API documentation is available at `/docs`.

## Testing
```sh
cd apps/backend
uv run pytest -m 'not integration'
RUN_INTEGRATION=1 uv run pytest -m integration
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run alembic upgrade head
```

```sh
cd apps/frontend
npm run lint
npm run typecheck
npm run build
```

```sh
docker compose up --build --wait --wait-timeout 240
curl --fail http://localhost:8000/api/v1/readiness
```

CI runs these quality gates, real service connectivity, migrations, and a full Compose smoke test. Lockfiles are committed; use `uv sync --frozen` and `npm ci` for reproducibility. Never commit `.env` or enterprise data.

## Verified local results
Python 3.12.14: 10 backend tests passed, one live integration test skipped. Frontend lint, TypeScript check, and production build passed. Docker is not installed locally; live connectivity, migration execution, container builds, and Compose smoke checks subsequently passed in [GitHub Actions](https://github.com/anoushkawayangankar/Automata/actions/runs/50635121899). One upstream Starlette/httpx deprecation warning is present. See [milestone evidence](docs/milestones/01-foundation.md).

## Roadmap
See [roadmap](docs/roadmap.md). Milestone 2 is implemented; see [simulation engine](docs/simulation-engine.md), [data model](docs/data-model.md), [event schema](docs/event-schema.md), [anomalies](docs/anomaly-generation.md) and [milestone evidence](docs/milestones/02-enterprise-simulation.md). Milestone 3 requires explicit approval.

MIT licensed. Repository: https://github.com/anoushkawayangankar/Automata

## Enterprise Simulation
Enable SIMULATION_ENABLED and set a locally generated SIMULATION_API_KEY (at least 32 characters) in the backend environment. Compose forwards these from .env. All simulation reads/writes/exports require the key; no public tenant-data endpoints exist. Open Enterprise Simulation in the dashboard and enter the key, which stays in browser memory. Use the small profile for a quick run or defaults for 5,000 purchase orders. Run `uv run python -m app.simulation.benchmark` from apps/backend to reproduce the default measured data validation. The configured organization is fictional; employees are not login users. See the simulation guide for endpoint examples and limitations.

Milestone 2 verification: 20 local tests passed (two live checks deferred), strict backend lint/format/types and frontend lint/types/build passed. CI verified live default-dataset persistence, migration round trip and Docker Compose smoke checks; see the milestone evidence linked above.

## Resuming development
Read [AGENTS.md](AGENTS.md) and all [project context files](docs/context/PROJECT_CONTEXT.md), beginning with [current state](docs/context/CURRENT_STATE.md). [Decisions](docs/context/DECISIONS.md), [session history](docs/context/SESSION_LOG.md) and [next steps](docs/context/NEXT_STEPS.md) preserve evidence and pending work independently of conversation history. Milestones 1–3 are complete; Milestone 4 process intelligence is complete with passing CI (release identifier v0.4.0); later work requires approval.

## Enterprise Data Ingestion (Milestone 3)
The Integrations panel supports simulated enterprise events, CSV, JSON and authenticated inbound webhooks. See [ingestion guide](docs/ingestion-engine.md), [connector contract](docs/connector-interface.md) and [milestone evidence](docs/milestones/03-data-ingestion.md). APIs use the existing opt-in development bearer key and tenant scope. Run `uv run python -m app.ingestion.benchmark` from apps/backend for reproducible local measurements. No real enterprise integration or process mining is implemented.

Milestone 3 is released as v0.3.0. [Release CI](https://github.com/anoushkawayangankar/Automata/actions/runs/51103299533) passed all jobs and 35 backend tests, including concurrent ingestion on PostgreSQL. Local 5000-event benchmarks and caveats are recorded in [milestone evidence](docs/milestones/03-data-ingestion.md).

## Process Intelligence (Milestone 4)
The Process Intelligence panel discovers observed DFGs, variants, elapsed bottlenecks, contiguous patterns and heuristic activity/workflow opportunities from ingested canonical events. PM4Py provides Inductive Miner, Petri nets/PNML and held-out conformance. React Flow provides interactive graph inspection. Read the [engine guide](docs/process-mining-engine.md), [algorithms](docs/process-discovery-algorithms.md), [conformance definitions](docs/conformance-analysis.md), [scoring formula](docs/automation-opportunity-scoring.md) and [verified evidence](docs/milestones/04-process-mining.md). No trained ML models, autonomous agents or recommendation execution are included. PM4Py is an AGPL-3.0 dependency with its own license; the root MIT notice does not replace third-party license terms.

Milestone 4 implementation [CI 51304336032](https://github.com/anoushkawayangankar/Automata/actions/runs/51304336032) passed 45 backend tests and all frontend, migration and Compose checks. See milestone evidence for held-out sample limits and actual benchmark results.

## Independent Milestones 3 and 4 audit
Audit status is **VERIFIED WITH LIMITATIONS** for both development milestones. See [requirements traceability](docs/verification/requirements-traceability.md), [pipeline and browser verification](docs/verification/end-to-end-verification.md) and [security and licensing findings](docs/verification/security-audit.md). Milestone 5 awaits explicit approval and agreed scope.
