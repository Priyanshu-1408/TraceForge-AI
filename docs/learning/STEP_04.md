# Step 04 · FastAPI foundation

**2026-12-26 · Complete.** The first two public routes make it possible to check that the server is alive and identify its API version without configuring external services.

## Concepts used

- An **application factory** assembles FastAPI, configuration, routers and middleware. Tests can construct isolated routes without adding diagnostic endpoints to the running server.
- **Pydantic Settings** reads defaults, an optional backend environment file and process variables. Process variables take precedence. Response models expose a smaller, explicitly selected set of public fields.
- **Middleware** surrounds the route. A request ID identifies one exchange in both the response and the structured application logs.
- **CORS** controls which browser origins may read responses. Authentication and project authorization remain separate future work.

## Changed files

| Paths | Purpose |
| --- | --- |
| [backend/app/main.py](../../backend/app/main.py) and package `__init__.py` files | Assemble the app and define the requested module boundaries. Models, services, repositories, integrations, agents and RAG remain empty of business logic. |
| [api/health.py](../../backend/app/api/health.py), [api/v1.py](../../backend/app/api/v1.py), [schemas/system.py](../../backend/app/schemas/system.py) | Public routes and typed response contracts |
| [core/config.py](../../backend/app/core/config.py), [core/logging.py](../../backend/app/core/logging.py), [core/middleware.py](../../backend/app/core/middleware.py), [core/errors.py](../../backend/app/core/errors.py) | Settings, JSON logging, request correlation and safe errors |
| `backend/.env.example`, `backend/pyproject.toml`, `backend/uv.lock` | Defaults, pytest discovery and pinned runtime and test dependencies |
| [test_api.py](../../backend/tests/test_api.py), [test_config.py](../../backend/tests/test_config.py), `package.json`, `ruff.toml` | API tests, configuration tests, root test command and first-party import grouping |
| [README](../../README.md), [contracts](../API_CONTRACTS.md), [architecture](../ARCHITECTURE.md), [security](../SECURITY.md), [plan](../DEVELOPMENT_PLAN.md), [progress](../PROGRESS.md) and this note | Startup, active endpoints, verification and future scope |

## Important functions and classes

- `create_app()` builds a FastAPI instance. Uvicorn imports the ready-to-use `app` from `app.main`.
- `Settings.validate_origins()` accepts canonical HTTP(S) origins and rejects wildcards, embedded credentials and paths. `CORS_ORIGINS=[]` permits no cross-origin browser reads.
- `health()` returns `HealthResponse`. `info()` builds `InfoResponse` from the public application metadata and router version.
- `request_context()` chooses an ID and records the method, matched route template, HTTP status and elapsed time. `JsonFormatter` renders one JSON record per logged request.
- `http_error()`, `validation_error()` and `handle_unexpected_errors()` use `error_response()` to select fixed public messages. Raw exceptions and validation inputs stay out of the response.

## Data flow

1. A client sends `GET /api/v1/info` with an optional `X-Request-ID`. Missing, invalid or repeated IDs are replaced with a UUID.
2. The request middleware stores the ID in request-local state. CORS checks the origin and handles browser preflight requests.
3. The versioned router returns only the service name, package version and API version. If an endpoint fails before the response starts, the exception boundary produces a safe error body with the same ID.
4. The outgoing response receives CORS headers where allowed and the request ID. The application logs the route template instead of the raw URL. An unexpected exception adds its class name without its message.

## Architecture decisions

Keep `/health` independent of the version prefix so monitoring can continue across future API changes. Mount product routes under `/api/v1`. Add request tracing last so it runs first, including for CORS preflights. Handle unexpected endpoint exceptions inside CORS so approved browser clients can read safe error responses. Use Python logging and a JSON formatter to avoid another logging dependency.

## Commands to run

From the repository root with uv and Python 3.12 available, install from the lock and run the API tests.

```sh
uv sync --directory backend --locked
uv run --directory backend --locked python -m pytest -q
uv run --directory backend --locked python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

The locked sync and 19 backend tests passed on Windows. The repository-wide `npm.cmd run check` passed lint, formatting and all 23 tests after correcting import order, formatting and temporary-file permissions. Uvicorn was also tested directly with the synced Windows interpreter, using a three-request limit during verification so the process would exit. The command below runs until Ctrl+C.

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log
```

## Manual verification steps

| Check | Expected result | Verification |
| --- | --- | --- |
| Open `http://127.0.0.1:8000/health` without credentials | HTTP 200 with `{"status":"ok"}` | Verified over loopback HTTP |
| Open `http://127.0.0.1:8000/api/v1/info` | HTTP 200 with `opsPilot AI`, `0.0.0` and `v1` | Verified over loopback HTTP |
| Request an unknown path, then compare the response header, error body and log | HTTP 404 with one matching request ID and no raw query value in logs | Verified over loopback HTTP |
| Send allowed and disallowed browser preflights | Only an explicitly allowed origin and method pass | Verified in TestClient |
| Raise an error from a test-only route | Generic HTTP 500 with a request ID. No exception message, raw path value or token appears in the application log. | Verified in TestClient |

## Known limitations

The health check cannot establish database readiness. The CORS allowlist covers GET and the optional request ID header. Expand it as new endpoints require. The application cannot replace a response that has already started streaming. Use the documented `--no-access-log` flag to avoid a second server access log with raw URLs. Execution on Linux and macOS remains unverified.

## Suggested learning exercises

1. Send a request with `X-Request-ID: checkout-42` and compare the response and log. Repeat with an invalid ID.
2. Set `CORS_ORIGINS=[]`, restart the API and compare a browser preflight with a direct health request.
3. Read the test-only failing route and explain why the error handler sees the exception while the client receives fixed text.
