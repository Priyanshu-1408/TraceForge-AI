# opsPilot AI progress

**Last updated 2026-12-26** · Step 04 complete · FastAPI foundation

The backend serves public health and service metadata endpoints. There is no database schema, authentication, provider connection, incident workflow or deployment yet.

## Documentation baseline

| Area | Record |
| --- | --- |
| Product | [README](../README.md) and [project specification](PROJECT_SPEC.md) define the Python MVP, 12 feature checks and a synthetic demonstration. |
| Design | [Architecture](ARCHITECTURE.md) and [security](SECURITY.md) describe one workflow, scoped retrieval, static validation and explicit approval before writes. |
| Delivery | [Development plan](DEVELOPMENT_PLAN.md) and [repository instructions](../AGENTS.md) specify the step order, tests, progress updates and learning notes. |
| Workspace | [Ignore rules](../.gitignore) cover local secrets and generated artifacts. The baseline reserved `docs/learning/` for future walkthroughs. |

### Baseline verification

- Parsed all seven Markdown files and resolved all 33 internal links, including section anchors. Reviewed the 12 MVP capabilities, six workflow nodes, 20 proposed steps and nine required learning-note sections.
- Checked `.gitignore` in a temporary repository with `git check-ignore --no-index --stdin -z`. All 24 private or generated paths were ignored and all 18 source, example and configuration paths remained trackable.
- Application tests were not run. No implementation or test runner exists yet.

## Step 02 · System architecture

**2026-12-25 · Design complete.** [Learning note](learning/STEP_02.md)

- [Architecture](ARCHITECTURE.md) assigns business logic to FastAPI, UI and session work to Next.js, and event capture to the SDK. It documents incident rules, alternative designs, hosting limits and scaling signals.
- [Investigation](INVESTIGATION.md) covers the GitHub App, pinned source, RAG, four AI nodes in one graph and two non-AI nodes for approval and PR execution.
- [Data and jobs](DATA_AND_JOBS.md) covers the relational model, project isolation, a single PostgreSQL-backed runner, leases, retries and budgets.
- [REST contracts](API_CONTRACTS.md) and the [threat model](SECURITY.md#threat-model) define request boundaries, failure behavior and negative test cases.
- The [plan](DEVELOPMENT_PLAN.md#design-baseline) reserves Step 01 for the documentation baseline and Step 02 for this design. The original 20 unstarted implementation steps retain their order as Steps 03–22.

### Step 02 verification

- Parsed all 11 Mermaid blocks with Mermaid 11.17.2. Rendered them locally in an isolated headless browser, reviewed the layouts and simplified the system and investigation diagrams.
- Reviewed the duplicate-event, cross-project, missing-evidence, stale-review and lost-PR-response paths against the written contracts.
- Parsed 11 Markdown files and resolved 82 internal links and section anchors. Confirmed 28 distinct HTTP method/path pairs and parsed all six JSON examples. Checked the example event IDs and UUIDs, the step sequence and all nine learning sections.
- `git diff --check` passed with Windows line-ending warnings. A separate whitespace and scope check covered the new untracked documents as well. Only the eight intended Markdown files under `docs/` changed.
- No application tests, migrations, live OAuth flows, model calls, GitHub operations or deployment tests were run. There is no application implementation yet.

**Open items.** The hosting budgets and proposed thresholds need measurement. Runtime checks for isolation, retries and approval remain work for the relevant implementation steps. No blocker remains for the architecture design.

## Step 03 · Monorepo setup

**2026-12-26 · Complete.** [Setup guide](../README.md#local-setup) · [Learning note](learning/STEP_03.md)

- Created `frontend/`, `backend/`, `sdk/`, `demo-app/`, `evaluations/` and `.github/workflows/`. Kept existing documentation in `docs/` and aligned the architecture paths with the requested layout.
- Configured the Python 3.12 backend with uv, the Node 24 LTS workspace with npm, Ruff, Biome, EditorConfig, Git exclusions and three sanitized environment templates. Kept UI, database and AI dependencies deferred.
- Documented setup for Windows and Linux/macOS. The health endpoint moved to Step 04 so this step stays limited to the repository foundation. Later planned steps follow in their existing order.

### Step 03 verification

- Windows PowerShell with Python 3.12.16, uv 0.14.0, Node 24.24.0 and npm 11.21.3. The reference tools were installed locally under ignored `.local/` without changing system defaults.
- `uv lock --project backend --check` succeeded. FastAPI, Pydantic and Uvicorn imported at their pinned versions.
- `npm.cmd run setup` succeeded, including an offline repeat using cached dependencies. Both lockfile hashes remained unchanged.
- `npm.cmd test` passed all four setup tests. The initial formatting check flagged a workspace array and Biome reported a deprecated setting. Both were corrected. `npm.cmd run format` and `npm.cmd run check` then passed with Ruff, Biome and all four tests.
- Reviewed 24 intended files. Parsed the JSON and TOML configurations and resolved 98 internal links across 14 Markdown files. All nine required learning sections are present.
- No remaining setup blocker. Linux and macOS instructions have not been run on those systems. There are no application tests or active service integrations yet.

## Step 04 · FastAPI foundation

**2026-12-26 · Complete.** [Startup instructions](../README.md#run-the-api) · [Learning note](learning/STEP_04.md)

- Created the modular `backend/app/` package, app factory and public `GET /health` and `GET /api/v1/info` routes. Updated the planned API prefix from `/v1` to `/api/v1`.
- Added Pydantic Settings, an exact-origin CORS allowlist, request IDs, JSON request logs and centralized safe errors. No external credentials or environment file are required.
- Added pytest and the FastAPI test client's HTTP dependency to the development group. The root test command now includes backend and repository tests.

### Step 04 verification

- On Windows with Python 3.12.16, `uv lock --project backend --check` and `uv sync --directory backend --locked` succeeded.
- `uv run --directory backend --locked python -m pytest -q` passed 19 backend tests. `npm.cmd run check` passed Ruff and Biome lint and formatting plus all 23 tests, including the four repository checks.
- Corrected import grouping and formatting reported by Ruff. An earlier run hit Windows permissions on temporary files and the pytest cache. The configuration test now uses the checked-in template and the two execution contexts have separate caches. The final runs completed without warnings.
- Started Uvicorn on `127.0.0.1:8000` without credentials or a `.env` file. Verified both HTTP 200 bodies, a safe 404, matching request IDs, allowed-origin headers and JSON logs without the synthetic query value. The test server stopped after verification.
- No blocker remains for this step. Linux and macOS execution was not tested. Health reports process liveness only.

## Next planned step

[Step 05](DEVELOPMENT_PLAN.md#phase-1--establish-the-service-boundary) proposes SQLAlchemy session management, an initial Alembic migration and disposable PostgreSQL. It has not started.
