# opsPilot AI

opsPilot AI is a planned debugging platform for Python applications. It will group recurring exceptions, investigate them against authorized source code and propose a patch that a developer can review before opening a GitHub pull request.

**Status — documentation only.** The SDK, backend, frontend and infrastructure have not been scaffolded. There is no application to install or run yet. Follow [progress](docs/PROGRESS.md) for verified work and the [development plan](docs/DEVELOPMENT_PLAN.md) for the next step.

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

Future walkthroughs belong in `docs/learning/STEP_XX.md`. The first one will accompany the first implementation step.
