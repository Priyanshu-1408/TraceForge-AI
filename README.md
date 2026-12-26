# opsPilot AI

opsPilot AI is a planned debugging platform for Python applications. It will group recurring exceptions, investigate them against authorized source code and propose a patch that a developer can review before opening a GitHub pull request.

**Status — Step 03, monorepo setup.** The workspace, dependency locks and development checks are ready. There is no running API, dashboard or SDK yet. No credentials or external services are required for setup. Follow [progress](docs/PROGRESS.md) and the [development plan](docs/DEVELOPMENT_PLAN.md).

## Local setup

Use Git, [Node.js 24 LTS](https://nodejs.org/en/about/previous-releases) and [uv](https://docs.astral.sh/uv/getting-started/installation/). The reference versions are Node 24.24.0 from `.nvmrc`, npm 11.21.3 bundled with it, uv 0.14.0 and Python 3.12. Run the commands in the repository root. The first installation needs network access.

### Windows PowerShell

Install Node 24.24.0 from the [Node.js distribution](https://nodejs.org/dist/v24.24.0/) or select it in your version manager. With an existing Python launcher, `py -m pip install --user uv==0.14.0` installs uv. Ensure the user Scripts directory is on PATH, then open a new terminal. The `.cmd` suffix works with PowerShell policies that block npm's script wrapper.

```powershell
node --version
npm.cmd --version
uv --version
uv python install 3.12
npm.cmd run setup
npm.cmd run check
```

### Linux and macOS

Use an installed Node 24.24.0, or run `nvm install` and `nvm use` with nvm. Install uv using the official instructions above or `pipx install uv==0.14.0` if pipx is available.

```sh
node --version
npm --version
uv --version
uv python install 3.12
npm run setup
npm run check
```

### Root commands

| Command | Effect |
| --- | --- |
| `npm run setup` | Rebuild Node dependencies with `npm ci --ignore-scripts` and sync the locked Python environment in `backend/.venv/`. No activation is needed. |
| `npm run lint` | Run Ruff on Python projects and Biome on frontend and root configuration. |
| `npm run format` | Apply Ruff and Biome formatting to source files. Review the resulting diff. |
| `npm run format:check` | Check formatting without rewriting files. |
| `npm test` | Run the repository setup tests with Python 3.12 and the standard library. |
| `npm run check` | Run lint, formatting checks and tests in order. |

Use the root npm workspace for `frontend/`. Add packages with `npm install --workspace frontend --save-exact <package>@<version>` and commit the root `package-lock.json`. For backend dependencies use `uv add --project backend "name==version"` and commit `backend/uv.lock` with its manifest. Use `--dev` for backend development tools. Keep one lockfile per package manager at this stage. Review generated changes before committing. Do not install the planned UI, database or AI stack until its step.

## Environment files

These templates describe future configuration. None is read by the setup commands. Copy only when needed and never overwrite an existing local file.

| Template | Local destination | Contents |
| --- | --- | --- |
| [Backend](backend/.env.example) | `backend/.env` | Service configuration and server-side credentials. Keep private keys outside the repository and supply their path. |
| [Frontend](frontend/.env.example) | `frontend/.env.local` | Public API URL and browser-safe Supabase settings. Never place secrets in `NEXT_PUBLIC_*`. |
| [Demo app](demo-app/.env.example) | `demo-app/.env` | Future SDK endpoint and a disposable ingestion-only key. |

For example, run `Copy-Item backend/.env.example backend/.env` in PowerShell or `cp backend/.env.example backend/.env` on Linux and macOS after confirming the destination is absent. Keep credentials and dumps out of templates and review `git status --short` before committing. Ignore rules cannot protect secrets pasted into tracked files.

## Workspace

| Directory | Responsibility |
| --- | --- |
| `frontend/` | Private npm workspace for the Next.js interface and sessions |
| `backend/` | Python 3.12 dependency configuration for the FastAPI monolith |
| `sdk/` and `demo-app/` | Future independent Python client and synthetic demo |
| `evaluations/` | Future labeled synthetic debugging cases |
| `tests/` | Cross-project configuration tests |
| `docs/` | Design, learning notes and progress |
| `.github/workflows/` | Reserved for future CI workflows |

## A debugging session

Suppose checkout fails five times in three minutes with `AttributeError: 'NoneType' object has no attribute 'strip'`. Each traceback points to `orders/checkout.py:42`, where the code calls `coupon.strip()`.

1. The Python SDK sends sanitized events. opsPilot AI groups the exceptions into one high-priority incident and keeps the five occurrences visible.
2. The developer selects the incident. The investigation retrieves the function and its callers at a specific Git commit. The traceback shows that `coupon` was `None`. An optional argument in a caller suggests how it got that value.
3. The developer asks the debugging chat which caller can omit the coupon. The answer cites source lines or explains what evidence is missing.
4. The workflow proposes a small diff and reports static checks, remaining risks and tests for the maintainer to run. Connected code is never executed by opsPilot AI.
5. The developer inspects the exact patch and target. Approval permits creation of a branch and pull request. Rejection stops the workflow. Merging and deployment remain outside the product.

## Planned stack

| Area | Technology |
| --- | --- |
| Dashboard | Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, Recharts |
| API and SDK | Python, FastAPI, Pydantic, SQLAlchemy, Alembic and a lightweight Python client |
| Investigation | LangGraph, Groq API, GPT-OSS 120B via the OpenAI-compatible Python SDK, structured outputs and tool calling |
| Retrieval and storage | Custom retrieval-augmented generation (RAG), Sentence Transformers, PostgreSQL on Supabase with pgvector |
| Identity and repository access | Supabase Auth with GitHub OAuth, GitHub App and GitHub REST API |
| Development and hosting | Docker, Docker Compose, GitHub Actions, Vercel, Render and Supabase |

One modular backend hosts all four AI nodes in a single workflow. The design favors a solo developer's budget and uses free tiers where practical.

## Repository guide

| Document | What it answers |
| --- | --- |
| [Project specification](docs/PROJECT_SPEC.md) | What should a developer be able to do, and how will we know it works? |
| [Architecture](docs/ARCHITECTURE.md) | How do events, source evidence, decisions and GitHub writes flow through the system? |
| [Security](docs/SECURITY.md) | What can each caller access, and what must block a write? |
| [Development plan](docs/DEVELOPMENT_PLAN.md) | In what order should the features be built and verified? |
| [Progress](docs/PROGRESS.md) | What actually exists and which checks have run? |
| [Repository instructions](AGENTS.md) | How should contributors implement, test and document each step? |

See the [architecture walkthrough](docs/learning/STEP_02.md) and [monorepo setup walkthrough](docs/learning/STEP_03.md).
