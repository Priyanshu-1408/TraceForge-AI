# Step 03 · Monorepo setup

**2026-12-26 · Complete.** The [setup guide](../../README.md#local-setup) covers Windows, Linux and macOS. This step establishes repeatable development commands before any application code is introduced.

## Concepts used

- A monorepo can have separate dependency boundaries. npm manages the frontend workspace. uv manages the backend environment. The future SDK stays independent of both.
- A manifest declares direct requirements. A lockfile records the resolved dependency graph and artifact hashes. A locked install catches incompatible manifest edits.
- EditorConfig supplies common editor defaults. Ruff handles Python and Biome handles frontend and JSON files. Git attributes keep repository text consistent across operating systems.
- Git ignore rules apply to file paths. They cannot remove secrets already tracked or detect a real key pasted into an example.

## Changed files

| Paths | Role |
| --- | --- |
| `.editorconfig`, `.gitattributes`, `.gitignore` | Whitespace, line endings and private or generated files |
| `.python-version`, `backend/pyproject.toml`, `backend/uv.lock`, `ruff.toml` | Python version, backend dependencies, resolution and lint policy |
| `.nvmrc`, `package.json`, `package-lock.json`, `frontend/package.json`, `biome.json` | Node version, npm workspace, root commands, resolution and formatting |
| `backend/.env.example`, `frontend/.env.example`, `demo-app/.env.example` | Separate server, browser and monitored application configuration |
| `sdk/README.md`, `evaluations/README.md`, `.github/workflows/.gitkeep` | Preserve project boundaries and track the empty workflow directory |
| [tests/test_setup.py](../../tests/test_setup.py) | Repository checks using Python's standard library |
| [README](../../README.md), [architecture](../ARCHITECTURE.md), [plan](../DEVELOPMENT_PLAN.md), [progress](../PROGRESS.md) and this note | Setup instructions, actual paths, updated sequence and verification |

## Important functions and classes

`RepositorySetupTests` is the only new test class. It checks Git exclusions with `git check-ignore --no-index`, verifies blank credential fields in templates, compares Python package versions against the manifest and checks npm workspace metadata and direct pins. The NUL-separated Git input preserves path boundaries on Windows. There are no application classes or route handlers yet.

## Data flow

1. `npm run setup` reads the root package scripts. `npm ci` installs the locked workspace dependencies without running package lifecycle scripts.
2. `uv sync --project backend --locked` resolves the selected Python 3.12 interpreter and synchronizes `backend/.venv/` with the existing lock. A stale lock stops setup.
3. `npm run check` runs lint, a non-writing formatting check and unit tests in sequence. A failing command stops the chain. No GitHub, Supabase or Groq credentials are read.

## Architecture decisions

Use one private npm workspace and a backend-local uv project. The runtime dependencies are limited to FastAPI, Pydantic and Uvicorn. Ruff and Biome cover formatting and linting without additional plugins. Standard-library tests avoid a test framework dependency. Keep the SDK, UI framework, database stack, model libraries and CI workflows for their requested steps.

## Commands to run

From the repository root with Git, Node 24, npm 11 and uv on PATH, use these PowerShell commands. On Linux and macOS replace `npm.cmd` with `npm`.

```powershell
uv python install 3.12
npm.cmd run setup
uv lock --project backend --check
npm.cmd test
npm.cmd run format
npm.cmd run check
```

These checks ran on Windows with isolated tools. The Python install used `--no-bin` to avoid changing system defaults. The first formatting check found a JSON layout issue and Biome flagged a deprecated option. The corrected configuration passed lint, formatting and all four tests. A repeated offline setup left both lockfiles unchanged.

## Manual verification steps

1. Check `node --version`, `npm.cmd --version` and `uv --version`. Verified Node 24.24.0, npm 11.21.3 and uv 0.14.0 on Windows.
2. Check imports with `uv run --project backend --locked python -c "import fastapi, pydantic, uvicorn"`. Verified with Python 3.12.16.
3. Inspect `git status --short` and confirm the examples and lockfiles are visible to Git while environments, caches and credentials are excluded. Reviewed locally and tested using synthetic filenames.
4. Repeat the setup on Linux or macOS and expect the same four checks to pass. This remains unverified on those platforms.

## Known limitations

The initial install needs access to package registries. There is no development server, database, UI, SDK implementation or active GitHub Actions workflow. The environment examples are reserved for future integrations.

## Suggested learning exercises

1. Use `git check-ignore -v --no-index backend/.env` to find the rule protecting the backend environment.
2. Compare a direct Python dependency in the manifest with its transitive dependencies in the lockfile.
3. Explain why a GitHub App private key must never appear in a frontend environment variable.
