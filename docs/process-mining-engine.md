# Process mining engine

## Architecture
```mermaid
flowchart LR
  C[Canonical events / tenant scope] --> P[Filters, UTC ordering, provenance and quality]
  P --> D[Custom DFG / variants / contiguous patterns]
  P --> S[Whole-case discovery / holdout split]
  S --> I[PM4Py Inductive Miner]
  I --> M[Process tree / Petri net / PNML]
  M --> R[Bounded conformance on holdout or explicit comparison]
  D --> B[Elapsed-time bottlenecks]
  B --> O[Transparent opportunity scoring]
  D --> A[Versioned analysis results]
  R --> A
  O --> A
  M --> A
  A --> U[FastAPI / React Flow dashboard / exports]
```

app/mining separates preparation, discovery, library integration, performance, patterns, opportunities, orchestration, persistence, API and benchmark. Pandas prepares PM4Py-compatible case:concept:name, concept:name and time:timestamp columns. NumPy computes descriptive statistics. NetworkX records connectivity; custom counters perform DFG discovery. No new service or infrastructure is introduced.

Canonical events from either simulation ingestion or external connectors remain tenant scoped. Model runs snapshot case event identifiers, timestamps, source/connector identifiers, department/status and selected names, not anomaly labels or arbitrary raw metadata. One run stores configuration, status, progress and results; a separate immutable ModelVersion stores representation, version and PNML. Opportunity findings live in the same atomic results document because they are derived from that snapshot; a separate independent table is not justified yet. Migration 0004 adds process_analyses and process_model_versions with tenant/model references.

Background analysis runs in a single in-process worker, outside the FastAPI event loop. Admission locks the organization row and allows one active analysis per tenant. Results/model commit atomically; errors store a generic type-based message without raw source content. Phase progress is pending 0%, running 5%, completed 100%, never a fabricated continuous estimate. This is not a durable job scheduler: a crash can strand active analyses, requiring operator intervention. No automatic restart/retry endpoint or process-wide hard CPU timeout is implemented. Tenant settings remain development-only bearer authorization, not production identity/RBAC/RLS.

## Preparation, performance and interpretation
See [algorithms](process-discovery-algorithms.md) for case/field selection, filters, deterministic ties, quality reports, complexity and PM4Py comparison. See [conformance](conformance-analysis.md) for sampling, metrics and alignment limits; [scoring](automation-opportunity-scoring.md) for features/formula and scenario semantics.

Duration is elapsed between recorded events. Mean/median/P90/P95 transition intervals, case durations, department-level incoming intervals, rework and variant durations are observed statistics. Department attribution uses the receiving event's department, not responsibility or causality. Bottlenecks rank total elapsed contribution and report its share of summed case elapsed time. Parallel execution cannot be established from event ordering alone. Red graph edges highlight the largest mean intervals, while API bottlenecks rank total contribution; these are different explicit views.

## API
All endpoints require the existing opt-in development bearer key under /api/v1/mining:

| Method/path | Behaviour |
|---|---|
| POST /analyses | Validated configuration; create background run (202). |
| GET /analyses | Paged history. |
| GET /analyses/{id} | Status, phase progress, quality/timings, saved model IDs. |
| GET /analyses/{id}/graph | Observed DFG; frequency/probability filtering. |
| GET /analyses/{id}/model | Structured inferred process tree/Petri net. |
| GET /analyses/{id}/variants | Paged variants; activity, minimum frequency, rare singleton filter. |
| GET /analyses/{id}/variants/{variant}/cases | Paged individual case events/provenance. |
| GET /analyses/{id}/variants/{left}/compare/{right} | Measured sequence/frequency/duration comparison. |
| GET /analyses/{id}/performance | Case/department elapsed metrics, long-running cases and bottlenecks. |
| GET /analyses/{id}/bottlenecks | Paged elapsed contribution findings. |
| GET /analyses/{id}/conformance | Held-out or explicit comparison metrics and diagnostics. |
| POST /analyses/{id}/conformance | Start another run using the saved reference model, with caller filters. |
| GET /analyses/{id}/patterns | Paged contiguous case-support patterns. |
| GET /analyses/{id}/opportunities | Paged activity/workflow heuristics and evidence. |
| GET /analyses/{id}/export?format=json or pnml | Analysis report or process model. |

Limits: 50,000 selected events, 100 activities, 1000 events per discovery trace, pattern length 2–8, pagination 1–200 (history/cases 1–100). Over-limit selection fails rather than silently truncating. Date filters need UTC offsets and end is exclusive. Select case_id or entity_id for case identity; canonical activity/timestamp are the supported columns. Include terminal_activities to make completion observable. Missing references return 404; unfinished outputs and concurrent admission return 409; invalid configuration returns 422. Exports include tenant-protected snapshots and are memory-buffered within the analysis cap.

```sh
curl -X POST http://localhost:8000/api/v1/mining/analyses \
  -H "Authorization: Bearer $SIMULATION_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"connector_id":"YOUR_INGESTED_CONNECTOR_ID","terminal_activities":["Case closed","Sales order fulfilled"],"noise_threshold":0.0}'
```

The Process Intelligence panel configures source/date/department/activity filters, discovery/noise, patterns, reference models, alignment requests and heuristic weights. It polls actual status/history, displays quality, interactive DFG and inferred Petri graph/tree, variants/cases/comparison, bottlenecks, conformance, patterns and opportunities, with PNML/JSON downloads. React Flow supplies node dragging, pan/zoom/minimap, directed edges, frequency widths and click inspection. Initial grid positioning is a layout convenience, not a claimed semantic flow layout. Several detailed result panels expose structured JSON to keep diagnostics inspectable; they are functional but not a polished chart suite. The independent audit exercised the main path in Chromium. See [browser evidence](verification/end-to-end-verification.md).

## Reproducibility and verification
From apps/backend:
```sh
uv sync --frozen --python 3.12
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy app
MPLCONFIGDIR=/tmp/automata-mpl PM4PY_SHOW_PROGRESS_BAR=False uv run python -m app.mining.benchmark
```

The benchmark warms library imports, generates seed-42 ERP events, and analyzes earliest timestamp prefixes of 1000, 10000 and 50000 events, retaining partial cases explicitly. Anomaly labels are accessed only after analysis for delay-group evaluation. Timing includes tracemalloc overhead and pipeline work, not database retrieval or generation. Memory is peak Python allocations, not total RSS. Results are in benchmarks/milestone-04-process-mining.json. Run migration/integration/Compose checks through CI when Docker/services are unavailable locally. See [milestone evidence](milestones/04-process-mining.md).

## Known limits
No production authentication, durable analysis scheduler, global CPU/memory enforcement, full-representativeness guarantee or real-time process mining. Source-labelled cases may represent partial observations. Strict business completion, resource utilization, causal effects, true execution effort and achievable savings cannot be inferred from these logs. PM4Py library licenses apply independently of Automata's MIT source notice. No trained ML models, autonomous agents or execution of recommendations are implemented. Milestone 5 requires explicit approval.
