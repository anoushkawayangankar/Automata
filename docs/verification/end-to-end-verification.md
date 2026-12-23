# End-to-end verification

## API and persistence

`test_full_pipeline` uses real FastAPI routes and background workers. It generates 20 purchase orders in a disposable tenant, exports 323 simulation events, submits JSON import batches of 37, waits for persistence and re-submits the same export. First ingestion accepts 323 and rejects zero. Repeat identifies 323 duplicates and inserts zero. A direct SQL query, tenant statistics and the mining selected-event count reconcile to 323. It reads DFG, variants, bottlenecks, conformance, patterns and opportunities, checks PM4Py DFG agreement and zero holdout overlap, and verifies JSON and PNML exports. Locally this test uses disposable file-backed SQLite. With RUN_INTEGRATION=1 it uses the migrated PostgreSQL service in CI. The regression fixture does not patch background dispatch.

Other audit tests inject a failure before the second ingestion batch commit, observe the retained checkpoint and retry. Readiness fault tests independently simulate connection failures in each dependency. CI runs live PostgreSQL and Redis checks and the Compose readiness smoke. Local Docker/PostgreSQL/Redis executables were unavailable. A worker process kill followed by restart was not executed. Source review confirms no automatic analysis recovery and an active analysis blocks duplicate admission.

## Browser

Playwright 1.66.1 drove installed Chrome against production-built Next.js and Uvicorn on loopback with a disposable SQLite persistence layer. It created and tested a connector, mapped the source activity field, uploaded 13 valid records and one invalid record and observed actual job counts and quarantine data. It then started analysis, observed terminal progress, clicked a DFG node, compared variants, inspected bottleneck/conformance/pattern/opportunity results and downloaded both PNML and JSON. Screenshots show [Integrations](screenshots/ingestion.png) and [Process Intelligence](screenshots/process-graph.png).

A browser console 404 was traced to /favicon.ico. No business API failures, uncaught page errors or non-aborted request failures were observed in the successful path. Readiness returned 503 with Redis unavailable in this isolated setup. The browser scenario does not test every loading/empty/error state, visual encoding for every result, browser retry controls, cross-browser layout or PostgreSQL browser deployment. Structured JSON diagnostics remain visible in several panels. These checks are partial for those UI requirements.

Re-run `tests/browser/milestone-audit.cjs` with Playwright and Chrome installed, using a disposable development application. Set AUDIT_FRONTEND_URL and SIMULATION_API_KEY, configure the frontend API origin at build time and allow the corresponding origin in CORS. Screenshots are written under docs/verification/screenshots.

## Verification counts and release evidence

The audit local full suite ran 54 cases, with **50 passed, zero failed and four skipped**. The skips were existing live tests for PostgreSQL/Redis readiness, simulation persistence, concurrent ingestion and mining persistence. Docker and native service binaries were unavailable locally. The newly added complete pipeline test ran on SQLite locally and selects PostgreSQL in CI. Ruff lint/format, mypy, frontend ESLint, TypeScript and a production build passed. Browser audit script returned success after classifying the favicon and readiness messages described above. Test runs produced third-party deprecation warnings.

The first audit application commit 30f3fae passed all GitHub Actions jobs, including the new full pipeline on PostgreSQL. The workflow upgrades to the current schema, downgrades to 0001 and upgrades again. Compose runs a separate build and readiness job. The final audit commit and patch tag are verified against GitHub following publication. [Audit CI](https://github.com/anoushkawayangankar/Automata/actions/runs/51309207829)
